"""The themed quiz long-form (standard English episode of longform_quiz.py): 50 questions on one theme, 16:9, about 13 minutes.

Questions come from data/original_trivia.json (questions.theme_pool), five rounds that look and play differently (MODES), and
one difficulty curve over the whole video (CURVE): the last round has no easy question. Question 1 is on screen in the first
frame. Every reveal shows the bank's `why` line; the lines in data/quiz_why_short.json (all hard questions) are also spoken.
A season, a Spanish episode and the old OpenTDB episode are built by longform_quiz.build, not here.
"""
import itertools, re, subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

import anim as A
import questions as Q
import render as R
from render import font, wrap, center_text, tone, whoosh, pad, write_wav, THEMES, DIFF_COL, GREEN, SR

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 1920, 1080, 24
CDS = {"easy": 3.0, "medium": 4.0, "hard": 6.0}  # countdown seconds; the two-choice round always gets 3
LATE_MIN = 4.0      # think-first round: the four answers appear with the clock, so an easy question gets 4 s too
WHY_MAX = 4.0       # a why line stays (or is spoken) this long at most
LIMIT = 840         # 14 min: past it the easy questions lose their why, then questions go (never under MIN_Q)
MIN_Q = 45
# How a theme is written: adj in titles and speech ("Animal Quiz", "50 animal questions"), thumb = the words on the thumbnail,
# about = "questions about ...", low = adj inside a sentence when it is not simply lower case. ORDER is the publishing order (the theme with a full set left that comes first).
# Order = publishing order, by measured demand: docs/longform-demand-2026-12-24.md. The Bible comes back three times with new questions,
# never twice in a row: after one other theme, then two, then three (28 and 42 days or more apart in the simulation of 24 December).
# Only for an episode that is not "easy to hard": curve = its own rows for CURVE, level = that in the description, span = the end of the title.
WEB = dict(tag="biblequiz", checked="the World English Bible and the King James Version")  # sources() would name the server that holds the text
INFO = {"The Bible": dict(slug="bible", adj="Bible", thumb="Bible Quiz", about="the Bible", low="Bible"),
        "Animals": dict(slug="animals", adj="Animal", thumb="Animal Quiz", about="animals"),
        "The Bible: Easy Mix": dict(slug="bibleeasy", adj="Easy Bible", thumb="Easy Bible Quiz", about="famous Bible stories", low="Bible",
                                    span="", level="mainly easy ones", curve=[(9, 1, 0), (8, 2, 0), (7, 3, 0), (6, 4, 0), (4, 6, 0)], **WEB),
        "World Geography": dict(slug="geography", adj="World Geography", thumb="World Quiz", about="world geography"),
        "The Human Body": dict(slug="body", adj="Human Body", thumb="Human Body Quiz", about="the human body"),
        "The Bible: Characters": dict(slug="biblepeople", adj="Bible Character", thumb="Bible Character Quiz", about="Bible characters",
                                      low="Bible character", **WEB),
        "Space": dict(slug="space", adj="Space", thumb="Space Quiz", about="space"),
        "Food and Drink": dict(slug="food", adj="Food and Drink", thumb="Food Quiz", about="food and drink"),
        "Sports": dict(slug="sports", adj="Sports", thumb="Sports Quiz", about="sports"),
        "The Bible: Hard": dict(slug="biblehard", adj="Hard Bible", thumb="Hard Bible Quiz", about="small Bible details", low="Bible",
                                span="", level="from medium to hard", curve=[(0, 9, 1), (0, 7, 3), (0, 5, 5), (0, 3, 7), (0, 1, 9)], **WEB),
        "Movies and TV": dict(slug="screen", adj="Movie and TV", thumb="Movie & TV Quiz", about="movies and TV", low="movie and TV"),
        "Music": dict(slug="music", adj="Music", thumb="Music Quiz", about="music"),
        "History's Strange Moments": dict(slug="history", adj="Strange History", thumb="Strange History Quiz", about="strange history"),
        "Everyday Inventions": dict(slug="inventions", adj="Invention", thumb="Invention Quiz", about="everyday inventions"),
        "Inventions and Everyday Things": dict(slug="everyday", adj="Everyday Things", thumb="Everyday Things Quiz", about="everyday things", low="everyday trivia")}
ORDER = list(INFO)
CURVE = [(7, 3, 0), (5, 5, 0), (4, 5, 1), (2, 4, 4), (0, 3, 7)]  # easy, medium, hard per round of 10 = the bank's 18 / 20 / 12
# mode: (name on screen and in the chapters, rule on the round card, the same rule spoken)
MODES = {"pick": ("Warm-Up", "FOUR ANSWERS, ONE IS RIGHT", ""),
         "judge": ("Right or Wrong", "WE GIVE AN ANSWER. IS IT RIGHT?", "We give you an answer. You say if it's right or wrong."),
         "two": ("Speed Round", "TWO ANSWERS, 3 SECONDS", "Two answers, three seconds."),
         "late": ("Think First", "NO ANSWERS UNTIL THE CLOCK STARTS", "You only see the answers when the clock starts."),
         "double": ("Double Points", "2 POINTS FOR EVERY ANSWER", "Every answer is worth two points.")}
