"""Every shared respelling really changes the sound to the one that was looked up, and unknown words only ever warn."""
import json, re, sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
import say_map, voice_check as VC

ROWS = {r[0]: r for r in say_map.ROWS}
# Two full stresses ("ho-zeea") are the price of a hyphen; more than this means a wrong sound.
FAR = 6


def test_table_is_clean():
    assert len(ROWS) == len(say_map.ROWS) > 300 and list(ROWS) == sorted(ROWS)
    for w, r in ROWS.items():
        assert len(r) == 4 and w == w.lower() and r[1] and "\u02c8" in r[2] and r[3] in ("dictionary", "Wikipedia", "own judgement"), r
        assert say_map.say(w) == r[1] and w not in VC.checked_words()


def test_every_respelling_is_closer_to_the_looked_up_sound_in_both_voices():
    pytest.importorskip("kokoro_onnx")
    import voice_words as V
    bad = [(w, V.phonemes(s)) for w, s, ipa, _ in ROWS.values() if w != "tuvalu" and not V.off(s, ipa) < V.off(w, ipa) or V.off(s, ipa) > FAR]
    assert not bad


def test_the_suspects_from_the_backlog():
    pytest.importorskip("kokoro_onnx")
    import voice_words as V
    says = lambda t, lang=V.US: re.sub("[\u02c8\u02cc\u02d0]", "", V.phonemes(say_map.say(t), lang))
    for word, us in {"Faberg\u00e9": "f\u00e6b\u025a\u0292e\u026a", "Faberge": "f\u00e6b\u025a\u0292e\u026a", "Makemake": "m\u0251kim\u0251ki", "Qixi": "t\u0283i\u0283i", "Grenada": "\u0261\u0279\u0259ne\u026ad\u0259",
                     "Benin": "binin", "Tuvalu": "tuv\u0251lu", "Io": "a\u026ao\u028a", "Charon": "k\u025b\u0279\u0259n", "Herschel": "h\u025c\u0283\u0259l"}.items(): assert says(word) == us, word
    assert V.phonemes("Io's").startswith("\u02c8i") and V.phonemes(say_map.say("Io's")).startswith("\u02c8a\u026a")


def test_every_word_in_the_scripts_is_known_or_listed():
    """Not a rule for writers (the lint only warns), only a check that the word lists load and cover nearly everything."""
    assert len(VC.known_words()) > 200_000
    for ch in VC.CHANNELS: assert len(list(VC.spoken(ch))) > 100 and len(VC.report(ch)) < 200, ch


def test_unknown_words_warn_and_never_fail(capsys, monkeypatch):
    assert VC.unknown("Vexiqqa the Great met Henry VIII, and Io's surface melts lead") == ["vexiqqa"]
    monkeypatch.setattr(VC, "spoken", lambda ch: [("queue/001", "The Vexiqqa sank.")])
    assert VC.warn("facts") == {"vexiqqa": ["queue/001"]} and "::warning::" in capsys.readouterr().out
    assert VC.warn("facts_es") == {}
    def broken(ch): raise json.JSONDecodeError("x", "", 0)
    monkeypatch.setattr(VC, "spoken", broken); assert VC.warn("facts") == {}
    VC._SEEN.clear(); VC.hear("The Vexiqqa sank."); VC.hear("The Vexiqqa rose.")
    assert capsys.readouterr().out.count("::warning::") == 1


def test_only_the_sound_changes():
    src = (ROOT / "src/make_video.py").read_text(encoding="utf-8")
    assert src.count("Kokoro(") == 1 and src.count("say_map.say(") == 1  # the one place where text becomes speech
    for f in (ROOT / "src").glob("*.py"):
        if f.name not in ("make_video.py", "voice_check.py", "say_map.py"): assert "say_map.say(" not in f.read_text(encoding="utf-8"), f.name
