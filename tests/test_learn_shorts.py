"""Shorts bandit: 24 h judging with views_24h, dud handling, the quiz format prior and the slot arm. No network."""
import sys, collections, json, math, random, datetime as dt
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import learn, hits


class Resp:
    def __init__(s, d): s.d = d
    def json(s): return s.d


def setup(monkeypatch, tmp_path, vids, stats):
    """vids -> state/videos.json under tmp_path; stats = {id: views or (views, likes, comments)}, mutable between runs."""
    (tmp_path / "state").mkdir(exist_ok=True)
    monkeypatch.setattr(learn, "ROOT", tmp_path); monkeypatch.setattr(hits, "HITS", tmp_path / "state" / "hits.json")
    monkeypatch.setenv("YT_API_KEY", "x")
    (tmp_path / "state" / "videos.json").write_text(json.dumps(vids))
    def get(url, params, timeout):
        items = []
        for i in params["id"].split(","):
            v = stats[i] if isinstance(stats[i], tuple) else (stats[i], 0, 0)
            items.append({"id": i, "statistics": {"viewCount": str(v[0]), "likeCount": str(v[1]), "commentCount": str(v[2])}})
        return Resp({"items": items})
    monkeypatch.setattr(learn.requests, "get", get)


def ago(h):
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=h)).isoformat()


def load(tmp_path, name):
    return json.loads((tmp_path / "state" / name).read_text())


def test_min_age():
    assert learn.min_age_h("quiz") == 24 and learn.min_age_h("facts") == 24
    assert learn.min_age_h("quiz_long") == 48 and learn.min_age_h("facts_long") == 48


def test_views_24h_captured_once(monkeypatch, tmp_path):
    vids = [{"id": "A", "published": ago(30), "arms": {"format": "emoji"}},
            {"id": "Y", "published": ago(10), "arms": {"format": "emoji"}},       # too young: not judged yet
            {"id": "O", "published": ago(200), "arms": {"format": "trivia"}}]     # old: no backfill guess
    stats = {"A": (500, 10, 2), "Y": 50, "O": 300}
    setup(monkeypatch, tmp_path, vids, stats)
    learn.update("quiz")
    got = {v["id"]: v for v in load(tmp_path, "videos.json")}
    assert got["A"]["views_24h"] == 500 and got["A"]["eng_24h"] == [10, 2] and got["A"]["views"] == 500
    assert "views_24h" not in got["O"] and got["O"]["views"] == 300
    assert "views" not in got["Y"]
    r24 = got["A"]["reward"]
    # a later run (video now older, more views) keeps the 24 h numbers and reward, but updates raw views
    got["A"]["published"] = ago(60)
    (tmp_path / "state" / "videos.json").write_text(json.dumps(list(got.values())))
    stats["A"] = (5000, 50, 5)
    learn.update("quiz")
    got = {v["id"]: v for v in load(tmp_path, "videos.json")}
    assert got["A"]["views_24h"] == 500 and got["A"]["views"] == 5000 and got["A"]["reward"] == r24
    w = load(tmp_path, "weights.json")["format"]
    assert w["emoji"][0] == 1 and w["trivia"][0] == 1


def test_dud_excluded_until_three_share(monkeypatch, tmp_path, capsys):
    vids = [{"id": f"G{i}", "published": ago(30), "arms": {"format": "listfill", "hook": f"h{i}"}} for i in range(2)]
    vids += [{"id": "D0", "published": ago(30), "arms": {"format": "listfill", "hook": "hd"}}]
    stats = {"G0": 900, "G1": 1200, "D0": 0}
    setup(monkeypatch, tmp_path, vids, stats)
    learn.update("quiz")
    got = {v["id"]: v for v in load(tmp_path, "videos.json")}
    assert got["D0"]["dud"] is True and "dud" not in got["G0"]
    w = load(tmp_path, "weights.json")
    assert w["format"]["listfill"][0] == 2 and "hd" not in w["hook"]  # one dud does not drag listfill down
    assert "[quiz] duds: 1 (D0)" in capsys.readouterr().out
    # 3 duds sharing listfill: they count with their real reward for listfill (but not for their unshared hooks)
    vids += [{"id": f"D{i}", "published": ago(30), "arms": {"format": "listfill", "hook": f"hd{i}"}} for i in (1, 2)]
    stats.update({"D1": 3, "D2": 19})
    (tmp_path / "state" / "videos.json").write_text(json.dumps(vids))
    learn.update("quiz")
    w = load(tmp_path, "weights.json")
    assert w["format"]["listfill"][0] == 5 and not any(h.startswith("hd") for h in w["hook"])


def _weights(monkeypatch, tmp_path, w):
    (tmp_path / "state").mkdir()
    monkeypatch.setattr(learn, "ROOT", tmp_path)
    (tmp_path / "state" / "weights.json").write_text(json.dumps(w))


