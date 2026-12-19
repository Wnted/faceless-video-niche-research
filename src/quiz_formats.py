"""Newer quiz Short formats. All reuse render.build's loop-friendly timeline (question on screen at frame 0
with the hook in the banner, last reveal ends on the same layout with the closing line).

  emoji      guess the movie / country / word from emojis (4 options)
  thisorthat two options, which is older / bigger / faster ... (fact-checked bank, spoken explanation)
  genius     one hard OpenTDB question, ~15-20 s, longer countdown
  fakeflag   four labelled flags, one is altered (mirrored, flipped, colors swapped ...)
  listfill   "GUESS THE 6 {THING}": one screen, 6 numbered slots, each answer fills its slot in green (easy -> hard)
"""
import json, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import render as R
import questions as Q
import quiz_bank as B

FORMATS = ["emoji", "thisorthat", "genius", "fakeflag", "listfill"]
HOOKS = {  # honest: each one describes exactly what the video contains
    "emoji": ["Guess it from the emojis", "Can you read these emojis?", "Emoji quiz: {n} rounds",
              "Can you get all {n} from emojis?"],
    "thisorthat": ["This or that? Pick fast", "Which one is it? {n} rounds", "These answers surprise people",
                   "Trust your gut: {n} rounds"],
    "genius": ["One hard question. 5 seconds.", "Can you get this hard one?", "Genius level question",
               "This one is rated HARD"],
    "fakeflag": ["One of these flags is fake", "Spot the fake flag", "Can you find the fake flag?",
                 "{n} rounds: find the fake flag"],
    "listfill": ["Number {k} is the real test", "Only geniuses get number {k}", "Can you fill all {n}?",
                 "Most people stop at number {k}"],
}
CLOSING = {"emoji": "How many did you get?", "thisorthat": "How many did you get?",
           "genius": "Did you get it?", "fakeflag": "How many did you spot?", "listfill": "Comment your score!"}
COUNTDOWN = {"emoji": 3.0, "thisorthat": 3.0, "genius": 5.0, "fakeflag": 3.5, "listfill": 3.0}  # spec section 3
ROUNDS = {"emoji": 5, "thisorthat": 4, "genius": 1, "fakeflag": 4, "listfill": 6}  # default; the count arm (4|6) overrides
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


# ---------------- scenes (layer API, docs/quiz-design.md section 3) ----------------
import math
import anim as A


class EmojiScene(R.Scene):
    """Card 340-720: category pill + emoji row (each emoji pops in, 0.1 s stagger) before the 4 option tiles."""
    fmt, karaoke = "emoji", False

    def make_layers(self, i, n, q):
        L = super().make_layers(i, n, q)
        card = R.panel(960, 380, (255, 255, 255), radius=44, grad=False, outline=None, shadow=0.55, sdy=12)
        lab = R.pill(f"GUESS THE {q['cat'].upper()}", 52, self.acc, R.INK)
        card.alpha_composite(lab, (int(card.width / 2 - lab.width / 2), 20 + 22))
        L["card"] = card
        k = len(q["emoji"]); size = min(230, int((900 - 30 * (k - 1)) / max(k, 1)))
        L["emojis"] = [emoji_img(ch, size) for ch in q["emoji"]]
        return L

    def emoji_times(self, q, lead, i):
        """Q1: the emoji row builds from frame 0 (striking first frame); later rounds: right after the slide-in."""
        t0 = 0.0 if i == 1 else lead
        return [t0 + k * 0.1 for k in range(len(q["emoji"]))]

    def extra_sfx(self, q, lead, i):
        return [(t, f"pop{1 + k % 4}") for k, t in enumerate(self.emoji_times(q, lead, i))]

    def opts_at(self, q, lead, ql):
        return max(lead + ql + 0.05, lead + 0.1 * len(q["emoji"]) + 0.25)

    def body(self, p, L):
        cy = (R.CARD_Y[0] + R.CARD_Y[1]) / 2; card = self.card_sprite(p, L, cy)
        out = [card]; ems = L["emojis"]; gap = 30
        tw = sum(e.width for e in ems) + gap * (len(ems) - 1); x = R.W / 2 - tw / 2
        times = self.emoji_times(p.q, p.lead, p.i)
        for k, e in enumerate(ems):
            if p.kind != "q": s = 1.0
            elif p.i == 1: s = A.lerp(1.12, 1.0, A.ease_out_cubic(A.prog(p.lt, times[k], 0.2)))  # visible in frame 0
            else: s = A.ease_out_back(A.prog(p.lt, times[k], 0.22), 2.0)
            out.append(A.Sprite(e, x + e.width / 2, cy + 45, s * card.scale)); x += e.width + gap
        return out + self.option_sprites(p, L)


