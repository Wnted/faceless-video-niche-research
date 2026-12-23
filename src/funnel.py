"""Shorts -> long-form money funnel. Shorts pay ~$0.05 per 1k views; long-form mid-rolls and Amazon links pay far more.

1. After every long-form upload: store its id per channel in state/funnel.json and post a top comment with the
   chapter list + Amazon affiliate links (commentThreads.insert, 50 units).
   PINNING IS NOT IN THE YOUTUBE DATA API: pin the comment by hand in YouTube Studio (or the app) if wanted.
2. Every new Short gets "Full video: https://youtu.be/<id>" as its first description line (no API cost).
   The Shorts "related video" link is not in the API either, so it is skipped.
3. Weekly (funnel-refresh.yml): rewrite the descriptions of the last 20 Shorts of a channel so they point at the
   newest long-form (videos.update, 50 units each, max 20 per run = 1000 of the 10k daily units per project).

4. Weekly too (same run): long-form title swap. A long-form 6+ days old with fewer views than its channel's long-form
   median (or < 300 views while fewer than 3 are ripe) gets the writer's `alt_title` once (videos.update, 50 units).
   Never under 200 impressions (nobody saw the title, reach.py), and not before day 28 while impressions are unknown.
   Stored on the video in state/videos_<ch>_long.json as "retitled" {at, views_before, old_title} so learn/report can judge.

5. Dead long-form guard: a long-form YouTube deleted/rejected (or never returned) must not be linked. short_desc, refresh
   and watch_next check status first (videos.list part=status, 1 unit per 50 ids; live = processed + public), mark dead
   records "dead": true in state/videos_<ch>_long.json and fall back to the newest live one (funnel.json is rewritten).
   API errors never block an upload: the stored id is used as before.

6. Same weekly run: the channel page becomes a funnel too (src/channel_layout.py): unsubscribed trailer = the live
   long-form, long-form playlist section first, channel description + keywords. Logged in funnel.json["layout"][ch].

Comments and description edits need the youtube.force-ssl scope. Tokens made before 2026-12-17 only have
youtube.upload, so those calls fail quietly ("insufficient scope") until the channel is re-connected with youtube-auth.
Usage: python src/funnel.py refresh --channel facts [--max 20]   |   python src/funnel.py selftest
"""
import argparse, datetime as dt, json, os, re, sys
from pathlib import Path
from urllib.parse import quote_plus

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state" / "funnel.json"
VDIR = ROOT / "state"
TAG = os.environ.get("AMAZON_TAG", "bigbrainqui04-20")
LINE = {"en": "Full video: ", "es": "Video completo: ", "pt": "Vídeo completo: ", "hi": "पूरा वीडियो: "}
LINE_RE = re.compile(r"^(Full video|Video completo|Vídeo completo|पूरा वीडियो): https://youtu\.be/\S+\n*", re.M)
CHAPTER_RE = re.compile(r"^\d{1,2}:\d{2}(:\d{2})? .+$", re.M)
NEXT = {"en": "Watch next: ", "es": "Mira también: ", "pt": "Assista também: ", "fr": "À voir aussi : ", "de": "Als Nächstes: "}
PRODUCTS = {  # Amazon search terms per long-form category; topic words from the video are added in front
    "Trivia": ["trivia board game", "brain teaser puzzle book", "family quiz card game"],
    "Facts": ["fun facts book", "did you know book for adults", "science encyclopedia"],
}


def channel():
    """Token channel the video goes to: facts_long uploads with YT_TOKEN_CHANNEL=facts, quiz_long -> quiz."""
    ch = os.environ.get("YT_TOKEN_CHANNEL") or os.environ.get("CHANNEL", "quiz")
    return ch[:-5] if ch.endswith("_long") else ch


def is_long(meta):
    return os.environ.get("CHANNEL", "").endswith("_long") or meta.get("duration", 0) >= 180


def load():
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def save(st):
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(st, indent=1, ensure_ascii=False))


def line_for(vid, lang=None):
    return LINE.get((lang or os.environ.get("YT_LANG", "en"))[:2], LINE["en"]) + "https://youtu.be/" + vid


def with_line(desc, vid, lang=None):
    """Description with exactly one funnel line, at the top (the only part shown before 'more')."""
    return line_for(vid, lang) + "\n\n" + LINE_RE.sub("", desc).lstrip("\n")


