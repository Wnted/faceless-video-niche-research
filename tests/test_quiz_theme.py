"""The themed quiz long-form (src/quiz_theme.py): question 1 at 0:00, one rising curve, five different rounds, honest texts."""
import collections, json, random, re, sys
from pathlib import Path
import numpy as np
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import claims_lint, titles
import questions as Q
QT = pytest.importorskip("quiz_theme")
L = pytest.importorskip("longform_quiz")
BANK = json.loads((QT.ROOT / "data" / "original_trivia.json").read_text(encoding="utf-8"))
THEMES = list(dict.fromkeys(q["theme"] for q in BANK))
BIBLE = [t for t in QT.ORDER if t.startswith("The Bible")]
RANK = {"easy": 0, "medium": 1, "hard": 2}
voice = lambda t, v: np.full(int(QT.SR * (0.35 + len(t.split()) / 2.9)), 0.4, np.float32)  # about Kokoro at speed 1.1


@pytest.fixture(autouse=True)
def no_state(monkeypatch, tmp_path):
    monkeypatch.setattr(Q, "STATE", tmp_path / "used.json"); monkeypatch.delenv("TEST", raising=False)


def _episode(theme="Animals", seed=1, **kw):
    rounds = QT.pick_rounds(theme, random.Random(seed), used=set(), **kw)
    return rounds, QT.timeline(rounds, theme, "50 questions, 60 points. Can you score 48?", "v", voice, soon="Space Quiz")


def test_curve_uses_the_bank_as_it_is_and_only_rises():
    assert QT.curve(5, 10) == QT.CURVE and [sum(c) for c in zip(*QT.CURVE)] == [18, 20, 12]
    hard = [m + 2 * h for _, m, h in QT.CURVE]
    assert hard == sorted(set(hard)) and QT.CURVE[-1][0] == 0
    assert [sum(r) for r in QT.curve(2, 3)] == [3, 3] and QT.modes(2) == ["pick", "double"] and QT.modes(5) == QT.ROUND_MODES


@pytest.mark.parametrize("theme", THEMES)
def test_every_theme_makes_a_full_episode(theme):
    for seed in range(8):
        rounds, (segs, clips, chapters, total) = _episode(theme, seed)
        qs = [q for r in rounds for q in r["qs"]]
        assert len(qs) == 50 == len({q["id"] for q in qs}) and {q["theme"] for q in qs} == {theme}
        assert all([RANK[q["difficulty"]] for q in r["qs"]] == sorted(RANK[q["difficulty"]] for q in r["qs"]) for r in rounds)
        assert [tuple(sum(q["difficulty"] == d for q in r["qs"]) for d in QT.CDS) for r in rounds] == QT.curve(5, 10, theme)
        if "curve" not in QT.info(theme): assert not any(q["difficulty"] == "easy" for q in rounds[-1]["qs"])
        assert segs[0][:3] == (0.0, segs[0][1], "q") and segs[0][3] == 1  # question 1 from the first moment
        assert min(at for at, a in clips) < 0.2
        assert chapters[0] == (0.0, "Round 1: Warm-Up") and len(chapters) == 6
        assert all(b[0] - a[0] >= 10 for a, b in zip(chapters, chapters[1:])) and total - chapters[-1][0] >= 10
        assert all(abs(a[0] + a[1] - b[0]) < 1e-6 for a, b in zip(segs, segs[1:]))
        end = max(at + len(a) / QT.SR for at, a in clips)
        assert 540 <= total <= 840 and 0.3 < total - end <= 1.0  # 9-14 min, and the voice ends within the last second


