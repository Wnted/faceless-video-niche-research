"""Catch-up for live channels: GitHub drops scheduled runs (e.g. produce-facts 13:47 on 2026-12-18), which means a missed post.
Shorts (main()): every cron time ("slot") needs one upload, matched by open_slots(). A slot that is SHORT_GRACE_H to MAX_LATE_H h old
and still open is dispatched when the workflow is not running and the last upload is GAP_H+ h old. The workflow's own late cron
uses the same matching (`short`), so a slot that catchup covered is not posted a second time.
Long-form (longform()): a dropped weekly long-form costs a full week of watch hours, so for each long-form cron time in
the last 24 h that is 6+ h old with no upload of that kind after it, dispatch the workflow (upload=true), unless a run after it
really tried: a dry run or a candidate sheet from main does not count, an automatic run that failed before the upload is tried once more.
Daily (daily()): from 08:00 UTC, if report.yml / learn.yml has no main-branch run created since today's cron time, dispatch it once.
Env: GH_TOKEN, GITHUB_REPOSITORY. Stdlib only."""
import datetime as dt, json, os, re, sys, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dashboard import cron_next  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LIVE = {"quiz": ("produce.yml", "videos.json"), "facts": ("produce-facts.yml", "videos_facts.json")}
# live long-form workflows -> (videos file, which records count). Not longform.yml / longform-facts.yml (recut Shorts,
# manual only since 2026-12-22: never dispatched from here) and not parked channels.
# All facts workflows write videos_facts_long.json: arms.format tells them apart (longform_facts.py writes
# longform_<ch> = compilation, longform_explained.py longform_explained/longform_scene, longform_sleep.py longform_sleep).
KIND_FORMATS = {"explained": ("longform_explained", "longform_scene"), "sleep": ("longform_sleep",)}
LONG = {"longform-quiz.yml": ("videos_quiz_long.json", None),
        "longform-explained.yml": ("videos_facts_long.json", "explained"),
        "longform-sleep.yml": ("videos_facts_long.json", "sleep")}
LONG_GRACE_H, LONG_WINDOW_H = 6, 24  # long-form crons fire 3-4 h late here (12-19), so wait 6 h; the late cron also skips itself via `recent` (no double post)
SHORT_GRACE_H = 5  # Shorts crons fire 3-6 h late too (12-20: 15:07 -> 19:13, 16:07 -> 19:52); with 30 min grace catchup dispatched
# a slot whose late cron then posted again
GAP_H = 5  # hours between two Shorts of a channel, here and in the workflows' `recent` step. In all 3 pairs of facts Shorts under
# 3 h apart the second got about half the views (584/237, 458/243, 781/422; n=3, weak but free)
MAX_LATE_H = 13  # a Shorts cron landed up to 11.4 h late (quiz 11:07 on 12-21): an upload counts for a slot at most this many hours after it
BOT = "github-actions[bot]"  # who started a run that catchup dispatched
MAX_TRIES = 3  # dispatches per missed Shorts slot, 2 h apart
LONG_FAILS = 2  # long-form runs that failed before the upload, per slot, before catchup stops trying
DAILY = ("report.yml", "learn.yml")  # once-a-day workflows: GitHub drops these crons too
DAILY_FROM_H, DAILY_DEFAULT_H = 8, 6  # check from 08:00 UTC; window start when a workflow has no readable cron
ACTIVE = ("queued", "in_progress", "waiting", "pending", "requested")
NOW = dt.datetime.now(dt.timezone.utc)
REPO = os.environ.get("GITHUB_REPOSITORY", "Wnted/faceless-video-niche-research")
H = {"Authorization": f"Bearer {os.environ.get('GH_TOKEN', '')}", "Accept": "application/vnd.github+json"}


def api(path, data=None):
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/{path}", headers=H, method="POST" if data else "GET",
                                 data=json.dumps(data).encode() if data else None)
    r = urllib.request.urlopen(req, timeout=30).read()
    return json.loads(r) if r else {}


def crons_of(wf):
    text = (ROOT / ".github" / "workflows" / wf).read_text(encoding="utf-8")
    return re.findall(r'cron:\s*"([^"]+)"', text) + re.findall(r"cron:\s*'([^']+)'", text)


