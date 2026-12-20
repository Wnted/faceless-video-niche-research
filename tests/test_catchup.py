"""catchup: long-form re-dispatch rules (2 h grace, once, a run after the cron counts as ran) + Shorts behaviour unchanged. No network."""
import sys, json, shutil, datetime as dt
from pathlib import Path
import pytest
REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))
import catchup

SAT_14 = dt.datetime(2026, 12, 19, 14, 0, tzinfo=dt.timezone.utc)  # longform-quiz cron (Sat 14:00)


@pytest.fixture
def env(tmp_path, monkeypatch):
    wf = tmp_path / ".github" / "workflows"; wf.mkdir(parents=True); (tmp_path / "state").mkdir()
    for f in ("longform-quiz.yml", "longform-facts.yml", "longform-explained.yml", "produce.yml", "produce-facts.yml"):
        shutil.copy(REPO / ".github" / "workflows" / f, wf / f)
    monkeypatch.setattr(catchup, "ROOT", tmp_path)
    st = {"runs": [], "since": [], "calls": []}

    def api(path, data=None):
        st["calls"].append((path, data))
        if data is not None: return {}
        if "created=" in path: return {"workflow_runs": st["since"]}
        return {"workflow_runs": st["runs"]}
    monkeypatch.setattr(catchup, "api", api)
    st["root"] = tmp_path
    st["dispatches"] = lambda: [(p, d) for p, d in st["calls"] if p.endswith("/dispatches")]
    return st


def at(monkeypatch, t, only=None):
    monkeypatch.setattr(catchup, "NOW", t)
    if only: monkeypatch.setattr(catchup, "LONG", {k: v for k, v in catchup.LONG.items() if k in only})


def videos(st, name, recs):
    (st["root"] / "state" / name).write_text(json.dumps(recs), encoding="utf-8")


def test_quiz_cron_7h_ago_no_record_no_run_dispatches_once(env, monkeypatch, capsys):
    at(monkeypatch, SAT_14 + dt.timedelta(hours=7), ["longform-quiz.yml"])
    catchup.longform()
    assert env["dispatches"]() == [("actions/workflows/longform-quiz.yml/dispatches", {"ref": "main", "inputs": {"upload": "true"}})]
    assert "dispatched" in capsys.readouterr().out


def test_run_created_after_cron_counts_as_ran(env, monkeypatch, capsys):
    at(monkeypatch, SAT_14 + dt.timedelta(hours=7), ["longform-quiz.yml"])
    env["since"] = [{"id": 1, "event": "schedule", "status": "completed", "conclusion": "success", "created_at": "2026-12-19T18:40:00Z"}]
    catchup.longform()
    assert env["dispatches"]() == [] and "ran after it" in capsys.readouterr().out


def test_push_smoke_run_after_cron_does_not_count(env, monkeypatch):
    at(monkeypatch, SAT_14 + dt.timedelta(hours=7), ["longform-quiz.yml"])
    env["since"] = [{"id": 2, "event": "push", "status": "completed", "created_at": "2026-12-19T15:00:00Z"}]
    catchup.longform()
    assert len(env["dispatches"]()) == 1


def test_feature_branch_runs_do_not_count(env, monkeypatch):
    at(monkeypatch, SAT_14 + dt.timedelta(hours=7), ["longform-quiz.yml"])
    env["since"] = [{"id": 4, "event": "workflow_dispatch", "head_branch": "ws/x", "status": "completed", "created_at": "2026-12-19T15:00:00Z"}]
    env["runs"] = [{"id": 5, "event": "workflow_dispatch", "head_branch": "ws/x", "status": "in_progress", "created_at": "2026-12-19T19:00:00Z"}]
    catchup.longform()
    assert len(env["dispatches"]()) == 1


def test_running_run_blocks_dispatch(env, monkeypatch):
    at(monkeypatch, SAT_14 + dt.timedelta(hours=7), ["longform-quiz.yml"])
    env["runs"] = [{"id": 3, "event": "workflow_dispatch", "status": "in_progress", "created_at": "2026-12-19T13:00:00Z"}]
    catchup.longform()
    assert env["dispatches"]() == []


def test_record_after_cron_no_dispatch(env, monkeypatch, capsys):
    at(monkeypatch, SAT_14 + dt.timedelta(hours=7), ["longform-quiz.yml"])
    videos(env, "videos_quiz_long.json", [{"id": "x", "published": "2026-12-19T15:20:00+00:00", "arms": {"format": "longform_native"}}])
    catchup.longform()
    assert env["dispatches"]() == [] and "uploaded after it" in capsys.readouterr().out
    assert not any("runs" in p for p, _ in env["calls"])  # no API call needed


