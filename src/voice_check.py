"""Finds words the English voices may read wrong, before anything is rendered. Fixes go into data/voice_respellings.tsv, the one shared list
(words with two sounds: PHRASES in src/say_map.py).

python src/voice_check.py                  -> one warning per unknown word in the English scripts and quiz banks (never fails a build)
python src/voice_check.py --channel sleep  -> only that part: facts, facts_psych, motivation, explained, sleep, quiz
check_scripts.py and check_explained.py print the same warnings. The quiz validators (check_quiz.py for every bank, check_original_trivia.py for
new questions: set, merge, check) FAIL on an unchecked word instead: a question is written once, so there is time to look the word up. And every render prints them for the text it is about to
speak (make_video.tts_factory), which also covers sleep episodes and live quiz questions.

A word is KNOWN when it is one of
  1. in data/voice_known_words.txt.gz: words where espeak, which feeds the Kokoro voices, agrees with a pronunciation dictionary
     (CMUdict or the misaki dictionaries) for the American AND the British voice; rebuilt with tools/voice_words.py build
  2. in data/voice_respellings.tsv, or covered by a rule in src/say_map.py
  3. in data/voice_checked.json: looked at by hand; the voice was right, or the odd reading was judged harmless
Anything else is only a warning outside the quiz validators. Look up how the word is said (dictionary, Wikipedia) and compare it with tools/voice_words.py say WORD, then
add it to 2 or 3. Phonemes are not sound: a respelling should also survive the speech-to-text round trip in tools/voice_roundtrip.py.
"""
import gzip, json, re, sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import say_map

KNOWN, CHECKED = ROOT / "data/voice_known_words.txt.gz", ROOT / "data/voice_checked.json"
TOKEN = re.compile(r"[^\W\d_]+(?:['\u2019][^\W\d_]+)*")
ENGLISH = {"facts": ("scripts/facts/queue", "scripts/facts/to_check", "scripts/facts/parked"), "facts_psych": ("scripts/facts_psych/queue",),
           "motivation": ("scripts/motivation/queue",)}
CHANNELS = [*ENGLISH, "explained", "sleep", "quiz"]


@lru_cache(None)
def known_words():
    return frozenset(gzip.decompress(KNOWN.read_bytes()).decode("utf-8").split()) if KNOWN.exists() else frozenset()


@lru_cache(None)
def checked_words():
    d = json.loads(CHECKED.read_text(encoding="utf-8")) if CHECKED.exists() else {}
    return frozenset(w.lower() for k, v in d.items() if not k.startswith("_") for w in v)


def words(text):
    """Lower-case words of a text; "NASA's" -> "nasa"."""
    out = []
    for w in TOKEN.findall(str(text).replace("\u2019", "'")):
        w = re.sub(r"'s$", "", w.lower())
        if len(w) > 1: out.append(w)
    return out


def is_known(w):
    ok = lambda x: x in known_words() or x in checked_words() or x in say_map.WORDS
    return ok(w) or (w.endswith("s") and ok(w[:-1]) and w[:-1] not in say_map.WORDS)


def _changed(new):
    """For re.sub: takes out the words a rule respells and leaves the others in the match, so "Vexiqqa uses" still reports the name."""
    def f(m):
        t = new(m) if callable(new) else m.expand(new)
        return m[0] if t == m[0] else f" {' '.join(w for w in words(m[0]) if w in words(t))} "
    return f


def unknown(text):
    """Words in a text nobody has checked for the English voices. Every word a say_map rule respells counts as handled."""
    text = say_map._ROMAN_RX.sub(_changed(say_map._roman), str(text))
    for rx, new in say_map.PHRASES: text = re.sub(rx, _changed(new), text, flags=re.I)
    return sorted({w for w in words(text) if not is_known(w)})


def _load(p): return json.loads(Path(p).read_text(encoding="utf-8"))


def script_texts(d):
    """The spoken strings of one Shorts or explained script (same order of preference as facts.build)."""
    q = d.get("question") or {}
    yield from (x for x in (d.get("hook_say") or d.get("hook"), d.get("cta"), q.get("text"), q.get("a"), q.get("b")) if x)
    for l in d.get("lines") or []:
        if l.get("say") or l.get("text"): yield l.get("say") or l["text"]
    for c in d.get("chapters") or []:
        if c.get("heading"): yield c["heading"]
        yield from script_texts(c)


def _bank(q):
    """One quiz question as it is spoken. Wrong options are only shown, so they are left out."""
    yield q.get("say") or q["q"]
    yield str(q.get("say_answer") or q.get("answer") or q.get("a") or "")
    if q.get("why"): yield q["why"]