def test_rounds_are_played_differently():
    rounds, _ = _episode(seed=4); by = {r["mode"]: r["qs"] for r in rounds}
    assert list(by) == QT.ROUND_MODES
    assert all(len(q["show"]) == 4 for m in ("pick", "late", "double") for q in by[m]) and all(len(q["show"]) == 2 for q in by["two"])
    for r in rounds:
        for q in r["qs"]:
            if r["mode"] == "judge": assert (q["claim"] == q["answer"]) == (q["right"] == 0) and q["claim"] in q["options"]
            else: assert q["show"][q["right"]] == q["answer"] and q["show"].count(q["answer"]) == 1 and set(q["show"]) <= set(q["options"])
            assert q["cd"] == (3 if r["mode"] == "two" else max(4, QT.CDS[q["difficulty"]]) if r["mode"] == "late" else QT.CDS[q["difficulty"]])
    assert sum(q["right"] == 0 for q in by["judge"]) == 5
    assert QT.points(rounds) == 60 and QT.score_bands(60)[-1] == ("56-60", "Trivia legend")
    assert len({c[:2] for c in QT.Scene(rounds, "Animals", 2, 1).cols}) == 5  # five backgrounds


def test_which_of_these_keeps_its_options():
    for theme in THEMES:
        for seed in range(20):
            for r in QT.pick_rounds(theme, random.Random(seed), used=set()):
                if r["mode"] in ("judge", "late"): assert not any(QT.OTHERS.search(q["q"]) or q["id"] in ("history-39", "inventions-18") for q in r["qs"])


def test_why_line_is_in_the_timing_and_short_when_spoken():
    rounds, _ = _episode(seed=2); said = []
    segs = QT.timeline(rounds, "Animals", "Hook.", "v", lambda t, v: said.append(t) or voice(t, v))[0]
    qs = [q for r in rounds for q in r["qs"]]; reveal = {s[3]: s[1] for s in segs if s[2] == "reveal"}
    spoken = [q for q in qs if q.get("why_short")]
    assert len(spoken) == 20 and all(q in spoken for q in qs if q["difficulty"] == "hard")
    for i, q in enumerate(qs, 1):
        if q in spoken: assert q["why_short"] in said and len(voice(q["why_short"], 0)) / QT.SR <= QT.WHY_MAX
        else: assert q["why"] not in said and 2.4 <= reveal[i] <= 6
    plain = QT.timeline(rounds, "Animals", "Hook.", "v", voice)[3]
    assert QT.timeline(rounds, "Animals", "Hook.", "v", voice, no_easy=True)[3] < plain
    assert QT.why_of(qs[0], no_easy=True) == (None, None)
    assert not any(t.startswith("The answer is") for t in said)


def test_short_why_lines_belong_to_the_checked_ones():
    short = json.loads((Q.DATA / "quiz_why_short.json").read_text(encoding="utf-8")); by = {q["id"]: q for q in BANK}
    assert set(short) <= set(by) and {q["id"] for q in BANK if q["difficulty"] == 3} <= set(short)
    assert collections.Counter(by[k]["theme"] for k in short) == {t: max(20, sum(q["difficulty"] == 3 and q["theme"] == t for q in BANK)) for t in THEMES}
    loaded = {q["id"]: q for q in Q.load_original()}
    for k, v in short.items():
        assert loaded[k]["why_short"] == v["short"], f"{k}: the why line changed, rewrite its short line"
        assert len(v["short"].split()) <= 10 and v["short"].endswith(".")
        for num in re.findall(r"\d[\d,]*", v["short"]): assert num in by[k]["why"] + by[k]["q"] + by[k]["answer"], k