def _big_tile(text, col, w=880, h=330):
    def make():
        im = R.panel(w, h, col, radius=48)
        d = ImageDraw.Draw(im); f, lines = R.wrap(d, text, "Black", 86, w - 240, 2, min_size=52)  # room for the check
        lh = f.size * 1.12; y0 = im.height / 2 - lh * len(lines) / 2 + lh / 2
        for k, l in enumerate(lines): R.text_layer(im, (im.width / 2, y0 + k * lh), l, f, (255, 255, 255), shadow=4)
        return im
    return R.cached(("big", text, col, w, h), make)


class ThisOrThatScene(R.Scene):
    """Question card on top, option A / B as two big tiles with a VS badge between them, fact card under them."""
    fmt, karaoke = "thisorthat", False
    TILE_H, VS_GAP = 300, 84

    def make_layers(self, i, n, q):
        L = {"chip": R.pill(f"Q{i}/{n}", 44, self.acc), "card": self.card(q["q"], -1, size=80, min_size=60)}
        L["tiles"] = [_big_tile(o, R.OPT_COLS[k], h=self.TILE_H) for k, o in enumerate(q["options"])]
        L["tiles_ok"] = [_big_tile(o, R.GREEN, h=self.TILE_H) for o in q["options"]]
        L["glow"] = [R.glow(t, R.GREEN, 30) for t in L["tiles_ok"]]
        def vs():
            im = Image.new("RGBA", (170, 170), (0, 0, 0, 0)); sh = Image.new("RGBA", (160, 160), (0, 0, 0, 150))
            im.paste(sh, (5, 10), R.circle_mask(160)); im.paste(Image.new("RGBA", (160, 160), (255, 255, 255, 255)), (5, 2), R.circle_mask(160))
            im.paste(Image.new("RGBA", (144, 144), self.acc + (255,)), (13, 10), R.circle_mask(144))
            return R.text_layer(im, (85, 82), "VS", R.font("Black", 64), R.INK)
        L["vs"] = R.cached(("vs", self.acc), vs)
        cb = R.CARD_Y[0] + L["card"].height - 40  # card bottom (card canvas has 20 px padding each side)
        ya = cb + 36 + self.TILE_H / 2; yb = ya + self.TILE_H + self.VS_GAP
        L["ys"], L["vs_y"], L["bottom"] = [ya, yb], (ya + yb) / 2, yb + self.TILE_H / 2
        if q.get("why"): L["explain"] = R.explain_img(q["why"], self.acc)
        return L

    def opts_at(self, q, lead, ql):  # Q1: both tiles in frame 0 (striking first frame); later: while they are read out
        if getattr(self, "cur_i", 1) == 1: return 0.0
        say = q.get("say", q["q"]); return lead + ql * min(1.0, len(q["q"]) / max(1, len(say))) * 0.95

    def body(self, p, L):
        card = self.card_sprite(p, L, R.CARD_Y[0] + L["card"].height / 2 - 20)
        out = [card] + self.option_sprites(p, L, ys=L["ys"])
        e = 1.0 if p.kind != "q" or (p.i == 1 and p.opts_at <= 0) else A.ease_out_back(A.prog(p.lt, p.opts_at + 0.1, 0.25), 2.0)
        if e > 0: out.append(A.Sprite(L["vs"], R.OPT_CX, L["vs_y"], e))
        return out

    def reveal_extra(self, p, L):
        if p.kind != "reveal" or "explain" not in L: return []
        k = A.ease_out_back(A.prog(p.lt, 0.4, 0.25))
        if k <= 0: return []
        img = L["explain"]; y = min(L["bottom"] + 24 + img.height / 2, 1590 - img.height / 2)
        return [A.Sprite(img, R.OPT_CX, y, A.lerp(0.8, 1, k), min(1, k * 2))]


