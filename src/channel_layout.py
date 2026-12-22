"""Channel page as a funnel (run at the end of funnel.refresh, weekly).

New visitors land on the channel page, and until now it featured no long-form at all (the Shorts end card even says
"Full-length quizzes on our channel!"). apply(ch, yt) makes the page point at the long-form money:
 a) brandingSettings (channels.list 1 unit + channels.update 50 units, only when something changed):
    - channel.unsubscribedTrailer = the live long-form from funnel.current(); while a seasonal episode is in its window
      (Christmas Dec 1-24, New Year Dec 25-Jan 1, same windows as longform_quiz.christmas_due / newyear_due) and live,
      that episode instead. Never a dead or still-processing video (checked with funnel.check, 1 unit).
    - channel.description = a 2-line pitch + the long-form playlist link (state/playlists_<ch>.json).
    - channel.keywords = the 10 most common tags across the channel's long-form records, multi-word tags in quotes.
    Read-modify-write: the FULL brandingSettings object goes back (title, country, defaultLanguage... are never dropped).
 b) channelSections: a singlePlaylist section with the long-form playlist at position 0, inserted only when no section
    holds it yet (50 units). Other sections are never changed or deleted. Some accounts get 403 on section writes:
    that is logged and the trailer/description still go through.
 c) Every write is read back; {trailer, section, desc_changed, ok, error, at} goes to state/funnel.json["layout"][ch].
Every step is wrapped: a failure prints ::warning:: and never fails the refresh.
Usage: python src/channel_layout.py selftest
"""
import copy, datetime as dt, json, sys, time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import funnel

ROOT = Path(__file__).resolve().parent.parent

PITCH = {
    "quiz": ("Trivia quizzes that test your general knowledge: history, science, flags, movies and more.\n"
             "Play along, keep score and challenge your family and friends.",
             "Full-length quizzes every Wed + Sat: "),
    "facts": ("Surprising facts about science, history, animals and the everyday things around you.\n"
              "Short facts every day, plus full deep dives that explain how the world really works.",
              "Full-length fact videos and explainers every week: "),
    "facts_es": ("Datos curiosos y sorprendentes sobre ciencia, historia, animales y las cosas de todos los días.\n"
                 "Datos cortos cada día y recopilaciones largas cada semana.",
                 "Recopilaciones largas de datos curiosos cada semana: "),
}


def _easter(year):
    """Western Easter Sunday (anonymous Gregorian algorithm; same as longform_quiz.easter_date)."""
    a, (b, c) = year % 19, divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25; g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return dt.date(year, month, day + 1)


# Same windows as longform_quiz.SEASONS (not imported: it pulls numpy/PIL, funnel-refresh installs only the Google libs).
def season_tags(now):
    """Tags of seasonal episodes whose window is open now, the one to feature first
    (NYE beats Christmas on Dec 21-24; St. Patrick's beats Easter until Mar 17)."""
    m, d, y = now.month, now.day, now.year
    tags = []
    if (m == 2 and d >= 15) or (m == 3 and d <= 17):  # before Easter: the nearer event leads until Mar 17
        tags.append(f"stpatricks-{y}")
    eo, ec = _easter(y) - dt.timedelta(days=27), _easter(y)  # Easter moves: 4 weeks before -> Easter Sunday
    if eo <= dt.date(y, m, d) <= ec:
        tags.append(f"easter-{y}")
    if (m == 1 and 10 <= d) or (m == 2 and d <= 14):  # Valentine's + Super Bowl (game Feb 14 2027) share the window;
        tags += [f"valentines-{y}", f"superbowl-{y}"]  # Valentine's is made second (newer), so it leads
    elif m == 1 and 6 <= d:  # Super Bowl opens Jan 6, Valentine's Jan 10
        tags.append(f"superbowl-{y}")
    if (m == 12 and d >= 21) or (m == 1 and d == 1):
        tags.append(f"newyear-{y + 1 if m == 12 else y}")
    if (m == 11 and d >= 15) or (m == 12 and d <= 24):
        tags.append(f"christmas-{y}")
    return tags


def season_tag(now):
    """Leading open seasonal tag, else None."""
    t = season_tags(now)
    return t[0] if t else None