def test_a_changed_why_line_drops_its_short_one(monkeypatch, tmp_path):
    bank = [dict(q) for q in BANK if q["id"] in ("space-39", "space-40")]; bank[0]["why"] = "Something else entirely, checked again."
    (tmp_path / "original_trivia.json").write_text(json.dumps(bank), encoding="utf-8")
    (tmp_path / "quiz_why_short.json").write_text((Q.DATA / "quiz_why_short.json").read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(Q, "DATA", tmp_path)
    assert ["why_short" in q for q in Q.load_original()] == [False, True]


def test_picture_is_never_a_hint(monkeypatch):
    base = next(q for q in Q.load_original() if q["id"] == "geography-11")
    assert QT.picture(base) is not None  # Mount Fuji beside "in which country?"
    assert QT.picture(dict(base, image_key="flag:jp")) is None  # the answer is Japan
    assert QT.picture(dict(base, image_key="emoji:\U0001F5FE")) is None and QT.picture(dict(base, image_key="nasa:x")) is None
    assert QT.picture({k: v for k, v in base.items() if k != "image_key"}) is None


def test_too_long_drops_the_easy_whys_first_then_questions_but_never_under_45(capsys):
    rounds, _ = _episode(); slow = lambda t, v: np.zeros(int(QT.SR * (1 + len(t.split()) / 1.9)))
    got, no_easy, _ = QT.fit(rounds, "Animals", lambda rs: "Hook.", "v", slow)
    n = sum(len(r["qs"]) for r in got)
    assert no_easy and 45 <= n <= 50 and sum(len(r["qs"]) for r in rounds) == 50
    log = capsys.readouterr().out.splitlines()
    assert "no why" not in log[0] and log[1].startswith("plan: 50") and "no why" in log[1]


def test_the_track_is_brought_to_minus_16(tmp_path):
    import shutil, subprocess
    if not shutil.which("ffmpeg"): pytest.skip("no ffmpeg")
    t = np.arange(QT.SR * 8) / QT.SR; QT.write_wav(tmp_path / "a.wav", np.sin(2 * np.pi * 440 * t).astype(np.float32) * 0.05)
    flt = QT.loudness(tmp_path / "a.wav"); assert flt.startswith("volume=")
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(tmp_path / "a.wav"), "-af", flt + ",ebur128=framelog=quiet", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    assert abs(float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1]) + 16) < 1
    assert QT.loudness(tmp_path / "missing.wav") == "anull"


def test_first_frame_shows_question_1_and_its_answers():
    rounds, (segs, _, _, total) = _episode()
    sc = QT.Scene(rounds, "Animals", 0, 1); first = next(QT.frames(sc, segs, total))
    assert first == QT.Scene(rounds, "Animals", 0, 1).question(1, "q", 9.0).tobytes()  # already in place: nothing slides in


@pytest.mark.parametrize("theme", THEMES)
def test_no_text_leaves_its_box(theme, monkeypatch):
    """Every question of the bank in every game: the text fits its tile, card or panel (they never overlap each other)."""
    real, bad = QT.fit_lines, []
    def spy(text, weight, size, max_w, max_h, rows, low=30):
        f, lines = real(text, weight, size, max_w, max_h, rows, low)
        d = QT.ImageDraw.Draw(QT.Image.new("RGB", (8, 8)))
        if len(lines) > rows or max(d.textlength(l, font=f) for l in lines) > max_w or len(lines) * f.size > max_h: bad.append(text)
        return f, lines
    monkeypatch.setattr(QT, "fit_lines", spy); rng = random.Random(1)
    pool = Q.theme_pool(set())[theme]
    for m in QT.ROUND_MODES:
        rounds = [{"mode": m, "name": QT.MODES[m][0], "qs": [QT.prepare(q, m, rng, k % 2 == 0) for k, q in enumerate(pool)]}]
        sc = QT.Scene(rounds, theme, 0, 1, "World Geography Quiz")
        for i in range(1, 51):
            q = sc.flat[i - 1][1]; sc.tile(i, 0, "on")
            if m == "pick": sc.card(i); sc.why(i, QT.why_of(q)[0]); sc.why(i, q["why"])
            if m == "judge": sc.claim(i, False); sc.claim(i, True)
    sc.round_card(0, 9); sc.outro(); sc.keep_score(1)
    assert not bad
    assert QT.CARD_Y > 158 and QT.CARD_Y + QT.CARD_H < QT.OPT_Y and QT.OPT_Y + QT.OPT_H < QT.LOW_Y and QT.LOW_Y + 176 < QT.H
    for m in QT.ROUND_MODES: assert all(QT.OPT_Y <= y and y + h <= QT.OPT_Y + QT.OPT_H for _, y, _, h in sc.slots(m, 4))


