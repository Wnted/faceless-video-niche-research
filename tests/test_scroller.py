"""scroller.py: rules, budget, seeds in and out, own-median, growth, markdown cleaning. Fake API, no network."""
import copy, datetime as dt, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import pytest, requests
import scroller as sc
import winners

NOW = dt.datetime(2026, 12, 24, 5, tzinfo=dt.timezone.utc)
GOOD = "Why This Baker Burns His Bread | 3D animation story"


def vid(i, ch, views, days, title=GOOD, sec=60, **sn):
    p = (NOW - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"id": i, "snippet": {"title": title, "channelId": ch, "channelTitle": ch, "publishedAt": p, "description": "", **sn},
            "contentDetails": {"duration": f"PT{sec // 60}M{sec % 60}S"}, "statistics": {"viewCount": str(views)}}


class Yt:
    """The four API calls over a plain list of videos; search returns `hits`."""
    def __init__(s, videos, hits=(), subs=None): s.v, s.hits, s.subs, s.calls = {v["id"]: v for v in videos}, hits, subs or {}, []

    def get(s, path, key=None, **p):
        s.calls.append((path, p))
        if path == "search": return {"items": [{"id": {"videoId": i}} for i in s.hits]}
        if path == "videos": assert len(p["id"].split(",")) <= 50; return {"items": [copy.deepcopy(s.v[i]) for i in p["id"].split(",") if i in s.v]}
        if path == "channels":
            return {"items": [{"id": c, "snippet": {"title": "N " + c}, "statistics": {"subscriberCount": str(s.subs.get(c, 500)), "videoCount": "9"},
                               "contentDetails": {"relatedPlaylists": {"uploads": "UU" + c}}} for c in p["id"].split(",")]}
        if path == "playlistItems":
            mine = sorted((v for v in s.v.values() if "UU" + v["snippet"]["channelId"] == p["playlistId"]), key=lambda v: v["snippet"]["publishedAt"], reverse=True)
            return {"items": [{"contentDetails": {"videoId": v["id"], "videoPublishedAt": v["snippet"]["publishedAt"]}} for v in mine[:p["maxResults"]]]}
        raise AssertionError(path)


def channel(c, top, n=8, title=GOOD, **kw):
    return [vid(f"{c}{i}", c, top if i == 0 else 1000 * i, 2 + 3 * i, title, **kw) for i in range(n)]


@pytest.fixture
def world(monkeypatch):
    def go(videos, hits=(), subs=None, examples=("EX0",), state=None, now=NOW, budget=sc.BUDGET):
        yt = Yt(videos, hits, subs)
        monkeypatch.setattr(winners, "get", yt.get); monkeypatch.setattr(sc, "EXAMPLES", list(examples))
        state, api = state if state is not None else {}, sc.Api("k", budget)
        sc.scroll(state, api, now)
        return state, api, yt
    return go


def test_example_gives_a_seed_and_a_good_find_becomes_one(world):
    vs = channel("EX", 900_000) + channel("NEW", 300_000) + channel("LOW", 150_000) + channel("OFF", 5_000_000, title="Roblox animation story why")
    st, api, yt = world(vs, hits=["NEW0", "LOW0", "OFF0"])
    assert {c: x["from"] for c, x in st["seeds"].items()} == {"EX": "example", "NEW": "search"} and st["new_today"] == ["NEW"]
    assert api.searches == 2 and api.units == 200 + 1 + 1 + 1 + 1 + 1 + 1 + 1 + 1  # examples, channels, found, list, new channel: info + list + videos, seed videos
    q = [p for a, p in yt.calls if a == "search"]
    assert [x["q"] for x in q] == list(sc.QUERIES[NOW.weekday()]) and q[0]["publishedAfter"] == "2026-11-24T05:00:00Z"
    assert len(st["seeds"]["EX"]["videos"]) == 8


