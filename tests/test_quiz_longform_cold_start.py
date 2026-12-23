"""English long-form quizzes start at question 1 (no title cards), count down 3/4/6 s by difficulty, claim nothing invented."""
import json, random, re, sys
from pathlib import Path
import numpy as np
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import claims_lint
L = pytest.importorskip("longform_quiz")


def _rounds(k=3):
    lv = ["easy", "medium", "hard"]
    return [(nm, [{"q": f"{nm} {i}?", "answer": "a", "options": list("abcd"), "difficulty": lv[i % 3]} for i in range(k)])
            for nm in ("One", "Two")]


def _build(tmp_path, es, rounds=None, hook="Who Wins?", theme=0):
    said = []
    total, chapters = L.build(rounds or _rounds(), hook, "v", tmp_path / "x.mp4",
                              lambda t, v: said.append(t) or np.zeros(L.SR), 1, theme, timing_only=True, es=es)
    return total, chapters, said


@pytest.mark.parametrize("es", [None] + [s["es"] for s in L.SEASON_SPECS.values()])
def test_question_1_is_the_first_thing_said_and_chapter_1_is_at_zero(tmp_path, es):
    total, chapters, said = _build(tmp_path, es)
    assert said[0].startswith("Question 1. ") and said[1].startswith("The answer is")
    assert said[2] == "One point if you got it! Keep score: 6 questions, 2 rounds, and every round goes from easy to hard. Who Wins?"
    assert chapters[0] == (0, "Round 1: One") and [c[1] for c in chapters] == ["Round 1: One", "Round 2: Two", "Final score"]
    assert not any("harder" in s for s in said)
    # 6 x (1.0 + 0.6 question, count, 2.0 reveal) + score line + round 2 card + outro
    assert total == pytest.approx(6 * (1.6 + 2.0) + 2 * (3 + 4 + 6) + 1.5 + 3.0 + 10.5)


def test_a_hook_that_is_no_question_is_not_spoken(tmp_path):
    assert _build(tmp_path, None, hook="Test Your Brain")[2][2].endswith("easy to hard.")


def test_easy_to_hard_is_only_said_when_every_round_does_that(tmp_path):
    rounds = _rounds()
    for q in rounds[1][1]: q["difficulty"] = "medium"  # what the fallback question source gives
    said = _build(tmp_path, None, rounds=rounds)[2]
    assert said[2] == "One point if you got it! Keep score: 6 questions, 2 rounds. Who Wins?"


def test_spanish_keeps_its_intro_and_five_seconds(tmp_path):
    total, chapters, said = _build(tmp_path, L.ES)
    assert said[0].startswith("¡Bienvenido") and "de fácil a difícil" in said[0]
    assert chapters[0] == (0, "Introducción") and chapters[1][0] >= 10
    assert total == pytest.approx(10.5 + 2 * 3.0 + 6 * (1.6 + 2.0 + 5.0) + 10.5)


def test_first_frame_is_question_1_and_sound_starts_at_once(tmp_path, monkeypatch):
    frames, wavs = [], []
    class Stop(Exception): pass
    class Pipe:
        def __init__(self, *a, **k): self.stdin = self
        def write(self, b): frames.append(b); raise Stop
    monkeypatch.setattr(L.subprocess, "Popen", Pipe)
    monkeypatch.setattr(L, "write_wav", lambda p, a: wavs.append(a))
    rounds = _rounds()
    with pytest.raises(Stop):
        L.build(rounds, "Who Wins?", "v", tmp_path / "x.mp4", lambda t, v: np.full(L.SR, 0.5), 1, 0, es=None)
    sc = L.Scene(L.THEMES[0], np.random.default_rng(1), 6, ["One", "Two"])
    assert frames[0] == sc.question(1, rounds[0][1][0], "One").tobytes()
    assert np.flatnonzero(np.abs(wavs[0]) > 0.3)[0] / L.SR < 0.5


def test_newyear_giveaways_are_gone(tmp_path):
    bank = json.loads(L.NY_BANK.read_text(encoding="utf-8"))
    assert "grapes" in bank[0]["questions"][0]["q"]
    gone = ("What do crowds shout", "How many days are in a leap year", "About how many weeks", "called a New Year's what")
    for q in (q for r in bank for q in r["questions"]):
        assert not q["q"].startswith(gone) and not q["q"].endswith(gone), q["q"]
    rounds = L.special_rounds(random.Random(1), bank=bank, drop=L.NY_DROP)
    assert sum(len(q) for _, q in rounds) == 60


def test_hooks_and_seasonal_texts_are_true():
    assert claims_lint.PENDING == {} and claims_lint.repo_errors() == ([], [])
    for h in L.HOOKS + L.ES["hooks"]: assert not claims_lint.claims(h)
    for s in L.SEASON_SPECS.values():
        assert "harder" not in json.dumps(s["es"]) and "each from easy to hard" in s["desc_top"]
        assert "gets 3 to 6 seconds" in s["desc_top"].format(n=60, r=6, names="x", cd=L.CD_TEXT)


def test_score_card_text_clears_the_answers():
    from PIL import Image, ImageDraw
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    assert d.textlength("KEEP SCORE  •  100 QUESTIONS  •  10 ROUNDS", font=L.font("Black", 54)) + 100 < L.W - 100
    sc = L.Scene(L.NY_THEME, np.random.default_rng(1), 60, ["x"] * 6, L.NY)
    q = json.loads(L.NY_BANK.read_text(encoding="utf-8"))[0]["questions"][0]
    assert sc.score(1, q, "Traditions Around the World").size == (L.W, L.H)
    assert sc.timer_y - 10 > 195 and sc.timer_y + 42 + 52 < L.H
