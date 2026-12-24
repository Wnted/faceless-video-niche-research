"""src/pub_quiz.py: the five-round pub quiz (longform_quiz.py --special pub)."""
import argparse, datetime as dt, json, random, re, sys
from pathlib import Path
import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import longform_quiz as LQ
import pub_quiz as P
import questions as Q
import quiz_formats as QF
import quiz_theme as QT

calls = []
KEYS = [r["key"] for r in P.ROUNDS]
need_emoji = pytest.mark.skipif(QF.emoji_font() is None, reason="no colour emoji font")


def tts(text, voice):
    calls.append(text); return np.zeros(int(P.SR * (0.25 + 0.36 * len(text.split()))), np.float32)  # about as fast as the real voice


@pytest.fixture(autouse=True)
def fresh_state(monkeypatch, tmp_path):
    monkeypatch.setattr(Q, "STATE", tmp_path / "used_questions.json"); monkeypatch.setattr(Q, "DATA", ROOT / "data")


def episode(nr=1, **kw): return P.pick(random.Random(f"pub:{nr}"), **kw)


# ---- the banks
def test_statements_follow_their_checked_question():
    bank = {q["id"]: q for q in Q.load_original()}; st = P.bank()["statements"]
    assert len({s["id"] for s in st}) == len(st) and len({s["say"] for s in st}) == len(st)
    for s in st:
        q = bank[s["id"]]; assert q["theme"] in P.DONORS and q["difficulty"] != "hard" and q["why"]
        assert "\u2014" not in s["say"] and s["say"][-1] in '."' and len(s["say"]) <= 90, s
        stem = lambda t: {w[:4] for w in re.findall(r"[a-z0-9]{3,}", t.lower()) if w not in ("the", "that", "was", "for", "and", "from", "with", "its", "his")}
        said = stem(s["say"]); right = stem(q["answer"]) & said; wrong = [o for o in q["options"] if o != q["answer"] and stem(o) and stem(o) <= said]
        if not s["true"]: assert wrong, f"{s['id']}: a false claim uses one of the wrong answers"
        elif not {"screen-26", "music-38", "everyday-20", "inventions-28", "history-20", "screen-32"} & {s["id"]}: assert right, s  # those six say the answer in other words
    for i in P.bank()["skip"]: assert i in bank


def test_odd_one_out_rows_have_one_answer():
    p = P.bank()
    for r in p["odd_pictures"]:
        assert len(r["emoji"]) == 4 == len(set(r["emoji"])) and r["level"] in P.LEVELS and r["why"].endswith(".") and r["source"]
        assert r["level"] == "easy" or r["hint"], "a harder row says what to think of, so that a second answer does not fit as well"
    names = p["picture_names"]; shown = lambda e: names[e.replace("\ufe0f", "")]
    for r in p["odd_pictures"]:  # the picture that gets the green mark (the last one) is the one the answer names
        assert shown(r["emoji"][3]) == r["odd"] and len({shown(e) for e in r["emoji"]}) == 4, r
    assert {e.replace("\ufe0f", "") for r in p["odd_pictures"] for e in r["emoji"]} == set(names)
    master = P.flags()
    for r in p["odd_flags"]:
        assert [P.region(c) for c in r["flags"]] == [r["place"]] * 3 and P.region(r["odd"]) != r["place"], r
        assert len({*r["flags"], r["odd"]}) == 4
        cont = lambda c: re.sub("the Caribbean|Central America", "America", P.region(c))
        for c in r["flags"] + [r["odd"]]:
            for t in master[c]["lookalikes"]: assert cont(t) == cont(c), f"{c} looks like {t} from another continent"
    assert len({f for r in p["odd_flags"] for f in r["flags"]}) == 108  # no flag belongs to two rows


@need_emoji
def test_every_picture_has_a_colour_glyph():
    for r in P.bank()["odd_pictures"]: assert all(QF.emoji_ok(e.replace("\ufe0f", "")) for e in r["emoji"]), r
    assert all(QF.emoji_ok(r["emoji"]) for r in P.pools(set(), set())["emoji"])