def test_refused_channel_is_remembered_and_not_paid_again(world):
    bad = channel("BAD", 300_000) + [vid(f"BADx{i}", "BAD", 9, 3, "Roblox gameplay") for i in range(8)]
    st, api, _ = world(channel("EX", 900_000) + bad, hits=["BAD0"])
    assert st["refused"]["BAD"]["why"] == "off topic" and "BAD" not in st["seeds"]
    day2 = NOW + dt.timedelta(days=1)
    st, api2, yt = world(channel("EX", 900_000) + bad, hits=["BAD0"], state=st, now=day2)
    assert not any(p.get("playlistId") == "UUBAD" for _, p in yt.calls) and api2.units < api.units
    st, _, yt = world(channel("EX", 900_000) + bad, hits=["BAD0"], state=st, now=NOW + dt.timedelta(days=15))
    assert "BAD" in st["refused"]


def test_a_followed_channel_stays_without_a_new_hit_but_not_in_another_style(world):
    old = lambda title: channel("NEW", 300_000, title=title)
    st, _, _ = world(channel("EX", 900_000) + old(GOOD), hits=["NEW0"])
    late = NOW + dt.timedelta(days=40)
    st, _, _ = world(channel("EX", 900_000) + old(GOOD), state=st, now=late)
    assert "NEW" in st["seeds"] and sc.strength(st["seeds"]["NEW"], late) == 0
    st, _, _ = world(channel("EX", 5, title="Roblox") + old("Roblox gameplay"), state=st, now=late + dt.timedelta(days=1))
    st, _, _ = world(channel("EX", 5, title="Roblox") + old("Roblox gameplay"), state=st, now=late + dt.timedelta(days=2))
    assert set(st["seeds"]) == {"EX"} and st["refused"]["NEW"]["why"] == "off topic"  # the hand-picked one stays


def test_vet_reasons():
    def why(videos, **ch):
        c = {"videos": {}, "style": False, **ch}; sc.take(c, videos, NOW); return sc.vet(c, NOW)
    assert why(channel("A", 300_000)) == ""
    assert why(channel("A", 199_999)).startswith("no fitting Short")
    assert why([vid(f"A{i}", "A", 900_000, 31 + i) for i in range(8)]).startswith("no fitting Short")  # a hit, but too old
    assert why(channel("A", 300_000, title="Why this baker burns bread")) == "3D/animation not said"
    assert why(channel("A", 300_000, title="Why this baker burns bread"), style=True) == ""  # the channel text says it
    assert why(channel("A", 300_000, title="3d animation")) == "no story or explanation words"
    assert why(channel("A", 300_000, sec=12)) == "length"
    assert why(channel("A", 300_000, title="यह क्यों animation")) == "not English"
    assert why(channel("A", 300_000, n=4)) == "only 4 Shorts"
    assert why(channel("A", 300_000), name="AndroKidsTv").startswith("for children")


def test_words_seen_in_the_first_real_runs():
    """Good Shorts that the first rules threw out (tags, 'of course', Romanian defaultLanguage), and the clips they must keep out."""
    f = lambda title, **sn: sc.fits({"title": title, **sn}, 60)
    assert f("Why Road Signs Are Designed to Break", defaultLanguage="ro") == "" and f("The President Just Wanted a Burger", defaultLanguage="pt-PT") == ""
    assert f("Why He Fries His Fries Twice", tags=["satisfying", "gaming", "meme"]) == ""
    for t in ("He Stopped a Zombie Army With the Wrong Door", "Never Pour Curry Outside the Rice Hole!", "The Silent Killer in Your Car", "Why Footballs Have Dimples", "Of Course the Bridge Fell"):
        assert f(t) == "", t
    for t in ("The Dog Who Stole Colors #animation #roblox", "How to Make 3D Animated Films", "I Built Captain America's Shield", "Marble Race 3D animation", "3D Printing a Castle"):
        assert f(t).startswith("off topic"), t
    assert f("3d Animation video Life Inside the Jail", description="यह जेल") == "language" and f("Why trains hiss", defaultAudioLanguage="hi") == "language"


def test_length_edges_and_not_a_short():
    f = lambda sec: sc.fits(vid("A", "A", 1, 1, sec=sec)["snippet"], sec)
    assert [f(s) for s in (24, 25, 100, 101)] == ["length", "", "", "length"]
    assert sc.row(vid("A", "A", 1, 1, sec=181)) is None
    hidden = vid("A", "A", 1, 1); del hidden["statistics"]["viewCount"]
    assert sc.row(hidden) is None


