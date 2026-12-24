"""Validate the hand-written quiz banks (src/quiz_bank.py) and flag data. No dependencies, runs in CI.

python src/check_quiz.py   -> prints counts, exits 1 on errors
Checks: no duplicate questions, answer is among options, options unique (emoji: 4 distinct answers per category),
flag names map to a PNG, lookalike flag codes exist, no invented statistics in titles / hooks / tags (claims_lint.py),
unscramble rows are exact anagrams, clue countries have 3 clues and a flag, every emoji puzzle has 3 wrong answers that do not fit its emojis,
find-it puzzles have one answer, no spoken word that nobody has checked for the English voices (voice_check.py).
"""
import ast, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import quiz_bank as B
import claims_lint

errs = []
def bad(m): errs.append(m)

norm = lambda t: re.sub(r"\W", "", t.lower())


def worksheet_errors(packs):
    """Errors in worksheet packs (src/worksheet.py): 10+ questions, short enough for one row, unique, titles <= 60
    chars; picture rows ("img"): flag code has a PNG, fakes are visible + not another real flag, REAL / FAKE answers
    match, emoji non-empty with colour glyphs (when an emoji font is installed)."""
    out = []; bad = out.append
    if not packs: bad("worksheet: no packs in data/worksheet_packs.json")
    try:
        from PIL import Image, ImageDraw
        import render as _R
        _d = ImageDraw.Draw(Image.new("L", (1, 1))); _f = _R.font("Bold", 36)
    except Exception: _d = None
    try: import worksheet as WS
    except Exception: WS = None
    names = json.loads((ROOT / "assets" / "flags" / "names.json").read_text(encoding="utf-8"))
    ids = set()
    for p in packs:
        pid = p.get("id"); qs = p.get("questions", [])
        if pid in ids: bad(f"worksheet: duplicate pack id {pid}")
        ids.add(pid)
        if not p.get("name") or not p.get("titles"): bad(f"worksheet {pid}: needs name + titles")
        for t in p.get("titles", []):
            if len(t) > 60: bad(f"worksheet {pid}: title too long {t!r}")
        if len(qs) < 10: bad(f"worksheet {pid}: {len(qs)} questions, needs 10+")
        seen_q = set()
        for q in qs:
            if not q.get("q") or not q.get("a"): bad(f"worksheet {pid}: empty question/answer {q}"); continue
            key = norm(q["q"]) + json.dumps(q.get("img"), sort_keys=True)
            if key in seen_q: bad(f"worksheet {pid}: duplicate {q['q']!r}")
            seen_q.add(key)
            if str(pid).startswith("unscramble_") and (sorted(norm(q["q"])) != sorted(norm(q["a"])) or norm(q["q"]) == norm(q["a"])):
                bad(f"worksheet {pid}: {q['q']!r} is not a scramble of {q['a']!r}")
            if len(q["q"]) > 40: bad(f"worksheet {pid}: question too long {q['q']!r}")
            if len(q["a"]) > 16: bad(f"worksheet {pid}: answer too long {q['a']!r}")
            if q.get("difficulty") not in ("easy", "medium", "hard"): bad(f"worksheet {pid}: bad difficulty {q}")
            if "wrong" in q and (not str(q["wrong"]).strip() or norm(q["wrong"]) == norm(q["a"]) or len(q["wrong"]) > 16):
                bad(f"worksheet {pid}: bad fake-out wrong answer {q}")
            img, maxw = q.get("img"), 760
            if img is not None:
                e = img_errors(img, q["a"], names, WS)
                for m in e: bad(f"worksheet {pid}: {m} in {q['q']!r}")
                if not e and WS is not None:
                    try: maxw = min(maxw, WS.q_maxw(q))
                    except Exception as ex: bad(f"worksheet {pid}: picture failed {ex} in {q['q']!r}")
            if _d is not None and _d.textlength(q["q"], font=_f) > maxw: bad(f"worksheet {pid}: question too wide {q['q']!r}")
    return out


def img_errors(img, answer, names, WS=None):
    """Errors in one picture row spec. answer: the row's "a"."""
    if not isinstance(img, dict): return [f"img must be an object, got {img!r}"]
    keys = set(img) - {"emoji", "flag", "fake"}
    if keys: return [f"img has unknown keys {sorted(keys)}"]
    if ("emoji" in img) == ("flag" in img): return ["img needs exactly one of emoji / flag"]
    if "emoji" in img:
        if not str(img["emoji"]).strip(): return ["img emoji is empty"]
        if "fake" in img: return ["img fake only works with flag"]
        try:
            import quiz_formats as QF
            if QF.emoji_font() is not None and not QF.emoji_ok(img["emoji"].replace("\ufe0f", "").replace("\u200d", "")):
                return [f"emoji {img['emoji']!r} has no colour glyph"]
        except ImportError: pass
        return []
    code = img["flag"]
    if code not in names or not (ROOT / "assets" / "flags" / f"{code}.png").exists():
        return [f"flag code {code!r} not in assets/flags"]
    name = names[code]; up = str(answer).upper()
    if up.startswith(("REAL", "FAKE")):  # real-or-fake row: "REAL - Romania" / "FAKE - Chad"
        want = ("FAKE" if img.get("fake") else "REAL") + " - " + name
        if norm(answer) != norm(want): return [f"answer {answer!r} should be {want!r}"]
    elif img.get("fake"):
        return [f"fake flag row needs a 'FAKE - {name}' answer, got {answer!r}"]
    elif norm(answer) != norm(name):
        return [f"flag {code} is {name!r}, answer says {answer!r}"]
    if img.get("fake") and WS is not None:
        why = WS.fake_check(code, img["fake"])
        if why: return [f"bad fake: {why}"]
    return []



