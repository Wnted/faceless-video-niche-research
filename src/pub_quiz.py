"""Pub quiz long-form (16:9, 12 to 14.5 minutes): five rounds that look and play differently, a score moment after every round.

Why: docs/longform-demand-2026-12-24.md. On the one small channel that was looked at closely, quizzes of five different rounds
had a middle of about 17,300 views, plain lists of 50 questions 5,281. One channel, so this is a test and not a promise.
Timing: our 49-question quiz (bQq_ktoKkbQ, 11:54) was watched for 262 s on average, 37 % (15 views, state/videos_quiz_long.json).
YouTube gave no curve, so nobody knows the exact second. What the number does say: at 262 s that viewer had seen one kind of card,
19 times, 14 s each, after 16 s of title cards. Here question 1 is on screen in the first frame, a question in the first two
rounds takes less time than that, and the third game has started before 262 s (LEAVE_AT, tests/test_pub_quiz.py).

Everything comes from our own banks: data/original_trivia.json (the DONORS themes), the emoji packs in data/worksheet_packs.json,
data/flags_master.json and data/pub_quiz.json (true or false lines, odd one out rows). Used rows are kept in
state/used_pub_quiz.json; bank questions also count as used for the themed quiz. capacity() says how many episodes are left.

When: the Wednesday slot of longform-quiz on 30 December 2026 and then every second Wednesday (due(), longform_quiz.pub_turn), in place of
the episode that slot had, never on top of it. Any fault gives the slot back to the normal themed quiz. It stops by itself when the
themed quizzes do clearly better after 28 days (verdict(), docs/pub-quiz.md) or when a round has no new rows. By hand: special = pub.
CLI: python src/pub_quiz.py             episodes left per round and in all, the next dates
     python src/pub_quiz.py --verdict   the numbers after 28 days and what the rule says
"""
import contextlib, datetime as dt, functools, json, os, random, re, signal, subprocess, sys
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
import anim as A
import questions as Q
import quiz_theme as QT
from quiz_theme import shape, text_box, fit_lines, balanced, tick, cross
from render import font, tone, whoosh, pad, write_wav, GREEN, SR

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 1920, 1080, 24
BANK, USED = ROOT / "data" / "pub_quiz.json", "used_pub_quiz.json"
KIND = "pub"
FIRST, EVERY = dt.date(2026, 12, 30), 14   # first Wednesday slot, days between two pub quizzes
SLOT_H = 14                                # UTC hour of the slot (longform-quiz.yml); a late cron or catchup may run up to a day after it
VOICE = "af_heart"                         # one host for every pub quiz: the best-graded English voice (docs/quiz-design.md)
JUDGE_DAYS, JUDGE_SLACK = 28, 7            # numbers of a video count from the first daily report in this window of its age
LEAVE_AT = 262.0                 # s, average view of our 49-question quiz: the third game must have started by then
OLD_PACE = 14.0                  # s per question in that quiz
MIN_SEC, MAX_SEC = 720, 870      # the channel cannot upload over 15 minutes
# the last themes in quiz_theme.ORDER: a themed episode needs all 50 questions of its theme, so taking some here ends that theme
DONORS = ["History's Strange Moments", "Movies and TV", "Music", "Everyday Inventions", "Inventions and Everyday Things"]
INK, GOLD, RED = (18, 20, 40), (255, 205, 60), (214, 48, 60)

# key, name, points each, rule on the bridge card, spoken bridge
ROUNDS = [
    dict(key="quick", name="Quick Start", pts=1, rule="FOUR ANSWERS, A SHORT CLOCK", say="", ep=11, cols=((28, 74, 196), (12, 30, 96))),
    dict(key="emoji", name="Emoji Code", pts=1, rule="THE PICTURES SPELL ONE ANSWER", ep=12, cols=((255, 214, 74), (255, 150, 84)),
         say="Round two is Emoji Code. No more facts for a while. Read the pictures together and they spell one answer."),
    dict(key="odd", name="Odd One Out", pts=1, rule="THREE BELONG TOGETHER, ONE DOES NOT", ep=12, cols=((0, 128, 122), (0, 62, 78)),
         say="Round three, Odd One Out. You get four pictures. Three belong together, and you point at the one that doesn't."),
    dict(key="truth", name="True or False", pts=1, rule="ONE CLAIM, TWO WAYS TO GO", ep=12, cols=((22, 138, 82), (196, 44, 56)),
         say="Round four, True or False. I make a claim. You decide if you believe me."),
    dict(key="final", name="Beat the Choices", pts=3, rule="3 POINTS BEFORE THE CHOICES SHOW, 1 POINT AFTER", ep=8, cols=((16, 16, 24), (4, 4, 8)),
         say="Last round, and the hardest one. Say your answer before the choices show up and it's worth three points. "
             "With the choices on screen, only one.")]
SCORE_SAY = ["That was round one. How many of the {p} did you get?",
             "Codes cracked. How many out of {p}? Add them to round one.",
             "Three rounds done. How many odd ones did you spot, out of {p}?",
             "That's the last claim. How many did you call right, out of {p}? Write down your total, because the final can still turn it around."]
SCORE_TOP = ["ROUND ONE DONE", "CODES CRACKED?", "GOOD EYE?", "FOOLED YOU?"]
CLOCK = {"quick": {"easy": 3.0, "medium": 4.0, "hard": 5.0}, "emoji": {"easy": 4.0, "medium": 5.0, "hard": 6.0},
         "odd": {"easy": 5.0, "medium": 6.0, "hard": 7.0}, "truth": {"easy": 5.0, "medium": 5.0, "hard": 5.0},
         "final": {"easy": 6.0, "medium": 6.0, "hard": 6.0}}
OPEN = 8.0                       # final: seconds to answer before the choices show
ASK = {"food": "Which food?", "sport": "Which sport?", "job": "Which job?", "book": "Which book?", "saying": "Which saying?", "animal": "Which animal?",
       "movie": "Which movie?", "word": "Which word?", "character": "Which character?", "place": "Which place?"}
WHERE = {"africa": "Africa", "europe": "Europe", "south-america": "South America", "north-america": "North America", "south-asia": "Asia",
         "east-n-southeast-asia": "Asia", "central-asia": "Asia", "middle-east": "the Middle East", "australia-oceania": "Oceania"}
CENTRAL = {"pa", "gt", "bz", "hn", "sv", "ni", "cr"}   # one Factbook folder holds Central America and the Caribbean
LEVELS = ["easy", "medium", "hard"]
OPEN_BAD = re.compile(r"\bof these\b|^(Why|How did|How do) ", re.I)  # a question nobody can answer in a word without the choices


# ---------------- the banks ----------------
@functools.lru_cache(maxsize=1)
def bank():
    return json.loads(BANK.read_text(encoding="utf-8"))


@functools.lru_cache(maxsize=1)
def flags():
    import flag_longform
    return {f["code"]: f for f in flag_longform.master()["flags"]}


def region(code):
    """Region of a flag, from the Factbook folder its line was checked in."""
    r = re.search(r"/master/([^/]+)/", flags()[code]["source"][0]).group(1)
    return ("Central America" if code in CENTRAL else "the Caribbean") if r == "central-america-n-caribbean" else WHERE[r]


def state_path(): return Q.STATE.with_name(USED)


def load_used():
    p = state_path(); return set(json.loads(p.read_text(encoding="utf-8"))) if p.exists() else set()


def pools(used=None, bank_used=None):
    """{round key: [unused rows]}. A row has key, difficulty and what its round draws. Bank questions are shared by three rounds:
    those with a true or false line are kept for that round, and hard ones for the final."""
    if used is None:
        import worksheet_long as WL
        used = load_used() | WL.seen()  # emoji puzzles of a worksheet or picture episode in the last 60 days
    theme = Q.theme_pool(bank_used)
    qs = {q["id"]: q for t in DONORS for q in theme.get(t, []) if q["id"] not in bank()["skip"]}
    said = {s["id"] for s in bank()["statements"]}; out = {}
    out["quick"] = [dict(q, key=i) for i, q in qs.items() if i not in said and q["difficulty"] != "hard"]
    out["truth"] = [dict(qs[s["id"]], key=s["id"], claim=s["say"], true=s["true"], tell=s.get("tell", ""), label=s.get("label", "")) for s in bank()["statements"] if s["id"] in qs]
    out["final"] = [dict(q, key=i) for i, q in qs.items() if q["difficulty"] == "hard" and not OPEN_BAD.search(q["q"])]
    import quiz_formats as QF
    out["emoji"] = [dict(key=f"emoji:{c}:{a}", cat=c, emoji=em, answer=a, difficulty=d, options=[a] + list(w)) for c, em, a, d, w in QF.pack_puzzles()]
    odd = [dict(key="odd:" + "".join(r["emoji"]), kind="emoji", items=r["emoji"], at=len(r["emoji"]) - 1, answer=r["odd"], difficulty=r["level"],
                why=r["why"], ask="Which one is the odd one out?", hint=r["hint"]) for r in bank()["odd_pictures"]]
    odd += [dict(key="odd:" + "-".join(r["flags"]) + "+" + r["odd"], kind="flag", items=r["flags"] + [r["odd"]], at=3, answer=flags()[r["odd"]]["name"],
                 difficulty=r["level"], place=r["place"], why=f"The other three are in {r['place']}. This one is in {region(r['odd'])}.",
                 ask=f"Which country is not in {r['place']}?", say=f"{flags()[r['odd']]['name']}. It's in {region(r['odd'])}.", hint="") for r in bank()["odd_flags"]]
    out["odd"] = odd
    return {k: [r for r in v if r["key"] not in used] for k, v in out.items()}


