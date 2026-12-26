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
    for s in P.TITLES: assert len(s.format(n=n, p=99)) <= 73 and "5" in s
    assert len(P.THUMB_LINE.split()) <= 3 and len(P.ROUNDS) == 5 and "\u2694" in P.thumb_puzzle(P.planned(1))
    P.thumbnail(tmp_path / "t.jpg", P.thumb_puzzle(rounds)); assert Image.open(tmp_path / "t.jpg").size == (1280, 720)


# ---- when it runs
def at(*a, h=18): return dt.datetime(*a, h, tzinfo=dt.timezone.utc)


def test_every_second_wednesday_and_only_once_per_slot():
    days = [d for k in range(90) if P.due(d := at(2026, 12, 24) + dt.timedelta(days=k), [])]
    assert [f"{d:%m-%d}" for d in days] == ["12-30", "01-13", "01-27", "02-10", "02-24", "03-10"] and all(d.weekday() == 2 for d in days)
    assert P.due(at(2026, 12, 31, h=9), []) and not P.due(at(2026, 12, 31, h=15), []) and not P.due(at(2026, 12, 30, h=9), [])  # a late cron, the next day, too early
    made = [dict(arms={"lq_len": "pub"}, created=at(2026, 12, 30, h=19).isoformat())]
    assert not P.due(at(2026, 12, 30, h=22), made) and P.due(at(2027, 1, 13), made)


def turn(now, made=(), **kw):
    a = dict(special="auto", theme="auto", length="auto", rounds=None, per_round=None, min_sec=None, max_sec=None); return LQ.pub_turn(argparse.Namespace(**{**a, **kw}), now, list(made))


def test_anything_asked_for_wins_and_a_closing_season_goes_first(monkeypatch):
    monkeypatch.delenv("TEST", raising=False); now = at(2026, 12, 30); done = [dict(special="christmas-2026"), dict(special="newyear-2027")]
    assert turn(now, done) and not turn(now, done, special="none") and not turn(now, done, theme="Space") and not turn(now, done, length="std") and not turn(now, done, per_round=3)
    assert not turn(now)  # New Year not made yet: it closes in two days
    assert turn(at(2027, 1, 13), done)  # Valentine's Day has a month left
    monkeypatch.setenv("TEST", "true"); assert not turn(now, done)
    monkeypatch.delenv("TEST"); monkeypatch.setattr(P, "due", lambda *a: 1 / 0); assert not turn(now, done)
    assert LQ.season_left("superbowl", at(2027, 2, 10)) == 4 and LQ.season_left("easter", at(2027, 3, 28)) == 0 and LQ.season_left("newyear", now) == 2


def test_the_calendar_to_the_end_of_february():
    sys.path.insert(0, str(ROOT / "tools")); import quiz_calendar as C
    state = ROOT / "tests" / "fixtures" / "quiz_state_1224"  # the state of 24 December: the live one moves on with every video
    slots = C.simulate(dt.date(2026, 12, 26), dt.date(2027, 2, 28), late=9.6, state=state); kinds = {f"{s['date']:%m-%d}": s["kind"] for s in slots}
    assert len(slots) == 19 and all(s["videos"] == 1 for s in slots) and kinds["12-26"] == "theme bible"
    assert [d for d, k in kinds.items() if k == "pub"] == ["12-30", "01-13", "01-27", "02-10", "02-24"]
    assert {"superbowl-2027", "valentines-2027", "stpatricks-2027"} <= set(kinds.values()) and not [r for r in C.repeats(C.past(state) + slots) if r[2] >= slots[0]["date"]]
    slots = C.simulate(dt.date(2026, 12, 26), dt.date(2027, 1, 13), fail=("2026-12-30",), state=state); kinds = [s["kind"] for s in slots]
    assert kinds[1] == "theme animals" and slots[1]["videos"] == 1 and "::warning::pub quiz failed" in slots[1]["log"] and kinds[-1] == "pub"


