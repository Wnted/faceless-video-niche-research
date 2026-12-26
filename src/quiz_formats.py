"""Newer quiz Short formats. All reuse render.build's loop-friendly timeline (question on screen at frame 0
with the hook in the banner, last reveal ends on the same layout with the closing line).

  emoji      guess the movie / country / word from emojis (4 options)
  thisorthat two options, which is older / bigger / faster ... (fact-checked bank, spoken explanation)
  genius     one hard OpenTDB question, ~15-20 s, longer countdown
  fakeflag   four labelled flags, one is altered (mirrored, flipped, colors swapped ...)
  clues      guess the country from 3 clues, vague -> giveaway, the reveal shows its flag (no options)
  listfill   "GUESS THE 6 {THING}": one screen, 6 numbered slots, each answer fills its slot in green (easy -> hard)
  findit     one picture puzzle, 12-15 s: odd one out / hidden object / what moved (drawn and timed by find_it.py)
"""
import json, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import render as R
import questions as Q
import quiz_bank as B
import find_it as FI

FORMATS = ["emoji", "thisorthat", "genius", "fakeflag", "listfill", "clues", "findit"]
HOOKS = {  # honest: each one is true by construction (claims_lint.py); the last round is always the hardest one
    "emoji": ["Guess it from the emojis", "Can you read these emojis?", "The last one is the hardest",
              "Can you get all {n} from emojis?"],
    "thisorthat": ["Pick fast", "Which one is it? Pick fast", "Can you get all {n}?", "Trust your gut on these"],
    "genius": ["One hard question. 5 seconds.", "Can you get this hard one?", "Just one question. Can you get it?",
               "This one is rated HARD"],
    "fakeflag": ["One of these flags is fake", "Spot the fake flag", "Can you find the fake flag?",
                 "The last fake is the hardest"],
    "listfill": ["Number {k} is the hardest", "Can you get all {n}?", "Can you get number {k}?", "Hardest one last"],
    "clues": ["Guess the country from 3 clues", "Can you get it from clue 1?", "Three clues, one country",
              "How many clues do you need?"],
    "findit": FI.all_titles(),  # each puzzle picks from its own 3 titles (find_it.words)
}
CLOSING = {"emoji": "How many did you get?", "thisorthat": "How many did you get?",
           "genius": "Did you get it?", "fakeflag": "How many did you spot?", "listfill": "Comment your score!",
           "clues": "How many did you get?", "findit": ""}
COUNTDOWN = {"emoji": 3.0, "thisorthat": 3.0, "genius": 5.0, "fakeflag": 3.5, "listfill": 3.0, "clues": 3.0, "findit": 10.5}  # spec section 3
ROUNDS = {"emoji": 5, "thisorthat": 4, "genius": 1, "fakeflag": 4, "listfill": 6, "clues": 3, "findit": 1}  # default; the count arm (4|6) overrides
GENIUS_CATS = [9, 17, 22, 23]  # general, science, geography, history: hard but answerable
ACCENT_RED = (239, 68, 68)
# The last line, spoken and on screen: one easy question instead of "comment your score" twice (9 comments on 16,004 views).
ASK = {"emoji": "Which one got you?", "fakeflag": "Which fake fooled you?", "listfill": "Which number got you?",
       "clues": "Which clue did you need?"}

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

    CARD_H, TILE_H, TILE_GAP, OPT0 = 420, 128, 20, 800  # card 340-760, tiles 800-1372, ring 1375-1585

    def make_layers(self, i, n, q):
        L = super().make_layers(i, n, q)
        card = R.panel(960, self.CARD_H, (255, 255, 255), radius=44, grad=False, outline=None, shadow=0.55, sdy=12)
        lab = R.pill(f"GUESS THE {q['cat'].upper()}", 48, self.acc, R.INK)
        card.alpha_composite(lab, (int(card.width / 2 - lab.width / 2), 20 + 16))
        L["card"] = card
        k = len(q["emoji"]); size = min(270, int((840 - 24 * (k - 1)) / max(k, 1)))  # panel: emojis must be huge
        L["emojis"] = [emoji_img(ch, size) for ch in q["emoji"]]
        L["tiles"] = [self.option_tile(j, o, h=self.TILE_H) for j, o in enumerate(q["options"])]
        L["tiles_ok"] = [self.option_tile(j, o, R.GREEN, h=self.TILE_H) for j, o in enumerate(q["options"])]
        L["glow"] = [R.glow(t, R.GREEN, 26) for t in L["tiles_ok"]]
        return L

    def tile_y(self, k): return self.OPT0 + self.TILE_H / 2 + k * (self.TILE_H + self.TILE_GAP)

    def extra_sfx(self, q, lead, i):  # every round: the emoji row pops in as the round starts (never an empty card)
        return [(0.02 + k * 0.08, f"pop{1 + k % 4}") for k in range(len(q["emoji"]))]

    def body(self, p, L):
        cy = R.CARD_Y[0] + self.CARD_H / 2; card = self.card_sprite(p, L, cy)
        out = [card]; ems = L["emojis"]; gap = 24
        tw = sum(e.width for e in ems) + gap * (len(ems) - 1); x = R.W / 2 - tw / 2
        for k, e in enumerate(ems):
            s = 1.0 if p.kind != "q" else A.lerp(1.06, 1.0, A.ease_out_back(A.prog(p.lt, 0.02 + k * 0.08, 0.22), 2.0))
            out.append(A.Sprite(e, x + e.width / 2, cy + 40, s * card.scale)); x += e.width + gap
        return out + self.option_sprites(p, L)


