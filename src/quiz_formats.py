"""Newer quiz Short formats. All reuse render.build's loop-friendly timeline (question on screen at frame 0
with the hook in the banner, last reveal ends on the same layout with the closing line).

  emoji      guess the movie / country / word from emojis (4 options)
  thisorthat two options, which is older / bigger / faster ... (fact-checked bank, spoken explanation)
  genius     one hard OpenTDB question, ~15-20 s, longer countdown
  fakeflag   four labelled flags, one is altered (mirrored, flipped, colors swapped ...)
"""
import json, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import render as R
import questions as Q
import quiz_bank as B

FORMATS = ["emoji", "thisorthat", "genius", "fakeflag"]
HOOKS = {  # honest: each one describes exactly what the video contains
    "emoji": ["Guess it from the emojis", "Can you read these emojis?", "Emoji quiz: {n} rounds",
              "Can you get all {n} from emojis?"],
    "thisorthat": ["This or that? Pick fast", "Which one is it? {n} rounds", "These answers surprise people",
                   "Trust your gut: {n} rounds"],
    "genius": ["One hard question. 5 seconds.", "Can you get this hard one?", "Genius level question",
               "This one is rated HARD"],
    "fakeflag": ["One of these flags is fake", "Spot the fake flag", "Can you find the fake flag?",
                 "{n} rounds: find the fake flag"],
}
CLOSING = {"emoji": "How many did you get?", "thisorthat": "How many did you get?",
           "genius": "Did you get it?", "fakeflag": "How many did you spot?"}
COUNTDOWN = {"emoji": 3.0, "thisorthat": 3.0, "genius": 5.0, "fakeflag": 4.0}
ROUNDS = {"emoji": 5, "thisorthat": 4, "genius": 1, "fakeflag": 4}
GENIUS_CATS = [9, 17, 22, 23]  # general, science, geography, history: hard but answerable
ACCENT_RED = (239, 68, 68)

# ---------------- emoji drawing ----------------
EMOJI_FONTS = ["/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", "/usr/share/fonts/noto/NotoColorEmoji.ttf",
               "C:/Windows/Fonts/seguiemj.ttf"]
_emoji_font, _emoji_cache = [], {}


def emoji_font():
    if not _emoji_font:
        for p in EMOJI_FONTS:
            if not Path(p).exists(): continue
            for size in (109, 128, 96):  # CBDT fonts only load at their bitmap size (Noto: 109)
                try: _emoji_font.append(ImageFont.truetype(p, size)); break
                except OSError: pass
            if _emoji_font: break
        if not _emoji_font: _emoji_font.append(None)
    return _emoji_font[0]


def _raw(ch):
    c = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
    ImageDraw.Draw(c).text((20, 20), ch, font=emoji_font(), embedded_color=True)
    return c.tobytes()


def emoji_img(ch, size):
    """One emoji as an RGBA image, or None if no color glyph exists for it."""
    k = (ch, size)
    if k not in _emoji_cache:
        f, img = emoji_font(), None
        if f:
            c = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
            ImageDraw.Draw(c).text((20, 20), ch, font=f, embedded_color=True)
            bb = c.getbbox()
            if bb and (ch == "\U0010fffd" or c.tobytes() != _raw("\U0010fffd")):  # a missing glyph draws like U+10FFFD
                g = c.crop(bb); s = size / max(g.size)
                img = g.resize((max(1, int(g.width * s)), max(1, int(g.height * s))), Image.LANCZOS)
        _emoji_cache[k] = img
    return _emoji_cache[k]


def emoji_ok(s):
    return all(emoji_img(ch, 64) is not None for ch in s)


def available(fmt):
    return fmt != "emoji" or emoji_font() is not None


# ---------------- shared drawing ----------------
def header(sc, d, i, n, pill, pill_col):
    d.rounded_rectangle((80, 290, 520, 380), 45, fill=(255, 255, 255))
    d.text((300, 335), f"{'ROUND' if n > 1 else 'QUESTION'} {i}/{n}", font=R.font("Black", 48), fill=sc.t[4], anchor="mm")
    f = R.font("Black", 46)
    while d.textlength(pill, font=f) > 260 and f.size > 28: f = R.font("Black", f.size - 4)
    d.rounded_rectangle((560, 290, 860, 380), 45, fill=pill_col)
    d.text((710, 335), pill, font=f, fill=(255, 255, 255), anchor="mm")


def options(sc, d, q, y, reveal):
    th = sc.t
    for k, opt in enumerate(q["options"]):
        correct = opt == q["answer"]
        fill, txt, badge = th[5], th[4], th[3]
        if reveal:
            fill, txt, badge = (R.GREEN, (255, 255, 255), (255, 255, 255)) if correct else ((70, 70, 85), (170, 170, 180), R.RED_DIM)
        d.rounded_rectangle((90, y, 990, y + 120), 40, fill=fill)
        d.ellipse((115, y + 18, 199, y + 102), fill=badge)
        d.text((157, y + 60), "ABCD"[k], font=R.font("Black", 48), fill=R.GREEN if reveal and correct else th[4], anchor="mm")
        fo, ol = R.wrap(d, opt, "Bold", 50, 700, 1, min_size=28)
        d.text((230, y + 60), ol[0], font=fo, fill=txt, anchor="lm")
        if reveal and correct:
            d.line([(925, y + 63), (945, y + 83), (972, y + 40)], fill=(255, 255, 255), width=10, joint="curve")
        y += 138
    return y