def test_the_rule_to_go_on_or_stop():
    d = dt.date(2027, 1, 1); vids, hist = [], {}
    def add(kind, k, views, minutes):
        i = f"{kind}{k}"; vids.append(dict(id=i, title=i, published=f"{d}T15:00:00+00:00", arms={"lq_len": "pub"} if kind == "pub" else {"lq_len": "std", "quiz_theme": "space"}))
        for age, x in ((20, 9999), (29, views), (33, 9999)):  # only the first report from day 28 on counts
            s = hist.setdefault((d + dt.timedelta(days=age)).isoformat(), {"quiz_long": {}, "_watch_quiz_long": {}}); s["quiz_long"][i] = x; s["_watch_quiz_long"][i] = minutes if age == 29 else 0
    add("pub", 1, 10, 20); add("std", 1, 100, 200); add("std", 2, 100, 200); assert P.verdict(vids, hist)[0] == "wait"
    add("pub", 2, 80, 20); assert P.verdict(vids, hist)[0] == "stop"      # middle 45 of 100 views and 20 of 200 minutes
    add("pub", 3, 80, 20); assert P.verdict(vids, hist)[0] == "go"        # 80 of 100 views: not clearly worse
    add("pub", 4, 81, 20); assert P.verdict(vids, hist)[0] == "stop"      # from four on, lower on both is enough
    vids.append(dict(id="x", published="2027-01-01T00:00:00+00:00", arms={"lq_len": "worksheet"})); assert len(P.results(vids, hist)["themed"]) == 2


def test_stop_and_empty_banks_give_the_slot_back(monkeypatch):
    monkeypatch.setattr(P, "verdict", lambda *a: ("stop", "x")); assert not P.due(at(2026, 12, 30), [])
    monkeypatch.setattr(P, "verdict", lambda *a: 1 / 0); assert P.due(at(2026, 12, 30), [])
    monkeypatch.setattr(P, "capacity", lambda *a: ({}, 0)); assert not P.due(at(2026, 12, 30), [])


def test_a_broken_or_silent_file_is_a_fault(tmp_path):
    import subprocess
    def film(name, sec, sound): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=s=64x64:d={sec}", "-f", "lavfi", "-i", sound, "-t", str(sec), str(tmp_path / name)], check=True); return tmp_path / name
    P.check_file(film("ok.mp4", 3, "sine=f=300"), 3)
    for f, sec in ((film("short.mp4", 1, "sine=f=300"), 9), (film("mute.mp4", 3, "anullsrc"), 3), (tmp_path / "none.mp4", 3)):
        with pytest.raises(RuntimeError): P.check_file(f, sec)
    import time
    def work(t):  # no sleep: another test file switches time.sleep off. A function, as in longform_quiz.main: Python 3.11+ does not guard the
        while time.monotonic() < t + 4: pass  # jump of a bare loop inside "with", so now and then the error went past pytest.raises
    with pytest.raises(TimeoutError), P.time_limit(1): work(time.monotonic())


def test_the_first_episode_is_the_checked_one():
    plan = P.bank()["planned"][0]; rounds = P.planned(1); assert [[r["key"] for r in rd["rows"]] for rd in rounds] == list(plan.values())
    assert P.same_subject(rounds) == 0 and [len(r["rows"]) for r in rounds] == [r["ep"] for r in P.ROUNDS] and P.planned(len(P.bank()["planned"]) + 1) is None
    for rd in rounds:
        lv = [P.LEVELS.index(r["difficulty"]) for r in rd["rows"]]; assert lv == sorted(lv)
        if rd["key"] != "truth": at_ = [r["right"] for r in rd["rows"]]; assert all(a != b for a, b in zip(at_, at_[1:])) and max(map(at_.count, range(4))) <= 4
    odd = [r["kind"] for r in rounds[2]["rows"]]; assert odd.count("flag") == 6
    gone = {plan["quick"][0], plan["emoji"][3], plan["odd"][1], plan["truth"][5]}; swapped = P.planned(1, used=gone); keys = [[r["key"] for r in rd["rows"]] for rd in swapped]
    assert not gone & {k for v in keys for k in v} and P.same_subject(swapped) == 0  # a used row never comes back, all the others stay
    for new, old in zip(keys, plan.values()): assert len(set(new)) == len(old) and [k for k, o in zip(new, old) if o not in gone] == [o for o in old if o not in gone]
    assert P.planned(1, used={q["key"] for q in P.pools(set())["final"]}) is None  # nothing left that could stand in


