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
    st = {"runs": [], "since": [], "calls": [], "jobs": []}

    def api(path, data=None):
        st["calls"].append((path, data))
        if data is not None: return {}
        if path.startswith("actions/runs/"): return {"jobs": st["jobs"]}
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
    assert env["dispatches"]() == [("actions/workflows/longform-quiz.yml/dispatches", {"ref": "main", "inputs": {"upload": "true", "catchup": "true"}})]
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
    assert env["dispatches"]() == [("actions/workflows/produce.yml/dispatches", {"ref": "main", "inputs": {"slot": "2026-12-19T11:07Z"}})]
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
    assert env["dispatches"]() == [("actions/workflows/longform-sleep.yml/dispatches", {"ref": "main", "inputs": {"upload": "true", "catchup": "true"}})]
    env["calls"].clear()
    videos(env, "videos_facts_long.json", [{"id": "s", "published": "2026-12-18T17:00:00+00:00", "arms": {"format": "longform_sleep"}}])
    catchup.longform()
    assert env["dispatches"]() == []


def make(conclusion="success", **steps):
    """The make job of a run as the API lists it: make(upload="success", save="success")."""
    names = {"upload": "Upload to YouTube", "save": "Save state"}
    return {"name": "make", "conclusion": conclusion, "steps": [{"name": names[k], "conclusion": v} for k, v in steps.items()]}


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
    assert env["dispatches"]() == [("actions/workflows/produce.yml/dispatches", {"ref": "main", "inputs": {"slot": "2026-12-19T11:07Z"}})]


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
    env["jobs"] = [make("skipped")]  # paused by a repo variable: a dispatch would skip itself too
    for r, want in ((run("2026-12-19T13:30:00Z"), 0), (run("2026-12-19T16:20:00Z", status="in_progress"), 0),   # paused / going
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


def test_short_workflows_check_their_own_slot():
    import yaml
    for wf, vf in catchup.LIVE.values():
        text = (REPO / ".github" / "workflows" / wf).read_text(encoding="utf-8")
        assert f'short "$RUNNER_TEMP/v.json" {wf} "$CRON" >>' in text and '"${{ inputs.slot || github.event.schedule }}"' in text
        assert "slot" in yaml.safe_load(text)[True]["workflow_dispatch"]["inputs"]
    assert catchup.GAP_H == 5
    for wf in catchup.LONG:  # catchup sends this input: an undeclared one is a 422 and no upload
        assert "catchup" in yaml.safe_load((REPO / ".github" / "workflows" / wf).read_text(encoding="utf-8"))[True]["workflow_dispatch"]["inputs"]


def test_a_run_that_waited_in_the_queue_reads_the_newest_state():
    """checkout without ref takes the commit of the trigger: a run that waited behind another one would pick the same script again."""
    import yaml
    for wf in [w for w, _ in catchup.LIVE.values()] + list(catchup.LONG):
        steps = yaml.safe_load((REPO / ".github" / "workflows" / wf).read_text(encoding="utf-8"))["jobs"]["make"]["steps"]
        assert steps[0]["uses"].startswith("actions/checkout") and steps[0]["with"]["ref"] == "${{ github.ref }}", wf


U = dt.timezone.utc
FACTS = ["7 1 * * *", "7 16 * * *"]


def test_a_late_short_belongs_to_the_slot_before_it():
    """12-22: the 16:07 facts Short landed at 01:22, after the next cron time. That one still needs its own."""
    now = dt.datetime(2026, 12, 22, 7, 28, tzinfo=U)
    before = [dt.datetime(2026, 12, d, h, 30, tzinfo=U) for d, h in ((19, 6), (19, 20), (20, 6), (20, 20), (21, 6))]
    late = dt.datetime(2026, 12, 22, 1, 22, tzinfo=U)
    assert catchup.open_slots(FACTS, before + [late], now)[-1:] == [dt.datetime(2026, 12, 22, 1, 7, tzinfo=U)]
    assert catchup.open_slots(FACTS, before + [late, now], now) == []


def test_late_cron_of_a_covered_slot_does_not_post_a_third_time(tmp_path, monkeypatch):
    """Quiz 11:07 landed at 22:28 on 12-21. With a catchup post at 16:20 the old 5 h check let it through: three posts that day."""
    f = tmp_path / "v.json"; monkeypatch.setattr(catchup, "NOW", dt.datetime(2026, 12, 21, 22, 28, tzinfo=U))
    f.write_text(json.dumps([{"published": "2026-12-21T01:33:00+00:00"}, {"published": "2026-12-21T16:20:00+00:00"}]))
    assert catchup.recent(str(f), 5) == "skip=false"  # the old check
    assert catchup.short_due(str(f), "produce.yml", "7 11 * * *") == "skip=true"
    assert catchup.short_due(str(f), "produce.yml", "2026-12-21T11:07Z") == "skip=true"  # the same as a catchup run
    f.write_text(json.dumps([{"published": "2026-12-21T01:33:00+00:00"}]))
    assert catchup.short_due(str(f), "produce.yml", "7 11 * * *") == "skip=false"
    f.write_text(json.dumps([{"published": "2026-12-21T01:33:00+00:00"}, {"published": "2026-12-21T19:00:00+00:00"}]))
    monkeypatch.setattr(catchup, "NOW", dt.datetime(2026, 12, 21, 23, 30, tzinfo=U))
    assert catchup.short_due(str(f), "produce.yml", "37 22 * * *") == "skip=true"  # its slot is open, but 4.5 h after a post
    assert catchup.short_due(str(tmp_path / "none.json"), "produce.yml", "7 11 * * *") == "skip=false"  # fails open


def test_short_cli_prints_only_the_output_line(tmp_path):
    import subprocess, sys
    f = tmp_path / "v.json"; f.write_text("[]")
    r = subprocess.run([sys.executable, str(REPO / "src" / "catchup.py"), "short", str(f), "produce.yml", "7 11 * * *"], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0 and r.stdout == "skip=false\n"


def test_a_short_that_skipped_itself_is_posted_after_the_gap(env, monkeypatch):
    """The 22:37 run lands under 5 h after the 11:07 one and skips. It ended green, and catchup took that as done: a lost post."""
    monkeypatch.setattr(catchup, "LIVE", {"quiz": ("produce.yml", "videos.json")})
    videos(env, "videos.json", [{"id": "a", "published": "2026-12-19T01:40:00+00:00"}, {"id": "b", "published": "2026-12-19T22:30:00+00:00"}])
    env["runs"] = [run("2026-12-20T02:50:00Z")]; env["jobs"] = [make(upload="skipped", save="skipped")]
    at(monkeypatch, dt.datetime(2026, 12, 20, 5, 29, tzinfo=U)); catchup.main()
    assert [d["inputs"]["slot"] for _, d in env["dispatches"]()] == ["2026-12-19T22:37Z"]
    env["calls"].clear(); env["jobs"] = [make(upload="success", save="success")]; catchup.main()
    assert len(env["dispatches"]()) == 1  # its upload step only found a video that was up already: the slot is still empty
    env["calls"].clear(); env["jobs"] = [make("failure", upload="success", save="failure")]; catchup.main()
    assert env["dispatches"]() == []  # it uploaded and lost its state: never a second one


def test_dry_runs_and_one_crash_do_not_end_a_long_form_slot(env, monkeypatch, capsys):
    """12-23: three candidate / dry runs from main after a slot would have cost that week's sleep episode."""
    at(monkeypatch, FRI_SLEEP + dt.timedelta(hours=7), ["longform-sleep.yml"])
    r = {"id": 7, "event": "workflow_dispatch", "status": "completed", "conclusion": "success", "created_at": "2026-12-18T16:00:00Z"}
    bad = {**r, "id": 8, "conclusion": "failure", "event": "schedule"}; again = {**bad, "event": "workflow_dispatch", "actor": {"login": catchup.BOT}}
    hand = {**again, "actor": {"login": "someone"}}
    off = {"name": "make", "conclusion": "skipped"}
    for runs, jobs, want in (([r], [make(upload="skipped", save="skipped")], 1),                       # dry run
                             ([r], [{"name": "candidates", "conclusion": "success"}, off], 1),         # candidate sheets
                             ([r], [off], 0), ([r], [make(upload="skipped", save="success")], 0),      # paused / no episode due
                             ([bad], [make("failure")], 1), ([bad, again], [make("failure")], 0),      # one crash: again, two: stop
                             ([hand, hand, bad], [make("failure")], 1),                                # dry runs that crashed: started by hand
                             ([hand, hand], [{"name": "candidates", "conclusion": "failure"}, off], 1),
                             ([bad], [make(upload="success", save="success")], 1),                     # refused a twin: next script
                             ([bad], [make("failure", upload="success", save="failure")], 0)):         # uploaded, state lost
        env["since"], env["jobs"] = runs, jobs; env["calls"].clear(); catchup.longform()
        assert len(env["dispatches"]()) == want, (runs, jobs)
    assert "UPLOADED, but the video is not in the state file" in capsys.readouterr().out


def test_two_weeks_with_late_dropped_and_failed_runs():
    """The real code against a fake GitHub, 23 December to 6 January with Christmas and New Year (tools/schedule_sim.py)."""
    sys.path.insert(0, str(REPO / "tools"))
    import schedule_sim as sim
    a, b = dt.datetime(2026, 12, 23, tzinfo=U), dt.datetime(2027, 1, 7, tzinfo=U)
    for r in sim.total(a, b, 4).values(): assert r["lost"] == r["double"] == r["close"] == 0, r
    rs = sim.total(a, b, 4, drop=.1, fail=.05).values()
    assert not any(r["double"] or r["close"] for r in rs) and sum(r["lost"] for r in rs) <= .02 * sum(r["slots"] for r in rs), rs
    r = sim.simulate(a, b, 1, pause=("produce.yml",))
    assert r["produce.yml"]["posts"] == 0 and r["produce-facts.yml"]["lost"] == 0