def _big_tile(text, col, w=880, h=330):
    """Option tile for this-or-that: a big picture (emoji, B.TOT_EMOJI) on the left, the text on the right."""
    def make():
        im = R.panel(w, h, col, radius=48)
        em = B.TOT_EMOJI.get(text); em = emoji_img(em, min(230, h - 70)) if em else None
        x0 = 20 + 40 + (em.width + 30 if em else 0); x1 = 20 + w - 120  # 120 px right: room for the check
        if em:
            disc = Image.new("RGBA", (em.width + 40, em.width + 40), (0, 0, 0, 0))
            disc.paste(Image.new("RGBA", disc.size, (255, 255, 255, 60)), (0, 0), R.circle_mask(disc.width))
            im.alpha_composite(disc, (20 + 20, int(im.height / 2 - disc.height / 2)))
            im.alpha_composite(em, (20 + 40, int(im.height / 2 - em.height / 2)))
        d = ImageDraw.Draw(im); f, lines = R.wrap(d, text, "Black", 86, x1 - x0, 2, min_size=52)
        lh = f.size * 1.12; y0 = im.height / 2 - lh * len(lines) / 2 + lh / 2
        for k, l in enumerate(lines): R.text_layer(im, ((x0 + x1) / 2, y0 + k * lh), l, f, (255, 255, 255), shadow=4)
        return im
    return R.cached(("big", text, col, w, h), make)


class ThisOrThatScene(R.Scene):
    """Question card on top, option A / B as two big tiles with a VS badge between them, fact card under them."""
    fmt, karaoke, min_after = "thisorthat", False, 1.2  # 2 options: reveal sooner (panel: ~7 s think was too long)
    TILE_H, VS_GAP = 340, 70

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

    def body(self, p, L):
        card = self.card_sprite(p, L, R.CARD_Y[0] + L["card"].height / 2 - 20)
        out = [card] + self.option_sprites(p, L, ys=L["ys"])
        e = 1.0 if p.kind != "q" or p.opts_at <= 0 else A.ease_out_back(A.prog(p.lt, p.opts_at + 0.1, 0.25), 2.0)
        if e > 0: out.append(A.Sprite(L["vs"], R.OPT_CX, L["vs_y"], e))
        return out

    def reveal_extra(self, p, L):
        if p.kind != "reveal" or "explain" not in L: return []
        k = A.ease_out_back(A.prog(p.lt, 0.4, 0.25))
        if k <= 0: return []
        img = L["explain"]; y = min(L["bottom"] + 24 + img.height / 2, 1590 - img.height / 2)
        return [A.Sprite(img, R.OPT_CX, y, A.lerp(0.8, 1, k), min(1, k * 2))]


def _flag_tile(name, img, k, w=400, h=267, border=(255, 255, 255), label=True):
    """Flag with a white frame, letter badge and its name (52 px) underneath; one sprite so it pops / dims as a unit."""
    def make():
        fr = 10; im = Image.new("RGBA", (w + 2 * fr + 40, h + 2 * fr + 40 + (80 if label else 0)), (0, 0, 0, 0))
        pan = R.panel(w + 2 * fr, h + 2 * fr, border, radius=22, grad=False, outline=None, shadow=0.55)
        im.alpha_composite(pan, (0, 0))
        im.paste(img.resize((w, h), Image.LANCZOS), (20 + fr, 20 + fr), R.rr_mask(w, h, 12))
        b = R.pill("ABCD"[k], 40, (20, 22, 40), (255, 255, 255), padx=18, h=66)
        im.alpha_composite(b, (6, 6))
        if label:
            t = R.text_img(name.upper(), "Black", 60, max_w=w + 20, max_lines=1, min_size=36, stroke=7)
            im.alpha_composite(t, (int(im.width / 2 - t.width / 2), h + 2 * fr + 40))
        return im
    return R.cached(("flag", name, id(img), k, w, h, border, label), make)


