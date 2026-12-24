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


def test_words_the_reviews_found_wrong_are_fixed():
    pytest.importorskip("kokoro_onnx")
    import voice_words as V
    for w, us, gb in (("Mufasa", "mu\u02d0f\u02c8\u0251\u02d0s\u0259", "mu\u02d0f\u02c8\u0251\u02d0s\u0259"), ("Pogues", "p\u02c8o\u028a\u0261z", "p\u02c8\u0259\u028a\u0261z"),
                      ("dormice", "d\u02c8\u0254\u02d0\u0279ma\u026as", "d\u02c8\u0254\u02d0ma\u026as"), ("marsquakes", "m\u02c8\u0251\u02d0\u0279zkwe\u026aks", "m\u02c8\u0251\u02d0zkwe\u026aks")):
        assert (V.phonemes(say_map.say(w), V.US), V.phonemes(say_map.say(w), V.GB)) == (us, gb), w
    for w in ("knucklebones", "freedivers", "freediving"): assert "l\u026ab" not in V.phonemes(say_map.say(w)) and "d\u026av" not in V.phonemes(say_map.say(w))
    s = "exist only because two stars live very close together."
    for lang in (V.US, V.GB): assert "l\u02c8\u026av " in V.phonemes(say_map.say(s), lang) and "la\u026av" not in V.phonemes(say_map.say(s), lang)


def test_every_word_in_the_scripts_is_known_or_listed():
    """Not a rule for writers (the lint only warns), only a check that the word lists load and cover nearly everything."""
    assert len(VC.known_words()) > 200_000
    for ch in VC.CHANNELS: assert len(list(VC.spoken(ch))) > 100 and len(VC.report(ch)) < 200, ch


def test_unknown_words_warn_and_never_fail(capsys, monkeypatch):
    assert VC.unknown("Vexiqqa the Great met Henry VIII, and Io's surface melts lead") == ["vexiqqa"]
    assert VC.unknown("Vexiqqa uses it, Vexiqqa II, and Vexiqqa live on") == ["vexiqqa"]  # a rule may not hide the words around the one it respells
    monkeypatch.setattr(VC, "spoken", lambda ch: [("queue/001", "The Vexiqqa sank.")])
    assert VC.warn("facts") == {"vexiqqa": ["queue/001"]} and "::warning::" in capsys.readouterr().out
    assert VC.warn("facts_es") == {}
    def broken(ch): raise json.JSONDecodeError("x", "", 0)
    monkeypatch.setattr(VC, "spoken", broken); assert VC.warn("facts") == {}
    VC._SEEN.clear(); VC.hear("The Vexiqqa sank."); VC.hear("The Vexiqqa rose.")
    assert capsys.readouterr().out.count("::warning::") == 1


def test_the_quiz_banks_have_no_unchecked_word_and_the_validator_fails_on_one(monkeypatch, capsys):
    assert VC.errors(VC.spoken("quiz")) == []
    import check_quiz
    monkeypatch.setattr(check_quiz, "errs", []); monkeypatch.setattr(VC, "spoken", lambda ch: [("bank.json", "The Vexiqqa sank."), ("other", "Vexiqqa")])
    with pytest.raises(SystemExit) as e: check_quiz.main()
    assert e.value.code == 1 and 'bank.json, other: nobody has checked how the voice says "vexiqqa"' in capsys.readouterr().out
    monkeypatch.setattr(VC, "KNOWN", ROOT / "data/no_such_file.gz"); assert "missing" in VC.errors([])[0]  # no word list is no pass


def test_words_of_the_original_quiz_bank_sound_right():
    pytest.importorskip("kokoro_onnx")
    import voice_words as V
    says = lambda t, lang: re.sub("[\u02c8\u02cc\u02d0]", "", V.phonemes(say_map.say(t), lang))
    for t, us, gb in (("reggae", "\u0279\u025b\u0261e\u026a", "\u0279\u025b\u0261e\u026a"), ("oboe", "o\u028abo\u028a", "\u0259\u028ab\u0259\u028a"), ("Leah", "li\u0259", "li\u0259"),
                      ("goatherd", "\u0261o\u028ath\u025cd", "\u0261\u0259\u028ath\u025cd"), ("Lynyrd Skynyrd", "l\u025bn\u025ad sk\u026an\u025cd", "l\u025bn\u0259d sk\u026an\u025cd"),
                      ("YMCA", "wa\u026a\u025bmsie\u026a", "wa\u026a\u025bmsie\u026a"), ("Notre-Dame", "no\u028at\u0279\u0259 d\u0251m", "n\u0259\u028at\u0279\u0259 d\u0251m"), ("all the Cs", "\u0254l \u00f0\u0259 siz", "\u0254l \u00f0\u0259 siz")):
        assert (says(t, V.US), says(t, V.GB)) == (us, gb), t
    assert say_map.say("all the CS students") == "all the CS students" and say_map.say("Notre Dame, Indiana").endswith("Dame, Indiana")


def test_only_the_sound_changes():
    src = (ROOT / "src/make_video.py").read_text(encoding="utf-8")
    assert src.count("Kokoro(") == 1 and src.count("say_map.say(") == 1  # the one place where text becomes speech
    for f in (ROOT / "src").glob("*.py"):
        if f.name not in ("make_video.py", "voice_check.py", "say_map.py"): assert "say_map.say(" not in f.read_text(encoding="utf-8"), f.name
