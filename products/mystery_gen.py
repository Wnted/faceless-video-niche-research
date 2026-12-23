"""Generator + solver for the Museum of True Oddities deduction cases (data/mysteries.json).

A case has n suspects, n rooms and n objects. Every suspect was in one room with one object, no two alike, and one
suspect is the culprit. A clue is an expression over names (suspect, room and object ids, plus "culprit"):
    ["same", a, b]   a and b belong to the same person        ["has", a, tag]   a's room or object carries the tag
    ["next", a, b]   a and b were in neighbouring rooms       ["left", a, b]    a was in a room left of b
    ["not", e] ["and", e, f] ["or", e, f] ["xor", e, f] ["if", e, f] ["iff", e, f]
    ["says", suspect, e]   the suspect states e. When a case has statements, exactly ONE speaker is mistaken.
verify() proves by checking every arrangement: exactly one solution, and no clue can be dropped without losing the answer.
steps() solves the way a person does: which smallest group of clues, added to the board so far, places something new?
Difficulty = the size of those groups (rate()). The published reasoning must follow these steps (check_case()).

  python products/mystery_gen.py --check              all cases in data/mysteries.json
  python products/mystery_gen.py --print [id]         printed text only, no answers (for blind solvers)
  python products/mystery_gen.py --make skeleton.json --seed 5 --tries 4000    new clue sets for a cast/rooms/objects skeleton
"""
import argparse, itertools, json, random, re, sys
from collections import Counter
from functools import lru_cache
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "mysteries.json"
CULPRIT = "culprit"
MAX_GROUP = 4  # most clues a single step may combine


@lru_cache(None)
def _space(n, statements):
    """All arrangements: R[w, room] = suspect index, O[w, object] = suspect index, C[w] = culprit, M[w] = mistaken speaker."""
    perms = list(itertools.permutations(range(n)))
    rows = [(r, o, c, m) for r in perms for o in perms for c in range(n) for m in (range(n) if statements else (0,))]
    return (np.array([x[0] for x in rows], np.int8), np.array([x[1] for x in rows], np.int8),
            np.array([x[2] for x in rows], np.int8), np.array([x[3] for x in rows], np.int8))


class Case:
    def __init__(self, case):
        self.case = case
        self.S, self.R, self.O = ([x["id"] for x in case[k]] for k in ("suspects", "rooms", "objects"))
        self.n = len(self.S)
        ids = self.S + self.R + self.O + [CULPRIT]
        if len(set(ids)) != len(ids) or not len(self.S) == len(self.R) == len(self.O): raise ValueError("ids must be unique, groups equal")
        self.exprs = [c["expr"] for c in case.get("clues", [])]
        self.speakers = [e[1] for e in self.exprs if e[0] == "says"]
        self.statements = case.get("statements", bool(self.speakers))
        self.r, self.o, self.c, self.m = _space(self.n, self.statements)
        self.where = np.argsort(self.r, axis=1)  # room position of each suspect
        self.holds = np.argsort(self.o, axis=1)
        self.tags = {x["id"]: set(x.get("tags", [])) for k in ("rooms", "objects") for x in case[k]}
        self.room_tags = set().union(*[self.tags[i] for i in self.R])
        self.pairs = ([(s, r) for s in self.S for r in self.R] + [(s, o) for s in self.S for o in self.O]
                      + [(r, o) for r in self.R for o in self.O] + [(CULPRIT, x) for x in self.S + self.R + self.O])
        self.marks = np.stack([self.who(a) == self.who(b) for a, b in self.pairs], 1)

    def who(self, ref):
        """Suspect index (per arrangement) that a name stands for."""
        if ref == CULPRIT: return self.c
        if ref in self.S: return np.full(len(self.c), self.S.index(ref), np.int8)
        return self.r[:, self.R.index(ref)] if ref in self.R else self.o[:, self.O.index(ref)]

    def pos(self, ref): return np.take_along_axis(self.where, self.who(ref)[:, None].astype(int), 1)[:, 0]

    def mask(self, e):
        k = e[0]
        if k == "same": return self.who(e[1]) == self.who(e[2])
        if k == "has":
            room = e[2] in self.room_tags
            ok = np.array([e[2] in self.tags[i] for i in (self.R if room else self.O)])
            if not ok.any() or ok.all(): raise ValueError(f"useless tag {e[2]}")
            return ok[np.take_along_axis(self.where if room else self.holds, self.who(e[1])[:, None].astype(int), 1)[:, 0]]
        if k == "next": return np.abs(self.pos(e[1]) - self.pos(e[2])) == 1
        if k == "left": return self.pos(e[1]) < self.pos(e[2])
        if k == "not": return ~self.mask(e[1])
        if k == "says": return self.mask(e[2]) ^ (self.m == self.S.index(e[1]))
        a, b = self.mask(e[1]), self.mask(e[2])
        return {"and": a & b, "or": a | b, "xor": a ^ b, "if": ~a | b, "iff": a == b}[k]

    def masks(self): return [self.mask(e) for e in self.exprs]

    def grids(self, w):
        """Distinct full answers (rooms, objects, culprit) among arrangements w; the mistaken speaker is not part of the answer."""
        i = np.flatnonzero(w)
        return {(*self.r[j].tolist(), *self.o[j].tolist(), int(self.c[j])) for j in i}

    def solution(self):
        g = self.grids(np.logical_and.reduce(self.masks()))
        if len(g) != 1: return None
        g = next(iter(g)); n = self.n
        return {"grid": {s: [self.R[g[:n].index(i)], self.O[g[n:2 * n].index(i)]] for i, s in enumerate(self.S)},
                "culprit": [self.S[g[-1]], self.R[g[:n].index(g[-1])], self.O[g[n:2 * n].index(g[-1])]]}

    def redundant(self):
        """Clues that can be removed while the full answer (who, where, with what, who did it) stays unique: must be empty."""
        ms = self.masks()
        return [i for i in range(len(ms)) if len(self.grids(np.logical_and.reduce(ms[:i] + ms[i + 1:] or [np.ones(len(self.c), bool)]))) == 1]

    def steps(self):
        """[{uses: clue numbers from 1, gives: [[a, b], ...] new matches, rules_out: [[a, b], ...]}] or None if stuck."""
        ms = self.masks(); known = np.ones(len(self.c), bool); out = []
        yes, no = np.zeros(len(self.pairs), bool), np.zeros(len(self.pairs), bool)
        while not yes[-(3 * self.n):].sum() == 3 or yes[:-(3 * self.n)].sum() < 3 * self.n:
            found = None
            for k in range(1, MAX_GROUP + 1):
                best = 0
                for g in itertools.combinations(range(len(ms)), k):
                    w = known & np.logical_and.reduce([ms[i] for i in g])
                    new = int((self.marks[w].all(0) & ~yes).sum())
                    if new > best: best, found = new, (g, w)
                if found: break
            if not found: return None
            g, w = found
            y, x = self.marks[w].all(0), ~self.marks[w].any(0)
            out.append({"uses": [i + 1 for i in g], "gives": [list(self.pairs[i]) for i in np.flatnonzero(y & ~yes)],
                        "rules_out": [list(self.pairs[i]) for i in np.flatnonzero(x & ~no)]})
            yes, no = y, x
            known = (self.marks[:, yes].all(1)) & ~(self.marks[:, no].any(1))
        return out