def test_no_two_questions_on_one_subject_in_an_episode():
    bank = {q["id"] for q in Q.load_original()}
    for pair in P.bank()["apart"]: assert len(set(pair)) == 2 and set(pair) <= bank
    for nr in range(1, 9): assert P.same_subject(episode(nr)) == 0


def test_six_episodes_without_a_repeat():
    left, n = P.capacity(set(), set()); assert n == min(left.values()) == 6 and set(left) == set(KEYS)
    used, seen_flags = set(), []
    for nr in range(1, n + 1):
        rounds = episode(nr); keys = [r["key"] for rd in rounds for r in rd["rows"]]
        assert len(keys) == len(set(keys)) == sum(r["ep"] for r in P.ROUNDS) and not used & set(keys)
        used |= set(keys); P.state_path().write_text(json.dumps(sorted(P.load_used() | set(keys))))
        Q.mark_used([r for rd in rounds for r in rd["rows"] if rd["key"] in ("quick", "truth", "final")])
        assert P.capacity()[1] == n - nr
    with pytest.raises(RuntimeError): episode(n + 1)


def test_bank_questions_are_shared_with_the_themed_quiz():
    before = QT.next_themes(); rounds = episode()
    Q.mark_used([r for rd in rounds for r in rd["rows"] if rd["key"] in ("quick", "truth", "final")])
    assert set(before) - set(QT.next_themes()) == set(P.DONORS)            # themes this episode took questions from are over as a whole
    assert min(map(QT.ORDER.index, P.DONORS)) > QT.ORDER.index("Sports")   # the ones that would be published last


# ---- one episode
def test_rounds_get_harder_and_mix_their_material():
    for nr in range(1, 8):
        rounds = {r["key"]: r["rows"] for r in episode(nr)}
        for k, rows in rounds.items():
            lv = [P.LEVELS.index(r["difficulty"]) for r in rows]; assert lv == sorted(lv), k
        assert {r["difficulty"] for r in rounds["final"]} == {"hard"} and "hard" not in {r["difficulty"] for r in rounds["quick"]}
        assert sum(r["true"] for r in rounds["truth"]) == 6 and [r["kind"] for r in rounds["odd"]].count("flag") == 6
        assert len({r["theme"] for r in rounds["quick"]}) >= 4 and len({r["cat"] for r in rounds["emoji"]}) >= 4
        answers = {r["answer"] for r in rounds["emoji"]}
        for r in rounds["emoji"]: assert r["show"][r["right"]] == r["answer"] and answers & set(r["options"]) == {r["answer"]}
        for r in rounds["quick"] + rounds["final"]: assert r["show"][r["right"]] == r["answer"] and len(set(r["show"])) == 4
        fl = [f for r in rounds["odd"] if r["kind"] == "flag" for f in r["items"]]; assert len(fl) == len(set(fl))
        for r in rounds["odd"]:
            if r["kind"] == "flag": assert P.flags()[r["items"][r["right"]]]["name"] == r["answer"]
            else: row = next(x for x in P.bank()["odd_pictures"] if set(x["emoji"]) == set(r["items"])); assert r["items"][r["right"]] == row["emoji"][3]
        for r in rounds["final"]: assert not P.OPEN_BAD.search(r["q"])


