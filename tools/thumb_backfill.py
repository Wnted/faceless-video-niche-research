"""One-off, re-run-safe custom thumbnail backfill for long-forms uploaded before the channels were verified.

Until 2026-12-21 thumbnails.set returned 403 (unverified channel), so every long-form went up with YouTube's auto
frame. For every record in state/videos_<ch>_long.json that is live (no "dead") and has no "thumb_set" key this
renders a 1280x720 JPG (< 2 MB) with the SAME generator its kind uses at upload time:
  quiz seasonal special (arms.special "christmas-2026", ...) -> longform_quiz.SEASON_SPECS[kind]["thumb"]
  quiz native episode   -> thumbs.safe_make(hook, arms.thumb_style, n) (worksheet/picture: WL.hook_text), fallback
                           longform_quiz.thumbnail / worksheet_long.thumbnail
  facts compilation     -> thumbs.safe_make(longform_facts.thumb_headline(...), style, thumb_text=headline)
  explained / scene     -> thumbs.safe_make(script thumb_text or title, style, thumb_text=...), fallback
                           longform_explained.thumbnail
The original mp4 is gone, so the frame is the video's own YouTube still (maxresdefault, else hqdefault).
A missing arms.thumb_style is picked like the uploader does (thumbs.pick_style) and stored only after a successful set.

--round 2 (2026-12-23): the five long-forms in ROUND2 get one more thumbnail in the new styles (thumbs.py subject / quiz_grid) over
a clean picture instead of YouTube's still, which already had text. Each is set once: a record with "thumb_round": 2 is skipped.

--dry plan (default): render only, no YouTube client, no state change.
--dry false: yt.thumbnails().set(...) per video; on success record["thumb_set"] = <iso date> (+ arms.thumb_style when it
was missing). Fail soft per video (::warning:: and continue). The workflow commits state with scripts/push_state.sh.
Usage: python tools/thumb_backfill.py quiz|facts [--round 1|2] [--dry plan|false] [--only id,id] [--live] [--out out/thumb-backfill]
"""
import argparse, datetime as dt, json, re, sys, urllib.request, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
STATE = ROOT / "state"
MAX_BYTES = 2_000_000
VERIFIED = "2026-12-21"  # both channels verified: uploads from here on set their own custom thumbnail at upload time


ROUND2 = {  # video id: (style, picture or grid, words)
    "bQq_ktoKkbQ": ("quiz_grid", "mixed", "WHICH STUMPS YOU?"),
    "alTppdOlvhk": ("quiz_grid", "christmas", "BEAT THE FAMILY"),
    "_s57BpzHYS0": ("subject", "zipper", "FAILED 20 YEARS"),
    "TazmYvCIlg4": ("subject", "octopus", "THREE HEARTS"),
    "ZEbYhM6pZ-0": ("subject", "lighthouse", "RINGS OF GLASS"),
}


def state_path(ch):
    return STATE / f"videos_{ch}_long.json"


def todo(records, before=VERIFIED):
    """Live records without "thumb_set" published before `before`. The cutoff matters: a video uploaded after the
    verification already has its real custom thumbnail (upload_youtube.py does not mark thumb_set), and its
    maxresdefault IS that thumbnail, so re-rendering it would stack new text on the old thumbnail."""
    return [r for r in records if r.get("id") and not r.get("dead") and "thumb_set" not in r
            and str(r.get("published") or "9999") < before]


def todo2(records):
    """Live records of ROUND2 that did not get their second thumbnail yet."""
    return [r for r in records if r.get("id") in ROUND2 and not r.get("dead") and r.get("thumb_round") != 2]


def render2(rec, out):
    import thumbs
    style, subject, words = ROUND2[rec["id"]]; jpg = Path(out) / f"{rec['id']}.jpg"
    return jpg, thumbs.try_subject(jpg, subject, words, out, style, strict=True)  # never the old style: then the live one stays


def seed_of(vid):
    return zlib.crc32(vid.encode()) % 100000


