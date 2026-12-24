"""Worksheet long-form (quiz_long, native 16:9): 10 themed worksheets x 10 questions = "Can You Score 100/100?", ~12-14 min.

The Shorts worksheet (src/worksheet.py) on one wide paper sheet: two columns of 5 rows, all 10 questions visible,
row highlight, countdown ring, the pen flies in and hand-writes the answer, red tick, one fake-out row per sheet.
Sheets 2, 5, 8 are picture packs (flags, real-or-fake flags, emoji movies) when they render.
Each sheet is a YouTube chapter. Native content (not recut Shorts), so no reused-content risk.
Called by longform_quiz.py (lq_len arm "worksheet"); `python src/worksheet_long.py out/x.mp4 --sheets 2` = local preview.
"""
import datetime as dt, functools, itertools, json, math, random, re, subprocess, tempfile, time
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import anim as A
import questions as Q
import render as R
import worksheet as WS

W, H, FPS, SR = 1920, 1080, 24, R.SR
PAPER = (70, 34, 1850, 1046)
COL_W = (PAPER[2] - PAPER[0]) // 2  # 890: questions 1-5 left, 6-10 right
ROW_Y0, ROW_H, ROWS = 228, 162, 5
INK, RED_INK, BLUE_INK, RULE, MARGIN, HILITE = WS.INK, WS.RED_INK, WS.BLUE_INK, WS.RULE, WS.MARGIN, WS.HILITE
Q_MAXW, ANS_MAXW = 640, 600
# Picture rows (flag / fake flag / emoji, WS.row_img): right-aligned in the row, ending IMG_RIGHT px into the column
# (left of the tick at 818); the question text and the hand-written answer stay left of it.
IMG_RIGHT, IMG_MAXW, IMG_MAXH = 770, 300, ROW_H - 40
PICTURE_EVERY = 3  # sheets 2, 5, 8 of 10 are picture sheets (flags / emoji Shorts get ~2x the views of text trivia)
# long-form viewers play along at home: ~1 s more think time than the Shorts (WS.THINK)
THINK = {"easy": 4.6, "medium": 5.4, "hard": 6.4}
MIN_AFTER = {"easy": 2.2, "medium": 2.6, "hard": 3.2}
TRAVEL = 0.28  # pen flight from its rest corner to the answer line
REST = (1868, 1060)  # pen rests in the bottom-right corner (tip only, barrel off-screen): never covers a question
VOICES = ["am_michael", "af_heart", "am_adam", "bm_george"]
TIERS100 = "0-49 Rookie · 50-69 Smart · 70-89 Brainiac · 90-99 Genius · 100 Legend"
HOOKS = ["Can You Score {n}/{n}?", "Can You Get {g}+ Right?", "How Many of {n} Can You Get?"]


def hook_text(h, n): return h.format(n=n, g=round(n * 0.9))