def _ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def _kind(fmt):
    """compilation / explained / sleep for a long-form arms.format."""
    return next((k for k, fs in KIND_FORMATS.items() if fmt in fs), "compilation")


def _counts(rec, kind):
    """Does this videos-file record belong to the workflow? Records without a format count for any facts workflow."""
    fmt = (rec.get("arms") or {}).get("format") or (rec.get("meta") or {}).get("format")
    if not fmt or kind is None: return True
    return _kind(fmt) == kind


def attempt(run):
    """What a finished run did, from its jobs: uploaded | recorded (its upload step ended well and the state was saved: when the state file
    has no new video for it, it refused a twin or found a lost upload) | failed (no upload) | nothing (it ran, no video was due) |
    off (paused, not set up, or skipped by its gate) | skipped (dry run, candidate sheets, or a Short that was too close to the last)."""
    jobs = {j.get("name"): j for j in api(f"actions/runs/{run['id']}/jobs?per_page=30").get("jobs", [])}
    make = jobs.get("make") or {}
    step = {str(x.get("name")): x.get("conclusion") for x in make.get("steps") or []}
    if any(c == "success" for n, c in step.items() if n.startswith("Upload to YouTube")): return "recorded" if step.get("Save state") == "success" else "uploaded"
    if any(x.get("conclusion") in ("failure", "timed_out", "cancelled", "startup_failure") for x in [run, *jobs.values()]): return "failed"
    if make.get("conclusion") in (None, "skipped"):
        return "skipped" if (jobs.get("candidates") or {}).get("conclusion") == "success" else "off"
    return "nothing" if step.get("Save state") == "success" else "skipped"


def longform():
    for wf, (vf, kind) in LONG.items():
        tag = f"[long {wf}]"
        try:
            t = last_slot(crons_of(wf), LONG_GRACE_H)  # newest slot only: at most one dispatch per workflow per check
            if not t:
                print(tag, f"no cron time {LONG_GRACE_H}-{LONG_WINDOW_H} h ago -> ok"); continue
            msg = f"{tag} cron {t:%a %H:%M} UTC ({(NOW - t).total_seconds() / 3600:.1f} h ago)"
            try: vids = json.loads((ROOT / "state" / vf).read_text(encoding="utf-8"))
            except Exception: vids = []
            if any(v.get("published") and _ts(v["published"]) > t and _counts(v, kind) for v in vids):
                print(msg, "-> uploaded after it, ok"); continue
            # only main-branch runs count: feature-branch dry runs (other agents' tests) never upload
            on_main = lambda rs: [r for r in rs if r.get("head_branch", "main") == "main"]
            runs = on_main(api(f"actions/workflows/{wf}/runs?per_page=10&branch=main").get("workflow_runs", []))
            if any(r.get("status") in ACTIVE for r in runs):
                print(msg, "-> a run is going"); continue
            since = api(f"actions/workflows/{wf}/runs?per_page=20&branch=main&created=%3E{t:%Y-%m-%dT%H:%M:%SZ}").get("workflow_runs", [])
            since = [r for r in on_main(since) if r.get("event") != "push" and r.get("created_at") and _ts(r["created_at"]) > t]
            did = [(attempt(r), r) for r in since]
            stop = next(((k, r) for k, r in did if k in ("uploaded", "nothing", "off")), None)  # never loop on a starved script queue
            if stop:
                lost = "UPLOADED, but the video is not in the state file" if stop[0] == "uploaded" else f"no upload ({stop[0]})"
                print(msg, f"-> ran after it ({stop[1].get('event')}), {lost}: check run {stop[1].get('id')}"); continue
            # only the workflow's own cron and catchup's runs count: a crashed dry run looks the same as a crashed real one, but a person started it
            fails = [r for k, r in did if k in ("failed", "recorded") and (r.get("event") == "schedule" or (r.get("actor") or {}).get("login") == BOT)]
            if len(fails) >= LONG_FAILS:
                print(msg, f"-> {len(fails)} runs since then put no video up, giving up on this slot: check run {fails[0].get('id')}"); continue
            api(f"actions/workflows/{wf}/dispatches", {"ref": "main", "inputs": {"upload": "true", "catchup": "true"}})
            print(msg, f"-> MISSED (no upload, {len(fails)} runs without a video), dispatched", wf, "upload=true")
        except Exception as e:
            print(tag, "-> check failed:", e)