class FakeFlagScene(R.Scene):
    """2x2 grid of big labelled flags under a one-line question card; reveal stamps FAKE on the altered one."""
    fmt, karaoke = "fakeflag", False
    POS = [(290, 723), (750, 723), (290, 1113), (750, 1113)]  # canvas centres (frame 40 px above); 40 px gutters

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
                s = A.lerp(1.04, 1.0, A.ease_out_cubic(A.prog(p.lt, k * 0.05, 0.2))) if p.i == 1 else 1.0
                out.append(A.Sprite(t, x, y, s)); continue  # all four on screen from the first frame (no ghost tile)
            if p.kind == "count" or p.lt < 0.15: out.append(A.Sprite(t, x, y)); continue
            lt = p.lt - 0.15
            if not fake:
                out.append(A.Sprite(t, x, y, 1, A.lerp(1, 0.35, A.prog(lt, 0, 0.15)))); continue
            s = 1 + 0.12 * A.ease_out_cubic(A.prog(lt, 0, 0.12)) - 0.06 * A.ease_out_cubic(A.prog(lt, 0.12, 0.13))
            out.append(A.Sprite(L["glow"], x, y, s, 0.6 + 0.25 * math.sin(p.T * 5)))
            out.append(A.Sprite(L["tile_red"], x, y, s))
            cs = A.lerp(2.2, 1.0, A.ease_out_cubic(A.prog(lt, 0.05, 0.15)))
            out.append(A.Sprite(L["stamp"], x, y - 40, cs, min(1, A.prog(lt, 0.05, 0.05) * 2)))
            out += R.confetti(lt, x, y - 40, seed=p.i * 11)
        return out

    def reveal_extra(self, p, L):
        if p.kind != "reveal" or "explain" not in L: return []
        k = A.ease_out_back(A.prog(p.lt, 0.4, 0.25))
        if k <= 0: return []
        img = L["explain"]
        return [A.Sprite(img, R.OPT_CX, self.explain_y(img), A.lerp(0.8, 1, k), min(1, k * 2))]


