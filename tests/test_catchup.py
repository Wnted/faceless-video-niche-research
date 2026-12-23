"""catchup: long-form re-dispatch rules (6 h grace, once, a run after the cron counts as ran) + Shorts behaviour unchanged. No network."""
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
    for f in ("longform-quiz.yml", "longform-facts.yml", "longform-explained.yml", "longform-sleep.yml", "produce.yml",
              "produce-facts.yml", "report.yml", "learn.yml"):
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


COMP = ("videos_facts_long.json", "compilation")  # a scheduled compilation workflow, to test the kind matching


def compilation_scheduled(env, monkeypatch, t):
    """Compilations are manual only now: give longform-facts.yml its old Wed + Sat cron back, in the test copy only."""
    (env["root"] / ".github" / "workflows" / "longform-facts.yml").write_text('on:\n  schedule: [{cron: "47 13 * * 3,6"}]\n', encoding="utf-8")
    monkeypatch.setattr(catchup, "LONG", {"longform-facts.yml": COMP})
    at(monkeypatch, t)


def test_facts_explained_record_does_not_satisfy_compilation(env, monkeypatch):
    compilation_scheduled(env, monkeypatch, dt.datetime(2026, 12, 19, 20, 47, tzinfo=dt.timezone.utc))  # Sat 13:47 + 7 h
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
    assert out.count("check failed") == 1 and "longform-explained.yml" in out  # quiz fails, explained and sleep have no slot


COMPILATIONS = ("longform.yml", "longform-facts.yml")


def test_compilations_have_no_schedule_but_keep_manual_dispatch():
    import yaml
    for wf in COMPILATIONS:
        path = REPO / ".github" / "workflows" / wf
        on = yaml.safe_load(path.read_text(encoding="utf-8"))[True]  # YAML 1.1 reads the key `on` as True
        assert "schedule" not in on and "upload" in on["workflow_dispatch"]["inputs"], wf
        assert catchup.crons_of(wf) == [] and wf not in catchup.LONG, wf


def test_no_catchup_dispatch_of_a_compilation_all_week(env, monkeypatch):
    shutil.copy(REPO / ".github" / "workflows" / "longform.yml", env["root"] / ".github" / "workflows" / "longform.yml")
    t0 = dt.datetime(2026, 12, 23, 0, 29, tzinfo=dt.timezone.utc)  # includes Wed + Sat 13:47 and Sun 16:23 + grace
    for h in range(7 * 24):
        at(monkeypatch, t0 + dt.timedelta(hours=h))
        catchup.longform()
    hit = {p.split("/")[2] for p, _ in env["dispatches"]()}
    assert hit == {"longform-quiz.yml", "longform-explained.yml", "longform-sleep.yml"}  # the others are still caught up


def test_missed_short_is_dispatched(env, monkeypatch, capsys):
    at(monkeypatch, dt.datetime(2026, 12, 19, 23, 0, tzinfo=dt.timezone.utc))
    monkeypatch.setattr(catchup, "LIVE", {"quiz": ("produce.yml", "videos.json")})
    catchup.main()
    assert env["dispatches"]() == [("actions/workflows/produce.yml/dispatches", {"ref": "main"})]
    assert "MISSED" in capsys.readouterr().out


FRI_SLEEP = dt.datetime(2026, 12, 18, 15, 23, tzinfo=dt.timezone.utc)  # longform-sleep cron (Fri 15:23)


def test_kind_matching_is_exact():
    rec = lambda f: {"arms": {"format": f}}
    assert catchup._counts(rec("longform_facts"), "compilation") and not catchup._counts(rec("longform_facts"), "sleep")
    assert catchup._counts(rec("longform_sleep"), "sleep") and not catchup._counts(rec("longform_sleep"), "compilation")
    assert not catchup._counts(rec("longform_sleep"), "explained")
    assert catchup._counts(rec("longform_scene"), "explained") and not catchup._counts(rec("longform_scene"), "compilation")
    assert catchup._counts({"meta": {"format": "longform_sleep"}}, "sleep") and catchup._counts({}, "sleep")