def test_sliding_tiles_never_touch_the_clock(monkeypatch):
    rounds, _ = _episode(); sc = QT.Scene(rounds, "Animals", 0, 1); low = []; real = QT.A.compose
    monkeypatch.setattr(QT.A, "compose", lambda bg, sp: low.append(max(s.cy + s.dy + s.img.height / 2 - 16 for s in sp)) or real(bg, sp))
    for i in (2, 12, 22, 32, 42): sc.question(i, "q", 0.0)
    assert len(low) == 5 and max(low) <= QT.LOW_Y + 46 + 22 - 62  # the top of the clock's circle


def test_titles_name_the_theme_and_claim_nothing(monkeypatch):
    for tpl in (titles.QUIZ, titles.QUIZ_MIX):
        monkeypatch.setattr(titles.learn, "choose", lambda o, rng, channel=None: {"lt_title": rng.choice(o["lt_title"])})
        for seed in range(200):
            theme = QT.info(THEMES[seed % len(THEMES)])
            _, t = titles.pick(tpl, random.Random(seed), "quiz_long", n=50, g=48 if tpl is titles.QUIZ else 40, p=60, theme=theme["adj"], about=theme["about"], **({"span": theme["span"]} if "span" in theme else {}))
            assert "general knowledge" not in t.lower() and "#" not in t and "{" not in t and len(t) <= 70 and not claims_lint.claims(t)
            if tpl is titles.QUIZ: assert theme["adj"].lower() in t.lower() or theme["about"].lower() in t.lower()
    assert not claims_lint.lint_items(claims_lint.code_items(QT.__file__))


def test_theme_names_read_well_in_titles_and_in_the_hook():
    for name, i in QT.INFO.items():
        for seed in range(12):
            _, t = titles.pick(titles.QUIZ, random.Random(seed), "quiz_long", n=50, g=48, p=60, theme=i["adj"], about=i["about"].title().replace("The ", "the "))
            assert len(t) <= 70 and " And " not in t and " Tv" not in t, t
        assert "tv" not in i.get("low", i["adj"].lower()).split(), name
    assert QT.INFO["The Bible"]["low"] == "Bible" and len({i["slug"] for i in QT.INFO.values()}) == len(QT.INFO) == 15


def test_themes_are_used_up_one_by_one_then_the_old_quiz_takes_over():
    seen = []
    while ready := QT.next_themes():
        seen.append(ready[0]); Q.mark_used([q for r in QT.pick_rounds(ready[0], random.Random(1)) for q in r["qs"]])
    assert seen == [t for t in QT.ORDER if t in THEMES]


def test_the_bible_comes_back_with_new_questions_and_true_names():
    assert BIBLE == ["The Bible", "The Bible: Easy Mix", "The Bible: Characters", "The Bible: Hard"] and set(BIBLE) <= set(THEMES)
    at = [QT.ORDER.index(t) for t in BIBLE]; assert QT.ORDER[:2] == ["The Bible", "Animals"]  # 26 Dec 2026 and what it announces
    assert at == sorted(at) and all(b - a >= 2 for a, b in zip(at, at[1:]))  # never twice in a row
    qs = [q for q in BANK if q["theme"] in BIBLE]; assert len({re.sub(r"\W+", " ", q["q"].lower()) for q in qs}) == len(qs) == 200
    share = {t: collections.Counter(q["difficulty"] for q in qs if q["theme"] == t) for t in BIBLE}
    assert share["The Bible: Easy Mix"] == {1: 34, 2: 16} and share["The Bible: Hard"] == {2: 25, 3: 25}
    texts = {t: [tpl.format(theme=QT.info(t)["adj"], n=50, g=48, p=60, about=QT.info(t)["about"].title().replace("The ", "the "),
                            span=QT.info(t).get("span", titles.EASY_HARD)) for tpl in titles.QUIZ.values()] for t in BIBLE}
    assert texts["The Bible: Easy Mix"][0] == "Easy Bible Quiz: 50 Questions and Answers"
    assert texts["The Bible: Characters"][0] == "Bible Character Quiz: 50 Questions and Answers, Easy to Hard"
    assert texts["The Bible: Hard"][0] == "Hard Bible Quiz: 50 Questions and Answers"
    assert len({x for v in texts.values() for x in v}) == 12
    for t in BIBLE[1:]:
        rounds, (_, _, chapters, _) = _episode(t); d = QT.description(rounds, t, chapters, lambda s: f"{int(s) // 60}:{int(s) % 60:02d}")
        assert "World English Bible and the King James Version" in d and "github" not in d.lower() and "#biblequiz" in d and not claims_lint.claims(d)
        assert ("from easy to hard" in d) == (t == "The Bible: Characters")