class ListFillScene(R.Scene):
    """One screen: prompt card + numbered list that fills in green (easy -> hard). The list does not slide between rounds."""
    fmt, karaoke, opts_after_audio, slide_between = "listfill", False, False, False
    ROW0, ROW_H, ROW_GAP = 668, 102, 12  # card 340-~650 (with picture), rows 668-1352, ring 1375-1585
    CARD_W, CARD_TOP, ROW_W, ROW_CX = 960, R.CARD_Y[0], 880, R.OPT_CX  # tiktok_scenes.py has its own
    CARD_VIS, CARD_LINES = 200, 1
    ROW_PAD = 170                          # width of a row that is no answer text

    def make_layers(self, i, n, q):
        L = {"chip": R.pill(f"{i}/{n}", 44, self.acc)}
        def card():
            w = self.CARD_W; d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
            head = f"GUESS THE {n} {q['thing'].upper()}"; fh = R.font("Black", 44)
            while d.textlength(head, font=fh) > w - 80 and fh.size > 30: fh = R.font("Black", fh.size - 2)
            vis = listfill_visual(q, self.CARD_VIS)  # picture of what is asked (parent animal / the country's flag)
            tx0 = 40 + (vis.width + 30 if vis is not None else 0)
            fq, ql = R.wrap(d, q["q"], "Black", 84, w - tx0 - 40, self.CARD_LINES, min_size=52)
            body_h = max(int(fq.size * 1.15) * len(ql), vis.height if vis is not None else 0)
            h = 26 + fh.size + 16 + body_h + 30
            im = R.panel(w, h, (255, 255, 255), radius=40, grad=False, outline=None, shadow=0.55, sdy=12)
            R.text_layer(im, (im.width / 2, 20 + 26 + fh.size / 2), head, fh, (70, 76, 110))
            by = 20 + 26 + fh.size + 16 + body_h / 2
            if vis is not None: im.alpha_composite(vis, (20 + 40, int(by - vis.height / 2)))
            for j, l in enumerate(ql): R.text_layer(im, (20 + (tx0 + w - 40) / 2, by + (j - (len(ql) - 1) / 2) * int(fq.size * 1.15)), l, fq, R.INK)
            return im
        L["card"] = R.cached(("lfcard", q["q"], q["thing"], n, self.CARD_W), card)
        return L

    def row(self, k, state, ans=""):
        def make():
            col = {"done": R.GREEN, "now": (255, 255, 255), "next": (34, 38, 70)}[state]
            im = R.panel(self.ROW_W, self.ROW_H, col, radius=30, grad=state != "next",
                         outline=(self.acc + (255,)) if state == "now" else (255, 255, 255, 40), ow=6 if state == "now" else 3)
            fg = R.INK if state == "now" else (255, 255, 255) if state == "done" else (150, 155, 185)
            R.text_layer(im, (20 + 64, im.height / 2), str(k), R.font("Black", 56), fg)
            txt = ans.upper() if state == "done" else "?" if state == "now" else ""
            if txt:
                d = ImageDraw.Draw(im); f, l = R.wrap(d, txt, "Black", 60, self.ROW_W - self.ROW_PAD, 1, min_size=36)
                R.text_layer(im, (20 + 140, im.height / 2), l[0], f, fg, anchor="lm", shadow=3 if state == "done" else 0)
            return im
        return R.cached(("lfrow", k, state, ans, self.acc, self.ROW_W, self.ROW_H), make)

    def body(self, p, L):
        cs = 1.0
        if p.kind == "q": cs = A.lerp(0.9 if p.i > 1 else 1.08, 1.0, A.ease_out_back(A.prog(p.lt, 0, 0.22)))
        elif p.kind == "count": cs = 1.0 + 0.0075 * (1 - math.cos(2 * math.pi * p.T / 1.6))
        out = [A.Sprite(L["card"], R.W / 2, self.CARD_TOP + L["card"].height / 2 - 20, cs)]
        for k in range(1, p.n + 1):
            y = self.ROW0 + (k - 1) * (self.ROW_H + self.ROW_GAP) + self.ROW_H / 2
            if k < p.i: out.append(A.Sprite(self.row(k, "done", self.answers[k - 1]), self.ROW_CX, y)); continue
            if k > p.i: out.append(A.Sprite(self.row(k, "next"), self.ROW_CX, y)); continue
            if p.kind == "reveal" and p.lt >= 0.15:
                lt = p.lt - 0.15
                s = 1 + 0.08 * A.ease_out_cubic(A.prog(lt, 0, 0.12)) - 0.08 * A.ease_out_cubic(A.prog(lt, 0.12, 0.15))
                img = self.row(k, "done", self.answers[k - 1])
                out.append(A.Sprite(R.glow(img, R.GREEN, 22), self.ROW_CX, y, s, 0.6))
                out.append(A.Sprite(img, self.ROW_CX, y, s))
                out.append(A.Sprite(R.check_icon(90), self.ROW_CX + self.ROW_W / 2 * s - 70, y, A.lerp(2, 1, A.ease_out_cubic(A.prog(lt, 0, 0.15)))))
                out += R.confetti(lt, self.ROW_CX, y, seed=k * 5, n=26, dur=0.9)
            else:
                pulse = 1.0 + (0.02 * math.sin(p.T * 6) if p.kind == "count" else 0)
                out.append(A.Sprite(self.row(k, "now"), self.ROW_CX, y, pulse))
        return out

    def reveal_extra(self, p, L): return []


def listfill_visual(q, size):
    """RGBA picture for a listfill prompt, or None: emoji of the animal (baby animals), the country's flag (capitals)."""
    thing, p = q.get("thing"), q.get("prompt")
    if thing == "baby animals" and p in B.LISTFILL_EMOJI: return emoji_img(B.LISTFILL_EMOJI[p], size)
    if thing == "capitals" and p:
        import flags as F
        code = {v.lower(): c for c, v in F.NAMES.items()}.get(p.lower().replace("the uk", "united kingdom"))
        if code:
            fw, fh = size * 3 // 2, size
            im = Image.new("RGBA", (fw + 12, fh + 12), (0, 0, 0, 0))
            im.paste(Image.new("RGBA", im.size, (30, 30, 40, 255)), (0, 0), R.rr_mask(im.width, im.height, 14))
            im.paste(F.load(code, (fw, fh)), (6, 6), R.rr_mask(fw, fh, 10)); return im
    return None