def _picks(n, rng, opts=None):
    return [learn.choose({"format": opts or learn.QUIZ_FORMATS}, rng, prior={"format": learn.FORMAT_PRIOR})["format"] for _ in range(n)]


def test_format_prior_mix(monkeypatch, tmp_path, capsys):
    _weights(monkeypatch, tmp_path, {"format": {"flags": [2, 6.9, 0.1], "trivia": [9, 9.0, 0.1]}})
    picks = _picks(1000, random.Random(7))
    share = lambda *f: sum(p in f for p in picks) / len(picks)
    # 2026-12-23: emoji first, flags last (engaged share 45-55% against 21-42%)
    assert share("emoji") > share("listfill") > share("flags") and share("worksheet") > share("listfill")
    assert "format prior active: emoji 0.33 worksheet 0.31 listfill 0.23 flags 0.13 (ripe n:" in capsys.readouterr().out


def test_10k_draws_never_pick_retired_formats_or_no_voice(monkeypatch, tmp_path, capsys):
    """10,000 draws in each phase (prior active, untested-first, ripe Thompson with trivia looking best): never trivia,
    genius or thisorthat, and the voice is never "none"."""
    best = {"trivia": [9, 9.9, 0.01], "genius": [9, 9.8, 0.01], "thisorthat": [9, 9.7, 0.01]}
    ripe = {o: [6, 5.0, 0.2] for o in learn.QUIZ_FORMATS}
    voice = {"none": [30, 9.9, 0.01], "af_bella": [30, 5.0, 0.1], "af_heart": [30, 5.0, 0.1]}
    for k, w in enumerate(({**best}, {**best, "listfill": [1, 6.9, 0.1]}, {**best, **ripe})):
        d = tmp_path / str(k); d.mkdir()
        _weights(monkeypatch, d, {"format": w, "voice": voice})
        rng = random.Random(2026 + k)
        picks = _picks(10000, rng); voices = {learn.quiz_arms(rng)["voice"] for _ in range(2000)}
        capsys.readouterr()
        assert not set(picks) & {"trivia", "genius", "thisorthat"} and set(picks) <= set(learn.QUIZ_FORMATS)
        assert voices == {"af_bella", "af_heart"}
        if k == 1:  # 85% prior + 15% uniform over the 6 formats
            for f in learn.QUIZ_FORMATS:
                assert abs(picks.count(f) / len(picks) - learn.FORMAT_PRIOR.get(f, 0) / sum(learn.FORMAT_PRIOR.values()) * 0.85 - 0.15 / len(learn.QUIZ_FORMATS)) < 0.02, f


def test_zero_weight_prior(monkeypatch, tmp_path):
    rng = random.Random(5)
    # only zero weights available -> no prior, no crash (no zero-total division / random.choices)
    assert learn._prior_pick("format", ["clues"], learn.FORMAT_PRIOR, {}, rng) is None
    assert learn._prior_pick("format", ["trivia", "flags"], {"trivia": 0, "flags": 0}, {}, rng) is None


def test_prior_ignored_once_ripe(monkeypatch, tmp_path, capsys):
    w = {o: [4, 5.0, 0.01] for o in learn.QUIZ_FORMATS}; w["fakeflag"] = [4, 9.0, 0.01]
    _weights(monkeypatch, tmp_path, {"format": w})
    picks = _picks(400, random.Random(3))
    assert sum(p == "fakeflag" for p in picks) / 400 > 0.8  # Thompson follows the data, not the prior
    assert "prior active" not in capsys.readouterr().out


def test_cosmetic_arms_are_frozen(monkeypatch, tmp_path):
    """Frozen arms return today's default whatever the weights say; format, voice and hook keep learning."""
    _weights(monkeypatch, tmp_path, {"music": {"none": [50, 9.9, 0.01]}, "title_bar": {"badge": [50, 9.9, 0.01]}})
    rng = random.Random(1)
    for _ in range(200):
        p = learn.choose({"music": ["none", "bed"], "title_bar": ["badge", "hook_card"], "cap_size": ["small", "big"],
                          "end_cta": ["on", "off"], "theme": ["a", "b"]}, rng)
        assert (p["music"], p["title_bar"], p["cap_size"], p["end_cta"], p["theme"]) == ("bed", "hook_card", "big", "off", "a")
    assert not {"format", "voice", "hook"} & set(learn.FROZEN)
    assert len({learn.choose({"hook": ["a", "b", "c"]}, rng)["hook"] for _ in range(100)}) == 3


