"""A script that cannot be rendered never costs a slot, a lost quiz never gets a second one, apt cannot hang a run. No network."""
import argparse, datetime as dt, json, os, random, subprocess, sys, time
from pathlib import Path
from unittest import mock
import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))
import facts, health, make_video as MV, render_failures as RF, scene

NOW = dt.datetime(2026, 12, 24, 12, tzinfo=dt.timezone.utc)


# ---------- a facts Short whose render fails ----------

@pytest.fixture
def queue(tmp_path, monkeypatch):
    (tmp_path / "state").mkdir(); (tmp_path / "out").mkdir(); q = tmp_path / "scripts/facts/queue"; q.mkdir(parents=True)
    for i in ("101", "102", "103", "104"):
        (q / f"{i}.json").write_text(json.dumps({"id": i, "topic": "everyday objects", "fact_check": {"pass": 2}}))
    for m in (facts, MV, health): monkeypatch.setattr(m, "ROOT", tmp_path)
    import hits
    monkeypatch.setattr(hits, "recent_hit_keys", lambda ch: set())
    return q


def run(monkeypatch, broken, tries=3, limit=60, how=None):
    """One produce-facts run. Returns the ids it tried to render."""
    tried = []
    def fake(a, seed, rng, path, sc):
        tried.append(sc["id"]); out = MV.ROOT / a.out; (out / f"{sc['id']}.mp4").write_text("video")
        if sc["id"] in broken: (how or (lambda: subprocess.run(["false"], check=True)))()
        facts.mark_done(path)
    monkeypatch.setattr(MV, "make_fact", fake)
    MV.make_facts(argparse.Namespace(channel="facts", out="out", tries=tries), 1, random.Random(1), limit=limit)
    return tried


def test_the_next_script_takes_the_slot_and_the_broken_one_is_reported(queue, monkeypatch):
    assert run(monkeypatch, {"101"}) == ["101", "102"]
    assert [f.name for f in (facts.ROOT / "out").iterdir()] == ["102.mp4"]  # the upload step takes everything in out/
    assert (queue / "101.json").exists() and not (queue / "102.json").exists()
    d = RF.failed_renders(facts.ROOT, "facts"); assert list(d) == ["101.json"] and d["101.json"]["n"] == 1
    line, = health.render_lines(); assert "facts/101.json could not be rendered" in line and "CalledProcessError" in line
    assert run(monkeypatch, {"101"}) == ["103"]  # the next run does not touch it


def test_one_more_try_after_two_days_then_never_until_it_is_edited(queue, monkeypatch):
    p = queue / "101.json"; pick = lambda h: facts.next_script("facts", NOW + dt.timedelta(hours=h))[1]["id"]
    RF.note_failed(facts.ROOT, "facts", {p: "boom"}, NOW)
    assert (pick(47), pick(49)) == ("102", "101")
    RF.note_failed(facts.ROOT, "facts", {p: "boom"}, NOW)
    assert pick(9999) == "102" and "until it is edited" in health.render_lines()[0]
    p.write_text(p.read_text().replace("everyday", "every-day"))
    assert pick(1) == "101" and not health.render_lines()


def test_a_dated_script_gets_its_second_try_before_the_window_ends(queue):
    p = queue / "101.json"; pick = lambda h: facts.next_script("facts", NOW + dt.timedelta(hours=h))[1]["id"]
    for until, want in ((30, "101"), (90, "102")):  # hours after the failure
        p.write_text(json.dumps({**json.loads(p.read_text()), "post_from": "2026-12-20T00:00:00Z", "post_until": (NOW + dt.timedelta(hours=until)).strftime("%Y-%m-%dT%H:%M:%SZ")}))
        RF.note_failed(facts.ROOT, "facts", {p: "boom"}, NOW); assert pick(10) == want
    RF.note_failed(facts.ROOT, "facts", {p: "boom"}, NOW); assert pick(60) == "102"  # twice is enough, window or not


def test_all_tries_together_leave_time_for_the_upload(queue, monkeypatch):
    clock = [0.0]; limits = []; import signal
    monkeypatch.setattr(time, "monotonic", lambda: clock[0]); monkeypatch.setattr(signal, "alarm", lambda s: limits.append(s) if s else None)
    def slow(): clock[0] += limits[-1]; raise MV.TooLong("slow")
    with pytest.raises(RuntimeError): run(monkeypatch, {"101", "102", "103"}, limit=MV.RENDER_LIMIT_S, how=slow)
    assert limits == [660, 660, 300] and sum(limits) == MV.RENDER_TOTAL_S