class CluesScene(R.Scene):
    """Card "Which country is it?" + 3 clue panels. Clue 1 is there from frame 0, clues 2 and 3 open as they are read out
    (their numbered slots are visible from the start). Reveal: the flag and the name where the timer was."""
    fmt, karaoke, has_options, min_after = "clues", False, False, 2.0
    Y0, ROW_H, GAP = 545, 250, 24  # card 340-~505, panels 545-1343, timer 1370-1590

    def clue_panel(self, k, text):
        def make():
            on = text is not None
            im = R.panel(960, self.ROW_H, (255, 255, 255) if on else (24, 28, 66), radius=36, grad=False,
                         outline=None if on else (255, 255, 255, 60), shadow=0.5 if on else 0.3)
            b = R.pill(f"CLUE {k + 1}", 38, self.acc if on else (70, 76, 120), R.INK if on else (170, 176, 210), padx=22, h=56)
            im.alpha_composite(b, (20 + 24, 20 + 12))
            d = ImageDraw.Draw(im)
            if on:
                f, lines = R.wrap(d, text, "Black", 66, 960 - 90, 2, min_size=48)
                if len(lines) > 1: f, lines = R.wrap(d, text, "Black", 58, 960 - 90, 2, min_size=48)  # clear of the "CLUE 1" pill
                if len(lines) == 2:  # even lines, no single short word below
                    w = " ".join(lines).split(); wide = lambda c: max(d.textlength(" ".join(x), font=f) for x in (w[:c], w[c:]))
                    cut = min(range(1, len(w)), key=wide); lines = [" ".join(w[:cut]), " ".join(w[cut:])]
                lh = f.size * 1.1; y0 = 20 + 84 + (self.ROW_H - 100) / 2 - lh * (len(lines) - 1) / 2
                for j, l in enumerate(lines): R.text_layer(im, (im.width / 2, y0 + j * lh), l, f, R.INK)
            else:
                R.text_layer(im, (im.width / 2, 20 + 90 + (self.ROW_H - 105) / 2), "?", R.font("Black", 96), (120, 128, 175))
            return im
        return R.cached(("clue", k, text, self.acc), make)

    def make_layers(self, i, n, q):
        import flags as F
        L = {"chip": R.pill(f"{i}/{n}", 44, self.acc), "card": self.card(q["q"], -1, size=76, min_size=60, max_lines=1)}
        L["on"] = [self.clue_panel(k, c) for k, c in enumerate(q["clues"])]
        L["off"] = [self.clue_panel(k, None) for k in range(len(q["clues"]))]
        def answer():
            fl = F.load(q["code"], (270, 180)); name = q["answer"].upper()
            im = R.panel(960, 220, R.GREEN, radius=36)
            im.paste(Image.new("RGBA", (282, 192), (255, 255, 255, 255)), (20 + 14, 20 + 14), R.rr_mask(282, 192, 16))
            im.paste(fl, (20 + 20, 20 + 20), R.rr_mask(270, 180, 12))
            d = ImageDraw.Draw(im); x0, x1 = 20 + 316, 20 + 960 - 24
            f, l = R.wrap(d, name, "Black", 92, x1 - x0, 1, min_size=54)
            R.text_layer(im, ((x0 + x1) / 2, im.height / 2), " ".join(l), f, (255, 255, 255), shadow=4)
            return im
        L["answer"] = R.cached(("clueans", q["code"], q["answer"]), answer)
        return L

    def opts_at(self, q, lead, ql):
        """Stores when each clue opens: as the voice reaches it (share of the spoken text). Nothing else to delay."""
        w = [len(c) + 6 for c in q["clues"]]; tot = sum(w)
        self.times = getattr(self, "times", {})
        self.times[q["code"]] = [0.0] + [lead + ql * sum(w[:k]) / tot for k in range(1, len(w))]
        return 0.0

    def extra_sfx(self, q, lead, i): return [(t, f"pop{k + 1}") for k, t in enumerate(self.times[q["code"]]) if t > 0]

    def body(self, p, L):
        out = [self.card_sprite(p, L, R.CARD_Y[0] + L["card"].height / 2 - 20)]
        times = getattr(self, "times", {}).get(p.q["code"], [0.0] * len(L["on"]))
        for k, t in enumerate(times):
            y = self.Y0 + self.ROW_H / 2 + k * (self.ROW_H + self.GAP)
            if p.kind == "q" and p.lt < t: out.append(A.Sprite(L["off"][k], R.W / 2, y)); continue
            s = A.lerp(1.05, 1.0, A.ease_out_cubic(A.prog(p.lt, t, 0.2))) if p.kind == "q" and (k or p.i == 1) else 1.0
            out.append(A.Sprite(L["on"][k], R.W / 2, y, s))
        return out

    def reveal_extra(self, p, L):
        if p.kind != "reveal": return []
        lt = p.lt - 0.15; k = A.ease_out_back(A.prog(lt, 0, 0.25))
        if k <= 0: return []
        y = 1480
        return [A.Sprite(L["answer"], R.W / 2, y, A.lerp(0.8, 1, k), min(1, k * 2))] + R.confetti(lt, R.W / 2, y - 60, seed=p.i * 7)


