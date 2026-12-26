"""scripts/get_voice.sh: takes our copy, falls back to the maker's page, never keeps a file with the wrong checksum. Small stand-in files, no network."""
import hashlib, os, re, shutil, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
FILES = {"kokoro-v1.0.int8.onnx": b"model" * 99, "voices-v1.0.bin": b"voices" * 99}


def run(tmp, ours=FILES, maker=FILES):
    """The real script with the checksums of the stand-in files; the two addresses are folders."""
    s = (ROOT / "scripts" / "get_voice.sh").read_text(encoding="utf-8")
    for n, data in FILES.items():
        s, c = re.subn(rf"({re.escape(n)}) [0-9a-f]{{64}}", rf"\1 {hashlib.sha256(data).hexdigest()}", s); assert c == 1, n
    (tmp / "scripts").mkdir(exist_ok=True); (tmp / "scripts" / "get_voice.sh").write_text(s, encoding="utf-8")
    for d, files in (("ours", ours), ("maker", maker)):
        shutil.rmtree(tmp / d, ignore_errors=True); (tmp / d).mkdir()
        for n, data in files.items(): (tmp / d / n).write_bytes(data)
    r = subprocess.run(["bash", str(tmp / "scripts" / "get_voice.sh")], capture_output=True, text=True, timeout=60,
                       env={**os.environ, "VOICE_OURS": f"file://{tmp}/ours", "VOICE_MAKER": f"file://{tmp}/maker", "VOICE_WAIT": "0"})
    return r.returncode, r.stdout


def good(tmp): return (tmp / "models" / "kokoro.onnx").read_bytes() == FILES["kokoro-v1.0.int8.onnx"] and (tmp / "models" / "voices.bin").read_bytes() == FILES["voices-v1.0.bin"]


def test_our_copy_alone_is_enough(tmp_path):
    c, out = run(tmp_path, maker={}); assert c == 0 and good(tmp_path) and "/maker" not in out


def test_maker_when_ours_is_gone_or_changed(tmp_path):
    c, out = run(tmp_path, ours={}); assert c == 0 and good(tmp_path) and out.count("::warning::") == 2
    shutil.rmtree(tmp_path / "models")
    c, _ = run(tmp_path, ours={n: b"something else" for n in FILES}); assert c == 0 and good(tmp_path)


def test_damaged_cache_is_fetched_again_and_good_cache_is_kept(tmp_path):
    (tmp_path / "models").mkdir(); (tmp_path / "models" / "kokoro.onnx").write_bytes(b"half a fi")
    c, _ = run(tmp_path); assert c == 0 and good(tmp_path)
    c, _ = run(tmp_path, ours={}, maker={}); assert c == 0 and good(tmp_path)


def test_nowhere_is_a_clear_error(tmp_path):
    c, out = run(tmp_path, ours={}, maker={n: b"wrong" for n in FILES})
    assert c == 1 and "::error::No voice" in out and not list((tmp_path / "models").iterdir())


def test_every_workflow_uses_the_script():
    bad = [p.name for p in (ROOT / ".github" / "workflows").glob("*.yml") if "thewh1teagle" in p.read_text(encoding="utf-8")]
    assert not bad, f"these fetch the voice themselves instead of scripts/get_voice.sh: {bad}"