class EmojiScene(R.Scene):
    def question(self, i, n, q, reveal=False, banner=None):
        im = self.bg.copy(); d = ImageDraw.Draw(im)
        if banner: self.banner(im, banner)
        header(self, d, i, n, f"{q['cat'].upper()}", self.t[3])
        d.rounded_rectangle((70, 420, 1010, 800), 48, fill=self.t[2])
        d.text((R.W // 2, 475), f"GUESS THE {q['cat'].upper()}", font=R.font("Black", 56), fill=self.t[4], anchor="mm")
        ems = [emoji_img(ch, 190 if len(q["emoji"]) <= 3 else 150) for ch in q["emoji"]]
        gap = 40; tw = sum(e.width for e in ems) + gap * (len(ems) - 1); x = (R.W - tw) // 2
        for e in ems:
            im.paste(e, (x, 530 + (230 - e.height) // 2), e); x += e.width + gap
        self.timer_y = options(self, d, q, 840, reveal) + 20
        return im


class ThisOrThatScene(R.Scene):
    def question(self, i, n, q, reveal=False, banner=None):
        th = self.t; im = self.bg.copy(); d = ImageDraw.Draw(im)
        if banner: self.banner(im, banner)
        header(self, d, i, n, "THIS OR THAT", th[3])
        f, lines = R.wrap(d, q["q"].upper(), "Black", 70, 920, 2, min_size=44)
        R.center_text(d, lines, f, R.W // 2, 420, (255, 255, 255), stroke=5, stroke_fill=(0, 0, 0))
        for k, (opt, y) in enumerate(zip(q["options"], (590, 930))):
            correct = opt == q["answer"]
            fill, txt = th[5], th[4]
            if reveal: fill, txt = (R.GREEN, (255, 255, 255)) if correct else ((70, 70, 85), (170, 170, 180))
            d.rounded_rectangle((90, y, 990, y + 280), 50, fill=fill)
            fo, ol = R.wrap(d, opt, "Black", 86, 800, 2, min_size=48)
            R.center_text(d, ol, fo, R.W // 2, y + 140 - len(ol) * fo.size * 0.6, txt, gap=1.15)
        d.ellipse((R.W / 2 - 75, 820, R.W / 2 + 75, 970), fill=th[3], outline=(255, 255, 255), width=8)
        d.text((R.W / 2, 895), "OR", font=R.font("Black", 64), fill=th[4], anchor="mm")
        if reveal:
            fw, wl = R.wrap(d, q["why"], "Bold", 46, 900, 4, min_size=34)
            R.center_text(d, wl, fw, R.W // 2, 1250, (255, 255, 255), stroke=3, stroke_fill=(0, 0, 0))
        self.timer_y = 1260
        return im


class FakeFlagScene(R.Scene):
    def question(self, i, n, q, reveal=False, banner=None):
        th = self.t; im = self.bg.copy(); d = ImageDraw.Draw(im)
        if banner: self.banner(im, banner)
        header(self, d, i, n, q["difficulty"].upper(), R.DIFF_COL[q["difficulty"]])
        R.center_text(d, ["WHICH FLAG IS FAKE?"], R.font("Black", 70), R.W // 2, 420, (255, 255, 255), stroke=5, stroke_fill=(0, 0, 0))
        fw, fh = 390, 260
        for k, (name, img) in enumerate(q["flags"]):
            cx, y = (300, 780)[k % 2], (560, 930)[k // 2]
            x = cx - fw // 2; fake = name == q["answer"]
            tile = img.resize((fw, fh), Image.LANCZOS)
            if reveal and not fake: tile = Image.blend(tile, Image.new("RGB", tile.size, (0, 0, 0)), 0.4)
            d.rounded_rectangle((x - 10, y - 10, x + fw + 10, y + fh + 10), 16,
                                fill=ACCENT_RED if reveal and fake else (255, 255, 255))
            im.paste(tile, (x, y))
            d.ellipse((x - 26, y - 26, x + 40, y + 40), fill=th[3])
            d.text((x + 7, y + 7), "ABCD"[k], font=R.font("Black", 40), fill=th[4], anchor="mm")
            fo, ol = R.wrap(d, name.upper(), "Black", 40, fw + 20, 1, min_size=24)
            d.text((cx, y + fh + 42), ol[0], font=fo, fill=(255, 255, 255), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0))
            if reveal and fake:
                d.rounded_rectangle((cx - 110, y + fh // 2 - 45, cx + 110, y + fh // 2 + 45), 20, fill=ACCENT_RED)
                d.text((cx, y + fh // 2), "FAKE", font=R.font("Black", 60), fill=(255, 255, 255), anchor="mm")
        if reveal:
            fw_, wl = R.wrap(d, q["why"], "Black", 54, 920, 2, min_size=36)
            R.center_text(d, wl, fw_, R.W // 2, 1300, (255, 255, 255), stroke=4, stroke_fill=(0, 0, 0))
        self.timer_y = 1290
        return im


# ---------------- content ----------------
def emoji_questions(n, rng):
    bank = [x for x in B.EMOJI if emoji_ok(x[1])]
    chosen = Q.pick_bank(bank, lambda x: "emoji:" + x[2], n, rng)
    out = []
    for cat, em, ans in chosen:
        wrong = rng.sample([a for c, _, a in bank if c == cat and a != ans], 3)
        opts = [ans] + wrong; rng.shuffle(opts)
        out.append({"q": f"Guess the {cat}: {em}", "say": f"Guess the {cat}.", "emoji": em, "cat": cat,
                    "answer": ans, "options": opts, "difficulty": "medium"})
    return out


def thisorthat_questions(n, rng):
    chosen = Q.pick_bank(B.THIS_OR_THAT, lambda x: "tot:" + x[0] + x[1] + x[2], n, rng)
    out = []
    for q, a, b, right, why in chosen:
        ans = a if right == "a" else b
        out.append({"q": q, "say": f"{q} {a}, or {b}?", "options": [a, b], "answer": ans, "why": why,
                    "say_answer": f"{ans}. {why}", "difficulty": "medium"})
    return out


FAKE_KINDS = {"swap": "The colors are swapped.", "vflip": "It's upside down.", "mirror": "It's mirrored.",
              "missing": "A detail is missing.", "shade": "One color is off."}


def fakeflag_questions(n, rng):
    import flags as F
    recent = json.loads(F.RECENT.read_text()) if F.RECENT.exists() else []
    pool = [c for c in F.NAMES if c not in recent[-40:]] or list(F.NAMES)
    rounds, used = [], set()
    for _ in range(400):
        if len(rounds) == n * 2: break
        avail = [c for c in pool if c not in used]
        if len(avail) < 4: break
        codes = rng.sample(avail, 4)
        fake = codes[0]; kind = rng.choice(list(FAKE_KINDS))
        img, _ = F.alter(fake, kind, rng)
        if img is None: continue
        diff = F._diff(F.load(fake, img.size), img)
        if diff < (0.05 if kind == "shade" else 0.035): continue  # change must be visible at tile size
        if any(F._diff(F.load(c, img.size), img) < 0.03 for c in codes[1:]): continue  # fake looks like another real tile (e.g. Mali mirrored = Guinea)
        used.update(codes)
        rng.shuffle(codes)
        rounds.append({"codes": codes, "fake": fake, "img": img, "kind": kind, "diff": diff})
    rng.shuffle(rounds)
    rounds = sorted(rounds[:n], key=lambda r: -r["diff"])  # obvious -> subtle
    F.RECENT.parent.mkdir(exist_ok=True)
    F.RECENT.write_text(json.dumps((recent + [c for r in rounds for c in r["codes"]])[-60:]))
    diffs = ["easy", "easy", "medium", "hard"] + ["hard"] * n
    out = []
    for i, r in enumerate(rounds):
        names = [F.NAMES[c] for c in r["codes"]]; fname = F.NAMES[r["fake"]]
        fl = [(F.NAMES[c], r["img"] if c == r["fake"] else F.load(c, r["img"].size)) for c in r["codes"]]
        out.append({"q": f"Which flag is fake? {', '.join(names)}", "say": "Which flag is fake?", "options": names,
                    "answer": fname, "flags": fl, "why": f"{fname}: {FAKE_KINDS[r['kind']]}",
                    "say_answer": f"{fname} is fake. {FAKE_KINDS[r['kind']]}", "difficulty": diffs[i], "kind": r["kind"]})
    return out


def genius_question(rng):
    for cat in rng.sample(GENIUS_CATS, len(GENIUS_CATS)):
        try:
            return Q.pick(cat, 1, rng, [("hard", 1)]), Q.CATEGORIES[cat]
        except Exception as e:
            print("genius pick failed:", cat, e)
    raise RuntimeError("no hard question available")


def make(fmt, hook_tpl, voice, out_path, tts, seed, theme, rng):
    """Build one video of a new format. Returns (duration, questions, category, hook)."""
    n = ROUNDS[fmt]; category = {"emoji": "Emoji", "thisorthat": "This or That", "fakeflag": "Flags"}.get(fmt)
    if fmt == "emoji": qs, scene = emoji_questions(n, rng), EmojiScene
    elif fmt == "thisorthat": qs, scene = thisorthat_questions(n, rng), ThisOrThatScene
    elif fmt == "fakeflag": qs, scene = fakeflag_questions(n, rng), FakeFlagScene
    else: (qs, category), scene = genius_question(rng), None
    hook = hook_tpl.format(n=len(qs))
    dur = R.build(qs, category, hook, voice, out_path, tts, seed, theme, scene_cls=scene,
                  cd=COUNTDOWN[fmt], closing=CLOSING[fmt])
    return dur, qs, category, hook