def test_worksheets_do_not_bring_back_a_puzzle_of_the_pub_quiz():
    import worksheet_long as WL
    day = dt.date(2027, 1, 2); pack = next(p for p in WL.WS.load_packs() if p.get("cat") == "food"); gone = [WL.seen_key(pack, q) for q in pack["questions"][:15]]
    WL.mark_seen(gone, day); assert not set(gone) & {q["key"] for p in WL.fresh_packs(10, day) for q in p["questions"]}
    assert not set(gone) & {r["key"] for r in P.pools(P.load_used() | WL.seen(day), set())["emoji"]} and set(gone) <= {r["key"] for r in P.pools(set(), set())["emoji"]}
    assert WL.seen(day + dt.timedelta(days=59)) == set(gone) and not WL.seen(day + dt.timedelta(days=61))


def test_never_a_season_and_only_started_from_known_places():
    assert "pub" in LQ.ONE_OFFS and "pub" not in LQ.SEASON_SPECS
    d = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)
    for k in range(400): assert LQ.season_due(d + dt.timedelta(days=k), []) != "pub"
    wf = (ROOT / ".github/workflows/longform-quiz.yml").read_text(encoding="utf-8")
    assert re.search(r"special: \{.*pub \(five-round.*default: 'auto'", wf)
    by_push = [l for l in wf.splitlines() if "--special pub" in l]  # only the smoke render of a push, and a push never uploads or saves state
    assert len(by_push) == 1 and 'if [ "$GITHUB_EVENT_NAME" = "push" ]' in by_push[0] and "--per-round 1" in by_push[0]
    assert "TEST: ${{ github.event_name == 'push'" in wf and wf.count("if: env.TEST != 'true' && env.DRY != 'true'") == 2
    assert not [f.name for f in (ROOT / "src").glob("*.py") if f.name not in ("pub_quiz.py", "longform_quiz.py", "worksheet_long.py", "stock.py") and "pub_quiz" in f.read_text(encoding="utf-8")]
    count = (ROOT / "src/stock.py").read_text(encoding="utf-8")  # it only counts what is left
    assert not re.search(r"\b(P|pub_quiz)\.(make|build|save_state)\b", count)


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
    files = [Q.STATE.with_name(f) for f in (P.USED, "seen_long_quiz.json", "used_questions_original.json")] + [tmp_path / "made.json"]; old = [f.read_bytes() for f in files]
    with monkeypatch.context() as mp:  # a fault between two state files: all of them as before
        mp.setattr(P.json, "dumps", (lambda real: lambda x, **k: 1 / 0 if isinstance(x, list) and len(x) == 4 else real(x, **k))(json.dumps))
        with pytest.raises(ZeroDivisionError): P.make(a, 1, random.Random(1), 4, made, tmp_path / "made.json", tmp_path, now + dt.timedelta(minutes=2))
    assert [f.read_bytes() for f in files] == old and len(made) == 3
    assert not set(n["question_ids"]) & set(m["question_ids"]) and n["title"] != m["title"] and P.capacity()[1] == 4
    monkeypatch.setattr(P, "capacity", lambda *x: ({}, 0))
    with pytest.raises(SystemExit, match="write more"): P.make(a, 1, random.Random(1), 4, made, tmp_path / "made.json", tmp_path, now)


# ---- the same question in other words (24 December: every simulated calendar had one within 60 days, and the check compared exact words only)
TWINS = [("Chambers in the human heart?", "4", "How many chambers does the human heart have?", "4"), ("Vitamin you make in sunlight?", "Vitamin D", "Which vitamin does your skin make in sunlight?", "Vitamin D"),
         ("Planets in our solar system?", "8", "How many planets are in our solar system?", "8"), ("Largest artery in the body?", "Aorta", "What is the biggest artery in the body, which carries blood out of the heart?", "Aorta"),
         ("Points for a touchdown?", "6", "How many points is a touchdown worth in American football?", "6"), ("Main ingredient in guacamole?", "Avocado", "Guacamole, a favorite game day dip, is made mostly from which fruit?", "Avocado"),
         ("Who was the teddy bear named after?", "A US president", "Which US president is the teddy bear named after?", "Theodore Roosevelt"),
         ("First man to walk on the Moon?", "Neil Armstrong", "First man on the Moon?", "Armstrong")]