def _flag_tile(name, img, k, w=420, h=280, border=(255, 255, 255), label=True):
    """Flag with a white frame, letter badge and its name (52 px) underneath; one sprite so it pops / dims as a unit."""
    def make():
        fr = 10; im = Image.new("RGBA", (w + 2 * fr + 40, h + 2 * fr + 40 + (80 if label else 0)), (0, 0, 0, 0))
        pan = R.panel(w + 2 * fr, h + 2 * fr, border, radius=22, grad=False, outline=None, shadow=0.55)
        im.alpha_composite(pan, (0, 0))
        im.paste(img.resize((w, h), Image.LANCZOS), (20 + fr, 20 + fr), R.rr_mask(w, h, 12))
        b = R.pill("ABCD"[k], 40, (20, 22, 40), (255, 255, 255), padx=18, h=66)
        im.alpha_composite(b, (6, 6))
        if label:
            t = R.text_img(name.upper(), "Black", 52, max_w=w + 20, max_lines=1, min_size=32, stroke=5)
            im.alpha_composite(t, (int(im.width / 2 - t.width / 2), h + 2 * fr + 40))
        return im
    return R.cached(("flag", name, id(img), k, w, h, border, label), make)


class FakeFlagScene(R.Scene):
    """2x2 grid of big labelled flags under a one-line question card; reveal stamps FAKE on the altered one."""
    fmt, karaoke = "fakeflag", False
    POS = [(300, 730), (740, 730), (300, 1110), (740, 1110)]  # canvas centres; the frame sits 40 px above

    def make_layers(self, i, n, q):
        L = {"chip": R.pill(f"Q{i}/{n}", 44, self.acc), "card": self.card("Which flag is fake?", -1, size=84)}
        L["tiles"] = [_flag_tile(nm, im, k) for k, (nm, im) in enumerate(q["flags"])]
        fake = [k for k, (nm, _) in enumerate(q["flags"]) if nm == q["answer"]][0]
        L["fake"] = fake
        L["tile_red"] = _flag_tile(q["flags"][fake][0], q["flags"][fake][1], fake, border=R.RED)
        L["glow"] = R.glow(L["tile_red"], R.RED, 26)
        L["stamp"] = R.cached(("stamp",), lambda: R.pill("FAKE", 84, R.RED, (255, 255, 255), padx=34).rotate(12, expand=True, resample=Image.BICUBIC))
        if q.get("why"): L["explain"] = R.explain_img(q["why"], self.acc)
        return L

    def body(self, p, L):
        card = self.card_sprite(p, L, R.CARD_Y[0] + L["card"].height / 2 - 20); out = [card]
        for k, (t, (x, y)) in enumerate(zip(L["tiles"], self.POS)):
            fake = k == L["fake"]
            if p.kind == "q":
                if p.i == 1 and p.opts_at <= 0:
                    out.append(A.Sprite(t, x, y, A.lerp(1.04, 1.0, A.ease_out_cubic(A.prog(p.lt, k * 0.05, 0.2))))); continue
                e = A.ease_out_cubic(A.prog(p.lt, p.opts_at + k * 0.08, 0.18))
                if e > 0: out.append(A.Sprite(t, x, y + 60 * (1 - e), 1, e))
                continue
            if p.kind == "count" or p.lt < 0.15: out.append(A.Sprite(t, x, y)); continue
            lt = p.lt - 0.15
            if not fake:
                out.append(A.Sprite(t, x, y, 1, A.lerp(1, 0.35, A.prog(lt, 0, 0.15)))); continue
            s = 1 + 0.12 * A.ease_out_cubic(A.prog(lt, 0, 0.12)) - 0.06 * A.ease_out_cubic(A.prog(lt, 0.12, 0.13))
            out.append(A.Sprite(L["glow"], x, y, s, 0.6 + 0.25 * math.sin(p.T * 5)))
            out.append(A.Sprite(L["tile_red"], x, y, s))
            cs = A.lerp(2.2, 1.0, A.ease_out_cubic(A.prog(lt, 0.05, 0.15)))
            out.append(A.Sprite(L["stamp"], x, y - 40, cs, min(1, A.prog(lt, 0.05, 0.05) * 2)))
        return out

    def reveal_extra(self, p, L):
        if p.kind != "reveal" or "explain" not in L: return []
        k = A.ease_out_back(A.prog(p.lt, 0.4, 0.25))
        if k <= 0: return []
        img = L["explain"]
        return [A.Sprite(img, R.OPT_CX, 1330 + img.height / 2, A.lerp(0.8, 1, k), min(1, k * 2))]

    def opts_at(self, q, lead, ql):  # the flags are the question: on screen from frame 0 (Q1) / as the slide lands
        return 0.0 if getattr(self, "cur_i", 1) == 1 else 0.2

    def pop_span(self, q): return 0.08 * 3 + 0.18

    def pop_times(self, q, opts_at): return [] if opts_at <= 0 else [opts_at + k * 0.08 for k in range(4)]