DEAD_UPLOAD = {"rejected", "failed", "deleted"}


def check(yt, ids, missing="dead"):
    """{id: 'live' | 'pending' | 'dead'} with one videos.list part=status per 50 ids (1 unit each). Not returned
    (= `missing`), rejected, failed or deleted = dead; processed + public = live; anything else (processing, private,
    scheduled) = pending. Raises on API errors or an odd reply, so callers fall back to old behaviour instead of killing a good id."""
    out = {i: missing for i in ids}
    for i in range(0, len(ids), 50):
        r = yt.videos().list(part="status", id=",".join(ids[i:i + 50])).execute()
        if not isinstance(r, dict) or not isinstance(r.get("items"), list):
            raise ValueError("videos.list reply without items")
        for it in r["items"]:
            st = it.get("status") or {}
            up = st.get("uploadStatus")
            out[it["id"]] = "dead" if up in DEAD_UPLOAD else \
                "live" if up == "processed" and st.get("privacyStatus") == "public" else "pending"
    return out


def live(yt, vid):
    """True when the video is processed and public (1 unit)."""
    return check(yt, [vid]).get(vid) == "live"


def mark_dead(path, ids):
    """Set "dead": true on these records in a videos_<ch>_long.json, so watch_next/retitle/learn skip them."""
    path, ids = Path(path), set(ids)
    if not ids or not path.exists():
        return
    vids = json.loads(path.read_text())
    hit = [v for v in vids if v.get("id") in ids and not v.get("dead")]
    for v in hit:
        v["dead"] = True
    if hit:
        path.write_text(json.dumps(vids, indent=1))
        print("funnel: marked dead (deleted/rejected/not returned):", ", ".join(v["id"] for v in hit))


def current(ch, yt=None):
    """funnel.json entry for `ch`, status-checked. Dead (deleted/rejected/not returned) -> the newest live long-form
    record of the channel replaces it in funnel.json (or the entry is dropped when none is live). Still processing or
    private -> a live record is linked meanwhile, funnel.json unchanged. Never raises; on API errors returns the stored one."""
    st = load(); cur = st.get(ch)
    if not cur:
        return None
    try:
        vf = videos_file(ch + "_long")
        recs = json.loads(vf.read_text()) if vf.exists() else []
        cands = sorted((v for v in recs if v.get("id") and not v.get("dead") and v["id"] != cur["id"]),
                       key=lambda v: v.get("published", ""), reverse=True)[:49]
        ids = [cur["id"]] + [v["id"] for v in cands]
        s = check(yt or client(), ids)
    except Exception as e:
        print("funnel: status check skipped:", str(e)[:200]); return cur
    if s[cur["id"]] == "live":
        return cur
    mark_dead(vf, [i for i in ids if s[i] == "dead"])
    alt = next((v for v in cands if s[v["id"]] == "live"), None)
    rec = alt and {"id": alt["id"], "title": alt.get("title", ""), "lang": cur.get("lang", "en"),
                   "at": dt.datetime.now(dt.timezone.utc).isoformat(), "comment": "", "commented": True}
    if s[cur["id"]] == "pending":
        return rec or cur
    if rec:
        rec["replaced"] = cur["id"]; st[ch] = rec
        print(f"funnel: {cur['id']} is dead; {ch} now points to newest live long-form {rec['id']}")
    else:
        st.pop(ch); print(f"funnel: {cur['id']} is dead and no live long-form is left on {ch}; funnel line off")
    save(st)
    return rec


def short_desc(meta, yt=None):
    """Hook for upload_youtube.py before a Short is uploaded."""
    if is_long(meta):
        return meta["description"]
    cur = current(channel(), yt)
    return with_line(meta["description"], cur["id"], cur.get("lang")) if cur else meta["description"]