def long_records(ch):
    vf = funnel.videos_file(ch + "_long")
    try:
        return [v for v in json.loads(vf.read_text()) if v.get("id") and not v.get("dead")] if vf.exists() else []
    except Exception:
        return []


def pick_trailer(ch, yt, now=None):
    """Live long-form id for the unsubscribed trailer, or None (= leave the trailer alone)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    recs = sorted(long_records(ch), key=lambda v: v.get("published", ""), reverse=True)
    special = {v["id"]: v.get("special") or (v.get("arms") or {}).get("special") for v in recs}
    cands = []
    tags = season_tags(now) if season_tag(now) else []
    for tag in tags:
        cands += [v["id"] for v in recs if special[v["id"]] == tag][:1]
    cur = funnel.current(ch, yt)
    if cur and special.get(cur["id"]) and special.get(cur["id"]) not in tags:
        # out-of-season special (the Christmas quiz in January): the newest regular episode first, the special as fallback
        cands += [v["id"] for v in recs if not special[v["id"]] and v["id"] not in cands][:1]
    if cur and cur.get("id") not in cands:
        cands.append(cur["id"])
    if not cands:
        return None
    s = funnel.check(yt, cands)  # raises on API errors: the caller then leaves the trailer as it is
    return next((i for i in cands if s.get(i) == "live"), None)


# Dedicated long-form playlist per channel (playlists.playlist_for(<ch>_long)). Channels without one (facts_es puts
# long-forms in its topic playlists, which are mostly Shorts) get no section and no description link.
LONG_PLAYLIST = {"quiz": "Trivia Quiz Compilations", "facts": "Facts Compilations"}


def playlist_id(ch):
    title = LONG_PLAYLIST.get(ch)
    p = ROOT / "state" / f"playlists_{ch}.json"
    try:
        return json.loads(p.read_text()).get("playlists", {}).get(title) if title and p.exists() else None
    except Exception:
        return None


def description(ch, pid):
    if not pid:
        return None
    pitch, lead = PITCH.get(ch, PITCH["facts"] if ch.startswith("facts") else
                            ("New videos every week. Subscribe so you don't miss one.\n"
                             "Start with the full-length videos below.", "Full-length videos every week: "))
    return f"{pitch}\n\n{lead}https://www.youtube.com/playlist?list={pid}"


def keywords(ch, yt):
    """Space-separated top-10 tags across the channel's long-form records (YouTube tags, falling back to stored ones)."""
    recs = long_records(ch)[-50:]
    tags = {v["id"]: v.get("tags") or [] for v in recs}
    try:
        if recs:
            for it in yt.videos().list(part="snippet", id=",".join(tags)).execute().get("items", []):
                tags[it["id"]] = (it.get("snippet") or {}).get("tags") or tags.get(it["id"], [])
    except Exception as e:
        print("::warning::channel layout: tag lookup failed, using stored tags:", str(e)[:200].replace("\n", " "))
    cnt, first = Counter(), {}
    for v in recs:
        for t in dict.fromkeys(x.strip().lower() for x in tags.get(v["id"], []) if x and x.strip()):
            cnt[t] += 1; first.setdefault(t, len(first))
    top = sorted(cnt, key=lambda t: (-cnt[t], first[t]))[:10]
    out = ""
    for t in top:
        t = t.replace('"', "").replace("<", "").replace(">", "")  # YouTube rejects < > in channel keywords
        if not t.strip():
            continue
        w = f'"{t}"' if " " in t else t
        if len(out) + len(w) + 1 > 500:
            break
        out = f"{out} {w}".strip()
    return out or None


def _branding(yt):
    items = yt.channels().list(part="brandingSettings", mine=True).execute().get("items") or []
    if not items:
        raise ValueError("channels.list returned no channel")
    return items[0]["id"], items[0].get("brandingSettings") or {}