def test_at_most_60_seeds_the_weakest_leave(world):
    names = [f"C{i:02}x" for i in range(66)]
    vs = [v for n, c in enumerate(names) for v in channel(c, 300_000 + n * 1000, n=5)]
    st, api, _ = world(vs, hits=[c + "0" for c in names[17:]], examples=[c + "0" for c in names[:17]])
    st, api, _ = world(vs, hits=[c + "0" for c in names[17:]], examples=[c + "0" for c in names[:17]], state=st, now=NOW + dt.timedelta(days=1))
    assert len(st["seeds"]) == 60 and api.units <= sc.BUDGET
    assert set(names) - set(st["seeds"]) == set(names[:6]) and st["refused"][names[0]]["why"] == "weakest of the list"


def test_never_over_budget_and_fresh_ones_first(world):
    """60 full channels: the cap holds, every fresh Short is read each day, older ones take turns."""
    names = [f"C{i:02}x" for i in range(60)]
    vs = [vid(f"{c}{i}", c, 300_000, 1 + i, sec=60) for c in names for i in range(50)]
    st, now = None, NOW
    for d in range(6):
        now = NOW + dt.timedelta(days=d)
        st, api, _ = world(vs, hits=[], examples=[c + "0" for c in names], state=st, now=now)
        assert api.units <= sc.BUDGET and api.searches == 2
        for c in names:
            fresh = [r for r in st["seeds"][c]["videos"].values() if sc.age(r, now) < 14]
            assert len(fresh) == 13 - d and all(r["read"] == now.date().isoformat() for r in fresh)
    assert sum(len(x["videos"]) for x in st["seeds"].values()) == 3000 and min(r["read"] for x in st["seeds"].values() for r in x["videos"].values()) > "2026-12-24"
    api = sc.Api("k", 99)
    with pytest.raises(RuntimeError, match="budget"): api.get("search", q="x")
    assert api.units == 0


def test_own_median_leaves_the_video_itself_out_and_flops():
    ch = {"videos": {}}
    sc.take(ch, [vid("HIT", "A", 1_000_000, 5)] + [vid(f"A{i}", "A", 10 ** i, 10 + i) for i in range(1, 6)] + [vid("YOUNG", "A", 3, 1)], NOW)
    assert sc.stats(ch, NOW, skip="HIT") == {"n": 5, "median": 1000, "flops": 0.6}  # 10, 100, 1,000 are flops; 10,000 is not
    assert sc.stats({"videos": {"a": ch["videos"]["HIT"]}}, NOW) == {"n": 1, "median": None, "flops": None}
    state = {"seeds": {"A": {**ch, "name": "A", "subs": 5, "from": "search"}}}
    top = sc.fresh_rows(state, NOW, {"HIT": [["2026-12-22T05:00:00Z", 400_000], ["2026-12-24T05:00:00Z", 1_000_000]]})[0]
    assert (top["id"], top["per_day"], top["x_median"], top["growth_per_day"]) == ("HIT", 200_000, 1000.0, 300_000)


def test_fresh_window_and_young_videos():
    ch = {"videos": {}, "name": "A", "subs": None, "from": "search"}
    sc.take(ch, [vid("OLD", "A", 9, 15), vid("NOW", "A", 500, 0.1), vid("LONG", "A", 9, 1, sec=150)], NOW)
    rows = sc.fresh_rows({"seeds": {"A": ch}}, NOW, {})
    assert [(r["id"], r["per_day"], r["x_median"]) for r in rows] == [("NOW", 500, None)]  # two hours old: not blown up to 5,000 a day


def test_history_one_reading_a_day_and_forgets():
    r = lambda v, p, read="2026-12-24": {"t": "", "v": v, "p": p, "s": 60, "no": "", "read": read}
    state = {"seeds": {"A": {"videos": {"x": r(50, "2026-12-20T00:00:00Z"), "old": r(9, "2026-12-01T00:00:00Z"), "stale": r(7, "2026-12-20T00:00:00Z", "2026-12-23")}}}}
    h = {"x": [["2026-12-23T05:00:00Z", 10], ["2026-12-24T01:00:00Z", 40]], "old": [["2026-12-13T00:00:00Z", 1]], "stale": [["2026-12-23T05:00:00Z", 7]], "gone": [["2026-12-23T05:00:00Z", 7]]}
    assert sc.remember(h, state, NOW) == {"x": [["2026-12-23T05:00:00Z", 10], ["2026-12-24T05:00:00Z", 50]], "stale": [["2026-12-23T05:00:00Z", 7]]}