def test_content_tests_run_one_after_another(monkeypatch):
    """Bible theme gets ~30% until 8 were made, then unscramble, then clues, then none; an "only" test runs next to them."""
    made, rng = [], random.Random(4); monkeypatch.delitem(learn.TESTS, "find_it", raising=False)
    shares = lambda: {t: k / 10000 for t, k in collections.Counter(learn.pick_test(made, rng) for _ in range(10000)).items() if t}
    for t in ("bible_theme", "unscramble", "clues"):
        got = shares(); assert set(got) == {t} and abs(got[t] - 0.30) < 0.02
        made += [{"arms": {"test": t}}] * 7; assert set(shares()) == {t}
        made += [{"arms": {"test": t}}, {"title": "no arms"}]
    assert shares() == {}
    monkeypatch.setitem(learn.TESTS, "find_it", dict(share=0.15, n=8, format="findit", packs=None, only=True))
    made = []; got = shares()
    assert set(got) == {"bible_theme", "find_it"} and abs(got["bible_theme"] - 0.30) < 0.02 and abs(got["find_it"] - 0.15) < 0.02


def _engaged(tmp_path, rows, channel="quiz"):
    (tmp_path / "state" / "report_history.json").write_text(json.dumps({"2026-12-23": {"_eng_" + channel: rows}}))


def test_engaged_share_scales_the_reward(monkeypatch, tmp_path):
    vids = [{"id": i, "published": ago(30), "arms": {"format": f}} for i, f in (("H", "emoji"), ("L", "flags"), ("N", "listfill"), ("D", "clues"))]
    setup(monkeypatch, tmp_path, vids, {"H": 1000, "L": 1000, "N": 1000, "D": 3})
    learn.update("quiz")  # no engaged data in the channel: views only, as before
    assert {v["reward"] for v in load(tmp_path, "videos.json")[:3]} == {round(learn.reward(1000), 3)}
    _engaged(tmp_path, {"H": {"engaged": 550, "views": 1000, "share": 0.55}, "L": {"engaged": 210, "views": 1000, "share": 0.21}})
    learn.update("quiz")
    got = {v["id"]: v for v in load(tmp_path, "videos.json")}
    assert got["H"]["reward"] == round(math.log1p(550), 3) > got["L"]["reward"] == round(math.log1p(210), 3)
    assert got["H"]["engaged"] == 550 and got["L"]["eng_share"] == 0.21
    assert "reward" not in got["N"] and got["D"]["dud"]  # not measured yet: waits; a dud does not wait
    assert "reward" in got["D"]


def test_engaged_order_on_the_real_state(monkeypatch, tmp_path):
    """Copy of the real files: emoji 4OeKxOHX0Kw (587 engaged) now clearly above flags i0cu8xBcM98 (234), same views."""
    fx = Path(__file__).resolve().parent / "fixtures" / "engaged_1223.json"
    d = json.loads(fx.read_text())
    setup(monkeypatch, tmp_path, d["videos"], {v["id"]: (v["views"], 0, 0) for v in d["videos"]})
    (tmp_path / "state" / "report_history.json").write_text(json.dumps({"2026-12-23": {"_ret_quiz": d["ret"], "_eng_quiz": d["eng"]}}))
    learn.update("quiz")
    r = {v["id"]: v["reward"] for v in load(tmp_path, "videos.json")}
    assert r["4OeKxOHX0Kw"] > r["i0cu8xBcM98"] + 0.5
    w = load(tmp_path, "weights.json")["format"]
    assert w["emoji"][1] > w["flags"][1]


def test_slot_bucket():
    want = {0: "00-05", 5: "00-05", 6: "06-11", 11: "06-11", 12: "12-17", 17: "12-17", 18: "18-23", 23: "18-23"}
    for h, b in want.items():
        assert learn.slot_bucket(h) == b
        assert learn.slot_bucket(dt.datetime(2026, 12, 19, h, 30, tzinfo=dt.timezone.utc)) == b
    src = (Path(__file__).resolve().parent.parent / "src" / "upload_youtube.py").read_text(encoding="utf-8")
    ns = {"dt": dt}; exec(src[src.index("def slot_bucket"):src.index("def main")], ns)  # upload copy, without google imports
    for h, b in want.items():
        assert ns["slot_bucket"](dt.datetime(2026, 12, 19, h, 0, tzinfo=dt.timezone.utc)) == b


def _peers(pcts, secs=60):
    """Retention rows of videos `secs` long, enough for a similar-length median."""
    return {f"p{secs}_{i}": {"avg_pct": p, "avg_s": secs * p / 100} for i, p in enumerate(pcts)}