def test_the_hook_calls_no_mixed_episode_easy_or_hard():
    """Easy Mix holds 16 medium questions and Hard 25: "50 hard Bible questions" would be untrue."""
    for t in ("The Bible: Easy Mix", "The Bible: Hard"): assert QT.info(t)["low"] == "Bible"


def test_a_coming_up_question_on_two_lines_is_not_cut_off(monkeypatch):
    q = "Which two people walked with Jesus on the road to a village before the feast of Pentecost?"
    rounds, _ = _episode("The Bible"); sc = QT.Scene(rounds, "The Bible", 0, 1); monkeypatch.setattr(sc, "teaser", lambda r: q)
    sc.round_card(1, 9.0); a = np.asarray(sc._keep(("round", 1), None)[2].img)[:, :, 3]
    rows = np.flatnonzero(a.max(1)); assert rows[-1] - rows[0] > 140 and rows[-1] < a.shape[0] - 4  # both lines are there, with room below


def test_new_bible_sets_only_speak_checked_names():
    """The right-or-wrong round also reads one wrong option aloud: common_wrong, or any of them when the question has none."""
    import voice_check
    for q in (q for q in BANK if q["theme"] in BIBLE[1:]):
        for o in [q["common_wrong"]] if q.get("common_wrong") else q["options"]: assert not voice_check.unknown(o), (q["id"], o)


@pytest.mark.parametrize("theme,title", [("The Bible: Easy Mix", "Easy Bible Quiz: 50 Questions and Answers"), ("The Bible: Hard", "Hard Bible Quiz: 50 Questions and Answers")])
def test_main_names_an_episode_with_its_own_curve_truly(monkeypatch, tmp_path, theme, title):
    monkeypatch.setattr(QT, "build", lambda rounds, *a, **k: (700, [(0, "Round 1: Warm-Up")]))
    monkeypatch.setattr(titles.learn, "choose", lambda o, rng, channel=None: {k: v[0] for k, v in o.items()})
    meta, = _main(monkeypatch, tmp_path, "--theme", theme)
    assert meta["title"] == title and "easy to hard" not in json.dumps(meta).lower() and meta["arms"]["quiz_theme"] == QT.info(theme)["slug"]


def test_a_missing_or_broken_bank_is_no_crash(monkeypatch, tmp_path):
    monkeypatch.setattr(Q, "DATA", tmp_path); assert QT.next_themes() == []
    (tmp_path / "original_trivia.json").write_text("[{", encoding="utf-8"); assert QT.next_themes() == []


def test_a_bank_with_three_themes_uses_those(monkeypatch, tmp_path):
    keep = [q for q in BANK if q["theme"] in ("World Geography", "The Human Body", "Animals")]
    (tmp_path / "original_trivia.json").write_text(json.dumps(keep + [dict(keep[0], theme="Food", id="food-01", q="New?")]), encoding="utf-8")
    monkeypatch.setattr(Q, "DATA", tmp_path)
    assert QT.next_themes() == ["Animals", "World Geography", "The Human Body"]  # Food has one question: not yet