def test_sleep_upload_does_not_satisfy_compilation(env, monkeypatch):
    compilation_scheduled(env, monkeypatch, dt.datetime(2026, 12, 19, 20, 47, tzinfo=dt.timezone.utc))  # Sat 13:47 + 7 h
    videos(env, "videos_facts_long.json", [{"id": "s", "published": "2026-12-19T15:00:00+00:00", "arms": {"format": "longform_sleep"}}])
    catchup.longform()
    assert [p for p, _ in env["dispatches"]()] == ["actions/workflows/longform-facts.yml/dispatches"]


def test_sleep_workflow_checked(env, monkeypatch):
    at(monkeypatch, FRI_SLEEP + dt.timedelta(hours=7), ["longform-sleep.yml"])
    videos(env, "videos_facts_long.json", [{"id": "c", "published": "2026-12-18T17:00:00+00:00", "arms": {"format": "longform_facts"}}])
    catchup.longform()  # a compilation after the sleep slot is not a sleep upload
    assert env["dispatches"]() == [("actions/workflows/longform-sleep.yml/dispatches", {"ref": "main", "inputs": {"upload": "true"}})]
    env["calls"].clear()
    videos(env, "videos_facts_long.json", [{"id": "s", "published": "2026-12-18T17:00:00+00:00", "arms": {"format": "longform_sleep"}}])
    catchup.longform()
    assert env["dispatches"]() == []


def run(created, event="schedule", branch="main", status="completed"):
    return {"id": 9, "event": event, "head_branch": branch, "status": status, "conclusion": "success", "created_at": created}


def test_daily_due_decision(monkeypatch):
    since = dt.datetime(2026, 12, 20, 6, 0, tzinfo=dt.timezone.utc)
    monkeypatch.setattr(catchup, "NOW", dt.datetime(2026, 12, 20, 9, 29, tzinfo=dt.timezone.utc))
    assert catchup.daily_due([], since) == ""
    assert catchup.daily_due([run("2026-12-19T06:12:00Z")], since) == ""  # yesterday's run only
    assert catchup.daily_due([run("2026-12-20T06:40:00Z")], since).startswith("ran 2026-12-20T06:40")
    assert catchup.daily_due([run("2026-12-20T07:00:00Z", event="push")], since) == ""
    assert catchup.daily_due([run("2026-12-20T07:00:00Z", branch="ws/x")], since) == ""
    assert catchup.daily_due([run("2026-12-19T06:12:00Z", status="queued")], since) == "a run is going"
    monkeypatch.setattr(catchup, "NOW", dt.datetime(2026, 12, 20, 7, 59, tzinfo=dt.timezone.utc))
    assert catchup.daily_due([], since).startswith("before 08:00")


def test_daily_dispatches_report_and_learn_once(env, monkeypatch, capsys):
    at(monkeypatch, dt.datetime(2026, 12, 20, 9, 29, tzinfo=dt.timezone.utc))
    assert catchup.daily_since("report.yml").strftime("%H:%M") == "06:00" and catchup.daily_since("learn.yml").strftime("%H:%M") == "05:17"
    env["runs"] = [run("2026-12-19T06:05:00Z")]
    catchup.daily()
    assert env["dispatches"]() == [("actions/workflows/report.yml/dispatches", {"ref": "main"}),
                                   ("actions/workflows/learn.yml/dispatches", {"ref": "main"})]
    env["calls"].clear()
    env["runs"] = [run("2026-12-20T05:20:00Z")]  # learn ran on time (05:17 cron), report did not (06:00)
    catchup.daily()
    assert env["dispatches"]() == [("actions/workflows/report.yml/dispatches", {"ref": "main"})]
    env["calls"].clear()
    (env["root"] / ".github" / "workflows" / "learn.yml").unlink()
    env["runs"] = [run("2026-12-20T09:30:00Z", event="workflow_dispatch")]  # our own dispatch: never twice
    catchup.daily()
    assert env["dispatches"]() == [] and "no such workflow" in capsys.readouterr().out


