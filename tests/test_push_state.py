"""scripts/push_state.sh with a real local git remote: what main changed while a video rendered must never lose the upload record."""
import json, os, shutil, subprocess
from pathlib import Path
import pytest
REPO = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("case", ["edited", "parked", "deleted", "state", "dirty"])
def test_upload_is_recorded_whatever_main_did_meanwhile(tmp_path, case):
    """Until 2026-12-23 `parked`, `deleted` and `dirty` ended in "state NOT saved": the next run would upload the same script again."""
    bin_ = tmp_path / "bin"; bin_.mkdir(); (bin_ / "sleep").write_text("#!/bin/sh\nexit 0\n"); (bin_ / "sleep").chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}
    for k in ("AUTHOR", "COMMITTER"): env[f"GIT_{k}_NAME"], env[f"GIT_{k}_EMAIL"] = "t", "t@example.org"
    git = lambda d, *a: subprocess.run(["git", *a], cwd=d, env=env, check=True, capture_output=True, text=True)
    run, main = tmp_path / "run", tmp_path / "main"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", "o.git"); git(tmp_path, "clone", "-q", "o.git", "run")
    for d in ("state", "scripts/facts/queue", "scripts/facts/done"): (run / d).mkdir(parents=True)
    for f in ("push_state.sh", "merge_state.py"): shutil.copy(REPO / "scripts" / f, run / "scripts" / f)
    q, v = run / "scripts/facts/queue/155.json", run / "state/videos_facts.json"
    q.write_text(json.dumps({"title": "T", "lines": [f"line {i}" for i in range(20)]}, indent=1)); v.write_text('[{"id": "A"}]')
    (run / "state/used.json").write_text('{"q": ["1"]}'); (run / "notes.txt").write_text("a\n")
    git(run, "checkout", "-q", "-B", "main"); git(run, "add", "-A"); git(run, "commit", "-qm", "i"); git(run, "push", "-q", "-u", "origin", "main")
    git(tmp_path, "clone", "-q", "o.git", "main"); other = main / "scripts/facts/queue/155.json"
    if case == "edited": other.write_text(other.read_text().replace("line 5\"", "line five\""))
    elif case == "parked": (main / "scripts/facts/parked").mkdir(); git(main, "mv", str(other), "scripts/facts/parked/")
    elif case == "deleted": git(main, "rm", "-q", str(other))
    else: (main / "state/used.json").write_text('{"q": ["1", "2"]}')
    git(main, "add", "-A"); git(main, "commit", "-qm", "main"); git(main, "push", "-q")
    shutil.move(str(q), run / "scripts/facts/done/155.json"); v.write_text('[{"id": "A"}, {"id": "NEW"}]')
    (run / "state/used.json").write_text('{"q": ["1", "3"]}'); git(run, "add", "state", "scripts"); git(run, "commit", "-qm", "facts: new video")
    if case == "dirty": (run / "notes.txt").write_text("b\n")
    r = subprocess.run(["bash", "scripts/push_state.sh"], cwd=run, env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    git(main, "pull", "-q")
    assert [x["id"] for x in json.loads((main / "state/videos_facts.json").read_text())] == ["A", "NEW"]
    assert [str(p.relative_to(main)) for p in (main / "scripts").rglob("155.json")] == ["scripts/facts/done/155.json"]
    assert "3" in json.loads((main / "state/used.json").read_text())["q"]
    if case == "edited": assert "line five" in (main / "scripts/facts/done/155.json").read_text()