def watch_next(meta, vids_path, yt=None):
    """Long-form: add 'Watch next: <title> https://youtu.be/<id>' for the channel's most-viewed earlier long-form
    (newest when no views are stored yet), above the chapters. Session time + views for the back catalogue."""
    desc = meta["description"]
    if not is_long(meta) or not Path(vids_path).exists():
        return desc
    vids = [v for v in json.loads(Path(vids_path).read_text()) if v.get("id") and v.get("title") and not v.get("dead")]
    if not vids:
        return desc
    try:  # a Christmas or New Year quiz has the most views in January, but nobody wants it then: link it only in its own season
        import channel_layout
        now = dt.datetime.now(dt.timezone.utc); inside = set(channel_layout.season_tags(now))
        tag = lambda v: (v.get("arms") or {}).get("special")
        vids = [v for v in vids if not tag(v) or tag(v) in inside] or vids
    except Exception as e:
        print("watch-next: season check skipped:", str(e)[:200])
    try:  # only link a live long-form (1 unit); on API errors keep the old pick
        s = check(yt or client(), [v["id"] for v in vids][-50:])
        mark_dead(vids_path, [i for i, x in s.items() if x == "dead"])
        vids = [v for v in vids if s.get(v["id"]) == "live"]
        if not vids:
            return desc
    except Exception as e:
        print("watch-next: status check skipped:", str(e)[:200])
    best = max(vids, key=lambda v: (v.get("views") or 0, v.get("published", "")))
    line = NEXT.get(os.environ.get("YT_LANG", "en")[:2], NEXT["en"]) + f"{best['title']} https://youtu.be/{best['id']}"
    if f"youtu.be/{best['id']}" in desc or len(desc) + len(line) > 4900:
        return desc
    blocks = desc.split("\n\n")
    at = next((i for i, b in enumerate(blocks) if CHAPTER_RE.search(b)), max(len(blocks) - 1, 1))
    blocks.insert(min(at, len(blocks)), line)
    return "\n\n".join(blocks)


def amazon(meta):
    words = [r for r in meta.get("rounds", [])[1:3]] + \
            [t[:-6] for t in meta.get("tags", []) if t.endswith(" facts") and t not in ("fun facts", "random facts")][:2]
    terms = [f"{w} book" for w in words] + PRODUCTS.get(meta.get("category"), PRODUCTS["Facts"])
    seen, out = set(), []
    for t in terms:
        if t.lower() not in seen:
            seen.add(t.lower()); out.append(f"{t.title()}: https://www.amazon.com/s?k={quote_plus(t)}&tag={TAG}")
    return out[:4]


def comment_text(meta):
    ch = [m.group(0) for m in CHAPTER_RE.finditer(meta.get("description", ""))]
    parts = []
    if ch:
        parts.append("Chapters\n" + "\n".join(ch))
    if meta.get("category") == "Trivia":
        parts.append("What was your score? Reply with it!")
    parts.append("Things we like for game night and curious minds:\n" + "\n".join(amazon(meta)))
    parts.append("As an Amazon Associate I earn from qualifying purchases.")
    return "\n\n".join(parts)[:9500]


def client():
    """YouTube client with ALL scopes the token has (scopes=None), so an upload-only token still uploads."""
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    sys.path.insert(0, str(Path(__file__).parent))
    import yt_auth
    sec = os.environ["YT_CLIENT_SECRET"]
    tok = yt_auth.load(channel(), sec) or os.environ.get("YT_REFRESH_TOKEN")  # newer .enc first: it may have more scopes
    creds = Credentials(None, refresh_token=tok, client_id=os.environ["YT_CLIENT_ID"], client_secret=sec,
                        token_uri="https://oauth2.googleapis.com/token")
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def post_comment(yt, vid, text):
    try:
        yt.commentThreads().insert(part="snippet", body={"snippet": {"videoId": vid, "topLevelComment": {
            "snippet": {"textOriginal": text}}}}).execute()
        print("funnel: top comment posted (pin it by hand in YouTube Studio; pinning is not in the API)")
        return True
    except Exception as e:
        print("funnel: comment not posted:", str(e)[:200])
        return False


def after_upload(vid, meta, yt=None):
    """Hook for upload_youtube.py after any upload. Never raises."""
    if not is_long(meta):
        return
    try:
        try:  # only store a long-form YouTube kept (right after upload it is usually still processing = fine).
            # Not returned this soon may just be lag: store it anyway, current() falls back later if it really is gone
            # (skipping a good upload would keep the funnel + affiliate comment off it until the next long-form).
            yt = yt or client()
            if check(yt, [vid], missing="pending")[vid] == "dead":
                print(f"funnel: {vid} rejected/failed right after upload; funnel.json unchanged"); return
        except Exception as e:
            print("funnel: status check skipped:", str(e)[:200])
        st = load()
        st[channel()] = {"id": vid, "title": meta.get("title", ""), "lang": os.environ.get("YT_LANG", "en"),
                         "at": dt.datetime.now(dt.timezone.utc).isoformat(), "comment": comment_text(meta), "commented": False}
        save(st)
        st[channel()]["commented"] = post_comment(yt or client(), vid, st[channel()]["comment"])
        save(st)
    except Exception as e:
        print("funnel: skipped:", str(e)[:200])