def test_daily_before_8_does_nothing(env, monkeypatch):
    at(monkeypatch, dt.datetime(2026, 12, 20, 7, 29, tzinfo=dt.timezone.utc))
    catchup.daily()
    assert env["calls"] == []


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


def test_recent_kind_filter(tmp_path, monkeypatch):
    """Late-cron guard for long-forms: only records of the workflow's own kind count (shared videos_facts_long.json)."""
    now = catchup.NOW
    f = tmp_path / "v.json"
    f.write_text(json.dumps([{"id": "c", "published": (now - dt.timedelta(hours=3)).isoformat(), "arms": {"format": "longform_facts"}},
                             {"id": "e", "published": (now - dt.timedelta(hours=30)).isoformat(), "arms": {"format": "longform_explained"}}]))
    assert catchup.recent(str(f), 20, "compilation") == "skip=true"
    assert catchup.recent(str(f), 20, "explained") == "skip=false"
    assert catchup.recent(str(f), 20, "sleep") == "skip=false"
    assert catchup.recent(str(f), 2) == "skip=false"
    assert catchup.recent(str(tmp_path / "missing.json"), 20, "sleep") == "skip=false"  # fails open


def test_late_cron_guard(tmp_path, monkeypatch):
    """Late cron skips only if its kind posted after the slot (minus 1 h); a special the evening before never blocks it."""
    monkeypatch.setattr(catchup, "NOW", SAT_14 + dt.timedelta(hours=4))
    monkeypatch.setattr(catchup, "crons_of", lambda wf: ["0 14 * * 3,6"])
    f = tmp_path / "v.json"
    rec = lambda h, fmt="longform_facts": {"id": "x", "published": (SAT_14 + dt.timedelta(hours=h)).isoformat(), "arms": {"format": fmt}}
    f.write_text(json.dumps([rec(1.2)]))
    assert catchup.late_cron(str(f), "longform-facts.yml", "compilation") == "skip=true"   # 12-19: manual at +1.2 h, cron at +4 h
    f.write_text(json.dumps([rec(-16)]))
    assert catchup.late_cron(str(f), "longform-facts.yml", "compilation") == "skip=false"  # special the evening before
    f.write_text(json.dumps([rec(1.2, "longform_explained")]))
    assert catchup.late_cron(str(f), "longform-facts.yml", "compilation") == "skip=false"  # other kind
    assert catchup.late_cron(str(tmp_path / "missing.json"), "longform-facts.yml") == "skip=false"  # fails open


def test_shorts_wait_for_late_cron(env, monkeypatch, capsys):
    # 12-20: facts 19:17 cron had not fired at 20:21; it fires 3-4 h late, so catchup must not dispatch yet
    monkeypatch.setattr(catchup, "LIVE", {"quiz": ("produce.yml", "videos.json")})
    videos(env, "videos.json", [{"id": "n", "published": "2026-12-19T02:10:00+00:00"}])  # the 22:37 post of the day before
    at(monkeypatch, dt.datetime(2026, 12, 19, 15, 0, tzinfo=dt.timezone.utc))  # 11:07 + 3.9 h
    catchup.main()
    assert env["dispatches"]() == []
    at(monkeypatch, dt.datetime(2026, 12, 19, 16, 30, tzinfo=dt.timezone.utc))  # 11:07 + 5.4 h: really dropped
    catchup.main()
    assert env["dispatches"]() == [("actions/workflows/produce.yml/dispatches", {"ref": "main"})]


def test_post_after_midnight_does_not_hide_a_dropped_run(env, monkeypatch):
    """The 22:37 post lands at ~02 UTC. It counted for the new day, so a dropped 11:07 run looked like "1 of 1 posted"."""
    monkeypatch.setattr(catchup, "LIVE", {"quiz": ("produce.yml", "videos.json")})
    night = {"id": "n", "published": "2026-12-19T02:10:00+00:00"}
    videos(env, "videos.json", [night])
    fired = []
    for h in range(3, 40):  # hourly from 03:29 on the 19th; the dispatched run posts 20 min later
        now = dt.datetime(2026, 12, 19, 0, 29, tzinfo=dt.timezone.utc) + dt.timedelta(hours=h); at(monkeypatch, now)
        env["calls"].clear(); catchup.main()
        if env["dispatches"]():
            fired.append(f"{now:%d %H:%M}")
            videos(env, "videos.json", [night] + [{"id": str(k), "published": x} for k, x in enumerate(
                [(now + dt.timedelta(minutes=20)).isoformat()])])
    assert fired == ["19 16:29", "20 04:29"]  # 11:07 and 22:37, both dropped: one post each, 5 h after their time