def count_from_title(title):
    """Question count from the title: "49 Trivia Questions", "Guess the Flag & Emoji Quiz - 80 Questions",
    "Only 1% Get 100/100 | 100 Question Worksheet Quiz #3", "How Smart Are You? 90+ Question ... Test #2"."""
    for pat in (r"(\d+)\+?\s+(?:[A-Za-z&]+\s+){0,2}Questions?\b", r"^\s*(\d+)", r"(\d+)/\1\b", r"(?<![#\d])(\d+)(?![\d%])"):
        m = re.search(pat, title or "", re.I)
        if m: return int(m.group(1))
    return None


def yt_frame(vid, path, fetch=None):
    """The video's own YouTube still: maxresdefault, else hqdefault. Returns the path or None."""
    fetch = fetch or _fetch
    for name in ("maxresdefault", "hqdefault"):
        try:
            data = fetch(f"https://i.ytimg.com/vi/{vid}/{name}.jpg")
            if data and len(data) > 5000:  # the 120x90 "no image" placeholder is ~1 kB
                Path(path).write_bytes(data); return path
        except Exception as e:
            print(f"frame {name} for {vid}: {str(e)[:120]}")
    return None


def _fetch(url):
    with urllib.request.urlopen(url, timeout=20) as r:
        return r.read() if r.status == 200 else None


def kind_of(ch, rec):
    a = rec.get("arms") or {}
    if ch == "quiz":
        return "special" if a.get("special") else "quiz_native"
    if a.get("format") in ("longform_explained", "longform_scene"):
        return "explained"
    return "facts_compilation"


def render(ch, rec, out, frame_fn=yt_frame):
    """Render the thumbnail for one record. Returns (jpg path, style) or raises."""
    import numpy as np
    import thumbs
    vid, a, title = rec["id"], rec.get("arms") or {}, rec.get("title", "")
    seed, jpg = seed_of(vid), Path(out) / f"{vid}.jpg"
    kind = kind_of(ch, rec)
    rng = np.random.default_rng(seed)
    if kind == "special":
        import longform_quiz as LQ
        season, _, year = a["special"].rpartition("-")
        n = count_from_title(title) or 50
        LQ.SEASON_SPECS[season]["thumb"](jpg, n, seed, int(year) if year.isdigit() else dt.date.today().year)
        style = a.get("thumb_style") or season
    else:
        frame = frame_fn(vid, Path(out) / f"{vid}-frame.jpg")
        style = a.get("thumb_style") or thumbs.pick_style(rng, "quiz" if ch == "quiz" else "facts")
        if kind == "quiz_native":
            import longform_quiz as LQ
            n = count_from_title(title) or 50
            hook = a.get("hook") or title.split("|")[0]
            if a.get("lq_len") in ("worksheet", "picture"):
                import worksheet_long as WL
                hook = WL.hook_text(hook, n)
                if not thumbs.safe_make(jpg, hook, style, None, n, seed, out, frame=frame):
                    WL.thumbnail(jpg, hook, n, seed)
            elif not thumbs.safe_make(jpg, hook, style, None, n, seed, out, frame=frame):
                theme = int(a["theme"]) if str(a.get("theme", "")).isdigit() else 0
                LQ.thumbnail(jpg, hook, n, LQ.THEMES[theme % len(LQ.THEMES)], np.random.default_rng(seed))
        elif kind == "facts_compilation":
            import longform_facts as LF
            topic = re.sub(r"^\s*\d+\+?\s*", "", title.split("|")[0]).strip()
            headline = LF.thumb_headline([], a.get("hook") or topic)
            if not thumbs.safe_make(jpg, headline, style, None, None, seed, out, thumb_text=headline, frame=frame):
                LF.thumbnail(jpg, headline, np.random.default_rng(seed))
        else:
            import longform_explained as LE
            sc = {}
            p = LE.QUEUE / f"{a.get('script', '')}.json"
            if a.get("script") and p.exists():
                sc = json.loads(p.read_text(encoding="utf-8"))
            text = sc.get("thumb_text") or sc.get("title") or title
            if not thumbs.safe_make(jpg, text, style, None, None, seed, out, thumb_text=sc.get("thumb_text"), frame=frame):
                LE.thumbnail(jpg, text, np.random.default_rng(seed))
        if frame: Path(frame).unlink(missing_ok=True)
    _fit(jpg)
    return jpg, style