def clue_errors(clues, names):
    """Errors in quiz_bank.CLUES: unique countries that have a flag, 3 different clues that never name the country."""
    out, seen = [], set(); have = set(names.values())
    for c in clues:
        n, diff, cl = c[0], c[1], c[2:]
        if n in seen: out.append(f"clues: duplicate {n}")
        seen.add(n)
        if n not in have: out.append(f"clues {n}: no flag with that name in assets/flags/names.json")
        if diff not in ("easy", "medium", "hard"): out.append(f"clues {n}: bad difficulty {diff!r}")
        if len(cl) != 3 or len({norm(x) for x in cl}) != 3: out.append(f"clues {n}: needs 3 different clues")
        for x in cl:
            if norm(n) in norm(x): out.append(f"clues {n}: clue names the country: {x!r}")
            if len(x) > 40: out.append(f"clues {n}: clue too long {x!r}")
    for d in ("easy", "medium", "hard"):
        if sum(c[1] == d for c in clues) < 4: out.append(f"clues: needs 4+ {d} countries")
    return out


def decoy_errors(close, emoji, also_fits=None):
    """Errors in quiz_bank.CLOSE_DECOYS: every emoji answer has a list of different wrong answers, three of them no answer of any
    puzzle (so three are always left, whatever else is in the video), and none that fits the emojis as well (ALSO_FITS)."""
    out, also_fits = [], also_fits or {}
    answers = {a for _, _, a in emoji}; norms = {norm(a) for a in answers}
    out += [f"decoys: no wrong answers for {a!r}" for a in sorted(answers - set(close))]
    out += [f"decoys: {a!r} is not an emoji answer" for a in list(close) + list(also_fits) if a not in answers]
    for a, d in close.items():
        ns = [norm(x) for x in d]
        if len(set(ns)) != len(ns) or norm(a) in ns: out.append(f"decoys {a!r}: a wrong answer is there twice or is the answer")
        if len(set(ns) - norms) < 3: out.append(f"decoys {a!r}: needs 3 wrong answers that are no answer of another puzzle")
        for x in d:
            if norm(x) in {norm(y) for y in also_fits.get(a, ())}: out.append(f"decoys {a!r}: {x!r} fits the emojis too")
            if len(x) > 24: out.append(f"decoys {a!r}: {x!r} is too long for a tile")
    return out


def pack_choice_errors(packs, emoji=None, close=None):
    """Errors in the emoji packs that also feed the emoji Shorts (packs with a "cat", quiz_formats.pack_puzzles): 30 rows, 10 per level, no
    picture or answer that another emoji puzzle already has, three wrong "choices" that are no answer of any emoji Short round, the first one
    is the worksheet fake-out of a medium row, and no answer here is a wrong answer of the older bank that would leave it under three."""
    emoji = B.EMOJI if emoji is None else emoji; close = B.CLOSE_DECOYS if close is None else close
    out = []; plain = lambda s: s.replace("\ufe0f", "").replace("\u200d", "")
    rows = [(p, q) for p in packs if p.get("cat") for q in p["questions"]]
    answers = {norm(a) for _, _, a in emoji} | {norm(q["a"]) for _, q in rows}
    seen_a = {norm(a) for _, _, a in emoji}; seen_e = {plain(e) for _, e, _ in emoji}
    for p in packs:
        if p.get("cat"): continue
        for q in p["questions"]:
            if (q.get("img") or {}).get("emoji"): seen_a.add(norm(q["a"])); seen_e.add(plain(q["img"]["emoji"]))
    for p in packs:
        if p.get("cat") and [sum(q["difficulty"] == d for q in p["questions"]) for d in ("easy", "medium", "hard")] != [10, 10, 10]:
            out.append(f"emoji pack {p['id']}: needs 10 easy, 10 medium, 10 hard rows")
    for p, q in rows:
        w = f"emoji pack {p['id']} {q['a']!r}"; e = plain((q.get("img") or {}).get("emoji", "")); c = q.get("choices") or []; ns = [norm(x) for x in c]
        if norm(q["a"]) in seen_a: out.append(f"{w}: another emoji puzzle has this answer")
        if e in seen_e: out.append(f"{w}: another emoji puzzle has the picture {e}")
        seen_a.add(norm(q["a"])); seen_e.add(e)
        if len(ns) != 3 or len(set(ns)) != 3 or "" in ns: out.append(f"{w}: needs 3 different choices")
        for x in c:
            if norm(x) in answers: out.append(f"{w}: choice {x!r} is the answer of an emoji puzzle")
            if len(x) > 24: out.append(f"{w}: choice {x!r} is too long for a tile")
        if q["difficulty"] == "medium" and q.get("wrong") != (c or [None])[0]: out.append(f"{w}: a medium row's fake-out is its first choice")
    for a, d in close.items():
        if len({norm(x) for x in d} - answers) < 3: out.append(f"decoys {a!r}: fewer than 3 are left next to the emoji packs")
    return out