class ListFillScene(R.Scene):
    """One screen: prompt card + numbered list that fills in green (easy -> hard). The list does not slide between rounds."""
    fmt, karaoke, opts_after_audio, slide_between = "listfill", False, False, False
    ROW0, ROW_H, ROW_GAP = 560, 112, 10

    def make_layers(self, i, n, q):
        L = {"chip": R.pill(f"{i}/{n}", 44, self.acc)}
        def card():
            w = 960; d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
            head = f"GUESS THE {n} {q['thing'].upper()}"; fh = R.font("Black", 44)
            while d.textlength(head, font=fh) > w - 80 and fh.size > 30: fh = R.font("Black", fh.size - 2)
            fq, ql = R.wrap(d, q["q"], "Black", 80, w - 80, 1, min_size=52)
            h = 30 + fh.size + 18 + int(fq.size * 1.15) + 30
            im = R.panel(w, h, (255, 255, 255), radius=40, grad=False, outline=None, shadow=0.55, sdy=12)
            R.text_layer(im, (im.width / 2, 20 + 30 + fh.size / 2), head, fh, (110, 115, 140))
            R.text_layer(im, (im.width / 2, 20 + 30 + fh.size + 18 + fq.size * 0.58), ql[0], fq, R.INK)
            return im
        L["card"] = R.cached(("lfcard", q["q"], q["thing"], n), card)
        return L

    def row(self, k, state, ans=""):
        def make():
            col = {"done": R.GREEN, "now": (255, 255, 255), "next": (34, 38, 70)}[state]
            im = R.panel(880, self.ROW_H, col, radius=30, grad=state != "next",
                         outline=(self.acc + (255,)) if state == "now" else (255, 255, 255, 40), ow=6 if state == "now" else 3)
            fg = R.INK if state == "now" else (255, 255, 255) if state == "done" else (150, 155, 185)
            R.text_layer(im, (20 + 64, im.height / 2), str(k), R.font("Black", 56), fg)
            txt = ans.upper() if state == "done" else "?" if state == "now" else ""
            if txt:
                d = ImageDraw.Draw(im); f, l = R.wrap(d, txt, "Black", 60, 880 - 170, 1, min_size=36)
                R.text_layer(im, (20 + 140, im.height / 2), l[0], f, fg, anchor="lm", shadow=3 if state == "done" else 0)
            return im
        return R.cached(("lfrow", k, state, ans, self.acc), make)

    def body(self, p, L):
        cs = 1.0
        if p.kind == "q": cs = A.lerp(0.9 if p.i > 1 else 1.08, 1.0, A.ease_out_back(A.prog(p.lt, 0, 0.22)))
        elif p.kind == "count": cs = 1.0 + 0.0075 * (1 - math.cos(2 * math.pi * p.T / 1.6))
        out = [A.Sprite(L["card"], R.W / 2, R.CARD_Y[0] + L["card"].height / 2 - 20, cs)]
        for k in range(1, p.n + 1):
            y = self.ROW0 + (k - 1) * (self.ROW_H + self.ROW_GAP) + self.ROW_H / 2
            if k < p.i: out.append(A.Sprite(self.row(k, "done", self.answers[k - 1]), R.OPT_CX, y)); continue
            if k > p.i: out.append(A.Sprite(self.row(k, "next"), R.OPT_CX, y)); continue
            if p.kind == "reveal" and p.lt >= 0.15:
                lt = p.lt - 0.15
                s = 1 + 0.08 * A.ease_out_cubic(A.prog(lt, 0, 0.12)) - 0.08 * A.ease_out_cubic(A.prog(lt, 0.12, 0.15))
                img = self.row(k, "done", self.answers[k - 1])
                out.append(A.Sprite(R.glow(img, R.GREEN, 22), R.OPT_CX, y, s, 0.6))
                out.append(A.Sprite(img, R.OPT_CX, y, s))
                out.append(A.Sprite(R.check_icon(90), R.OPT_CX + 440 * s - 70, y, A.lerp(2, 1, A.ease_out_cubic(A.prog(lt, 0, 0.15)))))
            else:
                pulse = 1.0 + (0.02 * math.sin(p.T * 6) if p.kind == "count" else 0)
                out.append(A.Sprite(self.row(k, "now"), R.OPT_CX, y, pulse))
        return out

    def reveal_extra(self, p, L): return []


