"""Japanese text -> Kokoro phonemes (misaki's cutlet G2P: fugashi + unidic-lite, no espeak).

kokoro-onnx's built-in espeak path can't read kanji, so facts_ja phonemizes here and calls
Kokoro.create(..., is_phonemes=True). misaki.ja imports pyopenjtalk at the top but the cutlet
version never uses it; pyopenjtalk has no wheels, so a stub stands in when it isn't installed.
"""
import sys, types

_G2P = None


def _shims():
    try:
        import pyopenjtalk  # noqa: F401
    except ImportError:
        sys.modules["pyopenjtalk"] = types.ModuleType("pyopenjtalk")
    try:
        import mojimoji  # noqa: F401
    except ImportError:  # no wheel for the newest Pythons; jaconv does the same width conversion
        import jaconv
        m = types.ModuleType("mojimoji")
        m.zen_to_han = lambda t, kana=True, digit=True, ascii=True: jaconv.z2h(t, kana=kana, digit=digit, ascii=ascii)
        m.han_to_zen = lambda t, kana=True, digit=True, ascii=True: jaconv.h2z(t, kana=kana, digit=digit, ascii=ascii)
        sys.modules["mojimoji"] = m


def phonemes(text):
    global _G2P
    if _G2P is None:
        _shims()
        from misaki import ja
        _G2P = ja.JAG2P()
    r = _G2P(text)  # misaki >= 0.9 returns (phonemes, tokens), older versions a plain string
    return r[0] if isinstance(r, tuple) else r


_TAGGER = None
_GLUE = {"助詞", "助動詞", "補助記号", "接尾辞"}  # attach to the previous word (rough bunsetsu)


def units(text):
    """Caption units for Japanese (no spaces): [(surface, morae)], particles/auxiliaries glued to their word,
    、。 dropped from the display. morae (kana length) weights the caption timing."""
    global _TAGGER
    if _TAGGER is None:
        from fugashi import Tagger
        _TAGGER = Tagger()
    out, glue_next = [], False
    for w in _TAGGER(text):
        f = w.feature; surf = w.surface.replace("、", "").replace("。", "")
        mor = len(f.kana or w.surface) if f.pos1 != "補助記号" else 0
        glue = out and (f.pos1 in _GLUE or (f.pos1 == "動詞" and f.pos2 == "非自立可能") or glue_next)
        if glue:
            out[-1] = (out[-1][0] + surf, out[-1][1] + mor)
        elif surf:
            out.append((surf, mor))
        glue_next = f.pos1 == "接頭辞"
    return [(u, max(m, 1)) for u, m in out if u]


def chunks(us, max_chars=8):
    """Pack units greedily into caption chunks of at most max_chars characters (a longer unit stands alone)."""
    res, cur = [], []
    for u in us:
        if cur and sum(len(x[0]) for x in cur) + len(u[0]) > max_chars:
            res.append(cur); cur = []
        cur.append(u)
    return res + ([cur] if cur else [])


if __name__ == "__main__":
    for t in sys.argv[1:] or ["タコには心臓が3つあります。", "富士山は今も活火山です！"]:
        print(t, "->", phonemes(t), [[u for u, _ in c] for c in chunks(units(t))])