def videos_file(ch):
    return VDIR / ("videos.json" if ch == "quiz" else f"videos_{ch}.json")


def refresh(ch, max_updates=20, yt=None):
    """Point the last `max_updates` Shorts of a channel at its newest long-form. Returns number updated."""
    if not load().get(ch):
        print(f"funnel: no long-form yet for {ch}; nothing to do"); return 0
    yt = yt or client()
    cur = current(ch, yt)
    if not cur:
        print(f"funnel: no live long-form on {ch}; nothing to do"); return 0
    if not cur.get("commented") and load().get(ch, {}).get("id") == cur["id"]:  # retry a comment that failed at upload time (e.g. before re-auth)
        st = load(); st[ch]["commented"] = post_comment(yt, cur["id"], cur.get("comment", "")); save(st)
    vf = videos_file(ch)
    ids = [v["id"] for v in (json.loads(vf.read_text()) if vf.exists() else []) if v["id"] != cur["id"]][-max_updates:]
    done = 0
    for i in range(0, len(ids), 50):
        for it in yt.videos().list(part="snippet", id=",".join(ids[i:i + 50])).execute().get("items", []):
            sn = it["snippet"]
            new = with_line(sn.get("description", ""), cur["id"], cur.get("lang"))
            if new == sn.get("description", ""):
                continue
            body = {"id": it["id"], "snippet": {k: sn[k] for k in ("title", "categoryId", "tags", "defaultLanguage",
                                                                    "defaultAudioLanguage") if k in sn}}
            body["snippet"]["description"] = new[:5000]
            try:
                yt.videos().update(part="snippet", body=body).execute(); done += 1
            except Exception as e:
                print(f"funnel: {it['id']} not updated:", str(e)[:200])
                if "insufficient" in str(e).lower() or "forbidden" in str(e).lower():
                    break
    print(f"funnel: {done} Shorts on {ch} now point to https://youtu.be/{cur['id']}")
    try:  # channel page: unsubscribed trailer + long-form playlist section + description (src/channel_layout.py)
        import channel_layout
        channel_layout.apply(ch, yt)
    except Exception as e:
        print("::warning::channel layout skipped:", str(e)[:200].replace("\n", " "))
    return done