ROUND_MODES = ["pick", "judge", "two", "late", "double"]
TIERS = ["Keep practicing", "Not bad", "Smart", "Genius", "Trivia legend"]
OTHERS = re.compile(r"\bof these\b|^Which (event|word)\b", re.I)  # a question that needs its four options on screen
NUM = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]


# ---------------- choosing the questions ----------------
def curve(n_rounds, per, theme=None):
    """[(easy, medium, hard)] per round: the theme's curve itself for 5 x 10, else its shape at the asked size (test renders)."""
    base = info(theme).get("curve", CURVE)
    out = []
    for i in range(n_rounds):
        row = base[round(i * (len(base) - 1) / max(1, n_rounds - 1))]
        exact = [x * per / 10 for x in row]; cnt = [int(x) for x in exact]
        for j in sorted(range(3), key=lambda j: cnt[j] - exact[j])[: per - sum(cnt)]: cnt[j] += 1
        out.append(tuple(cnt))
    return out


def modes(n_rounds):
    return ROUND_MODES[:n_rounds - 1] + ["double"] if n_rounds < 5 else [ROUND_MODES[i % 5] for i in range(n_rounds - 1)] + ["double"]


def next_themes(used=None, n_rounds=5, per=10):
    """Themes with enough unused questions for a whole episode, in publishing order (new ones in the bank come last)."""
    pool = Q.theme_pool(used); need = {t: [sum(c) for c in zip(*curve(n_rounds, per, t))] for t in pool}
    ok = [t for t, qs in pool.items() if all(sum(q["difficulty"] == d for q in qs) >= k for d, k in zip(CDS, need[t]))]
    return sorted(ok, key=lambda t: ORDER.index(t) if t in ORDER else len(ORDER))


def info(theme):
    return INFO.get(theme) or dict(slug="", adj=theme, thumb=f"{theme} Quiz", about=theme)


def pick_rounds(theme, rng, n_rounds=5, per=10, used=None):
    """[{mode, name, qs}]: unused questions of one theme along the curve, each question prepared for its round's game."""
    left = {d: [] for d in CDS}
    for q in Q.theme_pool(used).get(theme, []): left[q["difficulty"]].append(q)
    for v in left.values(): rng.shuffle(v)
    plan, mds, got = curve(n_rounds, per, theme), modes(n_rounds), {}
    for i in sorted(range(n_rounds), key=lambda i: mds[i] not in ("judge", "late")):  # these two cannot take "which of these"
        got[i] = []
        for d, k in zip(CDS, plan[i]):
            fit = [q for q in left[d] if mds[i] not in ("judge", "late") or not OTHERS.search(q["q"])]
            if len(fit) < k: raise RuntimeError(f"only {len(fit)} unused {d} questions for {theme}")
            got[i] += fit[:k]
            left[d] = [q for q in left[d] if q not in fit[:k]]
    out = []
    for i, m in enumerate(mds):
        truth = [k % 2 == 0 for k in range(len(got[i]))]; rng.shuffle(truth)  # half of the claims are right
        out.append({"mode": m, "name": MODES[m][0], "qs": [prepare(q, m, rng, t) for q, t in zip(got[i], truth)]})
    return out


def prepare(q, mode, rng, truth=True):
    """A copy of the question for one game: options on screen, the correct one, seconds on the clock, the picture."""
    q = dict(q); wrong = [o for o in q["options"] if o != q["answer"]]
    trap = q.get("common_wrong") if q.get("common_wrong") in wrong else rng.choice(wrong)
    if mode == "judge": q["claim"], q["show"], q["right"] = (q["answer"] if truth else trap), ["RIGHT", "WRONG"], 0 if truth else 1
    else:
        q["show"] = [q["answer"], trap] if mode == "two" else list(q["options"])
        rng.shuffle(q["show"]); q["right"] = q["show"].index(q["answer"])
    q["cd"] = 3.0 if mode == "two" else max(LATE_MIN if mode == "late" else 0, CDS[q["difficulty"]])
    q["picture"] = picture(q)
    return q


def picture(q):
    """RGBA image for image_key, or None: no key, nothing to draw it with, or it would hint at an answer."""
    key = str(q.get("image_key") or ""); kind, _, val = key.partition(":")
    if not val: return None
    try:
        import check_original_trivia as C
        if C.image_errors(q)[0]: return None
        if kind == "flag":
            im = Image.open(ROOT / "assets" / "flags" / f"{val}.png").convert("RGBA")
            return im.resize((300, int(im.height * 300 / im.width)), Image.LANCZOS)
        if kind == "emoji":
            import quiz_formats as QF
            return QF.emoji_img(val.replace("\ufe0f", ""), 230)
    except Exception as e:
        print(f"picture {key} skipped:", str(e)[:150])
    return None  # other kinds need a download: not in a render that must not fail


