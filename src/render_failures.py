"""Shorts scripts whose render failed: state/render_failed_<channel>.json. Written by make_video.py, read by facts.next_script and
health.py. Stdlib only: the daily report runs without numpy and Pillow."""
import datetime as dt, hashlib, json

FAIL_REST_H = 48  # a script whose render failed once is tried again after two days (it may have been the network); twice: not before it is edited


def _version(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()[:12]


def failed_renders(root, channel):
    """{queue file name: {n, at, error, version}} of the scripts whose render failed while another script rendered in the same run.
    Only files that are still queued and were not edited since."""
    q = root / "scripts" / channel / "queue"
    try: d = json.loads((root / "state" / f"render_failed_{channel}.json").read_text(encoding="utf-8"))
    except Exception: return {}
    return {k: v for k, v in d.items() if (q / k).exists() and v.get("version") == _version(q / k)}


def resting(entry, now, until=None):
    """True while next_script must leave this script alone. until: end of a dated script's posting window. When that comes
    before the rest is over, the second try is due in the next run."""
    end = dt.datetime.fromisoformat(entry["at"]) + dt.timedelta(hours=FAIL_REST_H)
    return entry.get("n", 1) >= 2 or (now < end and not (until and until <= end))


def note_failed(root, channel, failed, now=None):
    """Remember the failures of this run ({path: error text}); the daily report lists them (health.py)."""
    now = now or dt.datetime.now(dt.timezone.utc); d = failed_renders(root, channel)
    for p, err in failed.items():
        d[p.name] = {"n": d.get(p.name, {}).get("n", 0) + 1, "at": now.isoformat(timespec="seconds"), "error": err[:200], "version": _version(p)}
    f = root / "state" / f"render_failed_{channel}.json"
    if d or f.exists(): f.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