def listfill_questions(n, rng):
    """n prompts from one LISTFILL bank, easy -> hard (2/2/2 for 6, 4/3/3 for 10). Returns (questions, thing, k = the
    last slot: the hardest one, so "Number {k} is the real test" stays honest)."""
    thing = rng.choice(sorted(B.LISTFILL)); tq, ts, items = B.LISTFILL[thing]
    h = round(n * 0.3); plan = [("easy", n - 2 * h), ("medium", h), ("hard", h)]
    chosen = []
    for diff, k in plan:
        if k: chosen += Q.pick_bank([x for x in items if x[2] == diff], lambda x, t=thing: f"lf:{t}:{x[0]}", k, rng)
    qs = [{"q": tq.format(p=p), "say": ts.format(p=p), "answer": a, "options": [a], "say_answer": f"{a}.",
           "difficulty": d_, "thing": thing} for p, a, d_ in chosen]
    return qs, thing, len(qs)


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
                    "say_answer": f"{ans}!", "difficulty": "medium"})  # the why is on the fact card, not read out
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


def make(fmt, hook_tpl, voice, out_path, tts, seed, theme, rng, n=None, music="bed", hook_style="challenge"):
    """Build one video of a new format. Returns (duration, questions, category, hook).
    theme: ignored (the look is fixed per format, render.FORMAT_THEME). n: rounds (count arm), default ROUNDS[fmt]."""
    n = ROUNDS[fmt] if fmt in ("genius", "listfill") or not n else int(n)
    category = {"emoji": "Emoji", "thisorthat": "This or That", "fakeflag": "Flags"}.get(fmt)
    if fmt == "emoji": qs, scene = emoji_questions(n, rng), EmojiScene
    elif fmt == "thisorthat": qs, scene = thisorthat_questions(n, rng), ThisOrThatScene
    elif fmt == "fakeflag": qs, scene = fakeflag_questions(n, rng), FakeFlagScene
    elif fmt == "listfill":
        qs, category, k = listfill_questions(n, rng); answers = [q["answer"] for q in qs]
        scene = type("LF", (ListFillScene,), {"answers": answers}); category = category.title()
    else: (qs, category), scene = genius_question(rng), type("Genius", (R.Scene,), {"fmt": "genius"})
    hook = hook_tpl.format(n=len(qs), k=k if fmt == "listfill" else len(qs))
    dur = R.build(qs, category, hook, voice, out_path, tts, seed, scene_cls=scene, cd=COUNTDOWN[fmt],
                  closing=CLOSING[fmt], fmt=fmt, music=music, hook_style=hook_style)
    return dur, qs, category, hook