def points(rounds):
    return sum(len(r["qs"]) * (2 if r["mode"] == "double" else 1) for r in rounds)


def score_bands(total):
    cuts = [0, round(total * 0.4), round(total * 0.6), round(total * 0.8), round(total * 0.94), total + 1]
    return [(f"{a}-{b - 1}", t) for a, b, t in zip(cuts, cuts[1:], TIERS)]


# ---------------- drawing ----------------
CARD_Y, CARD_H, OPT_Y, OPT_H = 184, 300, 516, 290  # question card, then the area every game puts its answers in
LOW_Y = 846                                         # timer, why line or keep-score pill
IN = 0.3                                            # seconds a question takes to slide in


def shape(w, h, r, fill, border=None):
    """Smooth rounded rectangle with a soft shadow, as a sprite 16 px larger on every side."""
    im = Image.new("RGBA", (w + 32, h + 32), (0, 0, 0, 0)); m = R.rr_mask(w, h, r)
    im.paste((0, 0, 0, 80), (16, 24), m); im.paste(tuple(border or fill) + (255,), (16, 16), m)
    if border: im.paste(tuple(fill) + (255,), (24, 24), R.rr_mask(w - 16, h - 16, max(4, r - 8)))
    return im


def tick(d, cx, cy, s, col, w):
    d.line([(cx - s, cy), (cx - s * 0.25, cy + s * 0.7), (cx + s, cy - s * 0.7)], fill=col, width=w, joint="curve")


def cross(d, cx, cy, s, col, w):
    d.line([(cx - s, cy - s), (cx + s, cy + s)], fill=col, width=w); d.line([(cx - s, cy + s), (cx + s, cy - s)], fill=col, width=w)


def fit_lines(text, weight, size, max_w, max_h, max_lines, min_size=30):
    """(font, lines) at the largest size where every line fits the box."""
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    while True:
        f, lines = wrap(d, text, weight, size, max_w, max_lines, min_size=min_size)
        if (len(lines) <= max_lines and len(lines) * f.size * 1.18 <= max_h and max(d.textlength(l, font=f) for l in lines) <= max_w) or size <= min_size:
            return f, lines
        size -= 2