def test_timeline_starts_with_question_one_and_the_third_game_comes_before_viewers_left():
    calls.clear(); rounds = episode(); segs, clips, chapters, total = P.timeline(rounds, "x", tts)
    assert segs[0][0] == 0 and segs[0][2:4] == ("ask", 1) and min(c[0] for c in clips) <= 0.1 and calls[0] == rounds[0]["rows"][0]["q"]
    for a, b in zip(segs, segs[1:]): assert abs(a[0] + a[1] - b[0]) < 1e-6
    assert abs(segs[-1][0] + segs[-1][1] - total) < 1e-6
    for at, a in clips: assert at + len(a) / P.SR <= total + 1e-6
    assert P.third_game(segs, rounds) < P.LEAVE_AT and P.MIN_SEC <= total <= P.MAX_SEC
    first = P.Scene(rounds, 1).first[2]; assert P.third_game(segs, rounds) / (first - 1) < P.OLD_PACE  # score moment and bridges included
    assert [c[1] for c in chapters] == [f"Round {k + 1}: {r['name']}" for k, r in enumerate(P.ROUNDS)] + ["Final score"]
    ts = [c[0] for c in chapters]; assert ts[0] == 0 and all(b - a >= 10 for a, b in zip(ts, ts[1:] + [total]))
    kinds = [s[2] for s in segs]; assert kinds.count("score") == kinds.count("bridge") == 4 and kinds[-1] == "outro"
    for k, s in enumerate(segs):
        if s[2] == "score": assert segs[k - 1][2] == "end" and segs[k + 1][2] == "bridge" and s[1] >= 8 and segs[k + 1][1] <= 14


def test_points_and_the_open_question_window():
    rounds = episode(); segs = P.timeline(rounds, "x", tts)[0]
    assert P.total_points(rounds) == sum(r["ep"] * r["pts"] for r in P.ROUNDS) and P.ROUNDS[-1]["pts"] == 3
    opens = [s for s in segs if s[2] == "open"]; assert len(opens) == P.ROUNDS[-1]["ep"] and all(s[1] == P.OPEN for s in opens)
    for p in (1, 2, 3, 10, 11, 12, 21):  # the bands of a score moment cover every score once
        got = []
        for band, _ in P.bands(p): a, _, b = band.partition("-"); got += range(int(a), int(b or a) + 1)
        assert got == list(range(p + 1)), p


def test_spoken_reveals():
    row = dict(answer="A penguin", true=False, why="w", tell="It was a penguin."); assert P.say_line("truth", row) == "False. It was a penguin."
    assert P.say_line("truth", dict(answer="Emus", true=True, why="They ran.")) == "True. They ran."
    assert P.say_line("truth", dict(answer="Emus", true=True, why="They ran.", why_short="Birds won.")) == "True. Birds won."
    for r in P.pools(set(), set())["truth"]:  # a whole sentence with the bank's answer in it
        if r["true"]: assert not r["tell"]; continue
        words = lambda t: {w[:4] for w in re.findall(r"[a-z0-9]{2,}", t.lower())}
        assert re.match(r"(It|He|They)\b.*\.$", r["tell"]) and words(r["tell"]) & (words(r["answer"]) - {"the", "his"}) or r["key"] == "screen-20", r["key"]


def test_every_spoken_word_was_checked_for_the_voice():
    import voice_check as V
    p = P.pools(set(), set())
    for key in ("truth", "odd", "final", "quick"):
        for r in p[key]: assert not V.unknown(P.ask_line(key, r) + " " + P.say_line(key, r)), r["key"]


@need_emoji
def test_every_screen_draws_and_every_round_has_its_own_look():
    rounds = episode(); sc = P.Scene(rounds, 1); segs, _, _, total = P.timeline(rounds, "x", tts); looks = set()
    for s in segs:
        if s[2] in ("ask", "score", "bridge", "outro"): assert P.still_at(sc, segs, s[0] + 0.4 * s[1]).size == (1920, 1080)
    for k in range(5): looks.add(sc.bg[k].resize((1, 1)).getpixel((0, 0)))
    assert len(looks) == 5
    first = P.still_at(sc, segs, 0); assert np.asarray(first)[200:850, 60:900].mean() > 150  # question 1 stands in the first frame
    f = next(s for s in segs if s[2] == "open"); a, b = (np.asarray(P.still_at(sc, segs, t)) for t in (f[0] + 1, f[0] + f[1] + 1))
    assert np.abs(a[700:900, 60:480].astype(int) - b[700:900, 60:480]).mean() > 5  # the choices come only with the second clock