def test_only_what_beats_its_own_channel_is_in_the_top():
    row = lambda i, x, subs=5: {"id": i, "x_median": x, "subs": subs, "channel_id": i}
    top, small = sc.top_lists([row("usual", 0.8), row("just", 1.9), row("two", 2.0, 10_000), row("young channel", None)])
    assert [r["id"] for r in top] == ["two", "young channel"] and [r["id"] for r in small] == ["young channel"]


def test_deleted_short_and_closed_channel_leave_the_list(world):
    vs = channel("EX", 900_000) + channel("NEW", 300_000) + channel("SHUT", 300_000)
    st, _, _ = world(vs, hits=["NEW0", "SHUT0"])
    assert set(st["seeds"]) == {"EX", "NEW", "SHUT"}
    real = Yt.get
    class Gone(Yt):  # NEW0 is private but still in the uploads list; SHUT and EX no longer exist
        def get(s, path, key=None, **p):
            j = real(s, path, key, **p)
            return {"items": [i for i in j["items"] if i.get("id") not in ("NEW0", "SHUT", "EX")]}
    yt, api = Gone(vs), sc.Api("k"); winners.get = yt.get  # the fixture's monkeypatch puts the real one back
    sc.scroll(st, api, NOW + dt.timedelta(days=1))
    assert set(st["seeds"]) == {"EX", "NEW"} and st["refused"]["SHUT"]["why"] == "channel gone" and st["seeds"]["EX"]["videos"] == {}
    assert "NEW0" not in st["seeds"]["NEW"]["videos"] and len(st["seeds"]["NEW"]["videos"]) == 7


@pytest.mark.parametrize("silent", ["channels", "playlistItems", "videos"])
def test_an_empty_answer_never_gives_old_numbers_a_new_date(world, silent):
    vs = channel("EX", 900_000)
    st, _, _ = world(vs)
    yt = Yt(vs); winners.get = lambda path, **p: {"items": []} if path == silent else yt.get(path, **p)
    with pytest.raises(RuntimeError, match="YouTube returned"): sc.scroll(st, sc.Api("k"), NOW + dt.timedelta(days=1))


def test_failed_or_empty_search_is_said_and_the_rest_goes_on(world):
    vs = channel("EX", 900_000)
    st, _, _ = world(vs)
    assert len(st["search_problems"]) == 2 and "no results" in st["search_problems"][0]
    yt = Yt(vs)
    def get(path, **p):
        if path == "search": raise RuntimeError("quota exceeded for k3y")
        return yt.get(path, **p)
    winners.get, api = get, sc.Api("k3y")
    sc.scroll(st, api, NOW)
    assert api.units == 203 and "k3y" not in str(st["search_problems"]) and st["seeds"]["EX"]["videos"]["EX0"]["read"] == "2026-12-24"
    md = sc.report(st, sc.fresh_rows(st, NOW, {}), NOW)
    assert "a search failed or was empty" in md and "quota exceeded" in md


def test_one_broken_connection_is_tried_again_and_counted(monkeypatch):
    n = []
    def get(path, **p):
        n.append(path)
        if len(n) == 1 or path == "search": raise requests.ConnectionError("cut")
        return {"items": []}
    monkeypatch.setattr(winners, "get", get)
    api = sc.Api("k", 150)
    assert api.get("videos", id="a") == {"items": []} and api.units == 2 and len(n) == 2
    with pytest.raises(requests.ConnectionError): api.get("search", q="x")
    assert len(n) == 3 and api.units == 102  # a search is never paid twice
    one = sc.Api("k", 1); n.clear()
    with pytest.raises(requests.ConnectionError): one.get("videos", id="a")
    assert one.units == 1 and len(n) == 1


def test_a_premiere_is_looked_at_again_a_long_video_is_not():
    ch = {"videos": {}}
    sc.take(ch, [vid("SOON", "A", 0, 0, sec=0), vid("LONG", "A", 9, 1, sec=600)], NOW)
    assert ch == {"videos": {}, "not_short": ["LONG"]}