def test_only_1h_past_cron_no_dispatch(env, monkeypatch):
    at(monkeypatch, SAT_14 + dt.timedelta(hours=1), ["longform-quiz.yml"])
    catchup.longform()
    assert env["dispatches"]() == []


def test_wednesday_quiz_slot_is_checked(env, monkeypatch):
    at(monkeypatch, dt.datetime(2026, 12, 23, 21, 0, tzinfo=dt.timezone.utc), ["longform-quiz.yml"])  # Wed 14:00 + 7 h
    catchup.longform()
    assert len(env["dispatches"]()) == 1


def test_facts_explained_record_does_not_satisfy_compilation(env, monkeypatch):
    at(monkeypatch, dt.datetime(2026, 12, 19, 20, 47, tzinfo=dt.timezone.utc), ["longform-facts.yml"])  # Sat 13:47 + 7 h
    videos(env, "videos_facts_long.json", [{"id": "e", "published": "2026-12-19T15:00:00+00:00", "arms": {"format": "longform_explained"}}])
    catchup.longform()
    assert [p for p, _ in env["dispatches"]()] == ["actions/workflows/longform-facts.yml/dispatches"]
    env["calls"].clear()
    videos(env, "videos_facts_long.json", [{"id": "c", "published": "2026-12-19T15:00:00+00:00", "arms": {"format": "longform_facts"}}])
    catchup.longform()
    assert env["dispatches"]() == []
    videos(env, "videos_facts_long.json", [{"id": "n", "published": "2026-12-19T15:00:00+00:00"}])  # no format: counts
    catchup.longform()
    assert env["dispatches"]() == []


def test_api_error_fails_soft_per_workflow(env, monkeypatch, capsys):
    at(monkeypatch, dt.datetime(2026, 12, 19, 21, 0, tzinfo=dt.timezone.utc))
    def boom(path, data=None): raise OSError("HTTP 500")
    monkeypatch.setattr(catchup, "api", boom)
    catchup.longform()
    out = capsys.readouterr().out
    assert out.count("check failed") == 2 and "longform-explained.yml" in out  # quiz + facts fail, explained has no slot


def test_shorts_behaviour_unchanged(env, monkeypatch, capsys):
    at(monkeypatch, dt.datetime(2026, 12, 19, 23, 0, tzinfo=dt.timezone.utc))
    monkeypatch.setattr(catchup, "LIVE", {"quiz": ("produce.yml", "videos.json")})
    catchup.main()
    assert env["dispatches"]() == [("actions/workflows/produce.yml/dispatches", {"ref": "main"})]
    assert "BEHIND" in capsys.readouterr().out


def test_recent_skips_late_cron_only_when_newest_upload_under_2h(tmp_path, monkeypatch):
    monkeypatch.setattr(catchup, "NOW", SAT_14)
    f = tmp_path / "v.json"
    f.write_text(json.dumps([{"published": "2026-12-19T08:00:00+00:00"}, {"published": "2026-12-19T12:30:00+00:00"}]))
    assert catchup.recent(f) == "skip=true"  # catchup posted 1.5 h ago, the late cron must not post again
    f.write_text(json.dumps([{"published": "2026-12-19T11:30:00Z"}]))
    assert catchup.recent(f) == "skip=false"
    f.write_text(json.dumps([{"uploaded": "2026-12-19T13:00:00"}]))  # naive timestamp = UTC, 'uploaded' field also counts
    assert catchup.recent(f) == "skip=true"
    f.write_text("[]")
    assert catchup.recent(f) == "skip=false"
    assert catchup.recent(tmp_path / "missing.json") == "skip=false"  # fails open: never blocks a post


def test_produce_workflows_gate_every_step_after_the_recent_check():
    import yaml
    for wf, job in (("produce.yml", "make"), ("produce-facts.yml", "make")):
        steps = yaml.safe_load((REPO / ".github" / "workflows" / wf).read_text(encoding="utf-8"))["jobs"][job]["steps"]
        i = next(k for k, s in enumerate(steps) if s.get("id") == "recent")
        assert "schedule" in steps[i]["if"] and steps[i].get("continue-on-error")
        for s in steps[i + 1:]:
            assert "steps.recent.outputs.skip != 'true'" in s.get("if", ""), (wf, s.get("name") or s.get("run") or s.get("uses"))


def test_recent_cli_prints_only_the_output_line(tmp_path):
    # the workflow appends stdout to $GITHUB_OUTPUT: any extra stdout line breaks the step and silently disables the guard
    import subprocess, sys
    f = tmp_path / "v.json"
    f.write_text(json.dumps([{"published": "2000-01-01T00:00:00+00:00"}]))
    r = subprocess.run([sys.executable, str(REPO / "src" / "catchup.py"), "recent", str(f)], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0 and r.stdout == "skip=false\n"
