"""Library providers nasa: and blender: (src/nasa_media.py, src/blender_library.py). No network: downloads are faked."""
import hashlib, subprocess, sys
from pathlib import Path
import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import blender_library as B, clip_source as CS, facts, nasa_media as N

BASE = {"title": "Test world", "shows": "a grey ball", "credit": "NASA/JPL", "center": "JPL", "caption": "A test picture.", "file": N.FILES + "/image/T1/T1~orig.jpg",
        "media_type": "image", "orientation": "square", "w": 2000, "h": 2000, "is_artist_concept": False}


@pytest.fixture
def lib(monkeypatch, tmp_path):
    """Library with a photo T1, a concept T2, a video V1 and a file that is gone (G1); the fake download serves local files."""
    yy, xx = np.mgrid[0:1200, 0:1200]; ball = ((xx - 600) ** 2 + (yy - 600) ** 2 < 500 ** 2) * 160
    Image.fromarray(ball.astype(np.uint8)).convert("RGB").save(tmp_path / "ball.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=640x360:d=8:r=30", "-pix_fmt", "yuv420p", str(tmp_path / "v.mp4")], check=True)
    e = {"T1": dict(BASE), "T2": {**BASE, "is_artist_concept": True, "credit": "NASA/JPL-Caltech", "file": N.FILES + "/image/T2/T2~orig.jpg"},
         "V1": {**BASE, "media_type": "video", "start": 1, "length": 5, "orientation": "landscape", "file": N.FILES + "/video/V1/V1~orig.mp4"}, "G1": {**BASE, "file": N.FILES + "/image/G1/gone.jpg"}}
    monkeypatch.setitem(N._lib, str(N.DATA), e); calls = []
    monkeypatch.setattr(N, "download", lambda u: calls.append(u) or (None if "gone" in u else tmp_path / ("v.mp4" if u.endswith("mp4") else "ball.png")))
    monkeypatch.setattr(CS, "SOURCES", []); monkeypatch.setattr(CS, "NOTES", {}); monkeypatch.setattr(facts, "LAST_SOURCES", set(), raising=False)
    return e, calls


def first(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True)
    w, h = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", str(path)], capture_output=True, text=True).stdout.strip().split("x"))
    return np.frombuffer(r.stdout, np.uint8).reshape(h, w)


def test_unlisted_id_is_refused_without_any_download(lib, tmp_path):
    assert CS.resolve("nasa:PIA99999", 1, str(tmp_path), True) is None and lib[1] == []


def test_missing_file_returns_none_and_credits_nobody(lib, tmp_path):
    assert CS.resolve("nasa:G1", 1, str(tmp_path), True) is None and "nasa:G1" not in CS.NOTES


@pytest.mark.parametrize("land,shape", [(True, (1080, 1920)), (False, (1920, 1080))])
def test_still_keeps_the_whole_planet_on_black(lib, tmp_path, land, shape):
    a = first(CS.resolve("nasa:T1", 1, str(tmp_path), land)); assert a.shape == shape
    ys, xs = np.where(a > 80); assert ys.min() > 5 and ys.max() < shape[0] - 5 and xs.min() > 5 and xs.max() < shape[1] - 5
    assert abs((xs.max() - xs.min()) - (ys.max() - ys.min())) < 12  # still round


def test_credits_are_collected(lib, tmp_path):
    for s in ("nasa:T1", "nasa:T2"): CS.row(CS.resolve(s, .5, str(tmp_path), True), "pinned", "line", 0)
    assert facts.credit() == "Video clips: NASA/JPL and NASA/JPL-Caltech (artist's concept)."
    assert CS.NOTES["nasa:T1"]["url"] == "https://images.nasa.gov/details/T1"