def test_report_warns_when_the_list_is_old(tmp_path):
    (tmp_path / "latest.json").write_text('{"date": "2026-12-24"}')
    assert sc.freshness(dt.date(2026, 12, 26), tmp_path) == [] and "STALE" in sc.freshness(dt.date(2026, 12, 27), tmp_path)[0]
    assert "never" in sc.freshness(dt.date(2026, 12, 27), tmp_path / "no")[0]
    assert "scroller.freshness(now.date())" in (ROOT / "src" / "report.py").read_text(encoding="utf-8")


def test_clean_for_markdown():
    s = sc.clean("Why [x](http://e.vil) | **bold** `c` <img src=x> @someone #shorts\n\u202eevil https://a.b/c")
    assert not re.search(r"[|\[\]<>`*@\n\u202e]|http|#", s) and s.startswith("Why x")
    assert sc.clean("#a #b") == "(no words)" and len(sc.clean("a" * 300)) == 80


def test_per_channel_cap():
    rows = [{"channel_id": c, "id": i} for i, c in enumerate("AAAAABBC")]
    assert [r["id"] for r in sc.cap(rows, 25)] == [0, 1, 2, 5, 6, 7] and len(sc.cap(rows, 2)) == 2


def run(monkeypatch, tmp_path, get):
    monkeypatch.setattr(winners, "get", get); monkeypatch.setattr(sc, "OUT", tmp_path / "scroller"); monkeypatch.setattr(sc, "MD", tmp_path / "scroller.md")
    monkeypatch.setenv("YT_API_KEY", "sekret")
    return sc.main([])


def test_whole_run_writes_the_files_and_a_failure_keeps_them(monkeypatch, tmp_path, capsys):
    recent = lambda c, top: [v for v in channel(c, top)]
    now = dt.datetime.now(dt.timezone.utc); shift = now - NOW
    vs = recent("EX", 900_000)
    for v in vs: v["snippet"]["publishedAt"] = (sc.parse(v["snippet"]["publishedAt"]) + shift).strftime("%Y-%m-%dT%H:%M:%SZ")
    monkeypatch.setattr(sc, "EXAMPLES", ["EX0", "GONE"])
    assert run(monkeypatch, tmp_path, Yt(vs).get) == 0
    out = capsys.readouterr().out
    assert "only 1 fresh Shorts" in out and "no longer there: GONE" in out  # said out loud, not hidden
    md, latest = (tmp_path / "scroller.md").read_text(encoding="utf-8"), json.loads((tmp_path / "scroller" / "latest.json").read_text(encoding="utf-8"))
    assert latest["top"][0]["id"] == "EX0" and latest["units"] <= sc.BUDGET and latest["channels"][0]["flops"] == 1.0  # its hit is 2 days old
    assert "winners, not a normal result" in md and "Flop = under 10,000 views" in md and "| 100% |" in md
    def boom(*a, **k): raise RuntimeError("quotaExceeded for key sekret")
    assert run(monkeypatch, tmp_path, boom) == 1
    out = capsys.readouterr().out
    assert "::error::" in out and "sekret" not in out and (tmp_path / "scroller.md").read_text(encoding="utf-8") == md
    monkeypatch.delenv("YT_API_KEY"); assert sc.main([]) == 1


def test_the_searches_are_paid_by_winners():
    """The project's daily total may not grow: the scroller's cap is what left winners.py (26 lists of 102 units before)."""
    lists = len(winners.SHORTS) + len(winners.LONG)
    assert (26 - lists) * 102 >= sc.BUDGET and not {"stoic quotes", "ai", "facts_de"} & {s[0] for s in winners.SHORTS}
    assert all(len(q) == sc.SEARCHES_PER_DAY for q in sc.QUERIES) and len(sc.QUERIES) == 7


def test_workflow_stands_alone():
    y = (ROOT / ".github" / "workflows" / "scroller.yml").read_text(encoding="utf-8")
    assert "python src/scroller.py" in y and "||" not in y.split("python src/scroller.py")[1].split("\n")[0]  # a failure is red
    assert "secrets.YT_API_KEY" in y and "push:" not in y and "scroller" not in (ROOT / ".github" / "workflows" / "winners.yml").read_text(encoding="utf-8")