def slots(crons, start, until):
    """All cron times after `start` up to `until`, oldest first."""
    out = []
    for c in crons:
        t = cron_next(c, start)
        while t and t <= until:
            out.append(t); t = cron_next(c, t)
    return sorted(out)


def open_slots(crons, published, now=None):
    """Cron times of the last 3 days without an upload. Uploads are matched in order: each covers the oldest slot that is still open
    and at most MAX_LATE_H h older. (Asking for "any upload after the newest slot" counted the 16:07 facts Short that landed at 01:22
    as the 01:07 one.)"""
    now = now or NOW
    free = slots(crons, now - dt.timedelta(hours=72), now)
    for p in sorted(published):
        hit = next((t for t in free if t <= p <= t + dt.timedelta(hours=MAX_LATE_H)), None)
        if hit: free.remove(hit)
    return free


def last_slot(crons, grace_h, window_h=LONG_WINDOW_H):
    """Newest cron time that is grace_h to window_h hours old, or None."""
    start, until, due = NOW - dt.timedelta(hours=window_h), NOW - dt.timedelta(hours=grace_h), []
    for c in crons:
        t = cron_next(c, start)
        while t and t <= until:
            due.append(t); t = cron_next(c, t)
    return max(due, default=None)


def main():
    """Shorts: the newest open slot that is SHORT_GRACE_H to MAX_LATE_H h old gets one dispatch. (Counting uploads per UTC day hid a
    dropped 11:07 run: the 22:37 post of the day before lands at ~02 UTC and counted for the new day. And a dropped 22:37 run was
    never noticed, its grace ended after midnight.)"""
    for ch, (wf, vf) in LIVE.items():
        try: vids = json.loads((ROOT / "state" / vf).read_text(encoding="utf-8"))
        except Exception: vids = []
        pub = [_ts(v["published"]) for v in vids if v.get("published")]
        last_h = min(((NOW - p).total_seconds() / 3600 for p in pub), default=99)
        t = max((x for x in open_slots(crons_of(wf), pub) if SHORT_GRACE_H <= (NOW - x).total_seconds() / 3600 < MAX_LATE_H), default=None)
        if not t:
            print(f"[{ch}] no open cron time {SHORT_GRACE_H}-{MAX_LATE_H} h ago, last upload {last_h:.1f} h ago -> ok"); continue
        msg = f"[{ch}] cron {t:%a %H:%M} UTC open, last upload {last_h:.1f} h ago"
        if last_h < GAP_H:
            print(msg, f"-> waits for the {GAP_H} h gap"); continue
        try:
            runs = [r for r in api(f"actions/workflows/{wf}/runs?per_page=10&branch=main").get("workflow_runs", [])
                    if r.get("head_branch", "main") == "main"]
            if any(r.get("status") in ACTIVE for r in runs):
                print(msg, "-> a run is already going"); continue
            # one that uploaded (state lost) or was paused is not repeated. One that skipped itself (its cron landed under GAP_H
            # after another post) left the slot open: until 2026-12-23 that lost the post
            # (an upload that IS in the state file belongs to the slot before: the 16:07 facts Short can land at 01:22)
            known = lambda r: any(_ts(r["created_at"]) <= p <= _ts(r.get("updated_at") or r["created_at"]) for p in pub)
            did = [(attempt(r), r) for r in runs if r.get("created_at") and _ts(r["created_at"]) > t and not known(r)]
            stop = next(((k, r) for k, r in did if k in ("uploaded", "off", "nothing")), None)
            if stop:
                print(msg, f"-> ran after it: {stop[0]}, but no upload in the state file: check run {stop[1].get('id')}"); continue
            recent = [r for r in runs if r.get("event") == "workflow_dispatch" and (NOW - _ts(r["created_at"])).total_seconds() < 7200]
            tries = [r for r in runs if r.get("event") == "workflow_dispatch" and _ts(r["created_at"]) > t]
            if len(tries) >= MAX_TRIES:  # broken or paused: every further try would end the same way
                print(msg, f"-> {len(tries)} tries since then without an upload, giving up on this slot: check run {tries[0].get('id')}"); continue
            if recent:
                print(msg, "-> catch-up already tried in the last 2 h (check that run)"); continue
            # slot: the run checks again when it starts, because the late cron can fire in the same minute
            api(f"actions/workflows/{wf}/dispatches", {"ref": "main", "inputs": {"slot": f"{t:%Y-%m-%dT%H:%MZ}"}})
            print(msg, "-> MISSED (no upload after it), dispatched", wf)
        except Exception as e:
            print(msg, "-> dispatch failed:", e)


