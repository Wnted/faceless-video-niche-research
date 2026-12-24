"""Quiz Shorts sampled as a viewer, 2026-12-24: no fake flag nobody can judge, no question that answers itself as the opener."""
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import flags as F
import quiz_bank as B
import quiz_formats as QF
import worksheet as WS


@pytest.fixture(autouse=True)
def _state(tmp_path, monkeypatch):
    monkeypatch.setattr(F, "RECENT", tmp_path / "recent_flags.json"); monkeypatch.setattr(QF.Q, "STATE", tmp_path / "used_questions.json")


def test_fake_flags_never_turn_on_a_tint():
    """"The red is the wrong shade" cannot be checked without the real flag beside it. Four rounds, four different tricks."""
    for seed in range(6):
        kinds = [q["kind"] for q in QF.fakeflag_questions(4, random.Random(seed))]
        assert sorted(kinds) == ["mirror", "missing", "swap", "vflip"], (seed, kinds)


def test_no_fake_flag_that_is_real_or_that_nobody_can_see(monkeypatch):
    """The pixel check let through: Indonesia upside down (Poland, a bit redder), Iceland swapped (Norway), the Philippines upside
    down (its flag in time of war), and a turned Union Jack, where only the thin red diagonals move."""
    monkeypatch.setattr(F, "NAMES", {c: F.NAMES[c] for c in ("id", "sg", "mc", "is", "no", "ph", "gb", "us", "br", "ke", "in", "za", "cl", "pk", "gr", "tr")})
    code = {v: c for c, v in F.NAMES.items()}; unfair = QF.UNFAIR_FAKES | F.TOO_HARD
    assert {("is", "swap"), ("ph", "vflip"), ("id", "swap"), ("gb", "mirror")} <= unfair
    seen = {(code[q["answer"]], q["kind"]) for seed in range(12) for q in QF.fakeflag_questions(3, random.Random(seed))}
    assert len(seen) > 8 and not seen & unfair, seen & unfair


def test_opposites_never_open_on_a_swapped_prefix():
    med = [(p, a) for p, a, d in B.LISTFILL["opposites"][2] if d == "medium"]
    assert len(med) >= 9 and not {p for p, _ in med} & {"import", "include", "increase", "interior", "visible", "majority"}


def test_baby_animals_have_an_official_name_and_a_picture():
    items = B.LISTFILL["baby animals"][2]; hard = [x for x in QF.pictured("baby animals", items) if x[2] == "hard"]
    assert "platypus" not in [x[0] for x in items] and len(hard) >= 8


def test_two_forms_of_one_answer_are_never_on_one_sheet():
    q = lambda a: {"q": "?", "a": a}
    assert WS.clash(q("Washington"), q("Washington, DC")) and WS.clash(q("Mary"), q("Mary Magdalene"))
    assert not WS.clash(q("New York City"), q("New Jersey")) and not WS.clash(q("10"), q("100"))
    for seed in range(60):
        a = [x["a"] for x in WS.pick_questions(WS.find_pack("usa"), random.Random(seed), 10, opener=True)]
        assert not {"Washington", "Washington, DC"} <= set(a), seed


def test_odd_one_out_has_one_answer():
    """Rows with a second fair answer: a penguin among flying animals, a snake among legs, a whale among land animals."""
    rows = {q["img"]["emoji"] for q in WS.find_pack("emoji_odd_one_out")["questions"]}
    assert not [r for r in rows if "🐧" in r and "🦇" in r or "🐍" in r and "🐸" in r or "🐋" in r and "🐘" in r]


@pytest.mark.parametrize("text", ["The Great Barrier Reef is here", "The ancient city of Petra is here", "Rio de Janeiro is one of its cities"])
def test_clue_lines_are_even(text, monkeypatch):
    seen = []; real = QF.R.text_layer
    monkeypatch.setattr(QF.R, "text_layer", lambda im, xy, l, f, *a, **k: (seen.append((l, f)), real(im, xy, l, f, *a, **k))[1])
    monkeypatch.setattr(QF.R, "cached", lambda key, make: make())
    s = QF.CluesScene.__new__(QF.CluesScene); s.acc = (255, 210, 60); s.clue_panel(0, text)
    lines = [(l, f) for l, f in seen if l in text]
    assert " ".join(l for l, _ in lines) == text
    if len(lines) == 2:
        w = [f.getlength(l) for l, f in lines]; assert min(w) > 0.45 * max(w), lines