def _main(monkeypatch, tmp_path, *args, length="std"):
    import learn, make_video
    monkeypatch.setattr(make_video, "tts_factory", lambda sp: voice); monkeypatch.setattr(learn, "sp", lambda *a: tmp_path / "made.json")
    monkeypatch.setattr(sys, "argv", ["x", "--out", str(tmp_path), "--seed", "5", "--len", length, "--special", "none", *args])
    L.main()
    return [json.loads(p.read_text(encoding="utf-8")) for p in tmp_path.glob("longquiz-*.json")]


@pytest.mark.parametrize("style", ["quiz_grid", "words_portrait"])  # words_portrait = a live run without the grid pictures
def test_main_makes_the_themed_episode(monkeypatch, tmp_path, style):
    from PIL import Image
    built = []
    monkeypatch.setattr(QT, "build", lambda rounds, *a, **k: built.append(rounds) or (700, [(0, "Round 1: Warm-Up")]))
    monkeypatch.delenv("TEST", raising=False); monkeypatch.delenv("DRY", raising=False)
    if style != "quiz_grid": monkeypatch.setattr(L.thumbs, "SUBJECTS", tmp_path / "none")
    monkeypatch.setattr(L.thumbs, "video_frame", lambda *a, **k: pytest.fail("grabbed a video frame"))
    monkeypatch.setattr(Q, "pick", lambda *a: pytest.fail("asked OpenTDB"))
    monkeypatch.setattr(L.learn if hasattr(L, "learn") else titles.learn, "choose", lambda o, rng, channel=None: {k: v[0] for k, v in o.items()})
    meta, = _main(monkeypatch, tmp_path)
    assert meta["title"] == "Bible Quiz: 50 Questions and Answers, Easy to Hard" and "#" not in meta["alt_title"]
    assert meta["tiktok_caption"].startswith("Bible quiz: can you score 48 of 60 points?")  # 48 = where "Genius" starts
    assert QT.score_bands(60)[3] == ("48-55", "Genius") and all(h.format(n=50, p=60, g=48, adj="animal") for h in QT.HOOKS)
    assert "Open Trivia" not in meta["description"] and "General Knowledge" not in json.dumps(meta) and "0:00 Round 1" in meta["description"]
    assert meta["arms"]["quiz_theme"] == "bible" and meta["arms"]["thumb_style"] == style
    assert Image.open(tmp_path / meta["thumbnail"]).size == (1280, 720)
    assert len(Q.used_original()) == 50 and Q.load_used() == set() and QT.next_themes()[0] == "Animals" and len(built) == 1


def test_own_long_mixed_rounds_use_the_own_bank_and_keep_themes():
    rounds = L.own_mixed_rounds(random.Random("long:1"), 8, 12, used=set())
    qs = [q for _, r in rounds for q in r]
    assert len(rounds) == 8 and all(len(r) == 12 for _, r in rounds) and len({q["id"] for q in qs}) == 96
    assert all(sum(q["difficulty"] == d for q in r) == n for _, r in rounds for d, n in (("easy", 5), ("medium", 5), ("hard", 2)))
    assert all([q["difficulty"] for q in r] == sorted((q["difficulty"] for q in r), key=RANK.get) for _, r in rounds)
    assert len({q["theme"] for q in qs}) <= 3  # only as many themes as the 96 questions need are touched