def apply(ch, yt):
    """Make the channel page of `ch` point at its long-form. Returns the logged result. Never raises."""
    res = {"trailer": None, "section": None, "desc_changed": False, "ok": False, "error": None,
           "at": dt.datetime.now(dt.timezone.utc).isoformat()}
    errs, ok = [], True
    pid = playlist_id(ch)
    # a) brandingSettings: trailer, description, keywords
    try:
        cid, old = _branding(yt)
        new = copy.deepcopy(old)
        c = new.setdefault("channel", {})
        try:
            t = pick_trailer(ch, yt)
        except Exception as e:
            t = None; errs.append(f"trailer: {str(e)[:150]}")
            print("::warning::channel layout: trailer check failed, trailer unchanged:", str(e)[:200].replace("\n", " "))
        if t:
            c["unsubscribedTrailer"] = t
        elif c.get("unsubscribedTrailer"):  # nothing live to feature: never leave a dead video as the trailer
            try:
                if funnel.check(yt, [c["unsubscribedTrailer"]]).get(c["unsubscribedTrailer"]) == "dead":
                    c.pop("unsubscribedTrailer"); print(f"channel layout: dead trailer removed on {ch}")
            except Exception as e:
                print("::warning::channel layout: old trailer check failed:", str(e)[:200].replace("\n", " "))
        d = description(ch, pid)
        if d:
            c["description"] = d
        k = keywords(ch, yt)
        if k:
            c["keywords"] = k
        res["trailer"] = c.get("unsubscribedTrailer")
        if new != old:
            yt.channels().update(part="brandingSettings", body={"id": cid, "brandingSettings": new}).execute()
            back = _branding(yt)[1].get("channel") or {}
            res["desc_changed"] = (old.get("channel") or {}).get("description") != c.get("description")
            good = back.get("unsubscribedTrailer") == c.get("unsubscribedTrailer") and back.get("description") == c.get("description")
            ok = ok and good
            res["trailer"] = back.get("unsubscribedTrailer")
            if not good:
                errs.append("branding: read-back differs")
                print("::warning::channel layout: brandingSettings read-back differs from what was sent")
            print(f"channel layout: {ch} branding updated (trailer {res['trailer']}, description changed: {res['desc_changed']})")
        else:
            print(f"channel layout: {ch} branding already up to date")
    except Exception as e:
        ok = False; errs.append(f"branding: {str(e)[:200]}")
        print("::warning::channel layout: brandingSettings not updated:", str(e)[:200].replace("\n", " "))
    # b) long-form playlist section first
    if pid:
        try:
            def has(items):
                return any(((s.get("snippet") or {}).get("type") or "").lower() == "singleplaylist"  # API returns "singleplaylist"
                           and pid in ((s.get("contentDetails") or {}).get("playlists") or []) for s in items)
            secs = yt.channelSections().list(part="snippet,contentDetails", mine=True).execute().get("items") or []
            if has(secs):
                res["section"] = "exists"
            else:
                yt.channelSections().insert(part="snippet,contentDetails", body={
                    "snippet": {"type": "singlePlaylist", "position": 0},
                    "contentDetails": {"playlists": [pid]}}).execute()
                for _ in range(4):  # the channel page shows writes a few seconds late
                    time.sleep(5)
                    back = yt.channelSections().list(part="snippet,contentDetails", mine=True).execute().get("items") or []
                    if has(back): break
                res["section"] = "inserted" if has(back) else "insert_not_visible"
                if not has(back):
                    ok = False; errs.append("section: read-back missing")
                    print("::warning::channel layout: inserted section not found on read-back")
                print(f"channel layout: {ch} long-form playlist section {res['section']}")
        except Exception as e:
            ok = False; res["section"] = "failed"; errs.append(f"section: {str(e)[:200]}")
            print("::warning::channel layout: playlist section not added:", str(e)[:200].replace("\n", " "))
    else:
        res["section"] = "no_playlist"
        print(f"channel layout: no long-form playlist known for {ch} (state/playlists_{ch}.json); section and description skipped")
    res["ok"] = ok and not errs
    res["error"] = "; ".join(errs) or None
    try:
        st = funnel.load(); st.setdefault("layout", {})[ch] = res; funnel.save(st)
    except Exception as e:
        print("::warning::channel layout: log not saved:", str(e)[:200])
    return res