def test_retention_copied_and_scales_reward(monkeypatch, tmp_path):
    vids = [{"id": "A", "published": ago(30), "arms": {"format": "emoji"}}, {"id": "Y", "published": ago(10), "arms": {"format": "emoji"}}]
    setup(monkeypatch, tmp_path, vids, {"A": 500, "Y": 50})
    learn.update("quiz")
    r0 = {v["id"]: v for v in load(tmp_path, "videos.json")}["A"]["reward"]
    hist = tmp_path / "state" / "report_history.json"
    hist.write_text(json.dumps({"2026-12-18": {"_ret_quiz": {"A": {"avg_s": 1.0, "avg_pct": 1.0}}},
        "2026-12-19": {"_ret_quiz": {"A": {"avg_s": 49.8, "avg_pct": 83.0}, "Y": {"avg_s": 9.0, "avg_pct": 70.0}, **_peers([50, 60, 70])}}}))
    learn.update("quiz")
    got = {v["id"]: v for v in load(tmp_path, "videos.json")}
    assert got["A"]["avg_s"] == 49.8 and got["A"]["avg_pct"] == 83.0 and got["Y"]["avg_pct"] == 70.0
    assert got["A"]["reward"] > r0  # 83 % vs 60 % median of similar-length videos -> higher reward
    hist.write_text("not json")  # fail soft: back to views only
    learn.update("quiz")
    got = load(tmp_path, "videos.json")[0]
    assert got["avg_s"] == 49.8 and got["reward"] == r0


def test_retention_only_compared_with_similar_length():
    """A 60 s video is judged against 60 s videos, not against 15 s ones that always hold a higher share."""
    ret = {**_peers([110, 120, 130], 15), **_peers([40, 50, 60], 60), "V": {"avg_pct": 55, "avg_s": 33}}
    assert abs(learn.length_s(ret["V"]) - 60) < 1e-6 and learn.ret_median(ret, "V") == 50
    assert learn.ret_factor(55, learn.ret_median(ret, "V")) > 1 > learn.ret_factor(55, learn.ret_median(ret))
    assert learn.ret_median({**_peers([40, 50], 60), "V": ret["V"]}, "V") is None  # under 3 peers: neutral


def test_ret_factor_and_median():
    assert learn.ret_factor(None, 50) == 1.0 and learn.ret_factor(80, None) == 1.0 and learn.ret_factor("x", 50) == 1.0
    assert learn.ret_factor(50, 50) == 1.0
    assert learn.ret_factor(100, 50) > 1.0 > learn.ret_factor(20, 50)
    assert learn.ret_factor(400, 50) == learn.ret_factor(150, 50)  # loops capped at 150 %
    assert learn.ret_median({}) is None and learn.ret_median({"a": {"avg_s": 3}}) is None
    assert learn.ret_median({"a": {"avg_pct": 40}, "b": {"avg_pct": 60}, "c": {"avg_pct": 90}}) == 60
    assert learn.ret_median({"a": {"avg_pct": 40}, "b": {"avg_pct": 60}}) == 50


def test_retention_scales_shorts_reward(monkeypatch, tmp_path, capsys):
    vids = [{"id": "H", "published": ago(30), "arms": {"format": "emoji"}},    # holds viewers
            {"id": "L", "published": ago(30), "arms": {"format": "flags"}},    # same views, viewers swipe away
            {"id": "N", "published": ago(30), "arms": {"format": "listfill"}}]  # no retention yet: left out until it arrives
    setup(monkeypatch, tmp_path, vids, {"H": 1000, "L": 1000, "N": 1000})
    hist = tmp_path / "state" / "report_history.json"
    row = {"H": {"avg_s": 54, "avg_pct": 90}, "L": {"avg_s": 18, "avg_pct": 30}, **_peers([50, 60, 70])}
    hist.write_text(json.dumps({"2026-12-20": {"_ret_quiz": row}}))
    learn.update("quiz")
    got = {v["id"]: v for v in load(tmp_path, "videos.json")}
    assert got["H"]["avg_pct"] == 90 and got["H"]["reward"] > round(learn.reward(1000), 3) > got["L"]["reward"]
    assert "reward" not in got["N"] and "waiting for retention / engaged views, not scored yet: 1" in capsys.readouterr().out
    w = load(tmp_path, "weights.json")["format"]
    assert w["emoji"][1] > w["flags"][1] and "listfill" not in w
    row["N"] = {"avg_s": 36, "avg_pct": 60}; hist.write_text(json.dumps({"2026-12-21": {"_ret_quiz": row}}))
    learn.update("quiz")
    assert load(tmp_path, "weights.json")["format"]["listfill"][0] == 1  # retention arrived: now it counts


def test_no_retention_history_is_views_only(monkeypatch, tmp_path):
    vids = [{"id": "A", "published": ago(30), "arms": {"format": "emoji"}}]
    setup(monkeypatch, tmp_path, vids, {"A": (500, 10, 2)})
    learn.update("quiz")
    assert load(tmp_path, "videos.json")[0]["reward"] == round(learn.reward(500, 10, 2), 3)