def rate(steps, n, statements=False):
    """Effort = sum of (clues combined in a step)^2, +2 for a 4x4 board, +4 when one witness is mistaken -> easy / medium / hard."""
    effort = sum(len(s["uses"]) ** 2 for s in steps) + (2 if n > 3 else 0) + (4 if statements else 0)
    return effort, "easy" if n == 3 and effort <= 8 else "medium" if effort <= 12 else "hard"


# ---------------- generator ----------------
def kind(e):
    inner = e[1] if e[0] == "not" else e
    k = e[0] if e[0] != "not" else "not-" + inner[0]
    return k + ("*" if CULPRIT in json.dumps(e) else "")


def candidates(c, sol, rng, statements):
    """True clues of every kind for the solution (and one false statement when statements are on)."""
    S, R, O = c.S, c.R, c.O; tags = sorted({t for v in c.tags.values() for t in v})
    names = S + R + O
    group = {**{x: "s" for x in S}, **{x: "r" for x in R}, **{x: "o" for x in O}}
    atoms = [["same", a, b] for a, b in itertools.combinations(names, 2) if group[a] != group[b]]
    atoms += [["has", a, t] for a in S for t in tags]
    atoms += [["has", a, t] for a in R + O for t in tags if (group[a] == "r") != (t in c.room_tags)]
    if c.case.get("corridor"):
        atoms += [[k, a, b] for k in ("next", "left") for a, b in itertools.permutations(S + O, 2)]
    cul = [["same", CULPRIT, x] for x in R + O] + [["has", CULPRIT, t] for t in tags]
    w = int(np.flatnonzero(np.logical_and.reduce([c.marks[:, c.pairs.index((a, b))] for s, (r, o) in sol["grid"].items() for a, b in ((s, r), (s, o))]
                                                 + [c.c == S.index(sol["culprit"][0])]))[0])
    val = {json.dumps(e): bool(c.mask(e)[w]) for e in atoms + cul}
    lit = lambda e: e if val[json.dumps(e)] else ["not", e]
    pool = [lit(e) for e in atoms if e[0] != "same" or not val[json.dumps(e)] or rng.random() < 0.25]
    pool += [lit(e) for e in cul if e[0] == "has" or val[json.dumps(e)] or rng.random() < 0.5] * 6
    for _ in range(160):
        a, b = rng.sample(atoms, 2); va, vb = val[json.dumps(a)], val[json.dumps(b)]
        if len({a[1], a[2]} & {b[1], b[2]}) == 0 and rng.random() < 0.7: continue
        if va != vb: pool.append(["xor", a, b])
        if va == vb: pool.append(["iff", a, b])
        if vb or not va: pool.append(["if", a, b])
    if statements:
        liar = rng.choice(S)
        for s in S * 8:
            e = rng.choice(atoms + cul[:0]); t = val[json.dumps(e)]
            if s in e and rng.random() < 0.6: continue
            pool.append(["says", s, e if t != (s == liar) else ["not", e]])
    return pool