def selftest():
    import tempfile
    tmp = Path(tempfile.mkdtemp())
    funnel.VDIR, funnel.STATE = tmp, tmp / "funnel.json"
    global ROOT
    old_root = ROOT; ROOT = tmp; (tmp / "state").mkdir()
    (tmp / "state" / "playlists_quiz.json").write_text(json.dumps({"playlists": {"Trivia Quiz Compilations": "PLlong"}}))
    (tmp / "videos_quiz_long.json").write_text(json.dumps([{"id": "L1", "published": "2026-11-01T00:00:00+00:00"}]))
    funnel.save({"quiz": {"id": "L1", "title": "t", "lang": "en"}})

    class R:
        def __init__(s, f): s.f = f
        def execute(s): return s.f()

    class Y:
        branding = {"channel": {"title": "Big Brain", "country": "US", "defaultLanguage": "en"}, "watch": {"x": 1}}
        sections, updates, inserts = [], [], []
        def channels(s): return s
        def channelSections(s): return Sec(s)
        def videos(s): return s
        def list(s, part, mine=None, id=None):
            if id is not None:
                return R(lambda: {"items": [{"id": i, "status": {"uploadStatus": "processed", "privacyStatus": "public"},
                                             "snippet": {"tags": ["trivia quiz", "quiz"]}} for i in id.split(",")]})
            return R(lambda: {"items": [{"id": "UC1", "brandingSettings": copy.deepcopy(s.branding)}]})
        def update(s, part, body):
            return R(lambda: (s.updates.append(body), setattr(Y, "branding", copy.deepcopy(body["brandingSettings"]))))

    class Sec:
        def __init__(s, y): s.y = y
        def list(s, part, mine): return R(lambda: {"items": list(s.y.sections)})
        def insert(s, part, body): return R(lambda: (s.y.inserts.append(body), s.y.sections.append(body)))

    y = Y()
    r = apply("quiz", y)
    assert r["ok"] and r["trailer"] == "L1" and r["section"] == "inserted", r
    ch = y.updates[0]["brandingSettings"]["channel"]
    assert ch["title"] == "Big Brain" and ch["country"] == "US" and ch["keywords"] == '"trivia quiz" quiz', ch
    assert "list=PLlong" in ch["description"] and y.updates[0]["brandingSettings"]["watch"] == {"x": 1}
    r2 = apply("quiz", y)
    assert len(y.updates) == 1 and len(y.inserts) == 1 and r2["section"] == "exists" and r2["ok"], r2
    assert funnel.load()["layout"]["quiz"]["section"] == "exists"
    ROOT = old_root
    print("channel_layout selftest OK")


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["check"]:  # read-only: what the channel page really holds (2 units)
        yt = funnel.client()
        c = (_branding(yt)[1].get("channel") or {})
        sn = (yt.channels().list(part="snippet", mine=True).execute().get("items") or [{}])[0].get("snippet") or {}
        print("title:", sn.get("title"), "| handle:", sn.get("customUrl"))
        av = ((sn.get("thumbnails") or {}).get("high") or {}).get("url")
        print("avatar:", av)
        if av:  # keep a copy for other platforms' profiles (TikTok kit)
            import requests
            r = requests.get(av.split("=")[0] + "=s800-c-k-c0x00ffffff-no-rj", timeout=30)
            if r.ok:
                out = Path(__file__).resolve().parent.parent / "channel-kits" / funnel.channel() / "youtube_avatar.jpg"
                out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(r.content); print("avatar saved:", out, len(r.content))
        print("trailer:", c.get("unsubscribedTrailer"))
        st = (yt.channels().list(part="status", mine=True).execute().get("items") or [{}])[0].get("status") or {}
        print("longUploadsStatus:", st.get("longUploadsStatus"), "| madeForKids:", st.get("madeForKids"))
        print("keywords:", (c.get("keywords") or "")[:200])
        print("description:", (c.get("description") or "").replace("\n", " | ")[:400])
        for x in yt.channelSections().list(part="snippet,contentDetails", mine=True).execute().get("items") or []:
            print("section:", (x.get("snippet") or {}).get("type"), (x.get("snippet") or {}).get("position"),
                  (x.get("contentDetails") or {}).get("playlists"))
    else:
        print(__doc__)