def test_a_fault_that_hits_every_script_blames_none(queue, monkeypatch):
    with pytest.raises(subprocess.CalledProcessError): run(monkeypatch, {"101", "102", "103", "104"})
    assert not RF.failed_renders(facts.ROOT, "facts") and len(list(queue.iterdir())) == 4
    with pytest.raises(subprocess.CalledProcessError): run(monkeypatch, {"101"}, tries=1)  # the smoke test must turn red


def test_a_broken_script_is_better_than_an_empty_queue(queue):
    RF.note_failed(facts.ROOT, "facts", {p: "boom" for p in queue.iterdir()}, NOW)
    assert facts.next_script("facts", NOW)[1]["id"] == "101"


def test_a_render_that_hangs_is_stopped(queue, monkeypatch):
    def hang():
        try: subprocess.run(["sleep", "30"])
        except Exception: pass  # the fail-soft code of a render must not swallow the limit
    t = time.time(); assert run(monkeypatch, {"101"}, limit=1, how=hang) == ["101", "102"] and time.time() - t < 10
    assert "longer than 1 s" in RF.failed_renders(facts.ROOT, "facts")["101.json"]["error"]


def test_the_report_needs_no_numpy():
    """report.yml installs requests and cryptography only."""
    code = "import sys; sys.modules.update(numpy=None, PIL=None); sys.path.insert(0, 'src'); import health; health.render_lines()"
    subprocess.run([sys.executable, "-c", code], cwd=REPO, check=True)


# ---------- thumbnail still ----------

def test_clean_frame_of_a_clip_shorter_than_a_second(tmp_path):
    for dur in (0.5, 3):
        c = tmp_path / f"{dur}.mp4"; subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s=320x180:d={dur}:r=30", str(c)], check=True)
        assert facts.clean_frame(c, tmp_path / "s.jpg").stat().st_size > 500
    (tmp_path / "bad.mp4").write_bytes(b"x"); assert facts.clean_frame(tmp_path / "bad.mp4", tmp_path / "s.jpg") is None


# ---------- quiz long-form whose state was lost ----------

up = pytest.importorskip("upload_youtube")
DESC = "50 questions\n\nChapters:\n0:00 Intro\n1:00 Round 1\n\n#quiz"