def make(skel, seed, tries=3000, level=None):
    """Random clue sets for a skeleton until one is unique, has no spare clue and rates as `level`."""
    rng = random.Random(seed); level = level or skel["difficulty"]; st = bool(skel.get("statements"))
    lo, hi = skel.get("clue_range", {"easy": (3, 4), "medium": (4, 6), "hard": (5, 7)}[level])
    for _ in range(tries):
        base = Case({**skel, "clues": []})
        r, o = rng.sample(base.R, base.n), rng.sample(base.O, base.n)
        sol = {"grid": {s: [r[i], o[i]] for i, s in enumerate(base.S)}, "culprit": [rng.choice(base.S)]}
        pool = candidates(base, sol, rng, st); rng.shuffle(pool)
        picked, seen, spoke = [], Counter(), set()
        if st:  # one statement per suspect
            for s in base.S:
                x = next((e for e in pool if e[0] == "says" and e[1] == s), None)
                if x: picked.append(x); spoke.add(s)
            if len(spoke) < base.n: continue
        w = np.logical_and.reduce([base.mask(e) for e in picked] or [np.ones(len(base.c), bool)])
        for e in pool:
            k = kind(e)
            if e[0] == "says" or seen[k] >= 2: continue
            nw = w & base.mask(e)
            if nw.sum() == w.sum(): continue
            picked.append(e); seen[k] += 1; w = nw
            if len(base.grids(w)) == 1 or len(picked) > hi + 3: break
        if len(base.grids(w)) != 1: continue
        for e in rng.sample(picked, len(picked)):  # drop spare clues
            rest = [x for x in picked if x is not e]
            if rest and len(base.grids(np.logical_and.reduce([base.mask(x) for x in rest]))) == 1: picked = rest
        if not lo <= len(picked) <= hi or len({kind(e) for e in picked}) < min(3, len(picked)): continue
        if st and sum(e[0] == "says" for e in picked) < base.n: continue
        case = Case({**skel, "clues": [{"expr": e} for e in picked]})
        if case.redundant(): continue
        steps = case.steps()
        if not steps or not 2 <= len(steps) <= 7 or max(len(x["uses"]) for x in steps) > (2 if level == "easy" else 3): continue
        if rate(steps, case.n, st)[1] == level: yield {"clues": picked, "steps": steps, "solution": case.solution(), "rate": rate(steps, case.n, st)}


# ---------------- checks on the written cases ----------------
def load(path=DATA): return json.loads(Path(path).read_text(encoding="utf-8"))


def words_for(case):
    """id -> names that count as a mention in the text."""
    out = {CULPRIT: ["culprit"] + case.get("culprit_words", [])}
    for k in ("suspects", "rooms", "objects"):
        for x in case[k]: out[x["id"]] = [x["name"], x.get("short") or x["name"]] + x.get("alias", [])
    return out


def mentions(text, names): return any(re.search(r"(?<!\w)" + re.escape(n.lower()) + r"(?!\w)", text.lower()) for n in names)


def refs(e):
    if e[0] in ("same", "next", "left"): return {e[1], e[2]}
    if e[0] == "has": return {e[1]}
    if e[0] == "not": return refs(e[1])
    if e[0] == "says": return {e[1]} | refs(e[2])
    return refs(e[1]) | refs(e[2])


def tags_in(e):
    if e[0] == "has": return {e[2]}
    return set().union(set(), *[tags_in(x) for x in e[1:] if isinstance(x, list)])