def capacity(used=None, bank_used=None):
    """({round key: whole episodes left}, episodes left in all). No row comes twice."""
    p = pools(used, bank_used); left = {}
    for r in ROUNDS:
        n = len(p[r["key"]]) // r["ep"]
        if r["key"] == "truth": n = min(sum(x["true"] is v for x in p["truth"]) for v in (True, False)) // (r["ep"] // 2)
        if r["key"] == "odd": n = min(sum(x["kind"] == k for x in p["odd"]) for k in ("emoji", "flag")) // (r["ep"] // 2)
        left[r["key"]] = n
    return left, min(left.values())


def level_mix(rows, n):
    """How many easy, medium and hard rows to take, so that the last episode still has the same mix as the first."""
    have = [sum(r["difficulty"] == d for r in rows) for d in LEVELS]; exact = [n * h / max(1, sum(have)) for h in have]; out = [int(e) for e in exact]
    for j in sorted(range(3), key=lambda j: (out[j] - exact[j], j))[: n - sum(out)]: out[j] += 1
    return dict(zip(LEVELS, out))


def take(rows, n, rng, clash=lambda r: (), scarce=False):
    """n rows, easy to hard, no two of them with a shared clash word (an answer, a flag). Raises when the bank cannot.
    Rows that clash with many others go first, or the last episode would be left with nothing but those."""
    want = level_mix(rows, n); shared = Counter(w for r in rows for w in set(clash(r))) if scarce else {}
    for _ in range(60):
        mix = rng.sample(rows, len(rows)); got, seen = [], set()
        if scarce: mix.sort(key=lambda r: -max(shared[w] for w in clash(r)))
        for strict in (True, False):
            for r in mix:
                if len(got) == n: break
                if r in got or seen & set(clash(r)) or strict and sum(g["difficulty"] == r["difficulty"] for g in got) >= want[r["difficulty"]]: continue
                got.append(r); seen |= set(clash(r))
        if len(got) == n: return sorted(got, key=lambda r: LEVELS.index(r["difficulty"]))
    raise RuntimeError(f"only {len(rows)} unused rows left, {n} different ones needed")


def spread(rows, key):
    """The same rows, easy to hard as before, but two of one kind next to each other only when a level leaves no choice."""
    out = []
    for d in LEVELS:
        left = [r for r in rows if r["difficulty"] == d]
        while left:
            r = next((r for r in left if not out or r[key] != out[-1][key]), left[0]); left.remove(r); out.append(r)
    return out


def same_subject(rounds):
    """How many pairs of questions on one subject ("apart" in the bank) this episode holds."""
    keys = {r["key"] for rd in rounds for r in rd["rows"]}; return sum(set(pair) <= keys for pair in bank()["apart"])


def pick(rng, per=None, used=None, bank_used=None):
    """[{**round, rows}] for one episode, drawn again while two questions share a subject (at most 60 times, then the best draw)."""
    best = None
    for _ in range(60):
        got = draw_rounds(rng, per, used, bank_used); n = same_subject(got)
        if best is None or n < best[0]: best = (n, got)
        if not n: break
    return best[1]


def draw_rounds(rng, per=None, used=None, bank_used=None):
    """One draw of all five rounds. per: at most that many rows a round (test renders)."""
    p = pools(used, bank_used); out = []; n = {r["key"]: min(per or 99, r["ep"]) for r in ROUNDS}
    quick = spread(max((take(p["quick"], n["quick"], rng) for _ in range(8)), key=lambda rows: len({r["theme"] for r in rows})), "theme")
    emoji = take(p["emoji"], n["emoji"], rng, lambda r: r["options"])  # no answer is a wrong choice in another puzzle
    k = (n["odd"] + 1) // 2; odd = []
    for kind, m in (("emoji", k), ("flag", n["odd"] - k)):
        odd += take([r for r in p["odd"] if r["kind"] == kind], m, rng, lambda r: r["items"] if r["kind"] == "flag" else [r["answer"]], scarce=True)
    k = (n["truth"] + 1) // 2; truth = [r for v, m in ((True, k), (False, n["truth"] - k)) for r in take([x for x in p["truth"] if x["true"] is v], m, rng)]
    rng.shuffle(truth); truth.sort(key=lambda r: LEVELS.index(r["difficulty"]))
    final = spread(take(p["final"], n["final"], rng), "theme")
    return dress(dict(zip((r["key"] for r in ROUNDS), (quick, spread(emoji, "cat"), spread(odd, "kind"), truth, final))), rng)


def dress(rows, rng):
    """{round key: rows} -> the rounds of an episode. The right answer moves over A to D: never the same place twice in a row."""
    from quiz_formats import answer_slots
    out = []
    for r in ROUNDS:
        got = rows[r["key"]]; at = answer_slots(len(got), rng); out.append(dict(r, rows=[prepare(dict(x), r["key"], rng, a) for x, a in zip(got, at)]))
    return out


def planned(nr, used=None, bank_used=None):
    """The rounds of episode nr that were chosen and checked by hand ("planned" in the bank), or None: not planned. A row that another quiz used
    up in the meantime (the worksheets share the emoji packs) is swapped for one of the same kind and level; None only when there is none."""
    plan = bank().get("planned", [])
    if nr > len(plan): return None
    p = pools(used, bank_used); by = {k: {r["key"]: r for r in v} for k, v in p.items()}
    every = {k: {r["key"]: r for r in v} for k, v in pools(set(), set()).items()}; rng = random.Random(f"pub:{nr}"); mine = {i for e in plan for ids in e.values() for i in ids}; rows = {}
    for k, ids in plan[nr - 1].items():
        got = [by[k].get(i) for i in ids]
        for j, i in enumerate(ids):
            if got[j]: continue
            old = every[k].get(i); same = lambda r: old and all(r.get(f) == old.get(f) for f in ("difficulty", "kind", "true"))
            free = [r for r in p[k] if r["key"] not in mine and same(r) and not any(clashes(k, r, o) for o in got if o)]
            if not free: print(f"pub quiz {nr}: planned row {i} is gone or used and nothing can stand in, drawing the episode"); return None
            got[j] = rng.choice(free); mine.add(got[j]["key"]); print(f"pub quiz {nr}: {i} is used, {got[j]['key']} stands in")
        rows[k] = got
    out = dress(rows, rng)
    if same_subject(out): print(f"pub quiz {nr}: a stand-in shares a subject, drawing the episode"); return None
    return out


def clashes(key, a, b):
    """Two rows that draw_rounds would not put in one round either."""
    words = lambda r: set(r["options"] if key == "emoji" else r["items"] if key == "odd" and r["kind"] == "flag" else [r["answer"]] if key == "odd" else [r["key"]])
    return bool(words(a) & words(b))


def prepare(r, key, rng, at=None):
    """at: the place (0 to 3) of the right answer, None = anywhere."""
    r["cd"] = CLOCK[key][r["difficulty"]]
    if key == "truth": r["right"] = 0 if r["true"] else 1; return r
    if key == "odd": right, rest = r["items"][r["at"]], [x for k, x in enumerate(r["items"]) if k != r["at"]]
    else: right, rest = r["answer"], [x for x in r["options"] if x != r["answer"]]
    rng.shuffle(rest); r["right"] = rng.randrange(4) if at is None else at; rest.insert(r["right"], right); r["items" if key == "odd" else "show"] = rest; return r


def total_points(rounds): return sum(len(r["rows"]) * r["pts"] for r in rounds)