def balanced(text, f, max_w, n):
    """The text in n lines of about the same length, so no single word is left on the last line."""
    if n < 2: return [text]
    d = ImageDraw.Draw(Image.new("RGB", (8, 8))); best = None
    for w in range(int(max_w), int(max_w) // 2, -30):
        lines, cur = [], ""
        for word in text.split():
            t = f"{cur} {word}".strip()
            if cur and d.textlength(t, font=f) > w: lines.append(cur); cur = word
            else: cur = t
        lines.append(cur)
        if len(lines) > n or max(d.textlength(l, font=f) for l in lines) > max_w: break
        best = lines
    return best or [text]


def text_box(im, box, text, weight, size, fill, max_lines, min_size=30):
    """Text centred both ways in box (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box; f, lines = fit_lines(text, weight, size, x1 - x0, y1 - y0, max_lines, min_size)
    lines = balanced(text, f, x1 - x0, len(lines))
    y = (y0 + y1) / 2 - (len(lines) - 1) * f.size * 0.59; d = ImageDraw.Draw(im)
    for k, l in enumerate(lines): d.text(((x0 + x1) / 2, y + k * f.size * 1.18), l, font=f, fill=fill, anchor="mm")
    return f, lines


def background(theme, mode, rng):
    """The round's own colours plus the game's own pattern."""
    from longform_quiz import gradient
    im = gradient(theme[0], theme[1], rng).convert("RGBA")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); c = (255, 255, 255, 16)
    if mode == "judge": d.polygon([(W // 2 + 90, 0), (W, 0), (W, H), (W // 2 - 90, H)], fill=c)
    elif mode == "two":
        for x in range(-H, W, 160): d.polygon([(x, H), (x + 60, H), (x + 60 + H // 2, 0), (x + H // 2, 0)], fill=c)
    elif mode == "late":
        for y in range(60, H, 120):
            for x in range(60 + (y // 120 % 2) * 60, W, 120): d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(255, 255, 255, 26))
    elif mode == "double":
        import math
        for k in range(0, 24, 2):
            a, b = math.pi * k / 12, math.pi * (k + 1) / 12
            d.polygon([(W // 2, H // 2)] + [(W // 2 + 1300 * math.cos(t), H // 2 + 1300 * math.sin(t)) for t in (a, b)], fill=c)
    else:
        for r in (260, 480, 700, 920): d.ellipse((W - r, H - r, W + r, H + r), outline=(255, 255, 255, 26), width=14)
    return Image.alpha_composite(im, lay).convert("RGB")


_uid = itertools.count()


class Scene:
    def __init__(self, rounds, theme_name, theme_i, seed, soon=None):
        self.rounds, self.adj, self.soon = rounds, info(theme_name)["adj"], soon
        self.cols = [THEMES[(theme_i + r) % len(THEMES)] for r in range(len(rounds))]
        self.bg = [background(c, r["mode"], np.random.default_rng(seed + k)) for k, (c, r) in enumerate(zip(self.cols, rounds))]
        self.flat = [(k, q) for k, r in enumerate(rounds) for q in r["qs"]]; self.n = len(self.flat)
        self._c = {}; self.u = next(_uid)  # anim.py caches by key: two scenes must never share one

    def _keep(self, key, make):
        if key not in self._c:
            if len(self._c) > 40: self._c.clear(); A._scale_cache.clear(); A._alpha_cache.clear()  # big sprites: keep memory flat
            self._c[key] = make()
        return self._c[key]

    # ---- one question: sprites at time lt of phase "q" (being read), "count" or "reveal"
    def head(self, i):
        """Background, question number, round name, level and progress bar."""
        r, q = self.flat[i - 1]; th = self.cols[r]; im = self.bg[r].copy(); d = ImageDraw.Draw(im)
        from longform_quiz import pill
        pill(d, 250, 80, f"{i} / {self.n}", font("Black", 50), (255, 255, 255), th[4])
        t = (f"{self.adj} quiz: " if r == 0 else f"Round {r + 1}: ") + self.rounds[r]["name"]
        pill(d, W // 2, 80, t.upper(), fit_lines(t.upper(), "Black", 46, 1000, 90, 1, 26)[0], th[3], th[4])
        pill(d, W - 250, 80, q["difficulty"].upper(), font("Black", 46), DIFF_COL[q["difficulty"]], (255, 255, 255))
        d.rounded_rectangle((60, 146, W - 60, 158), 6, fill=(70, 70, 95))
        d.rounded_rectangle((60, 146, 60 + int((W - 120) * i / self.n), 158), 6, fill=th[3])
        return im

    def card(self, i):
        r, q = self.flat[i - 1]; th = self.cols[r]; w = 1260 if q["picture"] else 1680
        im = shape(w, CARD_H, 44, th[2]); text_box(im, (76, 36, w - 44, CARD_H - 4), q["q"], "Black", 84, th[4], 3, 44)
        out = [A.Sprite(im, 120 + w / 2, CARD_Y + CARD_H / 2, key=(self.u, "card", i))]
        if q["picture"]:
            p = shape(390, CARD_H, 44, (255, 255, 255)); s = q["picture"]
            p.alpha_composite(s, ((p.width - s.width) // 2, (p.height - s.height) // 2))
            out.append(A.Sprite(p, 1410 + 195, CARD_Y + CARD_H / 2, key=(self.u, "pic", i)))
        return out

    def slots(self, mode, n):
        """(x, y, w, h) of each answer tile."""
        if mode == "judge": return [(120 + k * 860, OPT_Y + 144, 820, OPT_H - 144) for k in range(2)]
        if mode == "two": return [(120 + k * 860, OPT_Y, 820, OPT_H) for k in range(2)]
        if mode == "double": return [(120 + k * 426, OPT_Y, 402, OPT_H) for k in range(4)]
        return [(120 + (k % 2) * 860, OPT_Y + (k // 2) * 150, 820, 134) for k in range(n)]

    def tile(self, i, k, state):
        """Answer tile k: "on", "right", "off" (a wrong answer after the reveal) or "hidden" (think-first round)."""
        r, q = self.flat[i - 1]; th = self.cols[r]; mode = self.rounds[r]["mode"]; x, y, w, h = self.slots(mode, len(q["show"]))[k]
        fill, txt, badge = th[5], th[4], th[3]
        if mode == "judge": fill, txt = ((22, 130, 70), (190, 40, 50))[k], (255, 255, 255)
        if state == "right": fill, txt, badge = GREEN, (255, 255, 255), (255, 255, 255)
        if state == "off": fill, txt, badge = (70, 70, 85), (175, 175, 185), R.RED_DIM
        if state == "hidden": fill, txt, badge = (52, 54, 78), (150, 152, 175), (90, 92, 118)
        im = shape(w, h, 40, fill, (255, 255, 255) if state == "right" else None); d = ImageDraw.Draw(im); t = q["show"][k]
        ink = GREEN if state == "right" else th[4]
        def same(box_w, box_h, weight, size, rows, low):  # one text size for all the answers of a question
            return min(fit_lines(o, weight, size, box_w, box_h, rows, low)[0].size for o in q["show"])
        if mode == "judge":
            f = font("Black", 66); tw = d.textlength(t, font=f); cy = 16 + h // 2; x0 = 16 + (w - tw - 100) / 2
            (tick if k == 0 else cross)(d, x0 + 32, cy, 30 if k == 0 else 24, txt, 14)
            d.text((x0 + 100, cy), t, font=f, fill=txt, anchor="lm"); return im
        if mode in ("two", "double"):  # letter on top, answer below
            cx = 16 + w // 2; d.ellipse((cx - 40, 34, cx + 40, 114), fill=badge)
            if state == "right": tick(d, cx, 74, 22, GREEN, 11)
            else: d.text((cx, 75), "ABCD"[k], font=font("Black", 48), fill=ink, anchor="mm")
            size, rows = (70, 2) if mode == "two" else (72, 3); size = same(w - 56, h - 126, "Black", size, rows, 26)
            text_box(im, (44, 124, w - 12, h - 2), t, "Black", size, txt, rows, 26)
            return im
        cy = 16 + h // 2; d.ellipse((38, cy - 42, 122, cy + 42), fill=badge)
        if state == "right": tick(d, 80, cy, 22, GREEN, 11)
        else: d.text((80, cy), "?" if state == "hidden" else "ABCD"[k], font=font("Black", 50), fill=ink, anchor="mm")
        if state == "hidden": d.rounded_rectangle((160, cy - 12, 160 + 300, cy + 12), 12, fill=(78, 80, 106))
        else: d.text((156, cy), t, font=font("Bold", same(w - 170, h, "Bold", 58, 1, 30)), fill=txt, anchor="lm")
        return im

    def claim(self, i, reveal):
        """Right-or-wrong round: the answer we give, and after the reveal the correct one."""
        q = self.flat[i - 1][1]; w, h = 1680, 126  # dark, not the round's colour: that can be green, which would say "right"
        im = shape(w, h, 40, GREEN if reveal else (28, 30, 52)); t = f"The answer is: {q['answer']}" if reveal else f"Our answer: {q['claim']}"
        text_box(im, (60, 16, w - 30, 16 + h), t, "Black", 64, (255, 255, 255), 1)
        return A.Sprite(im, W / 2, OPT_Y + h / 2, key=(self.u, "claim", i, reveal))

    def why(self, i, text):
        r, _ = self.flat[i - 1]; th = self.cols[r]; w, h = 1680, 176
        im = shape(w, h, 40, (255, 255, 255)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((44, 56, 214, 152), 30, fill=th[3]); d.text((129, 105), "FACT", font=font("Black", 52), fill=th[4], anchor="mm")
        f, lines = fit_lines(text, "Bold", 54, w - 290, h - 24, 2); lines = balanced(text, f, w - 290, len(lines))
        for k, l in enumerate(lines): d.text((250, 16 + h / 2 + (k - (len(lines) - 1) / 2) * f.size * 1.18), l, font=f, fill=(20, 20, 35), anchor="lm")
        return A.Sprite(im, W / 2, LOW_Y + h / 2, key=(self.u, "why", i))

    def keep_score(self, i):
        r, _ = self.flat[i - 1]; th = self.cols[r]; t = f"KEEP SCORE  \u2022  {self.n} QUESTIONS  \u2022  {len(self.rounds)} ROUNDS"
        im = shape(1680, 126, 60, th[3]); text_box(im, (60, 16, 1650, 142), t, "Black", 60, th[4], 1)
        return A.Sprite(im, W / 2, LOW_Y + 63 + 25, key=(self.u, "keep", i))

    def tiles(self, i, state_of, key):
        q = self.flat[i - 1][1]; mode = self.rounds[self.flat[i - 1][0]]["mode"]; out = []
        for k, (x, y, w, h) in enumerate(self.slots(mode, len(q["show"]))):
            st = state_of(k); im = self._keep(("tile", i, k, st), lambda: self.tile(i, k, st))
            out.append(A.Sprite(im, x + w / 2, y + h / 2, key=(self.u, "tile", i, k, st)))
        return out

    def question(self, i, phase, lt, why=None, keep=False):
        """Frame of question i, lt seconds into its phase: "q", "count" (without the clock) or "reveal"."""
        q = self.flat[i - 1][1]; mode = self.rounds[self.flat[i - 1][0]]["mode"]
        bg = self._keep(("head", i), lambda: self.head(i)); sp = list(self._keep(("card", i), lambda: self.card(i)))
        if mode == "judge": sp.append(self._keep(("claim", i, phase == "reveal"), lambda: self.claim(i, phase == "reveal")))
        n_fixed = len(sp)
        if phase == "reveal": sp += self.tiles(i, lambda k: "right" if k == q["right"] else "off", "r")
        elif mode == "late" and phase == "q": sp += self.tiles(i, lambda k: "hidden", "h")
        else: sp += self.tiles(i, lambda k: "on", "on")
        if phase == "q" and i > 1:  # slides in; question 1 is simply there in the first frame
            for k, s in enumerate(sp):
                e = A.ease_out_cubic(A.prog(lt, 0.03 * k, IN)); s = sp[k] = s.moved(0, (1 - e) * 34); s.alpha = 0.35 + 0.65 * e
        elif phase == "count" and mode == "late":
            for k in range(n_fixed, len(sp)):
                s = sp[k] = sp[k].moved(); s.scale = A.lerp(0.7, 1, A.ease_out_back(A.prog(lt, 0.05 * (k - n_fixed), 0.28)))
        elif phase == "reveal":
            s = sp.pop(n_fixed + q["right"]).moved(); s.scale = 1 + 0.07 * (1 - A.prog(lt, 0.12, 0.3)) * A.ease_out_cubic(A.prog(lt, 0, 0.12)) + 0.02
            sp.append(s)  # the right answer pops, on top of the others
            if keep: sp.append(self._keep(("keep", i), lambda: self.keep_score(i)))
            elif why:
                e = A.ease_out_cubic(A.prog(lt, 0.15, 0.35)); s = self._keep(("why", i), lambda: self.why(i, why)).moved(0, (1 - e) * 90)
                s.alpha = e; sp.append(s)
        im = A.compose(bg, sp)
        return self.clock(im, i, 0, q["cd"], waiting=True) if phase == "q" else im

    def clock(self, base, i, el, cd, waiting=False):
        """The countdown on a finished frame: a shrinking bar and the seconds left, both red in the last second.
        waiting = the full clock that stands still while the question is read."""
        th = self.cols[self.flat[i - 1][0]]; im = base.copy(); d = ImageDraw.Draw(im); y = LOW_Y + 46; frac = max(0.0, 1 - el / cd)
        left = max(1, int(np.ceil(cd - el - 1e-6))); hot = left <= 1; col = (239, 68, 68) if hot else th[3]
        d.rounded_rectangle((300, y, 1500, y + 44), 22, fill=(60, 60, 80))
        if frac > 0.02: d.rounded_rectangle((300, y, 300 + max(44, int(1200 * frac)), y + 44), 22, fill=col)
        beat = 1 + 0.16 * (1 - A.ease_out_cubic(A.prog(el % 1, 0, 0.35))) if left <= 3 and not waiting else 1; r = int(62 * beat)
        d.ellipse((1590 - r, y + 22 - r, 1590 + r, y + 22 + r), fill=(255, 255, 255), outline=col, width=8)
        d.text((1590, y + 22), str(left), font=font("Black", int(74 * beat)), fill=th[4], anchor="mm")
        return im

    # ---- cards between the rounds and at the end
    def round_card(self, r, lt):
        """After a round: "score so far?", then the next round's name, rule and one of its real questions."""
        th = self.cols[r]; rd = self.rounds[r]
        def draw():
            a = Image.new("RGBA", (W, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(a)
            d.text((W // 2, 110), "SCORE SO FAR?", font=font("Black", 128), fill=(255, 255, 255), anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
            d.text((W // 2, 232), f"out of {points(self.rounds[:r])}", font=font("Bold", 58), fill=(255, 255, 255), anchor="mm")
            b = shape(1500, 290, 60, th[3]); t = f"ROUND {r + 1}: {rd['name'].upper()}"
            text_box(b, (76, 30, 1456, 180), t, "Black", 104, th[4], 1); text_box(b, (76, 180, 1456, 280), MODES[rd["mode"]][1], "Bold", 56, th[4], 1)
            c = Image.new("RGBA", (W, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(c); q = self.teaser(r)  # room for two lines
            d.text((W // 2, 40), "COMING UP", font=font("Black", 44), fill=th[3], anchor="mm")
            f, lines = fit_lines(q, "Bold", 54, 1640, 130, 2); center_text(d, balanced(q, f, 1640, len(lines)), f, W // 2, 76, (255, 255, 255))
            return [A.Sprite(a, W / 2, 230, key=(self.u, "ra", r)), A.Sprite(b, W / 2, 570, key=(self.u, "rb", r)), A.Sprite(c, W / 2, 880, key=(self.u, "rc", r))]
        out = []
        for k, s in enumerate(self._keep(("round", r), draw)):
            e = A.ease_out_cubic(A.prog(lt, 0.9 * k if k < 2 else 1.4, 0.4)); s = s.moved(0, (1 - e) * 80); s.alpha = e; out.append(s)
        return A.compose(self.bg[r], out)

    def teaser(self, r):
        """A real question of the round, never its first one."""
        qs = self.rounds[r]["qs"]; return qs[len(qs) * 2 // 3 if len(qs) > 1 else 0]["q"]

    def outro(self, lt=9.0):
        """Score table on the left; the right half stays empty for the end-screen videos (set by hand in YouTube Studio)."""
        im = self.bg[-1].copy(); th = self.cols[-1]; d = ImageDraw.Draw(im); total = points(self.rounds)
        f = fit_lines("HOW MANY POINTS?", "Black", 92, 860, 120, 1)[0]
        d.text((500, 120), "HOW MANY POINTS?", font=f, fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
        for k, (band, label) in enumerate(score_bands(total)):
            y = 215 + k * 118
            d.rounded_rectangle((80, y, 920, y + 98), 46, fill=(255, 255, 255))
            d.text((124, y + 49), band, font=font("Black", 56), fill=th[4], anchor="lm"); d.text((880, y + 49), label, font=font("Bold", 50), fill=th[4], anchor="rm")
        from longform_quiz import pill
        pill(d, 500, 880, "COMMENT YOUR SCORE", font("Black", 56), th[3], th[4], 44, 104)
        t = f"Next in this series: the {self.soon}" if self.soon else "Subscribe for the next quiz"
        d.text((500, 990), t, font=fit_lines(t, "Bold", 48, 860, 80, 1)[0], fill=(255, 255, 255), anchor="mm")
        return im


# ---------------- timeline ----------------
def why_of(q, no_easy=False):
    """(line on screen, spoken line or None). The short line, when there is one, is both."""
    if no_easy and q["difficulty"] == "easy" or not q.get("why"): return None, None
    return (q["why_short"], q["why_short"]) if q.get("why_short") else (q["why"], None)


def timeline(rounds, theme, hook, voice, tts, no_easy=False, soon=None):
    """(segments, clips, chapters, total seconds). A segment is (start, length, kind, data); a clip is (start, samples)."""
    segs, clips, chapters, t = [], [], [], 0.0
    n = sum(len(r["qs"]) for r in rounds)
    def say(text, at):
        a = tts(text, voice); clips.append((at, a)); return at + len(a) / SR
    i = 0
    for r, rd in enumerate(rounds):
        chapters.append((t, f"Round {r + 1}: {rd['name']}"))
        if r:
            clips.append((t, whoosh(0.4)))
            end = say("Score so far?", t + 0.3)
            end = say(f"Round {NUM[r + 1] if r < 10 else r + 1}: {rd['name']}. {MODES[rd['mode']][2]}".strip(), max(end + 0.35, t + 1.3))
            du = max(4.5, end - t + 0.7); segs.append((t, du, "round", r)); t += du
        for q in rd["qs"]:
            i += 1
            if i > 1: clips.append((t, whoosh()))
            start = say(hook, t + 0.05) + 0.1 if i == 1 else t + 0.25  # one line, with question 1 already on screen
            line = f"{q['q']} {q['claim'].rstrip('.')}. Right or wrong?" if rd["mode"] == "judge" else q["q"]
            du = say(line, start) + 0.3 - t; segs.append((t, du, "q", i)); t += du
            for s in range(max(0, int(q["cd"]) - 3), int(q["cd"])): clips.append((t + s, tone([1500], 0.06, 60, 0.3)))
            segs.append((t, q["cd"], "count", i)); t += q["cd"]
            clips.append((t, tone([880, 1320, 1760], 0.7, 6, 0.3)))
            shown, spoken = why_of(q, no_easy)
            ans = q["answer"] if rd["mode"] != "judge" else "Right!" if q["right"] == 0 else f"Wrong. {q['answer']}"
            end = say(ans.rstrip(".!") + ("!" if ans.endswith("!") else "."), t + 0.2)
            if spoken: end = say(spoken, end + 0.2)
            read = min(WHY_MAX, max(2.4, len(shown.split()) * 0.27)) + 0.4 if shown else 0  # 0.27 s a word, from when it has slid in
            du = max(1.8, end - t + 0.45, read); segs.append((t, du, "reveal", i)); t += du
            if i == 1:
                rest = " In the last round, every answer counts double." if rounds[-1]["mode"] == "double" and len(rounds) > 1 else ""
                du = say(f"One point if you got it! Keep score, because the questions get harder as we go.{rest}", t) + 0.4 - t
                segs.append((t, du, "score", i)); t += du
    chapters.append((t, "Final score"))
    end = say(f"That was question {n}! Add up your points. How many did you get, out of {points(rounds)}?", t + 0.3)
    last = f"Tell us your score in the comments.{f' Next in this series: the {soon}.' if soon else ' And subscribe for the next quiz.'}"
    a = tts(last, voice); du = max(12.0, end - t + 0.6 + len(a) / SR + 0.6)
    clips.append((t + du - 0.6 - len(a) / SR, a)); segs.append((t, du, "outro", None)); t += du  # the voice ends 0.6 s before the video
    return segs, clips, chapters, t


def fit(rounds, theme, hook, voice, tts, max_sec=LIMIT, soon=None):
    """(rounds, no_easy, seconds): over max_sec the easy questions lose their why, then questions go, never under MIN_Q."""
    rounds = [dict(r, qs=list(r["qs"])) for r in rounds]; no_easy = False
    while True:
        n = sum(len(r["qs"]) for r in rounds); est = timeline(rounds, theme, hook(rounds), voice, tts, no_easy, soon)[3]
        print(f"plan: {n} questions = {est:.0f} s{' (no why on easy ones)' if no_easy else ''}")
        if est <= max_sec: return rounds, no_easy, est
        if not no_easy: no_easy = True; continue
        if n <= MIN_Q: return rounds, no_easy, est
        big = max(rounds, key=lambda r: len(r["qs"]))["qs"]; big.pop(len(big) // 2)


def frames(sc, segs, total, no_easy=False):
    """Yields every frame as raw RGB bytes. Frames where nothing moves are drawn once."""
    held, si, prev, last = None, 0, None, None
    for fi in range(int(total * FPS)):
        t = fi / FPS
        while si + 1 < len(segs) and t >= segs[si + 1][0] - 1e-6: si += 1; held = None
        st, du, kind, data = segs[si]; lt = max(0.0, t - st)
        if held is not None and kind != "count": yield held; continue
        if kind == "count":
            if held is None or lt < 0.6: held = sc.question(data, "count", lt)
            im = sc.clock(held, data, lt, du); yield im.tobytes(); last = im; continue
        if kind == "outro": im, still = sc.outro(), True
        elif kind == "round": im, still = sc.round_card(data, lt), lt > 1.9
        elif kind == "score": im, still = sc.question(data, "reveal", 9.0, keep=True), True
        else: im, still = sc.question(data, kind, lt, why=why_of(sc.flat[data - 1][1], no_easy)[0]), lt > 0.8
        if kind in ("outro", "round") and lt < 0.25:  # the colours change: cross-fade
            prev = last if prev is None else prev; im = Image.blend(prev, im, lt / 0.25); still = False
        else: prev = None
        last = im; raw = im.tobytes()
        if still: held = raw
        yield raw


def loudness(wav, target=-16.0):
    """ffmpeg filter that brings the track to the target: the voices differ by 4 LUFS (-24.6 to -20.7) and all are too quiet."""
    try:
        log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(wav), "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
                             capture_output=True, text=True).stderr
        gain = min(14.0, target - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1]))
    except (IndexError, ValueError, OSError) as e:
        print("loudness not measured:", str(e)[:100]); return "anull"
    return f"volume={gain:.1f}dB,alimiter=limit=0.84:level=false"


def build(rounds, theme, hook, voice, out_path, tts, seed, theme_i, no_easy=False, soon=None):
    """Render the episode. Returns (seconds, chapters)."""
    segs, clips, chapters, total = timeline(rounds, theme, hook, voice, tts, no_easy, soon)
    audio = pad(total + 1, np.random.default_rng(seed))
    for at, a in clips:
        s = int(at * SR); e = min(len(audio), s + len(a)); audio[s:e] += a[: e - s]
    wav = Path(out_path).with_suffix(".wav"); write_wav(wav, audio[: int(total * SR)] * 0.9)
    sc = Scene(rounds, theme, theme_i, seed, soon)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
                          "-af", loudness(wav), "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out_path)], stdin=subprocess.PIPE)
    for raw in frames(sc, segs, total, no_easy): p.stdin.write(raw)
    p.stdin.close(); p.wait(); wav.unlink()
    if p.returncode: raise RuntimeError("ffmpeg failed")
    return total, chapters


# ---------------- texts ----------------
# {p} = points in the episode (the last round counts double), {g} = 80% of them: the "Genius" band of the score table
HOOKS = ["{n} {adj} questions, {p} points. Can you score {g}?", "How many of these {n} {adj} questions can you get?"]


def sources(rounds, most=5):
    """The sites the questions of this episode were checked against, most used first."""
    from collections import Counter
    from urllib.parse import urlparse
    c = Counter(urlparse(q["source"]).netloc.removeprefix("www.") for r in rounds for q in r["qs"] if q.get("source"))
    return [d for d, _ in c.most_common() if "asset" not in d][:most]  # not the servers that only hold a site's pictures


def description(rounds, theme, chapters, ts):
    inf = info(theme); n = sum(len(r["qs"]) for r in rounds); about = inf["about"]; src = sources(rounds)
    proof = f"in {inf['checked']}" if inf.get("checked") else f"against published pages, including {', '.join(src)}" if src else ""
    tag = inf.get("tag") or inf["adj"].replace(" ", "").lower() + "quiz"
    credit = {"animals": "\nThumbnail photo: NASA/KSC.", "space": "\nThumbnail photo: NASA/JPL/Space Science Institute.",
              "geography": "\nThumbnail photo: NASA/NOAA/GSFC."}.get(info(theme)["slug"], "")
    return (f"{n} questions about {about} in {len(rounds)} rounds, {inf.get('level', 'from easy to hard')}: {', '.join(r['name'] for r in rounds)}. "
            f"You get 3 to 6 seconds for each one, then the answer and a fact about it. Keep score (up to {points(rounds)} points) and comment your total!\n\n"
            "Chapters:\n" + "\n".join(f"{ts(s)} {lbl}" for s, lbl in chapters)
            + "\n\nNew quiz every week. Subscribe so you don't miss it."
            + (f"\n\nWe wrote these questions ourselves and checked the answers {proof}." if proof else "")
            + credit + f"\n\n#quiz #trivia #{tag} #triviaquiz #quizwithanswers")