def check_case(case):
    """Problems (empty list = the case is proven and its text follows the solver)."""
    p = []; c = Case(case); names = words_for(case); sol = c.solution()
    if sol is None: return ["not exactly one solution"]
    if sol != case["solution"]: p.append(f"stored solution differs from the solver: {sol}")
    if c.redundant(): p.append(f"spare clues: {[i + 1 for i in c.redundant()]}")
    steps = c.steps()
    if not steps: return p + ["solver needs too large a leap"]
    if rate(steps, c.n, c.statements)[1] != case["difficulty"]: p.append(f"rated {rate(steps, c.n, c.statements)}")
    mine = [{k: s[k] for k in ("uses", "gives")} for s in case["steps"]]
    if mine != [{k: s[k] for k in ("uses", "gives")} for s in steps]: p.append(f"reasoning differs from the solver's steps: {json.dumps(steps)}")
    for i, s in enumerate(case["steps"], 1):
        for pair in s["gives"]:
            for r in pair:
                if not mentions(s["text"], names[r]): p.append(f"step {i} text never names {r}")
        for u in s["uses"]:
            if not re.search(rf"\b(clue|clues)\b[^.]*\b{u}\b", s["text"], re.I): p.append(f"step {i} text does not cite clue {u}")
    for i, (s, x) in enumerate(zip(steps, case.get("short_steps", [])), 1):  # Shorts wording: same clues, same step, fewer names
        if any(not re.search(rf"\bclue {u}\b", x, re.I) for u in s["uses"]): p.append(f"short step {i} does not cite clue {s['uses']}")
        if not any(all(mentions(x, names[r]) for r in pair) for pair in s["gives"]): p.append(f"short step {i} states none of the solver's matches")
    labels = case.get("tags", {})
    for i, cl in enumerate(case["clues"], 1):
        for r in refs(cl["expr"]):
            if not mentions(cl["text"], names[r]): p.append(f"clue {i} text never names {r}")
        for t in tags_in(cl["expr"]):
            if not mentions(cl["text"], labels[t]["words"]): p.append(f"clue {i} text never says {t}")
    return p


def printed(case):
    """Exactly what a reader gets: no expressions, no steps, no answer."""
    lab = case.get("tags", {})
    tag = lambda x: "".join(f" ({lab[t]['label']})" for t in x.get("tags", []))
    L = [f"CASE {case['n']}: {case['title']}  [{case['difficulty']}]", "", case["story"], "",
         "PEOPLE: " + "; ".join(f"{x['name']}, {x['job']}" for x in case["suspects"]),
         ("ROOMS, in corridor order from left to right: " if case.get("corridor") else "ROOMS: ") + "; ".join(x["name"] + tag(x) for x in case["rooms"]),
         "THINGS: " + "; ".join(x["name"] + tag(x) for x in case["objects"]),
         "RULES: Each person was in a different room with a different thing. One person is the culprit."
         + (" Clues that quote a person are true except one: exactly one of the speakers is mistaken. All other clues are true. Being mistaken does not make someone the culprit." if case.get("statements") else ""), "", "CLUES"]
    L += [f"{i}. {c['text']}" for i, c in enumerate(case["clues"], 1)]
    return "\n".join(L + ["", "QUESTION: " + case["question"]])


def skeletons(case):
    """Sentence templates in a case: names, numbers and tag words blanked out."""
    sub = [n for v in words_for(case).values() for n in v] + [w for t in case.get("tags", {}).values() for w in t["words"]]
    sub = sorted(set(sub), key=len, reverse=True)
    texts = [case["story"], case.get("short_story", ""), *[c["text"] for c in case["clues"]], *case["hints"], *[s["text"] for s in case["steps"]], *case.get("short_steps", []), case["reveal"], case["fact"]]
    out = set()
    for t in texts:
        for s in re.split(r"(?<=[.!?])\s+", t):
            s = s.lower()
            for n in sub: s = re.sub(r"(?<!\w)" + re.escape(n.lower()) + r"(?!\w)", "_", s)
            s = re.sub(r"\b(the|a|an) _", "_", re.sub(r"\d+", "#", s)); s = re.sub(r"[^\w#' ]", "", s).strip()
            if s: out.add(s)
    return out


def repeats(cases, limit=3):
    n = Counter(s for c in cases for s in skeletons(c))
    return {s: k for s, k in n.items() if k > limit}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true"); ap.add_argument("--print", nargs="?", const="all", dest="show")
    ap.add_argument("--make"); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--tries", type=int, default=3000); ap.add_argument("--want", type=int, default=3)
    a = ap.parse_args()
    if a.make:
        skel = load(a.make)
        for x in itertools.islice(make(skel, a.seed, a.tries), a.want): print(json.dumps(x))
        return
    cases = load()["cases"]
    if a.show:
        print(("\n\n" + "=" * 60 + "\n\n").join(printed(c) for c in cases if a.show in ("all", c["id"]))); return
    bad = 0
    for c in cases:
        p = check_case(c); bad += bool(p); k = Case(c); st = k.steps() or []
        print(f"{c['n']:2} {c['id']:16} {c['difficulty']:6} effort {rate(st, k.n, k.statements)[0]:2} clues {len(c['clues'])} steps {len(st)} " + ("OK" if not p else "PROBLEMS: " + "; ".join(p)))
    r = repeats(cases)
    if r: bad += 1; print("repeated sentence templates:", r)
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