# ---------------- drawing: one look per round ----------------
def lay(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def backdrop(key, cols, seed):
    from longform_quiz import gradient
    rng = np.random.default_rng(seed)
    if key == "truth":  # two halves, green and red
        im = gradient(cols[0], tuple(int(c * .6) for c in cols[0]), rng); right = gradient(cols[1], tuple(int(c * .6) for c in cols[1]), rng)
        im.paste(right.crop((W // 2, 0, W, H)), (W // 2, 0)); ImageDraw.Draw(im).rectangle((W // 2 - 5, 0, W // 2 + 5, H), fill=(255, 255, 255)); return im
    if key == "final":  # a dark stage with one spotlight
        im = Image.new("RGB", (W, H), cols[1]); m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
        d.polygon([(W // 2 - 150, -40), (W // 2 + 150, -40), (W - 130, H), (130, H)], fill=70); d.ellipse((130, H - 190, W - 130, H + 150), fill=105)
        im.paste((92, 84, 150), (0, 0), m.filter(ImageFilter.GaussianBlur(60))); return im
    im = gradient(cols[0], cols[1], rng).convert("RGBA"); l = lay(); d = ImageDraw.Draw(l)
    if key == "quick":
        for x in range(-H, W, 240): d.polygon([(x, H), (x + 90, H), (x + 90 + 620, 0), (x + 620, 0)], fill=(255, 255, 255, 13))
    elif key == "emoji":
        for y in range(40, H, 110):
            for x in range(40 + (y // 110 % 2) * 55, W, 110): d.ellipse((x - 13, y - 13, x + 13, y + 13), fill=(255, 255, 255, 80))
    elif key == "odd":
        for x in range(0, W, 120): d.line((x, 0, x, H), fill=(255, 255, 255, 20), width=3)
        for y in range(0, H, 120): d.line((0, y, W, y), fill=(255, 255, 255, 20), width=3)
    return Image.alpha_composite(im, l).convert("RGB")


@functools.lru_cache(maxsize=64)
def flag_card(code, w, h):
    import flag_longform
    f = flag_longform.art(code); s = min(w / f.width, h / f.height); f = f.resize((round(f.width * s), round(f.height * s)), Image.LANCZOS)
    im = Image.new("RGBA", (f.width + 8, f.height + 8), (0, 0, 0, 0))
    if f.getextrema()[3][0] == 255: ImageDraw.Draw(im).rectangle((0, 0, im.width, im.height), fill=(40, 40, 56, 255))
    im.alpha_composite(f, (4, 4)); return im


def emoji_row(text, w, h):
    """The emojis next to each other, as large as the box allows."""
    import quiz_formats as QF
    chars = [c for c in text if c != "\ufe0f"]; gap = 46; size = int(min(h, (w - gap * (len(chars) - 1)) / len(chars)))
    im = Image.new("RGBA", (size * len(chars) + gap * (len(chars) - 1), size), (0, 0, 0, 0))
    for i, c in enumerate(chars):
        e = QF.emoji_img(c, size)
        if e is None: raise RuntimeError(f"no colour emoji for {c!r}: install fonts-noto-color-emoji")
        im.alpha_composite(e, (i * (size + gap) + (size - e.width) // 2, (size - e.height) // 2))
    return im


_scenes = iter(range(10 ** 9))


class Scene:
    def __init__(self, rounds, seed):
        self.rounds = rounds; self.flat = [(k, r) for k, rd in enumerate(rounds) for r in rd["rows"]]; self.n = len(self.flat)
        self.bg = [backdrop(r["key"], r["cols"], seed + k) for k, r in enumerate(rounds)]
        self.first = [1 + sum(len(r["rows"]) for r in rounds[:k]) for k in range(len(rounds))]
        self._c, self.u = {}, f"pub{next(_scenes)}"

    def keep(self, key, make):
        if key not in self._c:
            if len(self._c) > 30: self._c.clear(); A._scale_cache.clear(); A._alpha_cache.clear()
            self._c[key] = make()
        return self._c[key]

    def sp(self, im, cx, cy, *key): return A.Sprite(im, cx, cy, key=(self.u,) + key)

    def head(self, i):
        """Top line, the same place in every round: round and name, question of this round, five steps of progress."""
        k, _ = self.flat[i - 1]; rd = self.rounds[k]; im = self.bg[k].copy(); d = ImageDraw.Draw(im); j = i - self.first[k] + 1
        dark = rd["key"] == "emoji"; ink = INK if dark else (255, 255, 255)
        d.rounded_rectangle((60, 34, 188, 114), 26, fill=INK if dark else GOLD)
        d.text((124, 74), f"R{k + 1}", font=font("Black", 54), fill=GOLD if dark else INK, anchor="mm")
        d.text((216, 74), rd["name"].upper(), font=font("Black", 50), fill=ink, anchor="lm")
        d.text((W - 60, 74), f"{j} / {len(rd['rows'])}", font=font("Black", 54), fill=ink, anchor="rm")
        for s in range(len(self.rounds)):  # one step per round, the current one fills up
            x0 = 60 + s * 364; frac = 1.0 if s < k else j / len(rd["rows"]) if s == k else 0
            d.rounded_rectangle((x0, 130, x0 + 344, 142), 6, fill=(0, 0, 0) if not dark else (196, 116, 60))
            if frac: d.rounded_rectangle((x0, 130, x0 + max(12, int(344 * frac)), 142), 6, fill=INK if dark else GOLD)
        return im

    # ---- the pieces of a question. state: "ask", "on" (choices there) or "end" (answer)
    def fact(self, i, text, y=968, h=150, label=None):
        w, rows = 1720, 2; room = w - 84 - (ImageDraw.Draw(Image.new("L", (8, 8))).textlength(label, font=font("Black", 46)) + 78 if label else 0)
        if fit_lines(text, "Bold", 50, room, h - 20, 2)[0].size < 50: y, h, rows = 944, 198, 3  # a long line behind a long label: a taller strip, not smaller letters
        im = shape(w, h, 36, (255, 255, 255)); d = ImageDraw.Draw(im); x = 60
        if label:
            f = font("Black", 46); tw = d.textlength(label, font=f); d.rounded_rectangle((44, 16 + h / 2 - 42, 44 + tw + 60, 16 + h / 2 + 42), 26, fill=GOLD)
            d.text((44 + 30 + tw / 2, 16 + h / 2), label, font=f, fill=INK, anchor="mm"); x = 44 + tw + 60 + 34
        f, lines = fit_lines(text, "Bold", 50, w + 16 - x - 40, h - 20, rows); lines = balanced(text, f, w + 16 - x - 40, len(lines))
        for k, l in enumerate(lines): d.text((x, 16 + h / 2 + (k - (len(lines) - 1) / 2) * f.size * 1.16), l, font=f, fill=INK, anchor="lm")
        return self.sp(im, W / 2, y, "fact", i)

    def option(self, i, k, w, h, state, fill=(255, 255, 255), ink=INK, badge=GOLD, size=54, rows=1, top=False):
        """An answer with its letter. state: "on", "right" or "off"."""
        _, r = self.flat[i - 1]
        if state == "right": fill, ink, badge = GREEN, (255, 255, 255), (255, 255, 255)
        if state == "off": fill, ink, badge = (74, 76, 92), (176, 178, 190), (104, 106, 122)
        im = shape(w, h, 34, fill, (255, 255, 255) if state == "right" else None); d = ImageDraw.Draw(im); room = (w - 40, h - 118) if top else (w - 150, h - 20)
        s = min(fit_lines(o, "Black", size, *room, rows, 24)[0].size for o in r["show"])
        cx, cy = (16 + w // 2, 66) if top else (74, 16 + h // 2); d.ellipse((cx - 38, cy - 38, cx + 38, cy + 38), fill=badge)
        if state == "right": tick(d, cx, cy, 20, GREEN, 10)
        else: d.text((cx, cy + 1), "ABCD"[k], font=font("Black", 44), fill=INK if state == "on" else (60, 62, 76), anchor="mm")
        if top: text_box(im, (36, 108, w - 4, h + 6), r["show"][k], "Black", s, ink, rows, 24)
        else:
            f, lines = fit_lines(r["show"][k], "Black", s, *room, rows, 24)
            for j, l in enumerate(lines): d.text((132, cy + (j - (len(lines) - 1) / 2) * s * 1.12), l, font=f, fill=ink, anchor="lm")
        return im

    def st(self, r, k, end): return "on" if not end else "right" if k == r["right"] else "off"

    def quick(self, i, end):
        """Question on the left, answers in a column on the right."""
        r = self.flat[i - 1][1]; im = shape(860, 650, 44, (255, 255, 255)); d = ImageDraw.Draw(im)
        text_box(im, (76, 60, 816, 610), r["q"], "Black", 84, INK, 6, 44)
        out = [self.sp(im, 60 + 430, 200 + 325, "card", i)]
        return out + [self.sp(self.option(i, k, 880, 146, self.st(r, k, end), rows=2, size=56), 980 + 440, 200 + 73 + k * 168, "opt", i, k, end) for k in range(4)]

    def emoji(self, i, end):
        """A white cloud with huge pictures, answers in one row below."""
        r = self.flat[i - 1][1]; im = shape(1800, 520, 90, (255, 255, 255)); row = emoji_row(r["emoji"], 1560, 360 if len(r["emoji"].replace("\ufe0f", "")) < 4 else 330)
        im.alpha_composite(row, ((im.width - row.width) // 2, 16 + 104 + (392 - row.height) // 2)); d = ImageDraw.Draw(im); t = ASK[r["cat"]].upper(); f = font("Black", 52)
        tw = d.textlength(t, font=f); d.rounded_rectangle((im.width / 2 - tw / 2 - 44, 38, im.width / 2 + tw / 2 + 44, 116), 38, fill=INK)
        d.text((im.width / 2, 77), t, font=f, fill=GOLD, anchor="mm")
        out = [self.sp(im, W / 2, 180 + 260, "card", i)]
        return out + [self.sp(self.option(i, k, 432, 236, self.st(r, k, end), rows=2, size=54, top=True), 60 + 216 + k * 456, 838, "opt", i, k, end) for k in range(4)]

    def odd(self, i, end):
        """Four picture cards in a row; at the end three keep together and one steps out."""
        r = self.flat[i - 1][1]; im = shape(1800, 132, 36, (0, 44, 58)); text_box(im, (60, 16, 1780, 148), r["ask"], "Black", 62, (255, 255, 255), 1, 36)
        out = [self.sp(im, W / 2, 234, "ask", i)]
        import quiz_formats as QF
        for k, x in enumerate(r["items"]):
            hit = end and k == r["right"]; off = end and not hit
            c = shape(426, 500, 40, (255, 255, 255) if not off else (190, 206, 206), GOLD if hit else None); d = ImageDraw.Draw(c)
            p = flag_card(x, 372, 270) if r["kind"] == "flag" else QF.emoji_img(x.replace("\ufe0f", ""), 290)
            if p is None: raise RuntimeError(f"no colour emoji for {x!r}: install fonts-noto-color-emoji")
            c.alpha_composite(p, ((c.width - p.width) // 2, 16 + 40 + (300 - p.height) // 2)); cy = 16 + 420
            if hit: d.rounded_rectangle((36, cy - 62, c.width - 36, cy + 62), 28, fill=GREEN); text_box(c, (50, cy - 60, c.width - 50, cy + 60), r["answer"], "Black", 52, (255, 255, 255), 2, 28)
            elif end: text_box(c, (40, cy - 60, c.width - 40, cy + 60), flags()[x]["name"] if r["kind"] == "flag" else bank()["picture_names"][x.replace("\ufe0f", "")], "Black", 52, INK, 2, 28)
            elif not end:
                d.ellipse((c.width / 2 - 46, cy - 46, c.width / 2 + 46, cy + 46), fill=GOLD); d.text((c.width / 2, cy + 1), "ABCD"[k], font=font("Black", 54), fill=INK, anchor="mm")
            out.append(self.sp(c, 60 + 213 + k * 458, 330 + 250, "opt", i, k, end))
        return out

    def truth(self, i, end):
        """One claim over two halves of the screen; at the end the wrong half goes dark and the right one gets a green tick."""
        r = self.flat[i - 1][1]; im = shape(1560, 350, 50, (255, 255, 255)); text_box(im, (80, 40, 1512, 342), f"\u201c{r['claim'].replace(chr(34), chr(39))}\u201d", "Black", 82, INK, 3, 46)
        out = [self.sp(im, W / 2, 350, "card", i)]
        for k, (t, col) in enumerate((("TRUE", (12, 104, 58)), ("FALSE", (150, 24, 38)))):
            off = end and k != r["right"]; w, h = 760, 260; c = shape(w, h, 60, (58, 60, 74) if off else col, GOLD if end and not off else (255, 255, 255) if not off else None)
            d = ImageDraw.Draw(c); f = font("Black", 124); ink = (130, 132, 146) if off else (255, 255, 255); tw = d.textlength(t, font=f); x0 = 16 + (w - tw - 150) / 2; cy = 16 + h // 2
            (tick if k == 0 else cross)(d, x0 + 46, cy, 46 if k == 0 else 38, ink, 20); d.text((x0 + 150, cy), t, font=f, fill=ink, anchor="lm")
            if end and not off:  # the same green tick as in the other rounds: a correct FALSE is red with a cross of its own
                big = Image.new("RGBA", (c.width + 80, c.height + 80), (0, 0, 0, 0)); big.alpha_composite(c, (40, 40)); c = big; d = ImageDraw.Draw(c); x, y = c.width - 96, 96
                d.ellipse((x - 74, y - 74, x + 74, y + 74), fill=(255, 255, 255)); d.ellipse((x - 62, y - 62, x + 62, y + 62), fill=GREEN); tick(d, x, y, 32, (255, 255, 255), 16)
            out.append(self.sp(c, W / 4 + k * W / 2, 690, "opt", i, k, end))
        return out

    def final(self, i, state):
        """Black stage: first the question alone, then the choices, then the answer."""
        r = self.flat[i - 1][1]; im = Image.new("RGBA", (1700, 330), (0, 0, 0, 0)); text_box(im, (10, 0, 1690, 330), r["q"], "Black", 98, (255, 255, 255), 3, 50)
        out = [self.sp(im, W / 2, 360, "card", i)]; p = "3 POINTS" if state == "ask" else "1 POINT"
        if state != "end":
            c = shape(620, 110, 54, GOLD if state == "ask" else (120, 122, 150)); d = ImageDraw.Draw(c); d.text((c.width / 2, 16 + 56), p, font=font("Black", 70), fill=INK, anchor="mm")
            out.append(self.sp(c, W / 2, 600, "pts", i, state))
        if state == "ask": return out
        y = 780 if state == "on" else 700
        return out + [self.sp(self.option(i, k, 432, 220, self.st(r, k, state == "end"), fill=(44, 44, 66), ink=(255, 255, 255), rows=3, size=54, top=True), 60 + 216 + k * 456, y, "opt", i, k, state) for k in range(4)]

    # ---- one frame of question i, lt seconds into "ask", "count" or "end" (final: "ask" lasts until the choices show)
    def question(self, i, phase, lt):
        k, r = self.flat[i - 1]; key = self.rounds[k]["key"]; end = phase == "end"
        state = "end" if end else "on" if phase == "count" else "ask"
        draw = getattr(self, key); got = self.keep((i, state if key == "final" else end), lambda: draw(i, state if key == "final" else end))
        bg = self.keep(("head", i), lambda: self.head(i)); sp = [s.moved() for s in got]; no = len(sp) - (4 if key != "truth" else 2)
        if key == "final" and state == "ask": no = len(sp)
        if phase == "ask" and i > 1:
            for j, s in enumerate(sp):
                e = A.ease_out_cubic(A.prog(lt, 0.04 * j, 0.3)); s.alpha = 0.3 + 0.7 * e
                if key == "quick": s.dx = (1 - e) * (-90 if j == 0 else 90)
                elif key == "emoji": s.scale = A.lerp(0.86, 1, A.ease_out_back(A.prog(lt, 0.04 * j, 0.32)))
                elif key == "odd": s.dy = (1 - e) * (60 if j else -40)
                elif key == "truth": s.dx = (1 - e) * (0 if j == 0 else -160 if j == 1 else 160)
        elif phase == "count" and key == "final":
            for j in range(no, len(sp)): sp[j].scale = A.lerp(0.6, 1, A.ease_out_back(A.prog(lt, 0.05 * (j - no), 0.28)))
        elif end:
            s = sp.pop(no + r["right"]); s.scale = 1.02 + 0.07 * (1 - A.prog(lt, 0.12, 0.3)) * A.ease_out_cubic(A.prog(lt, 0, 0.12))
            if key == "odd": s.dy = -26 * A.ease_out_cubic(A.prog(lt, 0, 0.3))
            if key == "truth": s.scale -= 0.02
            sp.append(s); t = self.line(i)
            if t:
                e = A.ease_out_cubic(A.prog(lt, 0.15, 0.35)); f = self.keep(("fact", i), lambda: self.fact(i, t, label={"odd": "WHY", "truth": None if r.get("true") else (r.get("label") or r["answer"]).upper()}.get(key, "FACT") if key in ("quick", "final", "odd", "truth") else None))
                f = f.moved(0, (1 - e) * 80); f.alpha = e; sp.append(f)
        return A.compose(bg, sp)

    def line(self, i):
        """What the white strip says at the reveal. Nothing in the emoji round, its picture is the explanation."""
        k, r = self.flat[i - 1]; return "" if self.rounds[k]["key"] == "emoji" else r.get("why_short") or r["why"]

    def clock(self, base, i, el, cd, phase):
        """Every round has its own clock: bar, dots, bar with a hint, a bar over the two halves, a gold number."""
        k, r = self.flat[i - 1]; key = self.rounds[k]["key"]; im = base.copy(); d = ImageDraw.Draw(im); frac = max(0.0, 1 - el / cd); left = max(1, int(np.ceil(cd - el - 1e-6))); hot = cd - el <= 1
        if key == "final":
            col = GOLD if phase == "ask" else (190, 192, 214); y = 780 if phase == "ask" else 985; rad = 92 if phase == "ask" else 66
            d.ellipse((W / 2 - rad, y - rad, W / 2 + rad, y + rad), fill=(30, 30, 46)); d.arc((W / 2 - rad, y - rad, W / 2 + rad, y + rad), -90, -90 + 360 * frac, fill=RED if hot else col, width=14)
            d.text((W / 2, y + 2), str(left), font=font("Black", 110 if phase == "ask" else 74), fill=(255, 255, 255), anchor="mm"); return im
        if key == "emoji":
            n = 12; on = int(np.ceil(n * frac - 1e-6))
            for j in range(n):
                x = W / 2 + (j - (n - 1) / 2) * 74; d.ellipse((x - 22, 996 - 22, x + 22, 996 + 22), fill=(RED if hot else INK) if j < on else (255, 226, 160))
            return im
        y, x0, x1 = {"quick": (960, 60, 1700), "odd": (978, 60, 1700), "truth": (930, 260, 1520)}[key]
        if key == "odd" and r["hint"]:
            f = fit_lines(r["hint"], "Bold", 50, 900, 70, 1)[0]; d.text((60, y), r["hint"], font=f, fill=(255, 255, 255), anchor="lm"); x0 = 1040
        d.rounded_rectangle((x0, y - 22, x1, y + 22), 22, fill=(0, 0, 0))
        if frac > 0.02: d.rounded_rectangle((x0, y - 22, x0 + max(44, int((x1 - x0) * frac)), y + 22), 22, fill=RED if hot and key != "truth" else GOLD)
        d.ellipse((x1 + 36, y - 62, x1 + 160, y + 62), fill=(255, 255, 255)); d.text((x1 + 98, y + 1), str(left), font=font("Black", 76), fill=INK, anchor="mm")
        return im

    # ---- between the rounds
    def ladder(self, im, k, x0, y0, w, h):
        """Five columns, one per round, as high as the points it is worth; the finished ones are lit."""
        d = ImageDraw.Draw(im); pts = [len(r["rows"]) * r["pts"] for r in self.rounds]; n = len(pts); cw = (w - 24 * (n - 1)) / n; top = max(pts)
        for j, p in enumerate(pts):
            x = x0 + j * (cw + 24); hh = 90 + (h - 190) * p / top; y = y0 + h - 70 - hh; done = j <= k
            d.rounded_rectangle((x, y, x + cw, y0 + h - 70), 22, fill=GOLD if done else (70, 72, 98)); d.text((x + cw / 2, y + 46), str(p), font=font("Black", 60), fill=INK if done else (190, 192, 210), anchor="mm")
            d.text((x + cw / 2, y0 + h - 34), f"R{j + 1}", font=font("Black", 44), fill=(255, 255, 255), anchor="mm")

    def menu(self, lt, du):
        """After question 1: the five games side by side, each under its own step of the progress line, lit when the voice names it."""
        on = sum(lt >= du * a for a in MENU_AT)
        def base():
            im = Image.new("RGB", (W, H), (22, 24, 48)); d = ImageDraw.Draw(im); d.text((W / 2, 130), "5 ROUNDS, 5 GAMES", font=font("Black", 118), fill=(255, 255, 255), anchor="mm")
            t = f"{self.n} QUESTIONS   {total_points(self.rounds)} POINTS"; d.rounded_rectangle((W / 2 - 560, 890, W / 2 + 560, 1010), 60, fill=GOLD); d.text((W / 2, 950), t, font=font("Black", 66), fill=INK, anchor="mm"); return im
        def panel(k, lit):
            rd = self.rounds[k]; c = shape(344, 580, 36, tuple(int(x * 0.92) for x in rd["cols"][0]) if rd["key"] != "final" else (6, 6, 12), GOLD if rd["key"] == "final" and lit else None)
            ink = INK if rd["key"] == "emoji" else (255, 255, 255); e = icon(rd["key"], 250); c.alpha_composite(e, ((c.width - e.width) // 2, 60)); text_box(c, (26, 350, c.width - 26, 560), rd["name"].upper(), "Black", 60, ink, 3, 36)
            if not lit: c.alpha_composite(Image.composite(Image.new("RGBA", c.size, (22, 24, 48, 185)), Image.new("RGBA", c.size, (0, 0, 0, 0)), c.getchannel("A").point(lambda v: 255 if v > 200 else 0)))
            return c
        out = []
        for k in range(len(self.rounds)):
            lit = k < on; s = self.sp(self.keep(("panel", k, lit), lambda: panel(k, lit)), 60 + k * 364 + 172, 520, "menu", k, lit); s = s.moved()
            if lit: s.scale = 1 + 0.07 * (1 - A.prog(lt - du * MENU_AT[k], 0.12, 0.3)) * A.ease_out_cubic(A.prog(lt - du * MENU_AT[k], 0, 0.12))
            out.append(s)
        return A.compose(self.keep("menu", base), out)

    def score(self, k, lt):
        """After round k: how many, what that means, and the points so far."""
        rd = self.rounds[k]; p = len(rd["rows"]) * rd["pts"]; so = total_points(self.rounds[: k + 1])
        def draw():
            im = Image.new("RGB", (W, H), (22, 24, 48)); d = ImageDraw.Draw(im); d.rectangle((0, 0, W, 18), fill=tuple(rd["cols"][0]))
            d.text((90, 130), SCORE_TOP[k] if k < len(SCORE_TOP) else "ROUND DONE", font=font("Black", 92), fill=(255, 255, 255), anchor="lm")
            d.text((90, 240), f"How many out of {p}?", font=font("Bold", 64), fill=(214, 216, 236), anchor="lm")
            for j, (band, label) in enumerate(bands(p)):
                y = 330 + j * 132; d.rounded_rectangle((90, y, 900, y + 108), 30, fill=(255, 255, 255)); d.text((130, y + 54), band, font=font("Black", 60), fill=INK, anchor="lm"); d.text((860, y + 54), label, font=font("Bold", 50), fill=INK, anchor="rm")
            d.rounded_rectangle((90, 878, 900, 1000), 40, fill=GOLD); t = f"SO FAR: OUT OF {so}" if k else f"{total_points(self.rounds)} POINTS IN ALL"
            d.text((495, 939), t, font=fit_lines(t, "Black", 66, 760, 100, 1)[0], fill=INK, anchor="mm")
            self.ladder(im, k, 1010, 200, 820, 800); return im
        im = self.keep(("score", k), draw); return im if lt > 0.3 else Image.blend(Image.new("RGB", (W, H), (22, 24, 48)), im, A.ease_out_cubic(lt / 0.3))

    def bridge(self, k, lt):
        """The next round's own background, its name, its rule and a sign of the game."""
        rd = self.rounds[k]; dark = rd["key"] == "emoji"; ink = INK if dark else (255, 255, 255)
        def draw():
            under = [self.sp(shape(1740, 390, 60, INK), W / 2, 330, "bu", k)] if rd["key"] == "truth" else []  # the white line runs through the middle
            a = Image.new("RGBA", (W, 190), (0, 0, 0, 0)); d = ImageDraw.Draw(a); d.text((W / 2, 95), f"ROUND {k + 1}", font=font("Black", 96), fill=INK if dark else GOLD, anchor="mm")
            b = Image.new("RGBA", (W, 240), (0, 0, 0, 0)); d = ImageDraw.Draw(b); t = rd["name"].upper(); d.text((W / 2, 120), t, font=fit_lines(t, "Black", 180, 1700, 230, 1)[0], fill=ink, anchor="mm")
            c = shape(1560, 126, 60, (255, 255, 255)); text_box(c, (60, 18, 1530, 142), rd["rule"], "Black", 58, INK, 1, 30)
            return under + [self.sp(a, W / 2, 210, "ba", k), self.sp(b, W / 2, 390, "bb", k), self.sp(c, W / 2, 940, "bc", k), self.sp(sign(rd["key"]), W / 2, 680, "bs", k)]
        out = []
        for j, s in enumerate(self.keep(("bridge", k), draw)):
            e = A.ease_out_cubic(A.prog(lt, 0.18 * j, 0.4)); s = s.moved(0, (1 - e) * 70); s.alpha = e; out.append(s)
        return A.compose(self.bg[k], out)

    def outro(self):
        """Final table on the left; the right half stays empty for the end-screen videos (set by hand in YouTube Studio)."""
        im = Image.new("RGB", (W, H), (22, 24, 48)); d = ImageDraw.Draw(im); tot = total_points(self.rounds)
        d.text((500, 120), f"OUT OF {tot}", font=font("Black", 104), fill=(255, 255, 255), anchor="mm")
        for j, (band, label) in enumerate(QT.score_bands(tot)):
            y = 215 + j * 118; d.rounded_rectangle((80, y, 920, y + 98), 46, fill=(255, 255, 255)); d.text((124, y + 49), band, font=font("Black", 56), fill=INK, anchor="lm"); d.text((880, y + 49), label, font=font("Bold", 50), fill=INK, anchor="rm")
        d.rounded_rectangle((80, 828, 920, 932), 50, fill=GOLD); d.text((500, 880), "COMMENT YOUR SCORE", font=font("Black", 56), fill=INK, anchor="mm")
        d.text((500, 990), "Which round was your best?", font=font("Bold", 48), fill=(255, 255, 255), anchor="mm"); return im


def bands(p):
    """Four bands over the points of one round."""
    c = [0, round(p * .4), round(p * .7), max(round(p * .9), round(p * .7) + 1), p + 1]
    return [(f"{a}-{b - 1}" if b - 1 > a else str(a), t) for a, b, t in zip(c, c[1:], ("Warming up", "Solid", "Strong", "Unstoppable")) if b > a]


def icon(key, size, pair=("\U0001f9e9", "\U0001f50d")):
    """A square sign of one game (menu card): question mark, two emojis, four tiles, tick and cross, the 3 of the final."""
    import quiz_formats as QF
    im = Image.new("RGBA", (300, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if key == "quick": d.text((150, 150), "?", font=font("Black", 300), fill=(255, 255, 255), anchor="mm")
    elif key == "emoji":
        for c, x, y in zip(pair, (0, 120), (0, 120)): e = QF.emoji_img(c, 180); im.alpha_composite(e, (x, y))
    elif key == "odd":
        for j in range(4):
            x, y = 30 + j % 2 * 130, 30 + j // 2 * 130
            if j == 2: d.ellipse((x, y, x + 110, y + 110), fill=GOLD)
            else: d.rounded_rectangle((x, y, x + 110, y + 110), 18, fill=(255, 255, 255))
    elif key == "truth": tick(d, 95, 80, 66, (255, 255, 255), 30); cross(d, 205, 220, 56, (255, 255, 255), 30)
    else: d.text((150, 150), "3", font=font("Black", 300), fill=GOLD, anchor="mm")
    return im.resize((size, size), Image.LANCZOS)


def sign(key):
    """A small picture of the game for its bridge card."""
    im = Image.new("RGBA", (1100, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if key == "emoji": r = emoji_row("\U0001f9e9\U0001f50d\U0001f4a1", 900, 250); im.alpha_composite(r, ((1100 - r.width) // 2, 25))
    elif key == "odd":
        for k in range(4):
            x = 100 + k * 240; hit = k == 2; d.rounded_rectangle((x, 40 - 24 * hit, x + 190, 230 - 24 * hit), 40, fill=GOLD if hit else (255, 255, 255))
            if hit: d.ellipse((x + 45, 61, x + 145, 161), fill=INK)
            else: d.rectangle((x + 50, 90, x + 140, 180), fill=(0, 96, 100))
    elif key == "truth": tick(d, 330, 150, 110, (255, 255, 255), 44); cross(d, 790, 150, 90, (255, 255, 255), 44)
    elif key == "final":
        for x, t, s, col in ((330, "3", 280, GOLD), (790, "1", 190, (150, 152, 180))): d.text((x, 150), t, font=font("Black", s), fill=col, anchor="mm")
        d.polygon([(500, 118), (590, 118), (590, 84), (660, 150), (590, 216), (590, 182), (500, 182)], fill=(255, 255, 255))
    return im


# ---------------- timeline ----------------
def ask_line(key, r):
    if key == "truth": return r["claim"]
    if key == "emoji": return ASK[r["cat"]]
    return r["ask"] if key == "odd" else r["q"]


def say_line(key, r):
    """What the voice says at the reveal. True or False: a true claim gets its why line, a false one what is right instead (the why line
    is on screen). The final: the fact only where a short checked line exists. Round one: the answer alone."""
    a = r["answer"].rstrip(".")
    if key == "truth": return f"True. {r.get('why_short') or r['why']}" if r["true"] else f"False. {r['tell']}"
    if key == "odd": return r.get("say") or f"{a}. {r['why']}"  # flags: the strip on screen has the whole sentence
    return a + ("!" if key == "emoji" else ".") + (" " + r["why_short"] if r.get("why_short") and key == "final" else "")


def timeline(rounds, voice, tts):
    """(segments, clips, chapters, seconds). Segment = (start, length, kind, data), clip = (start, samples)."""
    segs, clips, chapters, t, i = [], [], [], 0.0, 0
    n, tot = sum(len(r["rows"]) for r in rounds), total_points(rounds)
    def say(text, at): a = tts(text, voice); clips.append((at, a)); return at + len(a) / SR
    def ticks(at, cd, m):
        for s in range(1, min(m, int(cd)) + 1): clips.append((at + cd - s, tone([1500], 0.05, 70, 0.2)))
    for k, rd in enumerate(rounds):
        key = rd["key"]
        if k:
            clips.append((t, tone([523, 659, 784], 0.8, 5, 0.25))); end = say(SCORE_SAY[min(k - 1, 3)].format(p=len(rounds[k - 1]["rows"]) * rounds[k - 1]["pts"]), t + 0.45)
            du = max(8.0, end - t + 1.6); segs.append((t, du, "score", k - 1)); t += du
            chapters.append((t, f"Round {k + 1}: {rd['name']}")); clips.append((t, whoosh(0.4))); du = say(rd["say"], t + 0.4) + 0.6 - t; segs.append((t, du, "bridge", k)); t += du
        else: chapters.append((0.0, f"Round 1: {rd['name']}"))
        for r in rd["rows"]:
            i += 1
            if i > 1: clips.append((t, whoosh(0.25, 0.13)))
            spoken = say(ask_line(key, r), t + (0.05 if i == 1 else 0.2)) - t
            if key == "final":  # the first clock runs while the question stands alone
                du = spoken + 0.2; segs.append((t, du, "ask", i)); t += du; ticks(t, OPEN, 3); segs.append((t, OPEN, "open", i)); t += OPEN; clips.append((t, whoosh(0.3)))
            elif key == "emoji": segs.append((t, 0.5, "ask", i)); t += 0.5  # the pictures are the question: the clock starts at once
            else: segs.append((t, spoken + 0.15, "ask", i)); t += spoken + 0.15
            ticks(t, r["cd"], 3); segs.append((t, r["cd"], "count", i)); t += r["cd"]
            clips.append((t, tone([880, 1320, 1760], 0.7, 6, 0.28))); end = say(say_line(key, r), t + 0.2)
            shown = "" if key == "emoji" else r.get("why_short") or r["why"]
            read = min(4.0, max(2.0, len(shown.split()) * 0.25)) + 0.4 if shown else 0
            du = max(1.5, end - t + 0.45, read); segs.append((t, du, "end", i)); t += du
            if i == 1:
                clips.append((t, whoosh(0.3))); du = say(MENU_SAY, t + 0.1) + 0.3 - t; segs.append((t, du, "menu", None)); t += du
    chapters.append((t, "Final score"))
    end = say(f"That's it. The final was worth up to {len(rounds[-1]['rows']) * rounds[-1]['pts']} points. Add up your {len(rounds)} rounds. How many did you get, out of {tot}?", t + 0.4)
    a = tts("Tell us your total in the comments, and which round was your best.", voice)
    du = max(20.0, end - t + 0.6 + len(a) / SR + 0.6); clips.append((t + du - 0.6 - len(a) / SR, a)); segs.append((t, du, "outro", None)); t += du
    return segs, clips, chapters, t


def third_game(segs, rounds):
    """Second at which the first question of round three is on screen."""
    first = 1 + sum(len(r["rows"]) for r in rounds[:2]); return next(s[0] for s in segs if s[2] == "ask" and s[3] == first)


MENU_SAY = "One point if you had it. Next: emoji codes, odd one out, true or false, and a final worth three points an answer. Keep score!"
MENU_AT = (0.0, 0.24, 0.38, 0.5, 0.64)   # share of the menu line at which each panel lights up, about when the voice names that round


def frame(sc, seg, lt):
    """The picture lt seconds into a segment, and whether it still moves."""
    _, du, kind, data = seg
    if kind == "score": return sc.score(data, lt), lt < 0.35
    if kind == "bridge": return sc.bridge(data, lt), lt < 1.2
    if kind == "outro": return sc.outro(), False
    if kind == "menu": return sc.menu(lt, du), lt < du * MENU_AT[-1] + 0.5
    r = sc.flat[data - 1][1]
    if kind == "end": return sc.question(data, "end", lt), lt < 0.7
    final = sc.rounds[sc.flat[data - 1][0]]["key"] == "final"
    if kind == "ask": return sc.clock(sc.question(data, "ask", lt), data, 0, OPEN if final else r["cd"], "ask"), lt < 0.7
    base = sc.keep(("still", data, kind), lambda: sc.question(data, "ask" if kind == "open" else "count", 9.0)) if lt >= 0.6 or kind == "open" else sc.question(data, "count", lt)
    return sc.clock(base, data, lt, du, "ask" if kind == "open" else "count"), True


def still_at(sc, segs, t):
    """The frame at second t (for the tests and for looking at a transition)."""
    s = next(x for x in reversed(segs) if x[0] <= t + 1e-6); return frame(sc, s, max(0.0, t - s[0]))[0]


def frames(sc, segs, total):
    held, si = None, -1
    for fi in range(int(total * FPS)):
        t = fi / FPS
        while si + 1 < len(segs) and t >= segs[si + 1][0] - 1e-6: si += 1; held = None
        if held is None:
            im, moves = frame(sc, segs[si], max(0.0, t - segs[si][0])); raw = im.tobytes()
            if not moves: held = raw
            yield raw
        else: yield held


def build(rounds, voice, out_path, tts, seed):
    """Render the episode. Returns (seconds, chapters, segments)."""
    import flag_longform
    segs, clips, chapters, total = timeline(rounds, voice, tts)
    audio = pad(total + 1, np.random.default_rng(seed)) * 0.7
    for at, a in clips:
        s = int(at * SR); e = min(len(audio), s + len(a)); audio[s:e] += a[: e - s]
    wav = Path(out_path).with_suffix(".wav"); write_wav(wav, audio[: int(total * SR)] * 0.9)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
                          "-af", flag_longform.loudness(wav), "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out_path)], stdin=subprocess.PIPE)
    try:
        for raw in frames(Scene(rounds, seed), segs, total): p.stdin.write(raw)
        p.stdin.close(); p.wait()
    finally:
        if p.poll() is None: p.kill(); p.wait()
        wav.unlink(missing_ok=True)
    if p.returncode: raise RuntimeError("ffmpeg failed")
    check_file(out_path, total)
    return total, chapters, segs


def check_file(path, total):
    """Raises when the finished file is not a whole video with a voice in it, so that the themed quiz takes the slot."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    got = {k: float(v) for k, _, v in (l.strip().partition(",") for l in r.stdout.splitlines()) if re.fullmatch(r"[\d.]+", v)}
    if set(got) != {"video", "audio"} or max(abs(v - total) for v in got.values()) > 1.5: raise RuntimeError(f"broken file: {got}, {total:.1f} s planned")
    v = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.search(r"mean_volume: (-?[\d.]+) dB", v)
    if not m or float(m[1]) < -32: raise RuntimeError(f"no sound in the file: {m and m[0]}")


@contextlib.contextmanager
def time_limit(sec=45 * 60):
    """A hanging render ends in an error after 45 of the job's 90 minutes: enough time left for the themed quiz."""
    if not hasattr(signal, "SIGALRM"): yield; return
    def stop(*_): raise TimeoutError(f"pub quiz took longer than {sec / 60:.0f} minutes")
    old = signal.signal(signal.SIGALRM, stop); signal.alarm(sec)
    try: yield
    finally: signal.alarm(0); signal.signal(signal.SIGALRM, old)


# ---------------- when, and when not any more ----------------
def slot_start(now):
    """The Wednesday slot this run belongs to, or None. A run counts for it from 1 h before the cron time to 23 h after it."""
    t = now - dt.timedelta(hours=SLOT_H - 1); day = t.date(); n = (day - FIRST).days
    return dt.datetime(day.year, day.month, day.day, SLOT_H - 1, tzinfo=dt.timezone.utc) if n >= 0 and n % EVERY == 0 else None


def is_pub(m): return (m.get("arms") or {}).get("lq_len") == KIND


def due(now, made):
    """True when the running slot is a pub quiz slot that has no pub quiz yet, the banks hold a whole episode and the rule says go on."""
    slot = slot_start(now)
    if slot is None or any(is_pub(m) and dt.datetime.fromisoformat(m["created"]) >= slot for m in made): return False
    if not capacity()[1]: print("pub quiz: its turn, but a round has no new rows left (python src/pub_quiz.py): normal episode"); return False
    try: say, why = verdict()
    except Exception as e: say, why = "wait", f"numbers not read ({str(e)[:120]})"
    print(f"pub quiz rule: {say}, {why}"); return say != "stop"


def results(videos, hist):
    """{"pub": [...], "themed": [...]}: (title, views, minutes watched) of every quiz that reached 28 days, both from the first daily
    report (state/report_history.json) in which it was 28 to 35 days old, so that every video is measured at the same age. A report without
    the minutes of a video that was viewed (YouTube Analytics did not answer) does not count: the next day is taken, else the video is left out."""
    out = {"pub": [], "themed": []}
    for v in videos:
        arms = v.get("arms") or {}; kind = "pub" if is_pub(v) else "themed" if arms.get("quiz_theme") else None
        if not kind or v.get("dead") or not v.get("published"): continue
        day = dt.datetime.fromisoformat(v["published"]).date()
        for n in range(JUDGE_DAYS, JUDGE_DAYS + JUDGE_SLACK + 1):
            snap = hist.get((day + dt.timedelta(days=n)).isoformat()) or {}; views = (snap.get("quiz_long") or {}).get(v["id"])
            mins = (snap.get("_watch_quiz_long") or {}).get(v["id"], None if views else 0.0)
            if views is None or mins is None: continue
            out[kind].append((v.get("title", v["id"]), views, mins)); break
    return out


def verdict(videos=None, hist=None):
    """(go | stop | wait, reason). Middle views and middle minutes watched at 28 days, pub quizzes against themed quizzes.
    Two of each are needed. Two or three pub quizzes: stop only when BOTH numbers are under two thirds of the themed ones (so few
    videos differ that much by chance). From four on: stop when both are lower at all. Otherwise it goes on."""
    read = lambda n: json.loads((ROOT / "state" / n).read_text(encoding="utf-8"))
    got = results(read("videos_quiz_long.json") if videos is None else videos, read("report_history.json") if hist is None else hist)
    p, t = got["pub"], got["themed"]
    if len(p) < 2 or len(t) < 2: return "wait", f"{len(p)} pub and {len(t)} themed quizzes have their {JUDGE_DAYS} days, two of each are needed"
    mid = lambda rows, k: float(np.median([r[k] for r in rows])); share = 1.0 if len(p) >= 4 else 2 / 3
    pv, pm, tv, tm = mid(p, 1), mid(p, 2), mid(t, 1), mid(t, 2)
    nums = f"{len(p)} pub quizzes: middle {pv:.0f} views, {pm:.0f} min; {len(t)} themed: {tv:.0f} views, {tm:.0f} min"
    return ("stop" if pv < share * tv and pm < share * tm else "go"), nums


# ---------------- texts and thumbnail ----------------
# The names of the games stand in the title: on the one small channel with quizzes of this kind (docs/pub-quiz.md) every title does that.
TITLES = ["Pub Quiz in 5 Rounds: Emoji Codes, Odd One Out, True or False + More", "Pub Quiz Night: 5 Rounds of Emoji Codes, Flags and True or False",
          "Pub Quiz: {n} Questions, 5 Different Games (Emojis, Flags, True or False)"]
THUMB_LINE = "5-ROUND PUB QUIZ"
ART = {"\u2694": "crossed_swords", "\U0001f54a": "dove", "\U0001f577": "spider", "\U0001f981": "lion", "\U0001f418": "elephant", "\U0001f419": "octopus",
       "\U0001f989": "owl", "\U0001f355": "pizza", "\U0001f354": "hamburger", "\U0001f451": "crown", "\U0001f525": "fire", "\U0001f9c0": "cheese_wedge", "\U0001f353": "strawberry"}


def art(ch, size):
    """A large picture of one emoji: the drawn set of the other quiz thumbnails where it has it, else the emoji font."""
    import quiz_formats as QF, thumbs
    f = ART.get(ch) and thumbs.find_subject(f"quiz/{ART[ch]}")
    if not f: return QF.emoji_img(ch, size)
    im = Image.open(f).convert("RGBA"); im = im.crop(im.getchannel("A").getbbox()); s = size / max(im.size)
    return im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)


def thumb_puzzle(rounds):
    """Two emojis of a puzzle that really is in this episode, for the thumbnail: not a hard one, drawn pictures first."""
    rows = [r for rd in rounds if rd["key"] == "emoji" for r in rd["rows"]]; two = lambda r: [c for c in r["emoji"] if c != "\ufe0f"]
    ok = [r for r in rows if len(two(r)) == 2] or rows
    return two(max(ok, key=lambda r: (sum(c in ART for c in two(r)), r["difficulty"] == "medium", r["difficulty"] == "easy")))[:2]


def thumbnail(path, pair=("\u2694", "\U0001f54a")):
    """1280x720: picture + picture = ?, a code from round two that can be solved on the spot, over one line of words."""
    w, h = 1280, 720; im = Image.new("RGB", (w, h), (20, 22, 52)); d = ImageDraw.Draw(im); t, y0 = 376, 30; xs = (30, 452, 874)
    for x, col in zip(xs, ((222, 44, 62), (30, 150, 236), (128, 78, 232))): d.rounded_rectangle((x, y0, x + t, y0 + t + 14), 44, fill=col)
    for ch, x in zip(pair, xs):
        e = art(ch, 320); im.paste(e, (x + (t - e.width) // 2, y0 + 7 + (t - e.height) // 2), e)
    d.text((xs[2] + t / 2, y0 + t / 2 + 4), "?", font=font("Black", 400), fill=GOLD, anchor="mm", stroke_width=10, stroke_fill=INK)
    for c, a, b in (("+", 0, 1), ("=", 1, 2)):
        x = (xs[a] + t + xs[b]) / 2; d.ellipse((x - 58, y0 + 137, x + 58, y0 + 253), fill=(255, 255, 255)); d.text((x, y0 + 193), c, font=font("Black", 104), fill=INK, anchor="mm")
    f = fit_lines(THUMB_LINE, "Black", 190, 1220, 220, 1)[0]; d.text((w / 2, 566), THUMB_LINE, font=f, fill=(255, 255, 255), anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
    im.save(path, quality=92)


def description(rounds, chapters, ts):
    n = sum(len(r["rows"]) for r in rounds); src = QT.sources([{"qs": r["rows"]} for r in rounds if r["key"] in ("quick", "truth", "final")])
    return (f"A pub quiz for your sofa: {n} questions in {len(rounds)} rounds, and every round is a different game. "
            "Quick questions, emoji codes, odd one out, true or false, and a final where an answer before the choices show is worth three points. "
            f"Keep score (up to {total_points(rounds)} points) and tell us your total!\n\nChapters:\n" + "\n".join(f"{ts(s)} {l}" for s, l in chapters)
            + "\n\nPlay it with friends: pause after each round and compare."
            + (f"\n\nWe wrote these questions ourselves. The facts in the quick questions, the claims and the final were checked against published pages, including {', '.join(src)}." if src else "")
            + "\nWhich question is easy or hard is our own estimate. Flag drawings: github.com/hampusborgos/country-flags (public domain)."
              " Emoji: Noto Color Emoji (Google, SIL Open Font License).\n\n#pubquiz #quiz #trivia #quizwithanswers #familygamenight")


def make(a, seed, rng, ep, made, made_p, out, now):
    """One episode. Raises on any fault and has then changed no state: by hand the run fails, in its own slot the themed quiz takes over."""
    from longform_quiz import ts
    from make_video import tts_factory
    left, episodes = capacity(); print(f"pub quiz: {episodes} episode(s) left without repeats {left}")
    if not episodes: raise SystemExit("pub quiz: the banks do not hold a whole new episode, write more first (python src/pub_quiz.py)")
    nr = 1 + sum(map(is_pub, made)); full = a.per_round is None
    rounds = full and planned(nr) or pick(random.Random(f"pub:{nr}"), a.per_round)  # own draw per episode: a retry after a dead run takes the same questions
    test = a.per_round is not None; voice = VOICE; raw, memo = tts_factory(1.1), {}
    def tts(text, v):
        if (text, v) not in memo: memo[(text, v)] = raw(text, v)
        return memo[(text, v)]
    segs, _, _, est = timeline(rounds, voice, tts); n = sum(len(r["rows"]) for r in rounds)
    print(f"pub plan: {n} questions = {est:.0f} s, round three starts at {third_game(segs, rounds):.0f} s, voice {voice}")
    if not test and not MIN_SEC <= est <= MAX_SEC: raise SystemExit(f"{est:.0f} s is outside {MIN_SEC}-{MAX_SEC} s")
    stamp = now.strftime("%Y%m%d-%H%M"); mp4, jpg = out / f"longquiz-pub-{stamp}.mp4", out / f"longquiz-pub-{stamp}.jpg"
    dur, chapters, segs = build(rounds, voice, mp4, tts, seed); thumbnail(jpg, thumb_puzzle(rounds))
    title = TITLES[(nr - 1) % len(TITLES)].format(n=n, p=total_points(rounds))
    arms = {"lq_len": KIND, "format": "longform_native", "theme": KIND, "voice": voice, "thumb_style": KIND}  # own values: no bandit arm
    keys = [r["key"] for rd in rounds for r in rd["rows"]]
    meta = {"file": mp4.name, "thumbnail": jpg.name, "title": title, "alt_title": f"5 Round Quiz Night: {n} Questions With Answers", "description": description(rounds, chapters, ts),
            "category": "Trivia", "seed": seed, "arms": arms, "duration": round(dur, 1), "rounds": [r["name"] for r in rounds], "question_ids": keys,
            "segments": [[round(s, 2), round(d, 2), k, x] for s, d, k, x in segs] if os.environ.get("DRY") == "true" or test else [],
            "tags": ["pub quiz", "pub quiz questions and answers", "quiz night", "trivia quiz", "emoji quiz", "odd one out", "true or false quiz",
                     "general knowledge quiz", "quiz with answers", "family game night", "quiz"],
            "tiktok_caption": f"5 rounds, {total_points(rounds)} points. #pubquiz #quiz #trivia"}
    (out / f"longquiz-pub-{stamp}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    import worksheet_long as WL
    if hasattr(signal, "SIGALRM"): signal.alarm(0)  # the video is done: the time limit must not strike between two state files
    p = state_path(); files = [WL.seen_path(), Q._original_state(), p, made_p]; before = {f: f.read_bytes() if f.exists() else None for f in files}
    try: save_state(WL, rounds, keys, now, made, made_p, dict(ep=ep, title=title, arms=arms, created=now.isoformat()))
    except Exception:  # all of it or nothing
        for f, b in before.items(): f.unlink(missing_ok=True) if b is None else f.write_bytes(b)
        raise
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "title": title}, ensure_ascii=False)); return meta


def save_state(WL, rounds, keys, now, made, made_p, entry):
    WL.mark_seen([r["key"] for rd in rounds for r in rd["rows"] if rd["key"] == "emoji"], now.date())  # the worksheet episodes draw from the same emoji packs
    Q.mark_used([r for rd in rounds for r in rd["rows"] if rd["key"] in ("quick", "truth", "final")])
    p = state_path(); p.parent.mkdir(exist_ok=True); p.write_text(json.dumps(sorted(load_used() | set(keys)), ensure_ascii=False), encoding="utf-8")
    made_p.write_text(json.dumps(made + [entry], indent=1, ensure_ascii=False), encoding="utf-8"); made.append(entry)


if __name__ == "__main__":
    if "--verdict" in sys.argv:
        read = lambda n: json.loads((ROOT / "state" / n).read_text(encoding="utf-8")); got = results(read("videos_quiz_long.json"), read("report_history.json"))
        for k, rows in got.items():
            for t, v, m in rows: print(f"{k}: {v} views, {m:.0f} min at {JUDGE_DAYS} days: {t}")
        print("rule:", *verdict())
    else:
        left, n = capacity(); print("\n".join(f"{r['name']}: {left[r['key']]} episodes" for r in ROUNDS)); print(f"whole episodes left: {n}")
        days = [FIRST + dt.timedelta(days=EVERY * k) for k in range(400)]; print("next slots:", ", ".join(f"{d:%a %d %b %Y}" for d in [x for x in days if x >= dt.date.today()][:n]))