def quiz_texts():
    import quiz_bank as B
    for f in sorted((ROOT / "data").glob("*_trivia.json")):
        for p in _load(f):
            for q in p.get("questions") or [p]: yield from ((f.name, t) for t in _bank(q))
            yield f.name, p.get("name") or p.get("theme") or ""
    for f, get in (("quiz_why_short.json", lambda d: [v["short"] for v in d.values() if isinstance(v, dict)]),
                   ("flag_hints.json", lambda d: [x for v in d["flags"].values() for x in (v["name"], v["hint"])]),
                   ("worksheet_packs.json", lambda d: [x for p in d["packs"] for q in p["questions"] for x in (q.get("say") or q["q"], str(q["a"]))]),
                   ("mysteries.json", lambda d: [x for c in d["cases"] for x in _mystery(c)])):
        if (ROOT / "data" / f).exists(): yield from ((f, t) for t in get(_load(ROOT / "data" / f)))
    yield from (("flags names.json", n) for n in _load(ROOT / "assets/flags/names.json").values())
    if (ROOT / "data/flags_master.json").exists():
        d = _load(ROOT / "data/flags_master.json")
        yield from (("flags_master.json", c["name"]) for c in d.get("flags", []) if not c.get("say"))  # a "say" there is already a respelling
    yield from (("quiz_bank EMOJI", a) for _, _, a in B.EMOJI)
    yield from (("quiz_bank THIS_OR_THAT", x) for t in B.THIS_OR_THAT for i, x in enumerate(t) if i != 3)
    for q, s, items in B.LISTFILL.values():
        for p, a, *_ in items: yield "quiz_bank LISTFILL", s.format(p=p); yield "quiz_bank LISTFILL", a
    yield from (("quiz_bank CLUES", x) for c in B.CLUES for i, x in enumerate(c) if i != 1)


def _mystery(c):
    """Spoken parts of a mystery case: every text except ids, labels and sources."""
    if isinstance(c, dict):
        for k, v in c.items():
            if k not in ("id", "tags", "words", "source", "sources", "url", "checked", "difficulty", "refs"): yield from _mystery(v)
    elif isinstance(c, list):
        for v in c: yield from _mystery(v)
    elif isinstance(c, str) and not c.startswith("http"): yield c


def sleep_texts(p):
    """Spoken text of a sleep episode, read as plain text so this file needs no video modules."""
    import longform_sleep as LS
    ep = LS.load_episode(p); yield ep["name"]; yield ep["intro"]
    for c in ep["chapters"]: yield from script_texts(c)


def spoken(ch):
    """(where, text) for every line the English voices will read on a channel."""
    if ch in ENGLISH:
        for d in ENGLISH[ch]:
            for f in sorted((ROOT / d).glob("*.json")): yield from ((f"{f.parent.name}/{f.stem}", t) for t in script_texts(_load(f)))
    elif ch == "explained":
        for f in sorted((ROOT / "scripts/longform_explained/queue").glob("*.json")): yield from ((f.stem, t) for t in script_texts(_load(f)))
    elif ch == "sleep":
        for f in sorted((ROOT / "scripts/sleep").rglob("[0-9]*.md")): yield from ((f.stem, t) for t in sleep_texts(f))
    elif ch == "quiz": yield from quiz_texts()


def report(ch):
    """{unknown word: [where, ...]} for a channel."""
    out = {}
    try: lines = list(spoken(ch))
    except Exception as e: print(f"voice: {ch} not checked, its texts do not load ({type(e).__name__}: {e})"); return out  # the real checks report that
    for where, t in lines:
        for w in unknown(t): out.setdefault(w, []); where in out[w] or out[w].append(where)
    return out


HOW = 'look up how it is said, compare python tools/voice_words.py say "{w}", then add it to data/voice_respellings.tsv or data/voice_checked.json'


def errors(lines):
    """For the quiz validators: one error per unchecked word in [(where, text), ...]. Missing word lists are an error too, never a pass."""
    if not KNOWN.exists() or not CHECKED.exists(): return ["voice: the word lists in data/ are missing, nothing was checked"]
    out = {}
    for where, t in lines:
        for w in unknown(t): out.setdefault(w, []); where in out[w] or out[w].append(where)
    return [f'{", ".join(at[:3])}{"..." if len(at) > 3 else ""}: nobody has checked how the voice says "{w}": {HOW.format(w=w)}' for w, at in sorted(out.items())]


def question_errors(items, short=None):
    """errors() for quiz questions {id, q, answer, why} and their short lines {id: line}: everything that is spoken, not the wrong options."""
    return errors([(it["id"], t) for it in items for t in _bank(it)] + [(i, t) for i, t in (short or {}).items()])


def warn(ch, head="::warning::"):
    """One warning line per unknown word. Never an error: a new name is normal, it only has to be looked at."""
    r = report(ch) if (KNOWN.exists() and ch in CHANNELS) else {}
    for w, at in sorted(r.items()):
        print(f'{head}voice: "{w}" is not a word the voice is known to read right ({", ".join(at[:3])}{"..." if len(at) > 3 else ""}): '
              f'python tools/voice_words.py say "{w}", then data/voice_respellings.tsv or data/voice_checked.json')
    return r


_SEEN = set()


def hear(text):
    """Called for every line that is about to be spoken: warns once per unknown word, never stops a render."""
    try: new = set(unknown(text)) - _SEEN if KNOWN.exists() else ()
    except Exception: return
    for w in sorted(new): _SEEN.add(w); print(f'::warning::voice: "{w}" is not a word the English voice is known to read right (see src/voice_check.py)')


def main():
    todo = [sys.argv[sys.argv.index("--channel") + 1]] if "--channel" in sys.argv else CHANNELS
    if any(c not in CHANNELS for c in todo): sys.exit(f"channel must be one of {', '.join(CHANNELS)}")
    for c in todo: print(f"{c}: {len(warn(c))} words nobody has checked for the English voices")


if __name__ == "__main__":
    main()
