"""Long-upload guard: YouTube rejects videos over 15 min from channels without long uploads (phone verification).

state/long_uploads.json = {token channel: {"status": channels.list status.longUploadsStatus, "checked": iso}}.
- upload_youtube.py calls check() before uploading a video > LIMIT_SEC (1 unit) and skips the upload when the
  status is "eligible"/"disallowed" (a rejected video still costs 1600 units and the render).
- longform_quiz.py (lq_len "long") and longform_sleep.py read allowed() before rendering.
Unknown status (never checked, API error, missing scope) = allowed: today's behaviour, never blocks an upload.
While the stored status is blocked, every upload on that channel (Shorts too) re-checks it, so a channel verified later
is picked up within a day; a status nobody re-checked for STALE_DAYS counts as unknown again.
"""
import datetime as dt, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state" / "long_uploads.json"
LIMIT_SEC = 15 * 60
STALE_DAYS = 7  # after a week without a re-check, try a long video again
BLOCKED = ("eligible", "disallowed")  # eligible = could be enabled (verification) but is not yet


def _load():
    try: return json.loads(STATE.read_text())
    except Exception: return {}


def token_channel(ch):
    """quiz_long -> quiz, facts_long -> facts (the channel the token uploads to)."""
    ch = str(ch or "quiz")
    return ch[:-5] if ch.endswith("_long") else ch


def status(ch, now=None):
    """Stored longUploadsStatus for the channel, or None if unknown/stale."""
    e = _load().get(token_channel(ch)) or {}
    try:
        age = (now or dt.datetime.now(dt.timezone.utc)) - dt.datetime.fromisoformat(e["checked"])
        return e.get("status") if age <= dt.timedelta(days=STALE_DAYS) else None
    except Exception:
        return None


def allowed(ch, now=None):
    """False only when a fresh stored status says the channel cannot upload > 15 min."""
    return status(ch, now) not in BLOCKED


def record(ch, st, now=None):
    try:
        d = _load()
        d[token_channel(ch)] = {"status": st, "checked": (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds")}
        STATE.write_text(json.dumps(d, indent=1, sort_keys=True) + "\n")
    except Exception as e:
        print("long_uploads: state not saved:", str(e)[:200])


def check(yt, ch):
    """Ask YouTube (channels.list part=status, 1 unit) and store the answer. Returns the status or None. Never raises."""
    try:
        items = yt.channels().list(part="status", mine=True).execute().get("items") or []
        st = (items[0].get("status") or {}).get("longUploadsStatus") if items else None
    except Exception as e:
        print("long_uploads: channels.list failed:", str(e)[:200].replace("\n", " ")); return None
    if st: record(ch, st)
    return st


def duration(path):
    """Seconds of a video file via ffprobe, or None."""
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                           capture_output=True, text=True, timeout=60)
        return float(r.stdout.strip())
    except Exception:
        return None