def retitle(ch, yt=None, min_age_days=6, now=None):
    """Swap the title of under-performing long-forms of `ch` to their alt_title, once each. Returns swaps. Never raises."""
    try:
        vf = videos_file(ch + "_long")
        vids = json.loads(vf.read_text()) if vf.exists() else []
        now = now or dt.datetime.now(dt.timezone.utc)
        ripe = [v for v in vids if not v.get("dead") and (now - dt.datetime.fromisoformat(v["published"])).days >= min_age_days]
        sys.path.insert(0, str(Path(__file__).parent))
        import reach
        seen = reach.load(ch, VDIR)
        allowed = {v["id"] for v in ripe if v.get("alt_title") and not v.get("retitled") and reach.retitle_ok(v, seen, now)}
        if not allowed:
            print(f"retitle: nothing to swap on {ch} (needs {reach.MIN_IMPRESSIONS} impressions, or 28 days when unknown)"); return 0
        yt = yt or client(); stats = {}
        ids = [v["id"] for v in ripe]
        for i in range(0, len(ids), 50):
            for it in yt.videos().list(part="snippet,statistics", id=",".join(ids[i:i + 50])).execute().get("items", []):
                stats[it["id"]] = it
        views = sorted(int(it.get("statistics", {}).get("viewCount", 0)) for it in stats.values())
        bar = views[len(views) // 2] if len(views) >= 3 else 300
        done = 0
        for v in ripe:
            it = stats.get(v["id"])
            if not it or v["id"] not in allowed: continue
            n, sn = int(it.get("statistics", {}).get("viewCount", 0)), it["snippet"]
            if n >= bar or sn.get("title") == v["alt_title"]: continue
            body = {"id": v["id"], "snippet": {k: sn[k] for k in ("title", "description", "categoryId", "tags", "defaultLanguage",
                                                                  "defaultAudioLanguage") if k in sn}}
            body["snippet"]["title"] = v["alt_title"][:100]
            try:
                yt.videos().update(part="snippet", body=body).execute()
            except Exception as e:
                print(f"retitle: {v['id']} not updated:", str(e)[:200]); break
            v["retitled"] = {"at": now.isoformat(), "views_before": n, "old_title": sn.get("title", "")}
            done += 1; print(f"retitle: {v['id']} ({n} views < {bar}) -> {v['alt_title']!r}")
        if done: vf.write_text(json.dumps(vids, indent=1))
        print(f"retitle: {done} long-form titles swapped on {ch}")
        return done
    except Exception as e:
        print("retitle skipped:", str(e)[:200]); return 0


def selftest():
    import tempfile
    global STATE, VDIR
    VDIR = Path(tempfile.mkdtemp()); STATE = VDIR / "funnel.json"

    class Req:
        def __init__(s, f): s.f = f
        def execute(s): return s.f()

    class Fake:
        def __init__(s): s.comments, s.updates, s.store = [], [], {}
        def commentThreads(s): return s
        def videos(s): return s
        def insert(s, part, body): return Req(lambda: s.comments.append(body))
        def list(s, part, id): return Req(lambda: {"items": [{"id": i, "snippet": {"title": s.titles.get(i, "t"), "categoryId": "27",
                                         "description": s.store.get(i, "Old Short desc #shorts")},
                                         "statistics": {"viewCount": str(s.views.get(i, 0))},
                                         "status": {"uploadStatus": s.upload.get(i, "processed"), "privacyStatus": "public"}}
                                        for i in id.split(",") if i not in s.missing]})
        def update(s, part, body): return Req(lambda: (s.updates.append(body), s.store.__setitem__(body["id"], body["snippet"]["description"]),
                                                        s.titles.__setitem__(body["id"], body["snippet"]["title"])))
        titles, views, upload, missing = {}, {}, {}, set()

    os.environ.update(CHANNEL="quiz_long", YT_LANG="en"); os.environ.pop("YT_TOKEN_CHANNEL", None)
    meta = {"title": "50 Trivia Questions", "category": "Trivia", "duration": 600, "rounds": ["Mixed", "History", "Science"],
            "description": "Intro text\n\n0:00 Intro + Round 1\n1:23 Round 2: History\n12:05 Round 3: Science\n\n#quiz"}
    fake = Fake()
    after_upload("LONG1", meta, fake)
    st = load()
    assert st["quiz"]["id"] == "LONG1" and st["quiz"]["commented"], st
    txt = fake.comments[0]["snippet"]["topLevelComment"]["snippet"]["textOriginal"]
    assert "1:23 Round 2: History" in txt and "tag=bigbrainqui04-20" in txt and "History Book" in txt, txt
    os.environ["CHANNEL"] = "quiz"
    d = short_desc({"description": "Can you name it? #shorts", "duration": 30}, fake)
    assert d.startswith("Full video: https://youtu.be/LONG1\n\n"), d
    assert short_desc({"description": "x", "duration": 600}) == "x"
    assert with_line(d, "LONG2").count("youtu.be") == 1 and "LONG2" in with_line(d, "LONG2")
    videos_file("quiz").write_text(json.dumps([{"id": f"S{i}"} for i in range(25)] + [{"id": "LONG1"}]))
    assert refresh("quiz", 20, fake) == 20 and len(fake.updates) == 20
    assert refresh("quiz", 20, fake) == 0  # already pointing: no quota spent
    assert fake.updates[0]["snippet"]["description"].startswith("Full video: https://youtu.be/LONG1")
    old = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=10)).isoformat()
    new = dt.datetime.now(dt.timezone.utc).isoformat()
    videos_file("quiz_long").write_text(json.dumps([
        {"id": "L1", "published": old, "title": "a", "alt_title": "A2"}, {"id": "L2", "published": old, "title": "b", "alt_title": "B2"},
        {"id": "L3", "published": old, "title": "c"}, {"id": "L4", "published": new, "title": "d", "alt_title": "D2"}]))
    fake.views.update(L1=50, L2=900, L3=400, L4=0); n0 = len(fake.updates)
    assert retitle("quiz", fake) == 0 and len(fake.updates) == n0  # 10 days old, impressions unknown: title not judged yet
    seen = {"covered": [(dt.date.fromisoformat(old[:10]) + dt.timedelta(days=i)).isoformat() for i in range(8)]}
    rf = VDIR / "reach_quiz.json"
    rf.write_text(json.dumps({**seen, "days": {"L1": {old[:10]: [199, 1]}}}))
    assert retitle("quiz", fake) == 0  # hardly shown: a new title would not help
    rf.write_text(json.dumps({**seen, "days": {i: {old[:10]: [900, 9]} for i in ("L1", "L2")}}))
    assert retitle("quiz", fake) == 1 and fake.titles["L1"] == "A2" and len(fake.updates) == n0 + 1  # only the flop, not the young one
    assert retitle("quiz", fake) == 0  # once per video
    assert json.loads(videos_file("quiz_long").read_text())[0]["retitled"]["views_before"] == 50
    os.environ["CHANNEL"] = "quiz_long"
    m2 = {"duration": 900, "description": "Intro\n\nChapters:\n0:00 Intro\n1:00 R1\n\n#quiz"}
    wn = watch_next(m2, videos_file("quiz_long"), fake)
    assert "Watch next: d https://youtu.be/L4\n\nChapters:" in wn and wn.startswith("Intro\n\n"), wn  # no views stored: newest
    lv = json.loads(videos_file("quiz_long").read_text()); lv[1]["views"] = 900
    videos_file("quiz_long").write_text(json.dumps(lv))
    assert "Watch next: b https://youtu.be/L2" in watch_next(m2, videos_file("quiz_long"), fake)  # most viewed wins
    os.environ["CHANNEL"] = "quiz"
    assert watch_next({"duration": 30, "description": "s"}, videos_file("quiz_long")) == "s"  # Shorts untouched
    assert watch_next(m2, VDIR / "none.json") == m2["description"]
    # dead long-form (9BgcRsURKWA case, 2026-12-19): YouTube returns no item for the stored id
    pub = lambda h: (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=h)).isoformat()
    videos_file("quiz_long").write_text(json.dumps([{"id": "bQq_ktoKkbQ", "published": pub(30), "title": "49 Trivia"},
                                                    {"id": "9BgcRsURKWA", "published": pub(27), "title": "96 Trivia"}]))
    save({"quiz": {"id": "9BgcRsURKWA", "title": "96 Trivia", "lang": "en", "comment": "c", "commented": True}})
    fake.missing.add("9BgcRsURKWA")
    d = short_desc({"description": "Short #shorts", "duration": 30}, fake)
    assert d.startswith("Full video: https://youtu.be/bQq_ktoKkbQ\n\n"), d
    assert load()["quiz"]["id"] == "bQq_ktoKkbQ" and load()["quiz"]["replaced"] == "9BgcRsURKWA"
    assert [v.get("dead") for v in json.loads(videos_file("quiz_long").read_text())] == [None, True]
    os.environ["CHANNEL"] = "quiz_long"
    wn = watch_next(m2, videos_file("quiz_long"), fake)
    assert "youtu.be/bQq_ktoKkbQ" in wn and "9BgcRsURKWA" not in wn, wn  # dead record skipped
    fake.upload["NEWDEAD"] = "rejected"; n = load()["quiz"]["id"]
    after_upload("NEWDEAD", meta, fake)
    assert load()["quiz"]["id"] == n  # a long-form YouTube rejected is never stored
    os.environ["CHANNEL"] = "quiz"
    fake.upload["bQq_ktoKkbQ"] = "rejected"
    assert short_desc({"description": "s", "duration": 30}, fake) == "s" and "quiz" not in load()  # nothing live: no line
    print("funnel selftest OK\n--- comment preview ---\n" + txt)


if __name__ == "__main__":
    sys.modules.setdefault("funnel", sys.modules[__name__])  # channel_layout's `import funnel` = this module (same STATE)
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["refresh", "selftest"])
    ap.add_argument("--channel", default=None); ap.add_argument("--max", type=int, default=20)
    a = ap.parse_args()
    if a.cmd == "selftest":
        selftest()
    else:
        refresh(a.channel or channel(), a.max)
        retitle(a.channel or channel())