@need_emoji
def test_all_wordings_fit_and_the_end_screen_side_stays_empty():
    p = P.pools(set(), set()); rng = random.Random(1); rounds = [dict(r, rows=[P.prepare(dict(x), r["key"], rng) for x in p[r["key"]][::3]]) for r in P.ROUNDS]
    sc = P.Scene(rounds, 1)
    for i, (k, r) in enumerate(sc.flat, 1):
        if i % 4 == 0: assert sc.question(i, "end", 9.0).size == (1920, 1080)
    assert np.asarray(sc.outro())[100:1000, 960:].reshape(-1, 3).std(0).max() == 0


@need_emoji
def test_texts_and_thumbnail(tmp_path):
    rounds = episode(); ch = P.timeline(rounds, "x", tts)[2]; n = sum(len(r["rows"]) for r in rounds); t = P.description(rounds, ch, LQ.ts)
    for s in ("0:00 Round 1: Quick Start", f"{n} questions", "public domain", "en.wikipedia.org"): assert s in t
    for s in P.TITLES + [P.THUMB_LINE, t] + [r["say"] + r["rule"] for r in P.ROUNDS] + P.SCORE_SAY: assert "\u2014" not in s
    for s in P.TITLES: assert len(s.format(n=n, p=99)) <= 70 and "5" in s
    assert len(P.THUMB_LINE.split()) <= 3 and len(P.ROUNDS) == 5
    P.thumbnail(tmp_path / "t.jpg"); assert Image.open(tmp_path / "t.jpg").size == (1280, 720)


# ---- only by hand
def test_off_unless_asked_for():
    assert "pub" in LQ.ONE_OFFS and "pub" not in LQ.SEASON_SPECS
    d = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)
    for k in range(400): assert LQ.season_due(d + dt.timedelta(days=k), []) != "pub"
    wf = (ROOT / ".github/workflows/longform-quiz.yml").read_text(encoding="utf-8")
    assert re.search(r"special: \{.*pub \(five-round.*default: 'auto'", wf)
    by_push = [l for l in wf.splitlines() if "--special pub" in l]  # only the smoke render of a push, and a push never uploads or saves state
    assert len(by_push) == 1 and 'if [ "$GITHUB_EVENT_NAME" = "push" ]' in by_push[0] and "--per-round 1" in by_push[0]
    assert "TEST: ${{ github.event_name == 'push'" in wf and wf.count("if: env.TEST != 'true' && env.DRY != 'true'") == 2
    assert not [f.name for f in (ROOT / "src").glob("*.py") if f.name not in ("pub_quiz.py", "longform_quiz.py") and "pub_quiz" in f.read_text(encoding="utf-8")]


def fake_build(rounds, voice, out, tts_, seed):
    segs, _, ch, total = P.timeline(rounds, voice, tts_); Path(out).write_bytes(b"x"); return total, ch, segs


@need_emoji
def test_make_writes_the_episode_and_its_state(monkeypatch, tmp_path):
    import make_video
    monkeypatch.setattr(make_video, "tts_factory", lambda speed: tts); monkeypatch.setattr(P, "build", fake_build)
    now = dt.datetime(2027, 1, 5, 14, 0, tzinfo=dt.timezone.utc); made = [{"ep": 1, "arms": {"lq_len": "std"}}]; a = argparse.Namespace(per_round=None, rounds=None)
    m = P.make(a, 1, random.Random(1), 2, made, tmp_path / "made.json", tmp_path, now)
    assert (tmp_path / m["file"]).exists() and (tmp_path / m["thumbnail"]).exists() and (tmp_path / m["file"].replace(".mp4", ".json")).exists()
    assert m["arms"]["lq_len"] == "pub" and "special" not in m["arms"] and set(m["question_ids"]) == P.load_used() and json.loads((tmp_path / "made.json").read_text())[-1]["ep"] == 2
    n = P.make(a, 1, random.Random(1), 3, made, tmp_path / "made.json", tmp_path, now + dt.timedelta(minutes=1))
    assert not set(n["question_ids"]) & set(m["question_ids"]) and n["title"] != m["title"] and P.capacity()[1] == 4
    monkeypatch.setattr(P, "capacity", lambda *x: ({}, 0))
    with pytest.raises(SystemExit, match="write more"): P.make(a, 1, random.Random(1), 4, made, tmp_path / "made.json", tmp_path, now)
