"""Correct titles, descriptions and tags of the channel's own live videos from a json list.
Usage: python tools/fix_live.py <quiz|facts> <corrections.json> [--dry]
Keeps every other snippet field. Refuses a title when the live one no longer contains `was`. Safe to run twice."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
KEEP = ("title", "description", "tags", "categoryId", "defaultLanguage", "defaultAudioLanguage")  # update replaces the whole part


def plan(sn, fix):
    """(new snippet, notes): the live snippet with one correction applied."""
    new, notes = {k: sn[k] for k in KEEP if k in sn}, []
    if fix.get("title") and new["title"] != fix["title"]:
        if fix.get("was", "") in new["title"]:
            new["title"] = fix["title"]
        else:
            notes.append(f"title left alone, live one is {new['title']!r}")
    d = new.get("description", "")
    for a, b in fix.get("replace", []):
        if a not in d and b not in d:
            notes.append(f"not in the description: {a!r}")
        d = d.replace(a, b)
    if fix.get("line1") and fix["line1"] not in d:
        d = fix["line1"] + "\n\n" + d
    if len(new["title"]) > 100 or len(d.encode()) > 5000:
        raise ValueError("title or description too long")
    new["description"] = d
    drop = {t.lower() for t in fix.get("drop_tags", [])}
    if drop and "tags" in new:
        new["tags"] = [t for t in new["tags"] if t.lower() not in drop]
    return new, notes


def run(yt, fixes, dry=False):
    live = {i["id"]: i["snippet"] for i in yt.videos().list(part="snippet", id=",".join(fixes), maxResults=50).execute().get("items", [])}
    for vid, fix in fixes.items():
        if vid not in live:
            print(f"{vid}: not on YouTube, skipped"); continue
        new, notes = plan(live[vid], fix)
        for n in notes: print(f"{vid}: {n}")
        old = {k: live[vid][k] for k in KEEP if k in live[vid]}
        if new == old:
            print(f"{vid}: nothing to change"); continue
        for k in new:
            if new[k] != old.get(k): print(f"{vid} {k}:\n   {old.get(k)!r}\n   {new[k]!r}")
        if not dry:
            r = yt.videos().update(part="snippet", body={"id": vid, "snippet": new}).execute()["snippet"]
            print(f"{vid}: saved, title now {r['title']!r}")


if __name__ == "__main__":
    from googleapiclient.discovery import build
    import upload_youtube
    a = [x for x in sys.argv[1:] if x != "--dry"]
    if len(a) != 2 or a[0] not in ("quiz", "facts"): raise SystemExit(__doc__)
    run(build("youtube", "v3", credentials=upload_youtube.credentials()), json.loads(Path(a[1]).read_text(encoding="utf-8"))[a[0]], "--dry" in sys.argv)