def medium_first(items, diff=lambda x: x.get("difficulty")):
    """Order for every quiz: open on a medium item (the opener must make people think, never the giveaway),
    then the rest easy -> hard so the hardest is always last (hooks like "number {k} is the real test" stay true)."""
    order = ["easy", "medium", "hard"]
    items = sorted(items, key=lambda x: order.index(diff(x)) if diff(x) in order else 1)
    meds = [k for k, x in enumerate(items) if diff(x) == "medium"]
    if meds and len(items) > 2 and meds[0] != len(items) - 1: items.insert(0, items.pop(meds[0]))
    return items


def pictured(thing, items):
    """Items to draw from: only those with a picture when at least one has a picture (no half-empty cards), else all."""
    has = [x for x in items if listfill_visual({"thing": thing, "prompt": x[0]}, 64) is not None]
    return has or items


def listfill_questions(n, rng):
    """n prompts from one LISTFILL bank, easy -> hard (2/2/2 for 6, 4/3/3 for 10). Returns (questions, thing, k = the
    last slot: a "hard" one, so "Number {k} is the hardest" stays honest)."""
    thing = rng.choice(sorted(B.LISTFILL)); tq, ts, items = B.LISTFILL[thing]; items = pictured(thing, items)
    # v2.2: no "easy" items (panel: puppy / cub = zero challenge, gone by item 3): medium then hard, hardest last
    h = n // 2; plan = [("medium", n - h), ("hard", h)]
    chosen = []
    for diff, k in plan:
        if k: chosen += Q.pick_bank([x for x in items if x[2] == diff], lambda x, t=thing: f"lf:{t}:{x[0]}", k, rng)
    qs = [{"q": tq.format(p=p), "say": ts.format(p=p), "answer": a, "options": [a], "say_answer": f"{a}.",
           "difficulty": d_, "thing": thing, "prompt": p} for p, a, d_ in chosen]
    return medium_first(qs), thing, len(qs)