def test_main_long_arm_uses_own_questions(monkeypatch, tmp_path):
    built = []
    monkeypatch.setattr(QT, "build", lambda *a, **k: pytest.fail("built the themed quiz"))
    monkeypatch.setattr(L, "build", lambda rounds, *a, **k: built.append(rounds) or (1200, [(0, "Round 1: Warm-Up")]))
    monkeypatch.setattr(Q, "pick", lambda *a: pytest.fail("asked OpenTDB"))
    monkeypatch.setattr(titles.learn, "choose", lambda o, rng, channel=None: {k: v[0] for k, v in o.items()})
    meta, = _main(monkeypatch, tmp_path, length="long")
    assert meta["arms"]["lq_len"] == "long" and meta["title"].startswith("Mixed Trivia Quiz")
    assert "Open Trivia" not in meta["description"] and "own quiz bank" in meta["description"]
    assert len(meta["rounds"]) == 8 and len(meta["question_ids"]) == 96
    assert len(Q.used_original()) == 96 and Q.load_used() == set()
    assert len(built[0]) == 8 and all(len(r) == 12 for _, r in built[0])


def test_long_arm_falls_back_to_a_theme_when_the_bank_is_short(monkeypatch, tmp_path):
    def short(*a, **k): raise RuntimeError("own bank short")
    monkeypatch.setattr(L, "own_mixed_rounds", short)
    monkeypatch.setattr(QT, "build", lambda rounds, theme, *a, **k: (700, [(0, "Round 1: Warm-Up")]))
    monkeypatch.setattr(Q, "pick", lambda *a: pytest.fail("asked OpenTDB"))
    monkeypatch.setattr(titles.learn, "choose", lambda o, rng, channel=None: {k: v[0] for k, v in o.items()})
    meta, = _main(monkeypatch, tmp_path, length="long")
    assert meta["arms"]["lq_len"] == "std" and meta["arms"]["quiz_theme"] == "bible"


def test_asking_for_a_theme_wins_over_the_picture_turn(monkeypatch, tmp_path):
    (tmp_path / "made.json").write_text('[{"ep": 1}, {"ep": 2}, {"ep": 3}]'); built = []  # episode 4 = the picture arm's turn
    monkeypatch.setattr(L, "make_worksheet", lambda *a, **k: pytest.fail("made a worksheet"))
    monkeypatch.setattr(QT, "build", lambda rounds, theme, *a, **k: built.append(theme) or (700, [(0, "Round 1: Warm-Up")]))
    _main(monkeypatch, tmp_path, "--len", "auto", "--theme", "Space"); assert built == ["Space"]


def test_a_failed_themed_render_uses_no_questions_and_falls_back(monkeypatch, tmp_path):
    def boom(*a, **k): raise RuntimeError("ffmpeg failed")
    monkeypatch.setattr(QT, "build", boom); monkeypatch.setattr(L, "build", lambda *a, **k: (600, [(0, "Round 1: Science")]))
    monkeypatch.setattr(Q, "pick", lambda *a: [{"q": "Q?", "answer": "a", "options": list("abcd"), "difficulty": "easy"} for _ in range(10)])
    meta, = _main(monkeypatch, tmp_path)
    assert meta["title"].startswith("Mixed Trivia Quiz") and "Open Trivia Database" in meta["description"] and Q.used_original() == set()
    with pytest.raises(RuntimeError): _main(monkeypatch, tmp_path, "--theme", "Space")


def test_unchecked_questions_give_a_worksheet_instead(monkeypatch, tmp_path):
    monkeypatch.setattr(Q, "pick", lambda *a: [{"q": "Q?", "answer": "a", "options": list("abcd"), "difficulty": "medium", "unchecked": True}] * 10)
    called = []; monkeypatch.setattr(L, "make_worksheet", lambda *a, **k: called.append(1))
    monkeypatch.setattr(L, "build", lambda *a, **k: pytest.fail("built the mixed episode"))
    assert _main(monkeypatch, tmp_path, "--theme", "none") == [] and called == [1]


@pytest.mark.parametrize("theme", QT.ORDER)
def test_every_theme_has_both_thumbnail_pictures(theme):
    from PIL import Image
    for style in ("frame", "words_portrait"): assert Image.open(L.theme_still(theme, style)).size == (1280, 720)