def test_a_reworded_question_is_found_and_never_in_a_long_worksheet():
    import worksheet_long as WL
    sys.path.insert(0, str(ROOT / "tools")); import quiz_calendar as C
    slot = lambda day, q, a: dict(date=dt.date.fromisoformat(day), qs=[C.name(dict(q=q, answer=a))])
    for q, a, q2, a2 in TWINS:
        assert WL.same_question((q, a), (q2, a2)), q
        assert len(C.repeats([slot("2027-01-02", q, a), slot("2027-02-27", q2, a2)])) == 1 and not C.repeats([slot("2027-01-02", q, a), slot("2027-03-27", q2, a2)])
    for x, y in ((("Largest planet?", "Jupiter"), ("Which planet has the shortest day?", "Jupiter")), (("Color of the Smurfs?", "Blue"), ("What color are the hottest stars?", "Blue")),
                 (("First US president?", "Washington"), ("Capital of the USA?", "Washington, DC"))): assert not WL.same_question(x, y)
    bank = WL.bank_rows(); assert set((q, a) for _, _, q, a in TWINS[:7]) <= set(bank)
    text = [q for p in WL.fresh_packs(10, dt.date(2027, 1, 9)) if not WL.WS.is_picture_pack(p) for q in p["questions"]]
    assert len(text) > 300 and not {t[0] for t in TWINS[:6]} & {q["q"] for q in text}
    assert not [q["q"] for q in text for b in bank if WL.same_question((q["q"], q["a"]), b)]
    # seen in one pack: gone from every pack, also with other words; and no question twice in one episode
    moon = next(q for p in WL.fresh_packs(1) for q in p["questions"] if q["q"] == "First man on the Moon?"); WL.mark_seen([moon["key"]], dt.date(2027, 1, 9))
    assert not [q for p in WL.fresh_packs(1, dt.date(2027, 1, 20)) for q in p["questions"] if q["a"] in ("Neil Armstrong", "Armstrong")]
    for seed in range(5):
        qs = [(q["q"], q["a"]) for _, sheet in WL.pick_sheets(random.Random(seed), 10, pictures=False) for q in sheet]
        assert len(qs) == 100 and not [1 for i, x in enumerate(qs) for y in qs[:i] if WL.same_question(x, y)]


def test_a_question_of_the_christmas_quiz_waits_sixty_days(monkeypatch):
    import worksheet_long as WL
    Q.STATE.with_name("made_quiz_native.json").write_text(json.dumps([dict(special="christmas-2026", arms={}, created="2026-12-20T14:04:00+00:00")]))
    has = lambda: any("Play-Doh" in q["q"] for q in Q.theme_pool()["Everyday Inventions"])
    monkeypatch.setattr(WL, "day_now", lambda: dt.date(2027, 1, 27)); assert not has() and not any(r["key"] == "inventions-12" for v in P.pools().values() for r in v)
    monkeypatch.setattr(WL, "day_now", lambda: dt.date(2027, 2, 24)); assert has()


def test_a_report_without_minutes_does_not_count():
    vid = [dict(id="a", title="a", published="2027-01-01T15:00:00+00:00", arms={"lq_len": "pub"})]
    day = lambda n, **k: {(dt.date(2027, 1, 1) + dt.timedelta(days=n)).isoformat(): k}
    hist = day(28, quiz_long={"a": 50}) | day(29, quiz_long={"a": 52}, _watch_quiz_long={"b": 9.0}) | day(30, quiz_long={"a": 55}, _watch_quiz_long={"a": 70.0})
    assert P.results(vid, hist)["pub"] == [("a", 55, 70.0)] and P.results(vid, day(28, quiz_long={"a": 50}))["pub"] == [] and P.results(vid, day(28, quiz_long={"a": 0}))["pub"] == [("a", 0, 0.0)]


def test_every_planned_episode_is_whole_and_no_row_comes_twice():
    """Episodes chosen by hand run after 14 January 2027 without anybody reading them first."""
    used = set()
    for n, plan in enumerate(P.bank()["planned"], 1):
        rounds = P.planned(n, used=used); keys = [k for v in plan.values() for k in v]
        assert rounds, n; assert [[r["key"] for r in rd["rows"]] for rd in rounds] == list(plan.values())
        assert [len(r["rows"]) for r in rounds] == [r["ep"] for r in P.ROUNDS] and P.same_subject(rounds) == 0
        assert len(set(keys)) == len(keys) and not used & set(keys); used |= set(keys)