# ---------------- content ----------------
def answer_slots(n, rng, k=4):
    """Tile index of the right answer per round: never the same twice in a row, at most twice in a video (up to 8 rounds)."""
    out = []
    for _ in range(n):
        free = [s for s in range(k) if s not in out[-1:] and out.count(s) < max(2, -(-n // k))]
        out.append(rng.choice(free or [s for s in range(k) if s not in out[-1:]]))
    return out


WORKSHEET_PACKS = Path(__file__).resolve().parent.parent / "data" / "worksheet_packs.json"


def pack_puzzles(packs=None):
    """(category, emojis, answer, difficulty, wrong answers) of every row in the worksheet packs with a "cat" (emoji_food, emoji_jobs
    ...): the same puzzles as rounds of an emoji Short. check_quiz.pack_choice_errors checks them."""
    packs = packs if packs is not None else json.loads(WORKSHEET_PACKS.read_text(encoding="utf-8"))["packs"]
    return [(p["cat"], q["img"]["emoji"].replace("\ufe0f", ""), q["a"], q["difficulty"], q["choices"])
            for p in packs if p.get("cat") for q in p["questions"]]


def emoji_questions(n, rng):
    """n emoji puzzles, the hard ones last, each with three believable wrong answers. Half of the rounds come from the movie / country /
    word bank the first emoji Shorts were made of (B.EMOJI, B.CLOSE_DECOYS), half from the worksheet packs (pack_puzzles)."""
    lvl = lambda a: "hard" if a in B.EMOJI_HARD else "easy" if a in B.EMOJI_EASY else "medium"
    old = [x + (lvl(x[2]), B.CLOSE_DECOYS[x[2]]) for x in B.EMOJI if emoji_ok(x[1])]
    try: new = [x for x in pack_puzzles() if emoji_ok(x[1])]
    except Exception as e: print("emoji packs skipped:", str(e)[:100]); new = []  # fail soft: the old bank alone
    nh = max(1, round(n / 3))  # ~1/3 hard, always the last rounds
    k = n // 2 if new else 0; kh = nh // 2 + (nh % 2 and rng.randrange(2)) if new else 0  # rounds from the packs; hard ones of them
    def pick(bank, hard, m): return Q.pick_bank([x for x in bank if (x[3] == "hard") == hard], lambda x: "emoji:" + x[2], m, rng) if m else []
    first = pick([x for x in new if x[3] == "medium"], False, min(1, k - kh))  # always one that makes people think, for the opener
    chosen = pick(old, False, n - nh - (k - kh)) + first + pick([x for x in new if x not in first], False, k - kh - len(first)); rng.shuffle(chosen)
    chosen.sort(key=lambda x: x[3] == "easy")  # opener: a not-instant one; easy ones in the middle
    last = pick(old, True, nh - kh) + pick(new, True, kh); rng.shuffle(last); chosen += last
    out = []; slots = answer_slots(len(chosen), rng)
    taken = {x[2] for x in chosen}  # never offer another round's answer as a wrong one (it gives that round away)
    for (cat, em, ans, diff, close), slot in zip(chosen, slots):
        wrong = [a for a in close if a not in taken][:3]
        opts = rng.sample(wrong, len(wrong)); opts.insert(slot, ans)
        out.append({"q": f"Guess the {cat}: {em}", "say": f"Guess the {cat}.", "emoji": em, "cat": cat, "answer": ans,
                    "options": opts, "difficulty": diff})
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
              "missing": "A detail is missing."}  # no "shade": nobody can judge a tint without the real flag next to it (odd_flags still has it)


# Changes that end on another real flag (too close in colour for the pixel check) or that nobody can see at tile size.
UNFAIR_FAKES = {(c, k) for c in ("id", "sg", "mc") for k in ("vflip", "swap")} | {  # white over red: the flag of Poland
    ("is", "swap"), ("no", "swap"),  # each turns into the other one
    ("ph", "vflip"), ("ph", "swap"),  # red on top: the Philippines' own flag in time of war
}


def fakeflag_questions(n, rng):
    import flags as F
    recent = json.loads(F.RECENT.read_text()) if F.RECENT.exists() else []
    pool = [c for c in F.NAMES if c not in recent[-40:]] or list(F.NAMES)
    rounds, used, kinds_used = [], set(), []
    small = {c: np.asarray(F.load(c, (60, 40)), np.int16) for c in F.NAMES}  # every real flag, for the "fake = real" check
    for _ in range(400):
        if len(rounds) == n: break  # (was n * 2 then a random n: repeated the same trick)
        avail = [c for c in pool if c not in used]
        if len(avail) < 4: break
        codes = rng.sample(avail, 4)
        fake = codes[0]
        fresh = [k for k in FAKE_KINDS if kinds_used.count(k) < 1] or list(FAKE_KINDS)  # panel: "every fake is swapped"
        kind = rng.choice(fresh)
        if (fake, kind) in UNFAIR_FAKES or (fake, kind) in F.TOO_HARD: continue
        img, detail = F.alter(fake, kind, rng)
        if img is None: continue
        diff = F._diff(F.load(fake, img.size), img)
        if diff < 0.035: continue  # change must be visible at tile size
        sm = np.asarray(img.resize((60, 40), Image.LANCZOS), np.int16)
        if any(np.abs(sm - v).mean() / 255 < 0.04 for c, v in small.items() if c != fake): continue  # fake = a real flag (Guinea swapped = Mali)
        used.update(codes); kinds_used.append(kind)
        rounds.append({"codes": codes, "fake": fake, "img": img, "kind": kind, "diff": diff, "detail": detail})
    rng.shuffle(rounds)
    rounds = sorted(rounds[:n], key=lambda r: -r["diff"])  # obvious -> subtle
    if len(rounds) > 2: rounds.insert(0, rounds.pop(1))  # open on the 2nd-most-obvious (not the giveaway), end subtlest
    F.RECENT.parent.mkdir(exist_ok=True)
    F.RECENT.write_text(json.dumps((recent + [c for r in rounds for c in r["codes"]])[-60:]))
    diffs = ["medium", "easy", "medium", "hard"] + ["hard"] * n
    for r, slot in zip(rounds, answer_slots(len(rounds), rng)):  # was a free shuffle: the fake was tile A three times in a row
        r["codes"].remove(r["fake"]); r["codes"].insert(slot, r["fake"])
    out = []
    for i, r in enumerate(rounds):
        names = [F.NAMES[c] for c in r["codes"]]; fname = F.NAMES[r["fake"]]
        fl = [(F.NAMES[c], r["img"] if c == r["fake"] else F.load(c, r["img"].size)) for c in r["codes"]]
        out.append({"q": f"Which flag is fake? {', '.join(names)}", "say": "Which flag is fake?", "options": names,
                    "answer": fname, "flags": fl, "why": f"{fname}: {r['detail'] or FAKE_KINDS[r['kind']]}",
                    "say_answer": f"{fname} is fake." + (f" {r['detail'] or FAKE_KINDS[r['kind']]}" if i < len(rounds) - 1 else ""), "difficulty": diffs[i], "kind": r["kind"]})  # last round: the card says why, the voice asks the question
    return out


def clues_questions(n, rng):
    """n countries, each with its 3 clues: one of B.CLUE_OPENERS, then the other easy / medium ones, a hard one last.
    No country repeats until its part of the bank is empty."""
    import flags as F
    code = {v: c for c, v in F.NAMES.items()}; nh = max(1, n // 3); first = lambda x: x[0] in B.CLUE_OPENERS
    out = []
    for part, k in (([x for x in B.CLUES if first(x)], 1), ([x for x in B.CLUES if x[1] != "hard" and not first(x)], n - 1 - nh),
                    ([x for x in B.CLUES if x[1] == "hard"], nh)):
        for c in Q.pick_bank(part, lambda x: "clue:" + x[0], k, rng) if k else []:
            out.append({"q": "Which country is it?", "say": ". ".join(c[2:]) + ".", "clues": list(c[2:]), "answer": c[0],
                        "options": [], "code": code[c[0]], "difficulty": c[1]})
    return out


def genius_question(rng):
    for cat in rng.sample(GENIUS_CATS, len(GENIUS_CATS)):
        try:
            return Q.pick(cat, 1, rng, [("hard", 1)]), Q.CATEGORIES[cat]
        except Exception as e:
            print("genius pick failed:", cat, e)
    raise RuntimeError("no hard question available")


def make(fmt, hook_tpl, voice, out_path, tts, seed, theme, rng, n=None, music="bed", hook_style="challenge", end_cta="off",
         puzzle=None):
    """Build one video of a new format. Returns (duration, questions, category, hook).
    theme: ignored (the look is fixed per format, render.FORMAT_THEME). n: rounds (count arm), default ROUNDS[fmt].
    puzzle (findit): the puzzle from find_it.nth, or None for a new one from `seed`."""
    if fmt == "findit":  # one round on its own clock, not render.build's question timeline
        p = puzzle or FI.make(FI.KINDS[seed % 3], seed)
        return FI.build(p, voice, out_path, tts, seed, music=music), [{"q": p["say"], "answer": p["reason"], "kind": p["kind"]}], "Find It", hook_tpl
    n = ROUNDS[fmt] if fmt in ("genius", "listfill", "clues") or not n else int(n)
    category = {"emoji": "Emoji", "thisorthat": "This or That", "fakeflag": "Flags", "clues": "Countries"}.get(fmt)
    if fmt == "emoji": qs, scene = emoji_questions(n, rng), EmojiScene
    elif fmt == "thisorthat": qs, scene = thisorthat_questions(n, rng), ThisOrThatScene
    elif fmt == "fakeflag": qs, scene = fakeflag_questions(n, rng), FakeFlagScene
    elif fmt == "clues": qs, scene = clues_questions(n, rng), CluesScene
    elif fmt == "listfill":
        qs, category, k = listfill_questions(n, rng); answers = [q["answer"] for q in qs]
        scene = type("LF", (ListFillScene,), {"answers": answers}); category = category.title()
    else: (qs, category), scene = genius_question(rng), type("Genius", (R.Scene,), {"fmt": "genius"})
    hook = hook_tpl.format(n=len(qs), k=k if fmt == "listfill" else len(qs))
    dur = R.build(qs, category, hook, voice, out_path, tts, seed, scene_cls=scene, cd=COUNTDOWN[fmt],
                  closing=ASK.get(fmt, CLOSING[fmt]), ask=ASK.get(fmt), fmt=fmt, music=music, hook_style=hook_style, end_cta=end_cta)
    return dur, qs, category, hook