def main():
    seen = {}
    for cat, em, ans in B.EMOJI:
        if not em or not ans: bad(f"emoji empty entry {cat!r} {ans!r}")
        if em in seen: bad(f"emoji duplicate clue {em} ({seen[em]} / {ans})")
        seen[em] = ans
    cats = {}
    for cat, em, ans in B.EMOJI:
        cats.setdefault(cat, []).append(norm(ans))
    for cat, a in cats.items():
        if len(a) != len(set(a)): bad(f"emoji {cat}: duplicate answer")
        if len(set(a)) < 4: bad(f"emoji {cat}: needs 4 unique answers for options, has {len(set(a))}")

    keys, pairs = set(), set()
    for q, a, b, right, why in B.THIS_OR_THAT:
        if right not in ("a", "b"): bad(f"this-or-that {q!r} {a}/{b}: correct must be 'a' or 'b'")
        if norm(a) == norm(b): bad(f"this-or-that {q!r}: options identical ({a})")
        if not why.strip(): bad(f"this-or-that {a}/{b}: missing explanation")
        k = norm(q + a + b)
        if k in keys: bad(f"this-or-that duplicate: {q} {a} / {b}")
        keys.add(k)
        p = frozenset((norm(a), norm(b)))
        if p in pairs: bad(f"this-or-that same pair twice: {a} / {b}")
        pairs.add(p)

    for thing, (tq, ts, items) in B.LISTFILL.items():
        ps = [norm(x[0]) for x in items]
        if len(ps) != len(set(ps)): bad(f"listfill {thing}: duplicate prompt")
        for p_, a_, d_ in items:
            if d_ not in ("easy", "medium", "hard"): bad(f"listfill {thing}: bad difficulty {d_!r}")
            if not a_ or len(a_) > 18: bad(f"listfill {thing}: answer {a_!r} empty or over 18 chars")
        for d_, k_ in (("easy", 4), ("medium", 3), ("hard", 3)):
            if sum(1 for x in items if x[2] == d_) < k_ * 2: bad(f"listfill {thing}: needs {k_ * 2}+ {d_} items")

    names = json.loads((ROOT / "assets" / "flags" / "names.json").read_text(encoding="utf-8"))
    if len(set(names.values())) != len(names): bad("flags: duplicate country name in names.json")
    for c in names:
        if not (ROOT / "assets" / "flags" / f"{c}.png").exists(): bad(f"flags: no PNG for {c}")
    src = (ROOT / "src" / "flags.py").read_text(encoding="utf-8")
    look = ast.literal_eval(re.search(r"LOOKALIKE = (\[.*?\])\n", src, re.S).group(1))
    for a, b in look:
        if a not in names or b not in names: bad(f"flags: lookalike pair {a},{b} missing from names.json")

    wp = ROOT / "data" / "worksheet_packs.json"
    packs = json.loads(wp.read_text(encoding="utf-8"))["packs"] if wp.exists() else []
    errs.extend(worksheet_errors(packs))
    errs.extend(clue_errors(B.CLUES, names)); errs.extend(decoy_errors(B.CLOSE_DECOYS, B.EMOJI, B.ALSO_FITS))
    errs.extend(pack_choice_errors(packs))
    import find_it
    fe, fn = find_it.bank_errors(); errs.extend(fe); print(f"find it: {fn} puzzles checked, {len(find_it.OBJ)} drawn objects")
    lint, known = claims_lint.repo_errors(); errs.extend("claims: " + e for e in lint)
    print(f"claims lint: {len(lint)} errors, {len(known)} known lines in longform_quiz.py (quiz-longform-rebuild replaces them)")
    print(f"clues: {len(B.CLUES)} countries, emoji puzzles with wrong answers: {len(B.CLOSE_DECOYS)}")
    print(f"worksheet: {len(packs)} packs, {sum(len(p.get('questions', [])) for p in packs)} questions")

    import voice_check; v = voice_check.errors(voice_check.spoken("quiz")); errs.extend(v); print(f"voice: {len(v)} unchecked words in the quiz banks")
    print(f"emoji: {len(B.EMOJI)}, this-or-that: {len(B.THIS_OR_THAT)}, listfill: {sum(len(v[2]) for v in B.LISTFILL.values())}, flags: {len(names)}, lookalikes: {len(look)}, errors: {len(errs)}")
    for e in errs: print(" -", e)
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