def daily_since(wf):
    """Today's first cron time of a daily workflow (report 06:00, learn 05:17), else DAILY_DEFAULT_H:00."""
    day = NOW.replace(hour=0, minute=0, second=0, microsecond=0)
    try: ts = [t for t in (cron_next(c, day - dt.timedelta(minutes=1)) for c in crons_of(wf)) if t and t.date() == day.date()]
    except Exception: ts = []
    return min(ts, default=day.replace(hour=DAILY_DEFAULT_H))


def daily_due(runs, since):
    """'' when a dispatch is needed, else why not. runs: newest main-branch runs of the workflow."""
    if NOW.hour < DAILY_FROM_H: return f"before {DAILY_FROM_H:02d}:00 UTC"
    runs = [r for r in runs if r.get("head_branch", "main") == "main" and r.get("event") != "push"]
    if any(r.get("status") in ACTIVE for r in runs): return "a run is going"
    ran = [r for r in runs if r.get("created_at") and _ts(r["created_at"]) >= since]
    if ran: return f"ran {ran[0]['created_at']} ({ran[0].get('event')}, {ran[0].get('conclusion') or ran[0].get('status')})"
    return ""


def daily():
    """report.yml + learn.yml once a day: GitHub drops their crons too (no report on some days)."""
    for wf in DAILY:
        tag = f"[daily {wf}]"
        try:
            if not (ROOT / ".github" / "workflows" / wf).exists():
                print(tag, "no such workflow -> skip"); continue
            since = daily_since(wf)
            if NOW.hour < DAILY_FROM_H:
                print(tag, f"before {DAILY_FROM_H:02d}:00 UTC -> ok"); continue
            why = daily_due(api(f"actions/workflows/{wf}/runs?per_page=20&branch=main").get("workflow_runs", []), since)
            if why:
                print(tag, f"since {since:%H:%M} UTC:", why, "-> ok"); continue
            api(f"actions/workflows/{wf}/dispatches", {"ref": "main"})
            print(tag, f"no run since {since:%H:%M} UTC -> MISSED, dispatched", wf)
        except Exception as e:
            print(tag, "-> check failed:", e)


def recent(path, hours=2.0, kind=None):
    """Scheduled runs only: 'skip=true' if the newest record in this videos file was published/uploaded under `hours` ago
    (catchup or a manual dispatch posted it, then the late cron fired too = double post). kind: long-form workflows sharing
    videos_facts_long.json (compilation / explained / sleep), see _counts. Fails open."""
    try:
        vids = json.loads(Path(path).read_text(encoding="utf-8"))
        if kind: vids = [v for v in vids if isinstance(v, dict) and _counts(v, kind)]
        ts = [dt.datetime.fromisoformat(str(v.get("published") or v.get("uploaded")).replace("Z", "+00:00"))
              for v in vids if isinstance(v, dict) and (v.get("published") or v.get("uploaded"))]
        ts = [t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc) for t in ts]
        age = (NOW - max(ts)).total_seconds() / 3600 if ts else 99
    except Exception as e:
        print("recent check failed:", e, file=sys.stderr); return "skip=false"
    print(f"newest upload {age:.1f} h ago", file=sys.stderr)
    return f"skip={'true' if age < hours else 'false'}"