def channel(videos, status="processed"):
    """videos: [(id, title, hours ago, description)]"""
    yt = mock.MagicMock(); now = dt.datetime.now(dt.timezone.utc)
    yt.channels.return_value.list.return_value.execute.return_value = {"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "UU"}}}]}
    yt.playlistItems.return_value.list.return_value.execute.return_value = {"items": [
        {"snippet": {"title": t, "description": d, "publishedAt": (now - dt.timedelta(hours=h)).isoformat(), "resourceId": {"videoId": i}}} for i, t, h, d in videos]}
    yt.videos.return_value.list.return_value.execute.return_value = {"items": [{"id": v[0], "status": {"uploadStatus": status}} for v in videos]}
    yt.videos.return_value.insert.return_value.next_chunk.return_value = (None, {"id": "NEW"})
    return yt


@pytest.fixture
def retry(tmp_path, monkeypatch):
    """The upload step of a second run for the same slot, which rendered another quiz."""
    for k, v in {"CH": "quiz_long", "VIDS": tmp_path / "videos_quiz_long.json", "credentials": lambda: None, "MediaFileUpload": lambda *a, **k: None}.items(): monkeypatch.setattr(up, k, v)
    monkeypatch.setattr(up.long_uploads, "duration", lambda p: 60); monkeypatch.setattr(up.long_uploads, "status", lambda *a: "allowed")
    monkeypatch.setattr(up.funnel, "watch_next", lambda m, *a: m["description"]); monkeypatch.setattr(up.funnel, "short_desc", lambda m, yt: m["description"])
    seen = []; monkeypatch.setattr(up.funnel, "after_upload", lambda vid, m, yt: seen.append((vid, m["title"], m["description"]))); monkeypatch.setattr(up.playlists, "add", lambda *a: None)
    (tmp_path / "videos.json").write_text('[{"id": "SHORT"}]')
    def go(yt, **arms):
        monkeypatch.setattr(up, "build", lambda *a, **k: yt)
        (tmp_path / "made_quiz_native.json").write_text(json.dumps([{"ep": 5, "title": "Space Quiz: Score 40", "arms": {"hook": "h"}}]))
        m = tmp_path / "m.json"; m.write_text(json.dumps({"file": "v.mp4", "thumbnail": "t.jpg", "title": "Space Quiz: Score 40", "description": "new", "category": "Trivia",
                                                          "arms": {"format": "longform_native", "hook": "h", **arms}}))
        up.main(str(m)); return json.loads(up.VIDS.read_text()), seen, json.loads((tmp_path / "made_quiz_native.json").read_text())
    return go


def test_a_lost_quiz_is_recorded_and_gets_no_twin(retry, monkeypatch):
    yt = channel([("SHORT", "Quiz Short", 1, "x"), ("LOST", "Space Quiz: 50 Questions", 7, DESC)])
    vids, seen, made = retry(yt)
    assert not yt.videos.return_value.insert.called and not yt.thumbnails.return_value.set.called
    rec, = vids; assert rec["id"] == "LOST" and rec["title"] == "Space Quiz: 50 Questions" and set(rec["arms"]) == {"format", "slot"}
    assert (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(rec["published"])).total_seconds() > 6 * 3600  # its real time
    assert seen == [("LOST", "Space Quiz: 50 Questions", DESC)]  # the comment names the chapters of the video that is up
    assert made[-1]["title"] == "Space Quiz: 50 Questions"
    monkeypatch.setattr(health, "_json", lambda p, d: vids if "quiz" in p else d)
    line, = health.thumb_lines(); assert "Look at the thumbnail" in line and "LOST" in line  # nobody knows whether it was set
    vids, *_ = retry(yt); assert [v["id"] for v in vids] == ["LOST", "NEW"]  # known by now: the next quiz goes up


@pytest.mark.parametrize("video,status", [(("a", "Space Quiz", 80, DESC), "processed"), (("a", "Mystery of the coffee", 5, DESC), "processed"),
                                          (("a", "Emoji Quiz", 5, "a Short"), "processed"), (("a", "Space Quiz", 5, DESC), "failed")])
def test_other_videos_do_not_stop_the_quiz(retry, video, status):
    """An old one, another series, a Short and an upload YouTube rejected."""
    assert [v["id"] for v in retry(channel([video], status))[0]] == ["NEW"]


def test_a_lookup_that_fails_does_not_stop_the_quiz(retry):
    yt = channel([]); yt.playlistItems.return_value.list.return_value.execute.side_effect = RuntimeError("500")
    assert [v["id"] for v in retry(yt)[0]] == ["NEW"]


def test_the_retry_of_an_episode_draws_the_same_questions():
    import quiz_theme as QT
    draw = lambda: [q["id"] for r in QT.pick_rounds("Space", random.Random("space:5"), used=set()) for q in r["qs"]]
    assert draw() == draw() and 'random.Random(f"{slug}:{ep}")' in (REPO / "src/longform_quiz.py").read_text(encoding="utf-8")


# ---------- apt ----------

def apt(tmp_path, body, limits="2 2 2"):
    b = tmp_path / "bin"; b.mkdir(); log = tmp_path / "log"
    for n, t in {"apt-get": body, "dpkg": "exit 0", "sudo": 'exec "$@"'}.items():
        (b / n).write_text(f'#!/usr/bin/env bash\nLOG={log}; echo "{n} $*" >> $LOG\n{t}\n'); (b / n).chmod(0o755)
    m = tmp_path / "mirrors"; m.write_text("http://azure.archive.ubuntu.com/ubuntu/ priority:1\nhttps://archive.ubuntu.com/ubuntu/ priority:2\n")
    t = time.time()
    r = subprocess.run(["bash", str(REPO / "scripts/apt_install.sh"), "ffmpeg"], env={**os.environ, "PATH": f"{b}:{os.environ['PATH']}", "APT_LIMITS": limits, "APT_MIRRORS": str(m)},
                       capture_output=True, text=True, timeout=60)
    return r, log.read_text(), m.read_text(), time.time() - t


def test_a_hung_mirror_is_dropped_and_the_next_try_works(tmp_path):
    r, log, mirrors, s = apt(tmp_path, f'[ $(grep -c "^apt-get.*update" $LOG) -gt 1 ] || sleep 30')
    assert r.returncode == 0 and s < 20 and "try 1 failed" in r.stdout and "install -y -qq ffmpeg" in log
    assert "azure" not in mirrors and "archive.ubuntu.com" in mirrors


def test_apt_gives_up_loudly(tmp_path):
    r, log, *_ = apt(tmp_path, "exit 100"); assert r.returncode == 1 and "::error::" in r.stdout and log.count("\napt-get ") + log.startswith("apt-get ") == 3


def test_every_workflow_uses_the_limited_install():
    for f in (REPO / ".github/workflows").glob("*.yml"):
        t = f.read_text(encoding="utf-8")
        for line in t.splitlines(): assert "apt-get" not in line or line.lstrip().startswith("#"), (f.name, line)


# ---------- texts ----------

def test_the_weekly_plan_is_what_the_crons_do():
    import report
    n = {"quiz": 0, "facts": 0}
    for wf, ch in report.LONG_WF.items():
        for c in report.workflow_crons(REPO / ".github/workflows" / wf): n[ch] += len(c.split()[4].split(","))
    assert n == report.PLAN_WEEK