def col_x(j): return PAPER[0] + (j // ROWS) * COL_W
def row_y(j): return ROW_Y0 + (j % ROWS) * ROW_H
def tick_xy(j): return col_x(j) + 818, row_y(j) + 74
def ans_x(j): return col_x(j) + 128


def row_pic(q):
    """The row's picture (RGBA, fits IMG_MAXW x IMG_MAXH) or None for a text row."""
    if not q.get("img"): return None
    def make():
        im = WS.row_img(q)
        k = min(1.0, IMG_MAXW / im.width, IMG_MAXH / im.height)
        return im if k >= 1 else im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    return R.cached(("wsl_pic", repr(q["img"])), make)


def pic_left(j, q):
    """x where row j's picture starts (absolute), or None."""
    pic = row_pic(q)
    return None if pic is None else col_x(j) + IMG_RIGHT - pic.width


def q_maxw(j, q):
    pl = pic_left(j, q)
    return Q_MAXW if pl is None else min(Q_MAXW, pl - 18 - (col_x(j) + 104))


def ans_maxw(j, q):
    pl = pic_left(j, q)
    return ANS_MAXW if pl is None else min(ANS_MAXW, pl - 24 - ans_x(j))


def desk():
    def make():
        y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        top, bot = np.array((132, 88, 54), np.float32), np.array((92, 58, 34), np.float32)
        arr = np.repeat(top * (1 - y) + bot * y, W, axis=1)
        grain = np.random.default_rng(7).standard_normal((H // 8, W // 32)).astype(np.float32)
        g = Image.fromarray(((grain * 18) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
        arr = arr + (np.asarray(g.filter(ImageFilter.GaussianBlur(6)), np.float32)[..., None] - 128) * 0.5
        return Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    return R.cached(("wsl_desk",), make)


def page(title, qs, sheet, sheets, highlight=False):
    """The wide worksheet: header (sheet number, title, name/score lines) + 10 printed questions in 2 columns."""
    im = desk().copy()
    x0, y0, x1, y1 = PAPER
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).rounded_rectangle((x0 + 10, y0 + 14, x1 + 10, y1 + 14), 22, fill=120)
    im.paste((30, 18, 10), (0, 0), sh.filter(ImageFilter.GaussianBlur(16)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle(PAPER, 20, fill=WS.PAPER_COL)
    if highlight:
        for j in range(len(qs)):
            d.rounded_rectangle((col_x(j) + 18, row_y(j) + 6, col_x(j) + COL_W - 18, row_y(j) + ROW_H - 6), 14, fill=HILITE)
    for c in range(2):
        cx = x0 + c * COL_W
        for r in range(ROWS + 1):
            y = ROW_Y0 + r * ROW_H - 1
            d.line((cx + 18, y, cx + COL_W - 18, y), fill=RULE, width=3)
        d.line((cx + 88, ROW_Y0 - 8, cx + 88, y1 - 14), fill=MARGIN, width=3)
    d.line((x0 + COL_W, ROW_Y0 - 8, x0 + COL_W, y1 - 14), fill=(200, 205, 220), width=2)
    d.text((x0 + 48, 92), f"WORKSHEET {sheet}/{sheets}", font=R.font("Black", 34), fill=RED_INK, anchor="lm")
    f = WS.fit_font(d, title.upper(), "Black", 64, 1000, 40)
    d.text((W // 2, 92), title.upper(), font=f, fill=INK, anchor="mm")
    page.title_w = int(d.textlength(title.upper(), font=f))
    d.text((x0 + 48, 178), "Name:", font=R.font("Bold", 30), fill=(110, 116, 140), anchor="lm")
    d.line((x0 + 140, 190, x0 + 520, 190), fill=(170, 176, 196), width=3)
    d.text((1280, 178), "SCORE:", font=R.font("Black", 28), fill=(110, 116, 140), anchor="rm")
    d.line((1292, 190, 1380, 190), fill=(170, 176, 196), width=3)
    d.text((1388, 178), "/10", font=R.font("Black", 28), fill=(110, 116, 140), anchor="lm")
    for j, q in enumerate(qs):
        cx, y = col_x(j), row_y(j)
        d.text((cx + 46, y + 46), f"{j + 1}.", font=R.font("Black", 44), fill=RED_INK if j == len(qs) - 1 else INK, anchor="mm")
        tag, col = WS.DIFF_TAG.get(q.get("difficulty"), WS.DIFF_TAG["medium"])
        d.text((cx + 44, y + 100), tag, font=R.font("Black", 22), fill=col, anchor="mm")
        fq = WS.fit_font(d, q["q"], "Bold", 44, q_maxw(j, q), 30)
        d.text((cx + 104, y + 46), q["q"], font=fq, fill=INK, anchor="lm")
        pic, pl = row_pic(q), pic_left(j, q)
        if pic is not None:
            im.paste(pic, (pl, y + (ROW_H - pic.height) // 2), pic)
        for x in range(cx + 120, cx + 740 if pl is None else pl - 30, 22):  # dotted answer line
            d.line((x, y + 136, x + 11, y + 136), fill=(150, 156, 178), width=3)
    return im


def fit_w(im, max_w):
    if im.width <= max_w: return im
    return im.resize((max_w, max(1, int(im.height * max_w / im.width))), Image.LANCZOS)


def score_img(k, n=10):  # smaller hand-drawn red circle (header height)
    def make():
        im = Image.new("RGBA", (200, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.ellipse((12, 12, 188, 138), outline=RED_INK + (255,), width=6)
        d.arc((4, 6, 184, 134), 200, 330, fill=RED_INK + (255,), width=4)
        d.text((100, 76), f"{k}/{n}", font=WS.hand_font({1: 70, 2: 56}.get(len(str(k)), 46)), fill=RED_INK + (255,), anchor="mm")
        return im
    return R.cached(("wsl_score", k, n), make)


def sticky(text, sub, w=1100, h=300):
    def make():
        im = Image.new("RGBA", (w + 50, h + 50), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        sh = Image.new("L", im.size, 0); ImageDraw.Draw(sh).rectangle((26, 30, w + 26, h + 26), fill=110)
        im.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(10)))
        d.rectangle((14, 14, w + 14, h + 14), fill=(255, 224, 70, 255))
        f, lines = R.wrap(d, text, "Black", 68, w - 80, 2, min_size=44)
        y = 14 + h * 0.36 - (len(lines) - 1) * f.size * 0.58
        for k, ln in enumerate(lines): d.text((w / 2 + 14, y + k * f.size * 1.12), ln, font=f, fill=INK, anchor="mm")
        if sub:
            fs = WS.fit_font(d, sub, "Bold", 36, w - 60, 22)
            d.text((w / 2 + 14, h - 30), sub, font=fs, fill=RED_INK, anchor="mm")
        return im.rotate(-2.5, resample=Image.BICUBIC, expand=True)
    return R.cached(("wsl_sticky", text, sub), make)


# ---------------- timeline ----------------
def build(sheets, hook, voice, out_path, tts, seed, timing_only=False):
    """sheets: [(title, [10 questions])]. Returns (duration, chapters [(sec, label)])."""
    t_start = time.time()
    n_sh, n_q = len(sheets), sum(len(q) for _, q in sheets)
    no_voice = voice in (None, "none")
    vclips, sfx, extra, segs, chapters = [], [], [], [], []

    def say(text, at):
        if no_voice: return R.est_say(text)
        a = tts(text, voice)
        if timing_only: return len(a) / SR
        r = R._rms_db(a) if len(a) else -99
        if r > -60: a = a * 10 ** ((R.VOICE_RMS_DB - r) / 20)
        vclips.append((at, a)); return len(a) / SR

    def fx(name, at): sfx.append((at, name))

    fx("impact", 0.0)
    # short on purpose: the first question comes within about ten seconds (the total and the comment are asked for at the end)
    d = say(f"{hook if hook[-1] in '?!' else hook + '!'} {n_q} questions on {n_sh} worksheet{'s' if n_sh > 1 else ''}, each from easy to hard. Grab a pen.", 0.4)
    t = max(4.5, d + 0.7)
    segs.append(dict(kind="intro", s=0, start=0.0, dur=t))
    for s, (title, qs) in enumerate(sheets):
        chapters.append((t if s else 0, f"Worksheet {s + 1}: {title}"))  # the first chapter must start at 0:00 and hold the short intro
        fx("whoosh", t); fx("stamp", t + 0.45)
        d = say(f"Worksheet {s + 1}. {title}.", t + 0.5)
        dur = max(2.6, 0.5 + d + 0.5)
        segs.append(dict(kind="title", s=s, start=t, dur=dur)); t += dur
        fj = WS.fake_row(qs)
        for i, q in enumerate(qs):
            lead = 0.25
            fx("pop1" if i % 2 == 0 else "pop2", t + 0.02)
            if i == len(qs) - 1: fx("stamp", t + 0.05)
            ql = say(q.get("say") or WS.spoken(q["q"]), t + lead)
            dif = q.get("difficulty") if q.get("difficulty") in THINK else "medium"
            think = lead + ql + round(max(MIN_AFTER[dif], THINK[dif] - lead - ql), 2)
            k = think - 2.0
            while k > lead + ql - 1e-6:
                fx("tick", t + k); k -= 1.0
            fx("tick_hi", t + think - 1.0); fx("tick_hi", t + think - 0.5)
            segs.append(dict(kind="q", s=s, i=i, start=t, dur=think, cd_from=lead + ql)); t += think
            t0 = TRAVEL + 0.04
            wd = min(0.9, 0.3 + 0.045 * len(q["a"]))
            if i == fj:  # fake-out: common wrong answer, red scribble, then the right one
                ww = min(0.9, 0.3 + 0.045 * len(q["wrong"]))
                st0 = t0 + ww + 0.45; r0 = st0 + 0.45
                strokes = [dict(what="wrong", t0=t0, dur=ww), dict(what="strike", t0=st0, dur=0.3), dict(what="right", t0=r0, dur=wd)]
                extra += [(t + t0, WS.scribble(ww, i)), (t + st0, WS.scribble(0.3, i + 50) * 1.4), (t + r0, WS.scribble(wd, i + 99))]
                fx("whoosh", t + st0)
                al = r0 + say(WS.say_answer(q) or "Nope! " + WS.spoken(q["a"]) + ".", t + st0)
            else:
                strokes = [dict(what="right", t0=t0, dur=wd)]
                extra.append((t + t0, WS.scribble(wd, i)))
                al = t0 + say(WS.say_answer(q) or WS.spoken(q["a"]) + ".", t + t0)
            done_at = strokes[-1]["t0"] + strokes[-1]["dur"]
            fx("correct", t + done_at + 0.02); fx("pop3", t + done_at + 0.05)
            rd = max(1.6, done_at + 0.7, al + 0.35)
            segs.append(dict(kind="reveal", s=s, i=i, start=t, dur=rd, strokes=strokes, tick_at=done_at + 0.02)); t += rd
        last = s == n_sh - 1
        if not last:
            d = say(rng_line(s), t + 0.25)
            dur = max(2.2, 0.25 + d + 0.5)
            fx("riser", t)
            segs.append(dict(kind="score", s=s, start=t, dur=dur)); t += dur
    chapters.append((t, "Final score"))
    fx("riser", t); fx("stamp", t + 0.4)
    d = say(f"That's all {n_q} questions! Add up your scores. How many did you get out of {n_q}? "
            "Comment your total, and subscribe for a new worksheet quiz every week.", t + 0.4)
    dur = max(10.5, 0.4 + d + 1.5)
    segs.append(dict(kind="end", s=n_sh - 1, start=t, dur=dur)); t += dur
    total = t
    if timing_only: return total, chapters
    print(f"worksheet long: {n_sh} sheets, {n_q} questions = {total:.0f} s")

    # ---- audio ----
    import sfx as SFX
    tmp = Path(tempfile.mkdtemp(prefix="wsl"))
    voice_tr = np.zeros(int(SR * (total + 1)), np.float32)
    for at, a in vclips:
        s_ = int(at * SR); e = min(len(voice_tr), s_ + len(a)); voice_tr[s_:e] += a[: e - s_]
    sfx_tr = np.zeros(int(R.SR_MIX * (total + 1)), np.float32)
    for at, name in sfx:
        a = SFX.load(name) * 10 ** (R.SFX_DB.get(name, -18) / 20)
        s_ = int(at * R.SR_MIX); e = min(len(sfx_tr), s_ + len(a)); sfx_tr[s_:e] += a[: e - s_]
    for at, a in extra:
        s_ = int(at * R.SR_MIX); e = min(len(sfx_tr), s_ + len(a)); sfx_tr[s_:e] += a[: e - s_]
    mus = SFX.music("focus", total + 1, seed)
    mus = mus * 10 ** ((R.MUSIC_RMS_DB - 2 - R._rms_db(mus)) / 20)  # 2 dB quieter than Shorts: 13 min of bed
    fo = int(2.0 * R.SR_MIX); e = int(total * R.SR_MIX); mus[e - fo:e] *= np.linspace(1, 0, fo)
    wav = tmp / "final.wav"
    R.master_audio(voice_tr[: int(total * SR)], sfx_tr[: int(total * R.SR_MIX)], mus[: int(total * R.SR_MIX)], wav, tmp)

    # ---- art (one sheet in memory at a time) ----
    tick = WS.tick_img(88)
    pen_im, pen_sh, ptx, pty = WS.pen()
    ul = Image.new("RGBA", (1040, 30), (0, 0, 0, 0))
    ImageDraw.Draw(ul).line([(6, 18), (340, 12), (700, 16), (1034, 10)], fill=RED_INK + (255,), width=8, joint="curve")
    cur = {}

    def sheet(s):
        if cur.get("s") == s: return cur
        title, qs = sheets[s]
        base0, hi = page(title, qs, s + 1, n_sh), page(title, qs, s + 1, n_sh, highlight=True)
        tw = min(ul.width, page.title_w + 40)
        fj = WS.fake_row(qs); pieces = {}
        for j, q in enumerate(qs):
            a = WS.answer_img(q["a"])
            if j == fj:
                wi, a = WS.fit_pair(WS.answer_img(q["wrong"]), a, ans_maxw(j, q))
                pieces[j] = {"wrong": (wi, ans_x(j)), "strike": (WS.strike_img(wi.width + 16), ans_x(j) - 8),
                             "right": (a, ans_x(j) + wi.width + 40)}
            else:
                pieces[j] = {"right": (fit_w(a, ans_maxw(j, q)), ans_x(j))}
        cur.clear(); cur.update(s=s, qs=qs, hi=hi, pieces=pieces, ul=ul.crop((0, 0, tw, ul.height)), hl={})
        bases = [base0]
        for j in range(len(qs)):
            b = bases[-1].copy()
            for what in pieces[j]: paste_piece(b, j, what)
            tx, ty = tick_xy(j); b.paste(tick, (tx - tick.width // 2, ty - tick.height // 2), tick)
            bases.append(b)
        for b in bases: b.paste(cur["ul"], (W // 2 - tw // 2, 126), cur["ul"])
        cur["bases"] = bases
        return cur

    def paste_piece(img, j, what, frac=1.0):
        im, x = cur["pieces"][j][what] if "pieces" in cur and cur["pieces"].get(j, {}).get(what) else (None, 0)
        if im is None: return
        cw = int(im.width * frac)
        if cw > 2:
            c = im.crop((0, 0, cw, im.height)) if cw < im.width else im
            img.paste(c, (x, row_y(j) + 104 - im.height // 2), c)

    def highlighted(j, sw):
        """bases[j] with row j highlighted (sw = sweep 0..1); the full sweep is cached."""
        if sw >= 1 and j in cur["hl"]: return cur["hl"][j]
        img = cur["bases"][j].copy()
        x0, y0 = col_x(j) + 16, row_y(j) + 2
        cw = int((COL_W - 32) * sw)
        if cw > 2: img.paste(cur["hi"].crop((x0, y0, x0 + cw, y0 + ROW_H - 4)), (x0, y0))
        if sw >= 1: cur["hl"] = {j: img}
        return img

    def write_tip(j, what, k):
        im, x = cur["pieces"][j][what]
        return x + 10 + k * im.width * 0.92, row_y(j) + (104 if what == "strike" else 112)

    def pen_at(sg, lt, T):
        if sg["kind"] == "reveal":
            j = sg["i"]; prev, prev_t = REST, 0.0
            for st in sg["strokes"]:
                if lt < st["t0"]:
                    m = A.ease_out_cubic(A.prog(lt, prev_t, max(0.05, st["t0"] - prev_t - 0.04)))
                    sx, sy = write_tip(j, st["what"], 0)
                    return A.lerp(prev[0], sx, m), A.lerp(prev[1], sy, m) - 24 * math.sin(math.pi * m), 1 - m
                if lt < st["t0"] + st["dur"]:
                    k = A.prog(lt, st["t0"], st["dur"]); wx, wy = write_tip(j, st["what"], k)
                    if st["what"] == "strike": return wx, wy + 22 * math.sin(lt * 95), 0.0
                    return wx, wy + 9 * math.sin(lt * 70) - 6 * math.sin(lt * 23), 0.0
                prev, prev_t = write_tip(j, st["what"], 1), st["t0"] + st["dur"]
            k = A.ease_out_cubic(A.prog(lt, prev_t, 0.35))
            return A.lerp(prev[0], REST[0], k), A.lerp(prev[1], REST[1], k) - 40 * math.sin(math.pi * k), k
        return REST[0] + 4 * math.sin(T * 2.1), REST[1] + 5 * math.sin(T * 3.3), 1.0

    def frame(sg, lt, T):
        kind = sg["kind"]; c = sheet(sg["s"]); n = len(c["qs"])
        top, sprites = [], []
        if kind in ("q", "reveal"):
            j = sg["i"]
            img = highlighted(j, A.ease_out_cubic(A.prog(lt, 0, 0.3)) if kind == "q" else 1.0)
            tx, ty = tick_xy(j)
            if kind == "reveal":
                img = img.copy()
                for st in sg["strokes"]:
                    if lt > st["t0"]: paste_piece(img, j, st["what"], A.prog(lt, st["t0"], st["dur"]))
                tk = A.prog(lt, sg["tick_at"], 0.18)
                if tk > 0:
                    cp = tick.crop((0, 0, max(2, int(tick.width * tk)), tick.height))
                    img.paste(cp, (tx - tick.width // 2, ty - tick.height // 2), cp)
                if lt < 0.25: top.append(A.Sprite(WS.ring(0.0, None, 112), tx, ty, scale=max(0.05, 1 - lt / 0.25)))
            else:
                frac = 1 - A.prog(lt, 0, sg["dur"]); left = sg["dur"] - lt
                secs = max(1, math.ceil(left - 1e-6))
                pop = A.ease_out_back(A.prog(lt, 0.05, 0.25)); beat = left % 1.0
                pulse = 1 + 0.12 * max(0.0, 1 - (1 - beat) / 0.15) if lt >= sg["cd_from"] and left < 3.2 else 1.0
                top.append(A.Sprite(WS.ring(frac, secs, 112), tx + (A.shake(lt, 3, 14) if left < 1.0 else 0), ty,
                                    scale=max(0.05, pop * pulse)))
            label = f"Q{j + 1}"
        else:
            img = c["bases"][n] if kind in ("score", "end") else c["bases"][0]
            label = "?" if kind in ("score", "end") else "Q1"
        pop = 1.0
        if kind == "q": pop = 1 + 0.2 * (1 - A.ease_out_cubic(A.prog(lt, 0, 0.3)))
        if kind in ("score", "end"): pop = 1 + 0.25 * math.sin(math.pi * A.prog(lt, 0.0, 0.5))
        sprites.append(A.Sprite(score_img(label, n), 1690, 120, scale=pop))
        x, y, lift = pen_at(sg, lt, T) if kind in ("q", "reveal") else (REST[0], REST[1], 1.0)
        off = 10 + 22 * lift
        sprites.append(A.Sprite(pen_sh, x - ptx + pen_sh.width / 2 + off, y - pty + pen_sh.height / 2 + off * 1.2, key="wslpensh"))
        sprites.append(A.Sprite(pen_im, x - ptx + pen_im.width / 2, y - pty + pen_im.height / 2, key="wslpen"))
        if kind == "intro":
            s_ = A.ease_out_back(A.prog(lt, 0.3, 0.35))
            if s_ > 0.02: sprites.append(A.Sprite(sticky(f"{hook.upper()}", f"{n_sh} WORKSHEETS · {n_q} QUESTIONS · EASY → HARD · KEEP SCORE"), W // 2, 560, scale=s_))
        if kind == "title":
            s_ = A.ease_out_back(A.prog(lt, 0.4, 0.3)) * (1 - A.ease_in_cubic(A.prog(lt, sg["dur"] - 0.35, 0.35)))
            if s_ > 0.02: sprites.append(A.Sprite(sticky(f"WORKSHEET {sg['s'] + 1}", sheets[sg["s"]][0].upper(), 760, 220), W // 2, 600, scale=s_))
        if kind == "score":
            s_ = A.ease_out_back(A.prog(lt, 0.15, 0.3))
            if s_ > 0.02: sprites.append(A.Sprite(sticky("SCORE?/10 · ADD IT TO YOUR TOTAL", f"Next: worksheet {sg['s'] + 2} of {n_sh}", 900, 230), W // 2, 560, scale=s_))
        if kind == "end":
            s_ = A.ease_out_back(A.prog(lt, 0.2, 0.35))
            if s_ > 0.02: sprites.append(A.Sprite(sticky(f"HOW MANY DID YOU GET OUT OF {n_q}?", TIERS100), W // 2, 560, scale=s_))
        return A.compose(img, sprites + top)

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "veryfast", "-tune", "animation",
           "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
           "-movflags", "+faststart", str(out_path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    si, prev_img, fade = 0, None, 0.35
    try:
        for fi in range(int(round(total * FPS))):
            T = fi / FPS
            while si + 1 < len(segs) and T >= segs[si + 1]["start"]: si += 1
            sg = segs[si]; lt = T - sg["start"]
            img = frame(sg, lt, T)
            if sg["kind"] == "title" and lt < fade and prev_img is not None:  # page change: cross-fade
                img = Image.blend(prev_img, img, lt / fade)
            elif sg["kind"] != "title":
                prev_img = img if sg["kind"] in ("score", "intro") else prev_img
            p.stdin.write(img.tobytes())
        p.stdin.close(); p.wait()
    finally:
        for f in tmp.glob("*"): f.unlink()
        tmp.rmdir()
    if p.returncode: raise RuntimeError("ffmpeg failed")
    print(f"render: {total:.0f} s video in {time.time() - t_start:.0f} s")
    return total, chapters


def rng_line(s):
    lines = ["Write down your score, and add it to your total.", "Score that sheet out of ten. Next worksheet!",
             "How many did you get? Keep a running total.", "Mark your score. The next sheet is coming up."]
    return lines[s % len(lines)]


# ---------------- content ----------------
def picture_ok(qs):
    """True if every picture row of a sheet renders (flag files, fakes, colour emoji font); fail soft = text sheet."""
    try:
        for q in qs: row_pic(q)
        return True
    except Exception as e:
        print("worksheet long: picture sheet skipped:", str(e)[:200]); return False


# ---- what the last long quizzes asked: no question comes back within SEEN_DAYS (worksheet and picture episodes, src/pub_quiz.py)
SEEN, SEEN_DAYS = "seen_long_quiz.json", 60


def day_now(): return dt.date.today()


def seen_path(): return Q.STATE.with_name(SEEN)


def seen_key(pack, q):
    """One name per question. A puzzle of the emoji packs has the name that src/pub_quiz.py uses, because both draw from them."""
    if pack.get("cat"): return f"emoji:{pack['cat']}:{q['a']}"
    return f"{pack['id']}:{q['a']}" if q.get("img") else f"{q['q']}:{q['a']}"  # a text question can stand in two packs


def seen(today=None):
    """Keys asked in a long quiz less than SEEN_DAYS days ago."""
    p = seen_path(); d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    since = ((today or day_now()) - dt.timedelta(days=SEEN_DAYS)).isoformat(); return {k for k, day in d.items() if day > since}


def mark_seen(keys, today=None):
    today = today or day_now(); p = seen_path(); d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    old = (today - dt.timedelta(days=2 * SEEN_DAYS)).isoformat(); d = {k: v for k, v in d.items() if v > old}; d.update({k: today.isoformat() for k in keys})
    p.parent.mkdir(exist_ok=True); p.write_text(json.dumps(d, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")


# ---- the same question in other words. The worksheet rows are short ("Chambers in the human heart?"), the themed and seasonal quizzes ask in
# full sentences ("How many chambers does the human heart have?"): a viewer hears the same question twice.
SEASON_BANKS = ("christmas", "newyear", "superbowl", "valentines", "stpatricks", "easter")
_NUM = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())} | {"biggest": "largest"}
_FILLER = set("""the a an of in on is are do does did was were which what who how many much to for with and that it its has have your you by at from as this
name called be can most 1 first word week month earliest force s t""".split())


def _words(s):
    """Words without plural endings, numbers as digits."""
    ws = [_NUM.get(w, w) for w in re.findall(r"[a-z0-9]+", str(s).lower().replace("\u2019", "'").replace("'s", ""))]
    return {w[:-3] + "y" if w.endswith("ies") and len(w) > 5 else w[:-1] if w.endswith("s") and len(w) > 3 else w for w in ws}


@functools.lru_cache(maxsize=None)
def _parts(q, a): return frozenset(_words(q) - _FILLER), frozenset(_words(a) - {"the", "a", "an", "s"})


@functools.lru_cache(maxsize=1)
def bank_rows():
    """[(question, answer)] of every themed and seasonal quiz (the pub quiz takes its text questions from the themed bank)."""
    own = json.loads((Path(__file__).resolve().parent.parent / "data" / "original_trivia.json").read_text(encoding="utf-8"))
    return [(q["q"], q["answer"]) for q in own + [q for n in SEASON_BANKS for q in season_bank(n)]]


def season_asked(today=None):
    """[(question, answer)] of the seasonal quizzes made less than SEEN_DAYS days ago (state/made_quiz_native.json, "special": "christmas-2026")."""
    p = Q.STATE.with_name("made_quiz_native.json"); out = []; since = ((today or day_now()) - dt.timedelta(days=SEEN_DAYS)).isoformat()
    for m in json.loads(p.read_text(encoding="utf-8")) if p.exists() else []:
        kind = str(m.get("special") or (m.get("arms") or {}).get("special") or "").split("-")[0]
        if kind in SEASON_BANKS and m.get("created", "")[:10] >= since: out += [(q["q"], q["answer"]) for q in season_bank(kind)]
    return out


def season_bank(kind):
    f = Path(__file__).resolve().parent.parent / "data" / f"{kind}_trivia.json"; return [q for r in json.loads(f.read_text(encoding="utf-8")) for q in r["questions"]]


@functools.lru_cache(maxsize=1)
def _common():
    """In how many questions of all banks a word stands: "guacamole" in three, "country" in dozens."""
    rows = bank_rows() + [(q["q"], q["a"]) for p in WS.load_packs() if not WS.is_picture_pack(p) for q in p["questions"]]
    return Counter(w for q, a in set(rows) for w in _parts(q, str(a))[0])


def same_question(x, y):
    """True when two (question, answer) pairs ask the same thing: the same answer (or one inside the other, "Dickens" / "Charles Dickens"),
    and most of the shorter question's words in the other one, or one shared word that hardly any other question has. Rather once too often."""
    (qx, ax), (qy, ay) = _parts(x[0], str(x[1])), _parts(y[0], str(y[1]))
    both = qx & qy
    if {"teddy", "bear", "named"} <= both: return True  # "A US president" / "Theodore Roosevelt": the one pair with two answers
    if not ax or not ay or not (ax <= ay or ay <= ax): return False
    return bool(both) and (len(both) >= 0.6 * min(len(qx), len(qy)) or any(_common()[w] <= 4 for w in both))


def without(rows, asked):
    """The worksheet rows that do not ask, in any wording, what stands in asked [(question, answer)]."""
    return [q for q in rows if q.get("img") or not any(same_question((q["q"], q["a"]), x) for x in asked)]


def fresh_packs(per, today=None):
    """The packs of the season without what was seen lately; a pack that cannot fill a sheet any more is left out. A question that a themed
    or seasonal quiz also asks is never in a long worksheet: those quizzes have fixed lists, the worksheets have questions to spare."""
    gone = seen(today); out = []; packs = [{**p, "questions": [{**q, "key": seen_key(p, q)} for q in p["questions"]]} for p in WS.load_packs()]
    asked = bank_rows() + [(q["q"], q["a"]) for p in packs for q in p["questions"] if q["key"] in gone and not q.get("img")]
    for p in packs:
        p["questions"] = without([q for q in p["questions"] if q["key"] not in gone], asked)
        if len(p["questions"]) >= per: out.append(p)
    return out


def pick_sheets(rng, n_sheets=10, per=WS.N_Q, pictures=True):
    """n_sheets different packs, each easy -> hard, order random. With pictures, sheets 2, 5, 8 (every PICTURE_EVERY-th,
    from the 2nd) are picture packs (flags / real-or-fake flags / emoji) when they render; else text packs."""
    packs = [p for p in fresh_packs(per) if _in_season(p) and not p.get("shorts_only")]
    text = [p for p in packs if not WS.is_picture_pack(p)]
    pics = [p for p in packs if WS.is_picture_pack(p) and WS._renderable(p)] if pictures else []
    rng.shuffle(pics)
    slots = [i for i in range(1, n_sheets, PICTURE_EVERY)][: len(pics)]
    if len(text) < n_sheets - len(slots): raise ValueError(f"only {len(text)} text packs with {per} questions not asked in the last {SEEN_DAYS} days")
    asked, spare = [], rng.sample(text, len(text))
    def sheet():
        """The next text pack, without what an earlier sheet of this episode asks (Geography and Ocean Life share a question)."""
        while spare:
            p = spare.pop(0); left = without(p["questions"], asked)
            if len(left) >= per: qs = WS.pick_questions({**p, "questions": left}, rng, per); asked.extend((q["q"], q["a"]) for q in qs); return p["name"], qs
        raise ValueError(f"no text pack left with {per} questions of its own")
    out = [sheet() for _ in range(n_sheets - len(slots))]
    for i, p in zip(slots, pics):
        qs = WS.pick_questions(p, rng, per)
        if picture_ok(qs):
            out.insert(min(i, len(out)), (p["name"], qs))
        elif spare:  # keep the sheet count: one more text pack
            out.insert(min(i, len(out)), sheet())
    return out


PICTURE_HOOKS = ["Guess {n} Flags and Emojis", "Can You Score {n}/{n}?", "Can You Get {g}+ Right?"]


TITLE_PACKS = {"flags_by_sight", "flags_world", "real_or_fake_flags", "emoji_movies"}


def pick_picture_sheets(rng, n_sheets=8, per=WS.N_Q, min_sheets=None):
    """lq_len "picture": every sheet a picture pack (flags / real-or-fake flags / emoji). Each pack is split into as many
    sheets as it has questions for, no question twice; packs alternate (round robin) so two sheets of one pack never
    follow each other when avoidable. Raises if fewer than min_sheets (default: n_sheets // 2, >= 1) render."""
    pics = [p for p in fresh_packs(per) if WS.is_picture_pack(p) and WS._renderable(p)]
    if n_sheets >= len(TITLE_PACKS) and (lost := TITLE_PACKS - {p["id"] for p in pics if p["id"] in TITLE_PACKS}) and min_sheets is None:
        raise ValueError(f"the title names {sorted(lost)}: nothing new left there for {SEEN_DAYS} days")
    rng.shuffle(pics)
    # The episode is called "Guess the Flag & Emoji Quiz" / "Flags, Fake Flags & Emoji Movies": with more packs than sheets, the packs the
    # titles name are always in it (2026-12-23, 13 picture packs for 8 sheets), spread between the others.
    named = [p for p in pics if p["id"] in TITLE_PACKS]; rest = [p for p in pics if p["id"] not in TITLE_PACKS]
    fill = rest[: max(0, n_sheets - len(named))]; later = rest[len(fill):]
    pics = [p for pair in itertools.zip_longest(named, fill) for p in pair if p] + later
    per_pack = []
    for p in pics:
        left, sheets = list(p["questions"]), []
        while len(left) >= per:
            qs = WS.pick_questions({**p, "questions": left}, rng, per)
            if not picture_ok(qs): break
            sheets.append(qs); left = [q for q in left if q not in qs]
        per_pack.append((p["name"], sheets))
    out, k = [], 0
    while len(out) < n_sheets and any(len(sh) > k for _, sh in per_pack):
        for name, sh in per_pack:
            if len(sh) > k and len(out) < n_sheets:
                out.append((name, sh[k]))
        k += 1
    names, nth = [t for t, _ in out], {}
    for i, (t, qs) in enumerate(out):  # "World Flags 1" only when the episode has a second sheet of that pack
        if names.count(t) > 1: nth[t] = nth.get(t, 0) + 1; out[i] = (f"{t} {nth[t]}", qs)
    need = max(1, n_sheets // 2) if min_sheets is None else min_sheets
    if len(out) < need: raise ValueError(f"only {len(out)} picture sheets render (need {need})")
    return out


def _in_season(pack):
    try:
        return WS._in_season(pack, day_now())
    except Exception:
        return True


def thumbnail(path, hook, n, seed):
    """Fallback thumbnail: the worksheet on the desk, big hook."""
    rng = random.Random(seed)
    title, qs = pick_sheets(rng, 1)[0]
    im = page(title, qs, 1, 10).resize((1280, 720), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((60, 220, 1220, 520), 30, fill=(255, 224, 70))
    f = WS.fit_font(d, hook.upper(), "Black", 130, 1080, 60)
    d.text((640, 330), hook.upper(), font=f, fill=INK, anchor="mm")
    d.text((640, 455), f"{n} QUESTIONS", font=R.font("Black", 70), fill=RED_INK, anchor="mm")
    im.convert("RGB").save(path, quality=90)


if __name__ == "__main__":  # local preview without TTS: python src/worksheet_long.py out/wsl.mp4 --sheets 2
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("out", nargs="?", default="wsl.mp4")
    ap.add_argument("--sheets", type=int, default=2); ap.add_argument("--per", type=int, default=WS.N_Q)
    a = ap.parse_args()
    rng = random.Random(1)
    sh = pick_sheets(rng, a.sheets, a.per)
    dur, ch = build(sh, hook_text(HOOKS[0], sum(len(q) for _, q in sh)), "none", a.out, None, 1)
    print(dur, ch)