@pytest.mark.parametrize("land", [True, False])
@pytest.mark.parametrize("aid", ["T2", "V1"])
def test_artist_concept_always_carries_its_label(lib, tmp_path, land, aid):
    e = lib[0][aid]; e["is_artist_concept"] = False; (tmp_path / "a").mkdir(); (tmp_path / "b").mkdir()
    plain = first(CS.resolve("nasa:" + aid, 1, str(tmp_path / "a"), land)).astype(int); e["is_artist_concept"] = True
    lab = first(CS.resolve("nasa:" + aid, 1, str(tmp_path / "b"), land)).astype(int)
    W, H = lab.shape[1], lab.shape[0]; box = np.asarray(N.label_layer(W, H))[:, :, 3] > 200
    assert box.sum() > 1500 and lab[box].mean() > 200 and lab[box].mean() > plain[box].mean() + 40
    assert "artist's concept" in CS.NOTES["nasa:" + aid]["source"] and CS.NOTES["nasa:" + aid]["title"].startswith(N.LABEL)
    e["is_artist_concept"] = None; assert CS.resolve("nasa:" + aid, 1, str(tmp_path), land) is None   # unclear = refused


@pytest.mark.parametrize("change,why", [
    ({"credit": "ESA/Hubble"}, "NASA is not"), ({"credit": "NASA/ESO"}, "ESO"), ({"caption": "Image copyright J. Doe."}, "third-party"), ({"caption": "© 2017 Somebody"}, "third-party"),
    ({"caption": "This artist's concept shows a star."}, "artist concept"), ({"w": 700}, "too small"), ({"file": "https://example.com/a.jpg"}, "images-assets"), ({"shows": ""}, "no shows"),
    ({"media_type": "video"}, "approved stretch"), ({"is_artist_concept": "yes"}, "true or false")])
def test_rules_fail_closed(change, why):
    assert N.problem("T1", BASE) is None and why in (N.problem("T1", {**BASE, **change}) or "")


def test_every_listed_asset_passes_the_rules():
    lib = N.json.loads(N.DATA.read_text(encoding="utf-8"))["assets"]
    assert {k: N.problem(k, e) for k, e in lib.items() if N.problem(k, e)} == {}


def test_download_rejects_a_cut_off_file(monkeypatch, tmp_path):
    class R:
        ok, status_code, headers = True, 200, {"Content-Length": "90000"}
        def __enter__(s): return s
        def __exit__(s, *a): pass
        def iter_content(s, n): yield b"x" * 50000
    monkeypatch.setattr(N, "CACHE", tmp_path / "c"); monkeypatch.setattr(N.requests, "get", lambda *a, **k: R())
    assert N.download(N.FILES + "/image/a/a.jpg") is None and list((tmp_path / "c").iterdir()) == []
    R.headers = {"Content-Length": "50000"}; assert N.download(N.FILES + "/image/a/a.jpg").stat().st_size == 50000


def test_docs_list_every_spec(lib, tmp_path):
    N.docs(tmp_path / "d.md"); t = (tmp_path / "d.md").read_text(encoding="utf-8")
    assert all(f"`nasa:{k}`" in t for k in lib[0]) and all(f"`blender:{k}`" in t for k, v in B.SHOTS.items() if v.get("sha256")) and "**Artist concept.**" in t


def test_blender_shot_from_the_release(monkeypatch, tmp_path):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=192x108:d=60:r=30", "-g", "30", "-pix_fmt", "yuv420p", str(tmp_path / "s.mp4")], check=True)
    data = (tmp_path / "s.mp4").read_bytes(); hits = []
    class R: ok, status_code, content = True, 200, data
    monkeypatch.setattr(B, "CACHE", tmp_path / "c"); monkeypatch.setattr(B.requests, "get", lambda u, **k: hits.append(u) or R())
    monkeypatch.setattr(B, "SHOTS", {"x": {"shows": "x", "sha256": hashlib.sha256(data).hexdigest()}, "bad": {"shows": "x", "sha256": "0"}, "new": {"shows": "x"}})
    dur = lambda p: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout)
    a = CS.resolve("blender:x", 5, str(tmp_path), True); assert 5 <= dur(a) < 11
    assert abs(dur(CS.resolve("blender:x", 90, str(tmp_path), True)) - 60) < .2 and len(hits) == 1   # whole loop, cached
    assert CS.resolve("blender:bad", 5, str(tmp_path), True) is None   # wrong checksum
    n = len(hits); assert CS.resolve("blender:new", 5, str(tmp_path), True) is None and CS.resolve("blender:nope", 5, str(tmp_path), True) is None and len(hits) == n