def _fit(jpg):
    """Guarantee 1280x720 JPEG under 2 MB (the seasonal generators save once at quality 92)."""
    from PIL import Image
    im = Image.open(jpg).convert("RGB")
    if im.size != (1280, 720): im = im.resize((1280, 720))
    for q in (92, 85, 78, 70, 60):
        im.save(jpg, "JPEG", quality=q, optimize=True)
        if Path(jpg).stat().st_size < MAX_BYTES: break


def set_thumb(yt, vid, jpg):
    from googleapiclient.http import MediaFileUpload
    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(jpg), mimetype="image/jpeg")).execute()


def run(ch, dry="plan", out="out/thumb-backfill", yt=None, path=None, frame_fn=yt_frame, setter=set_thumb, today=None,
        before=VERIFIED, rnd=1, only=()):
    """Returns {"rendered": [...], "set": [...], "failed": [...]}."""
    path = Path(path or state_path(ch))
    out = Path(out) / ch; out.mkdir(parents=True, exist_ok=True)
    records = json.loads(path.read_text(encoding="utf-8"))
    res = {"rendered": [], "set": [], "failed": []}
    if dry not in ("plan", "false"):
        raise SystemExit(f"--dry must be plan or false, not {dry!r}")
    items = todo2(records) if rnd == 2 else todo(records, before)
    if only: items = [r for r in items if r["id"] in only]
    print(f"thumb_backfill {ch}: {len(items)} of {len(records)} records need a custom thumbnail (round {rnd}, dry={dry}" + ("" if rnd == 2 else f", published < {before}") + ")")
    if dry == "false" and items and yt is None:
        import os
        os.environ.setdefault("CHANNEL", ch)
        import funnel
        yt = funnel.client()
    for rec in items:
        vid = rec["id"]
        try:
            jpg, style = render2(rec, out) if rnd == 2 else render(ch, rec, out, frame_fn)
            res["rendered"].append(vid)
            print(f"rendered {vid} kind={kind_of(ch, rec)} style={style} bytes={Path(jpg).stat().st_size} -> {jpg}")
        except Exception as e:
            print(f"::warning::thumb_backfill {ch} {vid}: render failed: {str(e)[:200]}"); res["failed"].append(vid); continue
        if dry != "false":
            continue
        try:
            setter(yt, vid, jpg)
        except Exception as e:
            print(f"::warning::thumb_backfill {ch} {vid}: thumbnails.set failed: {str(e)[:200]}"); res["failed"].append(vid); continue
        rec["thumb_set"] = (today or dt.date.today()).isoformat()
        arms = rec.setdefault("arms", {})
        if rnd == 2: rec["thumb_round"] = 2; arms["thumb_style"] = style
        else: arms.setdefault("thumb_style", style)
        res["set"].append(vid)
        print(f"thumb set {vid} (style {style})")
        path.write_text(json.dumps(records, indent=1), encoding="utf-8")  # save per success
    print(f"thumb_backfill {ch}: rendered {len(res['rendered'])}, set {len(res['set'])}, failed {len(res['failed'])}")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("channel", choices=["quiz", "facts"])
    ap.add_argument("--dry", default="plan", choices=["plan", "false"])
    ap.add_argument("--out", default=str(ROOT / "out" / "thumb-backfill"))
    ap.add_argument("--before", default=VERIFIED, help="only videos published before this ISO date/time (default: verification day)")
    ap.add_argument("--round", type=int, default=1, choices=[1, 2], help="2 = the new thumbnails of ROUND2")
    ap.add_argument("--only", default="", help="comma separated video ids (write an id that starts with - as --only=-id); empty = all")
    ap.add_argument("--live", action="store_true", help="also save the thumbnail that is live now as <id>-live.jpg, to compare")
    a = ap.parse_args()
    res = run(a.channel, a.dry, a.out, before=a.before, rnd=a.round, only=[x.strip() for x in a.only.split(",") if x.strip()])
    if a.live:
        for vid in res["rendered"]: yt_frame(vid, Path(a.out) / a.channel / f"{vid}-live.jpg")


if __name__ == "__main__":
    main()
