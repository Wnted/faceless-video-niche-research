"""Shorts bandit: 24 h judging with views_24h, dud handling, the quiz format prior and the slot arm. No network."""
import sys, json, random, datetime as dt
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


def test_format_prior_mix(monkeypatch, tmp_path, capsys):
    (tmp_path / "state").mkdir()
    monkeypatch.setattr(learn, "ROOT", tmp_path)
    (tmp_path / "state" / "weights.json").write_text(json.dumps({"format": {"flags": [2, 6.9, 0.1], "trivia": [9, 9.0, 0.1]}}))
    rng = random.Random(7)
    picks = [learn.choose({"format": learn.QUIZ_FORMATS}, rng, prior={"format": learn.FORMAT_PRIOR})["format"] for _ in range(1000)]
    share = lambda *f: sum(p in f for p in picks) / len(picks)
    # worksheet (docs/quiz-design.md section 0) is A/B-tested against the slide formats at ~39%
    assert 0.30 <= share("worksheet") <= 0.45 and share("emoji", "flags") >= 0.32 and share("trivia") <= 0.04
    assert "format prior active: worksheet 0.39 emoji 0.22 flags 0.22 listfill 0.17 (ripe n:" in capsys.readouterr().out
    # renormalised over what is available: without emoji, flags carries most of the weight
    picks = [learn.choose({"format": ["trivia", "flags"]}, rng, prior={"format": learn.FORMAT_PRIOR})["format"] for _ in range(500)]
    assert sum(p == "flags" for p in picks) / 500 > 0.6



def test_format_prior_sim_10k(monkeypatch, tmp_path, capsys):
    """10,000 seeded picks while the prior is active: trivia (weight 0) only via EXPLORE, listfill ~15%."""
    (tmp_path / "state").mkdir()
    monkeypatch.setattr(learn, "ROOT", tmp_path)
    (tmp_path / "state" / "weights.json").write_text(json.dumps({"format": {"trivia": [5, 6.2, 0.1], "listfill": [1, 6.9, 0.1]}}))
    rng = random.Random(2026)
    picks = [learn.choose({"format": learn.QUIZ_FORMATS}, rng, prior={"format": learn.FORMAT_PRIOR})["format"] for _ in range(10000)]
    share = lambda f: picks.count(f) / len(picks)
    # expected: trivia = EXPLORE/8 ~1.9%; listfill = .85*.35/2.05 + EXPLORE/8 ~16.4% (prior share alone 14.5%)
    assert share("trivia") < 0.03 and 0.12 <= share("listfill") <= 0.175
    for f in ("thisorthat", "genius", "fakeflag"): assert 0.01 <= share(f) < 0.03  # EXPLORE still reaches them
    capsys.readouterr()


def test_zero_weight_prior_does_not_block_release(monkeypatch, tmp_path, capsys):
    """trivia has weight 0: it is not a prior option, so unripe trivia neither gets prior picks nor holds the release."""
    (tmp_path / "state").mkdir()
    monkeypatch.setattr(learn, "ROOT", tmp_path)
    w = {o: [4, 5.0, 0.01] for o in learn.QUIZ_FORMATS}; w["trivia"] = [0, 0.0, 1.0]
    (tmp_path / "state" / "weights.json").write_text(json.dumps({"format": w}))
    rng = random.Random(5)
    picks = [learn.choose({"format": learn.QUIZ_FORMATS}, rng, prior={"format": learn.FORMAT_PRIOR})["format"] for _ in range(50)]
    assert "prior active" not in capsys.readouterr().out
    assert set(picks) == {"trivia"}  # released: untested-first logic takes over (trivia n=0 < 2)
    # only zero weights available -> no prior, no crash (no zero-total division / random.choices)
    assert learn._prior_pick("format", ["trivia"], learn.FORMAT_PRIOR, {}, rng) is None
    assert learn._prior_pick("format", ["trivia", "flags"], {"trivia": 0, "flags": 0}, {}, rng) is None


def test_prior_ignored_once_ripe(monkeypatch, tmp_path, capsys):
    (tmp_path / "state").mkdir()
    monkeypatch.setattr(learn, "ROOT", tmp_path)
    w = {o: [4, 5.0, 0.01] for o in learn.QUIZ_FORMATS}; w["trivia"] = [4, 9.0, 0.01]
    (tmp_path / "state" / "weights.json").write_text(json.dumps({"format": w}))
    rng = random.Random(3)
    picks = [learn.choose({"format": learn.QUIZ_FORMATS}, rng, prior={"format": learn.FORMAT_PRIOR})["format"] for _ in range(400)]
    assert sum(p == "trivia" for p in picks) / 400 > 0.8  # Thompson follows the data, not the prior
    assert "prior active" not in capsys.readouterr().out


