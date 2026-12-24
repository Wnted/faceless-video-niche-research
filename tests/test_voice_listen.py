"""The speech-to-text check of the mystery videos: right script, and only real mishearings count."""
import json, sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
pytest.importorskip("kokoro_onnx")
import mystery_video as MV, voice_listen as L

heard = lambda t: [(w, float(i)) for i, w in enumerate(t.split())]


def test_script_of_a_short_and_of_the_first_long_case(tmp_path):
    said, end = L.script("out/mystery-short-owney.mp4", 1)
    assert end is None and said[0] == MV.HOOK["owney"] and any("Good Boy" in s for s in said)  # as the voice gets it, not "GOOD BOY"
    (tmp_path / "mystery-long.json").write_text(json.dumps({"chapters": [[0.0, "Case 1"], [151.5, "Case 2"]]}), encoding="utf-8")
    one, end = L.script(tmp_path / "mystery-long.mp4", 1); every, none = L.script(tmp_path / "mystery-long.mp4", 0)
    assert end == 151.5 and none is None and every[:len(one)] == one and every[len(one)].startswith("Case 2.") and one[len(MV.INTRO)].startswith("Case 1.")


def test_another_spelling_is_the_same_sound_and_a_wrong_word_is_not():
    said = ["Clue one: the gray fox left in eighteen fifty-one.", "It wore forty-one tags."]
    n = lambda t: [(r[0], r[1], r[2]) for r in L.differences(said, heard(t))[0]]
    assert L.differences(said, heard("Clue one, the gray fox left in eighteen fifty one. It wore forty-one tags!"))[0] == []
    assert {r[0] for r in n("Clue 1: the grey fox left in 1851. It wore 41 tags.")} == {"same sound"}
    assert n("Clue one: the gray fox left in eighteen fifty-one. It wore forty-one tugs.") == [("misheard", "tags.", "tugs.")]
    assert n("Clue one: the gray fox left in eighteen fifty-one. It wore tags.") == [("misheard", "forty one", "")]
    assert {r[0] for r in n("")} == {"misheard"}
    assert [r[0] for r in L.differences(["The Glasshouse was open."], heard("The glass house was open."))[0]] == ["same sound"]