def test_shorts_green_or_running_run_blocks_a_second_dispatch(env, monkeypatch, capsys):
    monkeypatch.setattr(catchup, "LIVE", {"quiz": ("produce.yml", "videos.json")})
    videos(env, "videos.json", [{"id": "n", "published": "2026-12-19T09:00:00+00:00"}])
    at(monkeypatch, dt.datetime(2026, 12, 19, 16, 29, tzinfo=dt.timezone.utc))
    for r, want in ((run("2026-12-19T13:30:00Z"), 0), (run("2026-12-19T16:20:00Z", status="in_progress"), 0),   # skipped itself / going
                    (run("2026-12-19T02:00:00Z"), 1), (run("2026-12-19T13:30:00Z", branch="sprint/x"), 1),    # before it / another branch
                    ({**run("2026-12-19T13:30:00Z"), "conclusion": "failure"}, 1),                            # crashed: try again
                    ({**run("2026-12-19T15:00:00Z", event="workflow_dispatch"), "conclusion": "failure"}, 0)):  # tried under 2 h ago
        env["runs"] = [r]; env["calls"].clear(); catchup.main()
        assert len(env["dispatches"]()) == want, r


def test_a_broken_workflow_is_tried_three_times_per_slot(env, monkeypatch, capsys):
    """It was dispatched again every 2 h for 24 h. The next slot starts counting from zero."""
    monkeypatch.setattr(catchup, "LIVE", {"quiz": ("produce.yml", "videos.json")})
    fired = []
    for h in range(16, 40):
        now = dt.datetime(2026, 12, 19, 0, 29, tzinfo=dt.timezone.utc) + dt.timedelta(hours=h); at(monkeypatch, now)
        env["calls"].clear(); catchup.main()
        if env["dispatches"]():
            fired.append(f"{now:%d %H}")
            env["runs"].insert(0, {**run(f"{now:%Y-%m-%dT%H:%M:%SZ}", event="workflow_dispatch"), "conclusion": "failure"})
    assert len([x for x in fired if x < "20 04"]) == len([x for x in fired if x >= "20 04"]) == 3, fired
    assert "giving up on this slot" in capsys.readouterr().out


def test_facts_posts_twice_every_day_and_keeps_5h_apart(env, monkeypatch, capsys):
    """Both facts crons count on odd and even days; a missed slot waits until the last Short is 5 h old."""
    assert catchup.crons_of("produce-facts.yml") == ["7 1 * * *", "7 16 * * *"] and catchup.crons_of("produce.yml") == ["7 11 * * *", "37 22 * * *"]
    monkeypatch.setattr(catchup, "LIVE", {"facts": ("produce-facts.yml", "videos_facts.json")})
    for day in (21, 22):
        now = dt.datetime(2026, 12, day, 21, 30, tzinfo=dt.timezone.utc); at(monkeypatch, now)
        for h, want in ((4.5, 0), (5.5, 1)):  # one post today, the 16:07 one is missing
            videos(env, "videos_facts.json", [{"id": "a", "published": (now - dt.timedelta(hours=h)).isoformat()}])
            env["calls"].clear(); catchup.main()
            assert len(env["dispatches"]()) == want, (day, h)
            assert "cron" in capsys.readouterr().out


def test_short_workflows_use_the_5h_guard():
    for wf in ("produce.yml", "produce-facts.yml"):
        text = (REPO / ".github" / "workflows" / wf).read_text(encoding="utf-8")
        assert 'recent "$RUNNER_TEMP/v.json" 5 >>' in text and "id: recent" in text and "github.event.schedule }}" not in text
    assert catchup.GAP_H == 5