def test_slot_bucket():
    want = {0: "00-05", 5: "00-05", 6: "06-11", 11: "06-11", 12: "12-17", 17: "12-17", 18: "18-23", 23: "18-23"}
    for h, b in want.items():
        assert learn.slot_bucket(h) == b
        assert learn.slot_bucket(dt.datetime(2026, 12, 19, h, 30, tzinfo=dt.timezone.utc)) == b
    src = (Path(__file__).resolve().parent.parent / "src" / "upload_youtube.py").read_text(encoding="utf-8")
    ns = {"dt": dt}; exec(src[src.index("def slot_bucket"):src.index("def main")], ns)  # upload copy, without google imports
    for h, b in want.items():
        assert ns["slot_bucket"](dt.datetime(2026, 12, 19, h, 0, tzinfo=dt.timezone.utc)) == b


def test_retention_copied_and_scales_reward(monkeypatch, tmp_path):
    vids = [{"id": "A", "published": ago(30), "arms": {"format": "emoji"}}, {"id": "Y", "published": ago(10), "arms": {"format": "emoji"}}]
    setup(monkeypatch, tmp_path, vids, {"A": 500, "Y": 50})
    learn.update("quiz")
    r0 = {v["id"]: v for v in load(tmp_path, "videos.json")}["A"]["reward"]
    (tmp_path / "state" / "report_history.json").write_text(json.dumps({
        "2026-12-18": {"_ret_quiz": {"A": {"avg_s": 1.0, "avg_pct": 1.0}}},
        "2026-12-19": {"_ret_quiz": {"A": {"avg_s": 12.5, "avg_pct": 83.0}, "Y": {"avg_s": 9.0, "avg_pct": 70.0}}}}))
    learn.update("quiz")
    got = {v["id"]: v for v in load(tmp_path, "videos.json")}
    assert got["A"]["avg_s"] == 12.5 and got["A"]["avg_pct"] == 83.0 and got["Y"]["avg_pct"] == 70.0
    assert got["A"]["reward"] > r0  # 83 % vs channel median 76.5 %: holds viewers better -> higher reward
    (tmp_path / "state" / "report_history.json").write_text("not json")  # fail soft: back to views only
    learn.update("quiz")
    got = load(tmp_path, "videos.json")[0]
    assert got["avg_s"] == 12.5 and got["reward"] == r0


def test_ret_factor_and_median():
    assert learn.ret_factor(None, 50) == 1.0 and learn.ret_factor(80, None) == 1.0 and learn.ret_factor("x", 50) == 1.0
    assert learn.ret_factor(50, 50) == 1.0
    assert learn.ret_factor(100, 50) > 1.0 > learn.ret_factor(20, 50)
    assert learn.ret_factor(400, 50) == learn.ret_factor(150, 50)  # loops capped at 150 %
    assert learn.ret_median({}) is None and learn.ret_median({"a": {"avg_s": 3}}) is None
    assert learn.ret_median({"a": {"avg_pct": 40}, "b": {"avg_pct": 60}, "c": {"avg_pct": 90}}) == 60
    assert learn.ret_median({"a": {"avg_pct": 40}, "b": {"avg_pct": 60}}) == 50


def test_retention_scales_shorts_reward(monkeypatch, tmp_path):
    vids = [{"id": "H", "published": ago(30), "arms": {"format": "emoji"}},    # holds viewers
            {"id": "L", "published": ago(30), "arms": {"format": "trivia"}},   # same views, viewers swipe away
            {"id": "N", "published": ago(30), "arms": {"format": "listfill"}}]  # no retention data: neutral
    setup(monkeypatch, tmp_path, vids, {"H": 1000, "L": 1000, "N": 1000})
    (tmp_path / "state" / "report_history.json").write_text(json.dumps(
        {"2026-12-20": {"_ret_quiz": {"H": {"avg_s": 30, "avg_pct": 90}, "L": {"avg_s": 10, "avg_pct": 30}}}}))
    learn.update("quiz")
    got = {v["id"]: v for v in load(tmp_path, "videos.json")}
    assert got["H"]["avg_pct"] == 90 and got["H"]["reward"] > got["N"]["reward"] > got["L"]["reward"]
    assert got["N"]["reward"] == round(learn.reward(1000), 3)
    w = load(tmp_path, "weights.json")["format"]
    assert w["emoji"][1] > w["trivia"][1]


def test_no_retention_history_is_views_only(monkeypatch, tmp_path):
    vids = [{"id": "A", "published": ago(30), "arms": {"format": "emoji"}}]
    setup(monkeypatch, tmp_path, vids, {"A": (500, 10, 2)})
    learn.update("quiz")
    assert load(tmp_path, "videos.json")[0]["reward"] == round(learn.reward(500, 10, 2), 3)