def short_due(path, wf, cron):
    """Shorts workflows, scheduled and catchup runs: 'skip=true' when this run's own slot already has an upload (`cron` = github.event.schedule,
    or the slot time from catchup; catchup posted it and this is the late cron, or the other way round) or the last upload is under GAP_H h old (catchup posts the slot once the gap is over).
    Before 2026-12-23 only the gap was checked: catchup at 16:15 and the 11:07 cron at 22:28 made three posts in a day. Fails open."""
    try:
        vids = json.loads(Path(path).read_text(encoding="utf-8"))
        pub = [_ts(v["published"]) for v in vids if isinstance(v, dict) and v.get("published")]
        age = min(((NOW - p).total_seconds() / 3600 for p in pub), default=99)
        all_ = [_ts(cron)] if re.match(r"\d{4}-", cron) else slots([cron] if cron else crons_of(wf), NOW - dt.timedelta(hours=LONG_WINDOW_H), NOW)
        covered = bool(all_) and all_[-1] not in open_slots(crons_of(wf), pub)
    except Exception as e:
        print("short check failed:", e, file=sys.stderr); return "skip=false"
    print(f"newest upload {age:.1f} h ago, own slot {all_[-1] if all_ else None}: {'has an upload' if covered else 'open'}", file=sys.stderr)
    return f"skip={'true' if covered or age < GAP_H else 'false'}"


def late_cron(path, wf, kind=None, slack_h=1.0):
    """Long-form workflows, scheduled runs only: 'skip=true' if a record of this kind was published after this cron's
    newest slot (minus slack_h): catchup or a manual dispatch already covered the slot, and this is the late cron (= double
    post, 12-19). Uploads before the slot (a special the evening before) never block it. Fails open."""
    try:
        start = NOW - dt.timedelta(hours=LONG_WINDOW_H)
        due = []
        for c in crons_of(wf):
            t = cron_next(c, start)
            while t and t <= NOW:
                due.append(t); t = cron_next(c, t)
        if not due:
            print(f"no {wf} slot in the last {LONG_WINDOW_H} h", file=sys.stderr); return "skip=false"
        slot = max(due)
        vids = json.loads(Path(path).read_text(encoding="utf-8"))
        hit = [v for v in vids if isinstance(v, dict) and v.get("published") and _counts(v, kind)
               and _ts(v["published"]) > slot - dt.timedelta(hours=slack_h)]
    except Exception as e:
        print("late-cron check failed:", e, file=sys.stderr); return "skip=false"
    print(f"slot {slot:%a %H:%M} UTC: {len(hit)} upload(s) of this kind since", file=sys.stderr)
    return f"skip={'true' if hit else 'false'}"


def pacer():
    """GitHub also drops the pacer's hourly cron (none fired 14:20-15:20 UTC on 2026-12-18): start it if no run for 70 min."""
    try:
        runs = api("actions/workflows/claude-pacer.yml/runs?per_page=3").get("workflow_runs", [])
        if any(r.get("status") in ("queued", "in_progress", "waiting", "pending") for r in runs):
            print("[pacer] running -> ok"); return
        last = max((dt.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")) for r in runs), default=None)
        if last and (NOW - last).total_seconds() < 70 * 60:
            print(f"[pacer] last run {(NOW - last).total_seconds() / 60:.0f} min ago -> ok"); return
        api("actions/workflows/claude-pacer.yml/dispatches", {"ref": "main", "inputs": {"paced": "true"}})
        print("[pacer] no run for 70+ min -> dispatched")
    except Exception as e:
        print("[pacer] dispatch failed:", e)


if __name__ == "__main__":
    if sys.argv[1:2] == ["late"]:  # python src/catchup.py late VIDEOS_FILE WORKFLOW [kind] >> $GITHUB_OUTPUT
        a = sys.argv[2:]
        print(late_cron(a[0], a[1], a[2] if len(a) > 2 else None)); sys.exit(0)
    if sys.argv[1:2] == ["short"]:  # python src/catchup.py short VIDEOS_FILE WORKFLOW "CRON" >> $GITHUB_OUTPUT
        print(short_due(*(sys.argv[2:] + [""])[:3])); sys.exit(0)
    if sys.argv[1:2] == ["recent"]:  # python src/catchup.py recent state/videos.json [hours] [kind] >> $GITHUB_OUTPUT
        a = sys.argv[2:]
        print(recent(a[0], float(a[1]) if len(a) > 1 else 2.0, a[2] if len(a) > 2 else None)); sys.exit(0)
    for step in (main, longform, daily, pacer):  # fail soft: one broken check never blocks the others
        try: step()
        except Exception as e: print(f"[{step.__name__}] failed:", e)
