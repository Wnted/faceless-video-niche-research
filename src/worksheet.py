"""Worksheet quiz Short (docs/quiz-design.md section 0): the WHOLE quiz on one paper worksheet, 10 numbered (rows arm: or 7)
questions visible from frame 0, a pen moves to each one, ring timer, the answer is hand-written in, a red tick,
running score circled at the top. Themed packs (data/worksheet_packs.json) with honest challenge titles, 60-90 s (7 rows: about 45).

Cheap to render: the page (paper, questions, highlight version) is drawn once; the answered rows are baked into
n + 1 cached base pages; per frame only the current row's highlight, the writing, the ring, the score and the pen are
pasted. Audio reuses render.master_audio (voice chain, sidechain-ducked bed, 2-pass loudnorm).
"""
import contextlib, functools, json, math, random, re, subprocess, tempfile, time
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import anim as A
import render as R

ROOT = Path(__file__).resolve().parent.parent
PACKS = ROOT / "data" / "worksheet_packs.json"
W, H, FPS, SR = R.W, R.H, R.FPS, R.SR
N_Q = 10
ROWS = ["10", "7"]  # rows arm (make_video): the whole sheet, or fewer, bigger rows in about 45 s
PAPER = (40, 112, 1040, 1588)  # x0, y0, x1, y1; nothing sharp below y=1600 (platform UI zone, QA check d)
ROW_Y0, ROW_H = 352, 123
PAPER_COL, INK, BLUE_INK, RED_INK = (253, 251, 245), (22, 27, 52), (28, 70, 190), (214, 36, 36)
RULE, MARGIN, HILITE = (186, 208, 236), (240, 150, 150), (255, 233, 64)
TITLE_CX, SCORE_X0 = 458, 725  # title centre; left edge of the printed "SCORE:" (right-aligned at 835)
ANS_MAXW, LINE_X1, RING_D = 800, 820, 124  # widest hand-written answer, end of the dotted line, size of the countdown ring
TITLE_W = 700  # widest title line: ends left of the red counter circle (x 826, 819 at its pop)
NUM_X, Q_X, Q_MAXW, ANS_X, TICK_X = 92, 140, 740, 172, 972  # question text ends by x 880 (ring / tick column)
# v1.1 (fake-viewer panel): think time by difficulty (easy rows go fast, the slow part is where it is hard)
THINK = {"easy": 3.0, "medium": 4.4, "hard": 5.4}      # minimum think time from the question's first frame
MIN_AFTER = {"easy": 1.8, "medium": 2.2, "hard": 2.8}  # at least this much countdown after the voice
DIFF_TAG = {"easy": ("EASY", (22, 163, 74)), "medium": ("MED", (217, 119, 6)), "hard": ("HARD", RED_INK)}
LETTER_PX, LETTER_STEP = 60, 92  # "letters" packs (unscramble): one big letter per LETTER_STEP px, less when the row is too short
MOVE = 0.35          # pen glide to the next row
LOOP_FADE = 0.3
CLOSING, CLOSING_NOTE = "Which row got you?", "Which row got you? Comment it!"  # spoken / on the sticky note
CTA_SUB = "Tap our channel name"  # end_cta "on": sticky note sub-line under render.CTA_TEXT
TIERS = {10: "0-4 Rookie · 5-7 Smart · 8-9 Great · 10 Perfect", 7: "0-2 Rookie · 3-5 Smart · 6 Great · 7 Perfect"}
# ws_loop arm (worksheet only): "real_test" = open loop from frame 0. Row 10 (the hardest) carries a red rubber stamp
# instead of its HARD tag, and the hook slot says real_test_say(n). Avg view time was 3.4-15.7 s on 30-65 s Shorts.
WS_LOOPS = ["off", "real_test"]
# row1 test (learn.OPENING_TESTS): "fast" cuts the think time of row 1 only, so the first answer is written in sooner
ROW1 = ["std", "fast"]
ROW1_AFTER, ROW1_MIN = 1.0, 3.0  # fast row 1: countdown seconds left after the voice; never answered before ROW1_MIN s
WORDS = {7: "seven", 10: "ten"}
REAL_TEST_MAX_S = 1.2
STAMP_TEXT = "THE REAL TEST"
STAMP_CX, STAMP_DY, STAMP_ROT = 716, 84, 8   # stamp centre (x, y below the row top), degrees counter-clockwise
STAMP_PULSE = (0.05, 0.3)                      # starts with the row-10 fx("stamp"), 1 -> 1.15 -> 1
# Picture rows (docs/quiz-design.md section 0: emoji 969-1,107 / flags 787-1,142 avg views vs trivia 497): a pack
# question may carry "img": {"emoji": "🦁👑"} | {"flag": "ro"} | {"flag": "ro", "fake": "<kind>"}. The picture sits
# right-aligned in the row (ends at IMG_RIGHT, left of the ring), the short text and the hand-written answer go left of it.
IMG_RIGHT = 900
STAMP_IMG_SIZE, STAMP_IMG_DY, STAMP_IMG_ROT = 34, 90, 3   # real_test stamp on a picture row 10 (on the answer line until the reveal)
FLAG_BOX = (170, 100)        # max flag size (native aspect kept: Switzerland is square, the USA is 1.9:1)
EMOJI_PX, EMOJI_MAXW = 104, 400
FAKE_KINDS = ("mirror", "vflip", "swap", "shade", "missing")  # flags.alter kinds that make a fake (lookalike = a real flag)
FAKE_MIN_DIFF, FAKE_MIN_OTHER = 0.04, 0.06   # fake must differ from its real flag and from every other real flag


@dataclass(frozen=True)
class Rows:
    """Row layout for one row count. Heights are y offsets from the row's top, sizes are px."""
    h: int = ROW_H
    q_px: int = 46; q_min: int = 32; q_y: int = 36      # printed question: largest and smallest size on one line, its middle
    q2_px: int = 0; q2_min: int = 0; q2_y: int = 0      # too long for that: two lines of this size, middle of the first (0 = never)
    num_px: int = 44; num_y: int = 36; tag_px: int = 22; tag_y: int = 86
    letter_px: int = LETTER_PX; letter_y: int = 30
    ans_y: int = 84; ans_k: float = 1.0; line_y: int = 108  # hand-written answer: middle and scale; the dotted line under it
    mid: int = 62                                       # ring and tick
    pic_k: float = 1.0                                  # pictures: x FLAG_BOX / EMOJI_PX
    stamp_dy: int = STAMP_DY; stamp_rot: int = STAMP_ROT; stamp_text: int = 60  # stamp_text: the printed text ends here
    img_stamp_dy: int = STAMP_IMG_DY
    think: tuple = tuple(THINK.items())                 # shorter with 7 rows: about 45 s in all, and the bigger text reads faster


GEO = {10: Rows(), 7: Rows(h=175, q_px=64, q_min=44, q_y=52, q2_px=46, q2_min=38, q2_y=27, num_px=58, num_y=50, tag_px=26, tag_y=108,
                           letter_px=80, letter_y=48, ans_y=134, ans_k=1.15, line_y=164, mid=88, pic_k=1.35,
                           stamp_dy=130, stamp_rot=4, stamp_text=100, img_stamp_dy=134,
                           think=(("easy", 2.8), ("medium", 4.0), ("hard", 4.6)))}


# The sheet for TikTok (make_video --pace tiktok): 7 rows on a narrow paper that stands on the middle between the cut-off edge and the icons, the title
# in big letters above it, no score circle, pictures above the answer line instead of beside it. phone_sheet() puts these numbers in place of the ones above for one render; the YouTube sheet never sees them.
PHONE = None
PHONE_SHEET = dict(
    PHONE=dict(title_y=(236, 374), margin=84, note=(551, 315), pen=240, pen_x=1130), PAPER=(192, 386, 888, 1574), ROW_Y0=393, NUM_X=234, Q_X=290, Q_MAXW=474, ANS_X=300, TICK_X=828,
    ANS_MAXW=462, LINE_X1=764, RING_D=104, IMG_RIGHT=764, EMOJI_MAXW=250, FLAG_BOX=(170, 104),
    GEO={**GEO, 7: Rows(h=168, q_px=52, q_min=44, q_y=46, q2_px=44, q2_min=34, q2_y=28, num_px=54, num_y=48, tag_px=24, tag_y=102, letter_px=60, letter_y=48,
                 ans_y=128, ans_k=1.1, line_y=158, mid=84, pic_k=0.92, think=GEO[7].think)})


@contextlib.contextmanager
def phone_sheet():
    g = globals(); old = {k: g[k] for k in PHONE_SHEET}; g.update(PHONE_SHEET)
    try: yield
    finally: g.update(old)


def geo(n): return GEO.get(n, GEO[10])


def for_rows(text, n):
    """A pack title written for 10 questions, for n: "Get 10/10" -> "Get 7/7", "10 Capitals: 8+ Is a Great Score" -> "7 ... 6+ ..."."""
    if n == 10: return text
    return re.sub(r"\b8\+", "6+", re.sub(r"\b10\b", str(n), text))


def real_test_say(n=N_Q): return f"Number {WORDS[n]} is the real test."


def hook_read(title):
    """The title as the voice reads it ("10/10" was read "ten slash ten")."""
    return re.sub(r"\b(\d+)/(\d+)\b", r"\1 out of \2", title)


def hand_font(size):
    k = ("hand", size)
    if k not in R._font_cache:
        f = ImageFont.truetype(str(R.FONTS / "Caveat-Variable.ttf"), size)
        try: f.set_variation_by_name("Bold")
        except Exception: pass
        R._font_cache[k] = f
    return R._font_cache[k]


def fit_font(d, text, weight, size, max_w, min_size=30):
    while size > min_size and d.textlength(text, font=R.font(weight, size)) > max_w: size -= 2
    return R.font(weight, size)


def spoken(text):
    """What the voice reads: math symbols as words, no "= ?" tail."""
    t = str(text).replace("= ?", "").replace("=?", "")
    for a, b in (("×", " times "), ("÷", " divided by "), ("−", " minus "), ("+", " plus "), ("%", " percent"), ("=", " equals ")):
        t = t.replace(a, b)
    return " ".join(t.split())


def row_y(j, n=N_Q): return ROW_Y0 + j * geo(n).h  # top of row j (0-based) on a sheet of n rows


# ---------------- picture rows ----------------
def flag_img(code, fake=None, k=1.0):
    """Flag picture (RGB, native aspect, fits FLAG_BOX). fake: a flags.alter kind, deterministic per (code, kind) so
    the pack's REAL / FAKE answer is right whatever the video seed. k: x FLAG_BOX. Returns (img, reason) for fakes, (img, None) else."""
    import flags as F
    def make():
        nat = Image.open(F.FL / f"{code}.png").size
        f = k * min(FLAG_BOX[0] / nat[0], FLAG_BOX[1] / nat[1]); size = (round(nat[0] * f), round(nat[1] * f))
        if not fake: return F.load(code, size), None
        alt, detail = F.alter(code, fake, random.Random(f"ws:{code}:{fake}"))
        if alt is None: raise ValueError(f"flags.alter cannot make a {fake} fake of {code}")
        reason = F.SAY[fake] if fake in ("mirror", "vflip") else detail
        return alt.resize(size, Image.LANCZOS), reason
    return R.cached(("ws_flag", code, fake, k), make)


def fake_check(code, kind):
    """None if (code, kind) makes a usable fake, else why not: alter fails, the change is invisible, or the result
    looks like another real flag (Ireland mirrored = Ivory Coast, Poland upside down = Monaco)."""
    import flags as F
    if kind not in FAKE_KINDS: return f"fake kind {kind!r} not in {FAKE_KINDS}"
    try: alt, _ = flag_img(code, kind)
    except ValueError as e: return str(e)
    alt = alt.resize((300, 200), Image.LANCZOS)
    if F._diff(F.load(code, (300, 200)), alt) < FAKE_MIN_DIFF: return f"{kind} {code}: change too small to see"
    for c in F.NAMES:
        if c != code and F._diff(F.load(c, (300, 200)), alt) < FAKE_MIN_OTHER: return f"{kind} {code} looks like the real {c} flag"
    return None


def emoji_row(text, k=1.0):
    """The emoji clue as one RGBA strip (colour glyphs from quiz_formats.emoji_img), None if a glyph is missing."""
    import quiz_formats as QF
    px = round(EMOJI_PX * k)
    def make():
        ims = [QF.emoji_img(ch, px) for ch in text if ch not in "\ufe0f\u200d"]
        if not ims or any(i is None for i in ims): return None
        gap = 14; w = sum(i.width for i in ims) + gap * (len(ims) - 1)
        out = Image.new("RGBA", (w, px), (0, 0, 0, 0)); x = 0
        for i in ims: out.paste(i, (x, (px - i.height) // 2), i); x += i.width + gap
        if w > EMOJI_MAXW: out = out.resize((EMOJI_MAXW, round(px * EMOJI_MAXW / w)), Image.LANCZOS)
        return out
    return R.cached(("ws_emoji", text, k), make)


def row_img(q, n=N_Q):
    """The row's picture as RGBA (flags get a thin dark border), or None for a text row. n: rows on the sheet."""
    spec, k = q.get("img"), geo(n).pic_k
    if not spec: return None
    if spec.get("emoji"):
        im = emoji_row(spec["emoji"], k)
        if im is None: raise ValueError(f"no colour emoji font / glyph for {spec['emoji']!r}")
        return im
    def make():
        fl, _ = flag_img(spec["flag"], spec.get("fake"), k)
        im = Image.new("RGBA", (fl.width + 6, fl.height + 6), (0, 0, 0, 0))
        ImageDraw.Draw(im).rectangle((0, 0, im.width - 1, im.height - 1), fill=(60, 64, 84, 255))
        im.paste(fl, (3, 3)); return im
    return R.cached(("ws_rowimg", spec["flag"], spec.get("fake"), k), make)


def img_x(pic): return IMG_RIGHT - pic.width


def q_maxw(q, n=N_Q):
    """Widest the printed question may be: Q_MAXW, or up to the picture (18 px gap)."""
    pic = row_img(q, n)
    return Q_MAXW if pic is None else min(Q_MAXW, img_x(pic) - 18 - Q_X)


def ans_maxw(q, n=N_Q):
    """Widest the hand-written answer may be: 800, or up to the picture (24 px gap)."""
    pic = row_img(q, n)
    return ANS_MAXW if pic is None or PHONE else img_x(pic) - 24 - ANS_X


def say_answer(q):
    """Spoken reveal for picture rows: real/fake rows say why ("Fake! It's mirrored!"), else the pack's own."""
    if q.get("say_answer"): return q["say_answer"]
    spec = q.get("img") or {}
    if spec.get("flag") and str(q["a"]).upper().startswith(("REAL", "FAKE")):
        import flags as F
        name = F.NAMES.get(spec["flag"], spec["flag"].upper())
        if not spec.get("fake"): return f"Real! That is the {name} flag."
        return f"Fake! {flag_img(spec['flag'], spec['fake'])[1]}"
    return None


# ---------------- static art ----------------
def phone_title(im, title):
    """The title above the narrow paper, on the wood, as wide as the phone shows."""
    y0, y1 = PHONE["title_y"]; t = R.text_img(title.upper(), "Black", 78, stroke=8, stroke_fill=(24, 14, 8), max_w=920, max_lines=2, min_size=44, balance=True)
    if t.height > y1 - y0: t = t.resize((round(t.width * (y1 - y0) / t.height), y1 - y0), Image.LANCZOS)
    im.paste(t, (W // 2 - t.width // 2, (y0 + y1 - t.height) // 2), t)


def desk():
    """Warm wooden desk: smooth vertical gradient + soft blurred grain (no sharp edges in the UI zone)."""
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    top, bot = np.array((132, 88, 54), np.float32), np.array((92, 58, 34), np.float32)
    arr = np.repeat(top * (1 - y) + bot * y, W, axis=1)
    rng = np.random.default_rng(7)
    grain = rng.standard_normal((H // 8, W // 32)).astype(np.float32)
    g = Image.fromarray(((grain * 18) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    g = np.asarray(g.filter(ImageFilter.GaussianBlur(6)), np.float32)[..., None] - 128
    arr = arr + g * 0.5
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))


def underline_box(title_w):
    """(x, width) of the red title underline: under the title's last line, always ending left of "SCORE:" (it crossed it)."""
    w = int(min(700, title_w + 40, 2 * (SCORE_X0 - 15 - TITLE_CX)))
    return TITLE_CX - w // 2, w


def page(title, qs, highlight=False, loop="off"):  # sets page.title_bottom (y) + page.title_w for the hook underline
    """The paper worksheet with title and the printed questions, 10 or 7 (geo). highlight=True draws every row highlighted
    (cropped per row at runtime), the marker under the text like a real highlighter."""
    n, g = len(qs), geo(len(qs))
    im = desk()
    x0, y0, x1, y1 = PAPER
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).rounded_rectangle((x0 + 10, y0 + 16, x1 + 10, y1 + 16), 22, fill=120)
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    im.paste((30, 18, 10), (0, 0), sh)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle(PAPER, 20, fill=PAPER_COL)
    if highlight:
        for j in range(len(qs)):
            y = row_y(j, n)
            d.rounded_rectangle((x0 + 22, y + 6, x1 - 22, y + g.h - 6), 14, fill=HILITE)
    for j in range(len(qs) + 1):  # ruled lines
        d.line((x0 + 20, row_y(j, n) - 1, x1 - 20, row_y(j, n) - 1), fill=RULE, width=3)
    mx = x0 + (PHONE["margin"] if PHONE else 92); d.line((mx, y0 + 22, mx, y1 - 22), fill=MARGIN, width=3)
    if PHONE: phone_title(im, title); page.title_bottom, page.title_w = ROW_Y0, 0
    else:
        # title (2 lines max, left of the score circle)
        f, lines = R.wrap(d, title.upper(), "Black", 62, TITLE_W, 2, min_size=44)
        ty = 232 - (len(lines) - 1) * f.size * 0.58
        for k, ln in enumerate(lines):
            d.text((TITLE_CX, ty + k * f.size * 1.12), ln, font=f, fill=INK, anchor="mm")
        page.title_bottom = int(ty + (len(lines) - 1) * f.size * 1.12 + f.size * 0.5)
        page.title_w = int(d.textlength(lines[-1], font=f))
        if len(lines) == 1:
            d.text((88, 318), "Name:", font=R.font("Bold", 30), fill=(110, 116, 140), anchor="lm")
            d.line((180, 330, 560, 330), fill=(170, 176, 196), width=3)
        d.text((835, 318), "SCORE:", font=R.font("Black", 26), fill=(110, 116, 140), anchor="rm")
        d.line((845, 330, 930, 330), fill=(170, 176, 196), width=3)
        d.text((938, 318), f"/{n if n in GEO else N_Q}", font=R.font("Black", 26), fill=(110, 116, 140), anchor="lm")
    for j, q in enumerate(qs):
        y = row_y(j, n)
        d.text((NUM_X, y + g.num_y), f"{j + 1}.", font=R.font("Black", g.num_px), fill=RED_INK if j == len(qs) - 1 else INK, anchor="mm")
        stamped = loop == "real_test" and j == len(qs) - 1
        if not stamped:  # real_test: the stamp sprite replaces row 10's HARD tag
            tag, col = DIFF_TAG.get(q.get("difficulty"), DIFF_TAG["medium"])
            d.text((NUM_X - 4, y + g.tag_y), tag, font=R.font("Black", g.tag_px), fill=col, anchor="mm")
        pic = row_img(q, n)
        if pic is not None:
            im.paste(pic, (img_x(pic), y + (8 + (96 - pic.height) // 2 if PHONE else (g.h - pic.height) // 2)), pic)
        maxw = stamp_qmax(n) if stamped and pic is None else q_maxw(q, n)
        if q.get("letters"): draw_letters(d, q["q"], y, maxw, g)
        else: draw_question(d, q["q"], y, maxw, g)
        for x in range(ANS_X - 8, LINE_X1 if pic is None or PHONE else img_x(pic) - 30, 22):  # dotted answer line
            d.line((x, y + g.line_y, x + 11, y + g.line_y), fill=(150, 156, 178), width=3)
    return im


def draw_question(d, text, y, max_w, g):
    """The printed question on one line, or on two where that keeps it big (Rows.q2_px)."""
    small = g.q2_min if g.q2_px and max_w < 500 and not PHONE else g.q_min  # beside a picture: "Name the movie." stays on one line
    f = fit_font(d, text, "Bold", g.q_px, max_w, small)
    if g.q2_px and d.textlength(text, font=f) > max_w:
        f, lines = R.wrap(d, text, "Bold", g.q2_px, max_w, 2, min_size=g.q2_min)
        if len(lines) == 2:
            for k, l in enumerate(lines): d.text((Q_X, y + g.q2_y + k * f.size * 1.0), l, font=f, fill=INK, anchor="lm")
            return
    d.text((Q_X, y + g.q_y), text, font=f, fill=INK, anchor="lm")


def draw_letters(d, text, y, max_w, g=GEO[10]):
    """An unscramble row: every letter on its own, letter_px high, spread over the row; clear of the answer line under it."""
    n = len(text); size = min(g.letter_px, int(max_w / (0.86 * n))) if g.letter_px > LETTER_PX else LETTER_PX  # bigger, but never touching
    step = min(LETTER_STEP * g.letter_px / LETTER_PX, (max_w - size * 0.8) / max(1, n - 1))
    for k, ch in enumerate(text): d.text((Q_X + size * 0.4 + k * step, y + g.letter_y), ch, font=R.font("Black", size), fill=INK, anchor="mm")


def answer_img(text):
    f = hand_font(84)
    tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
    w = int(tmp.textlength(text, font=f)) + 24
    im = Image.new("RGBA", (max(40, min(w, 800)), 96), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 50), text, font=f, fill=BLUE_INK + (255,), anchor="lm")
    if w > 800: im = im.resize((800, int(96 * 800 / w)), Image.LANCZOS)
    return im


def strike_img(w, h=70):
    """Red scribble that crosses out a wrong answer (3 zigzag passes)."""
    s = 2; im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts, n = [], max(4, w // 34)
    for k in range(n + 1):
        pts.append((k * w / n * s, (h * 0.32 if k % 2 else h * 0.68) * s))
    d.line(pts, fill=RED_INK + (255,), width=7 * s, joint="curve")
    d.line([(0, h * 0.52 * s), (w * s, h * 0.46 * s)], fill=RED_INK + (255,), width=8 * s)
    return im.resize((w, h), Image.LANCZOS)


def fit_pair(wrong, right, max_w=720, gap=40):
    """Wrong + right answer images on one line: scaled down together if they don't fit."""
    tot = wrong.width + gap + right.width
    if tot <= max_w: return wrong, right
    k = max_w / tot
    return (wrong.resize((int(wrong.width * k), int(wrong.height * k)), Image.LANCZOS),
            right.resize((int(right.width * k), int(right.height * k)), Image.LANCZOS))


def fake_row(qs):
    """The one row (around Q5-6) where the pen first writes the common wrong answer, crosses it out and corrects it
    (fake-viewer panel: mid-video pattern break). None if no question there has a "wrong" field. Never a wrong answer that is
    another row's right answer: writing "Nathan" on row 5 gave away "Prophet who confronted David?" on row 10."""
    norm = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower())
    for j in (4, 5, 3, 6):
        wrong = norm(qs[j].get("wrong") or "") if j < len(qs) else ""
        others = set() if j < len(qs) and str(qs[j]["a"]).upper().startswith(("REAL", "FAKE")) else {norm(q["a"]) for q in qs}
        if wrong and wrong != norm(qs[j]["a"]) and wrong not in others:
            return j
    return None


def tick_img(size=96):
    """Hand-drawn red tick (supersampled)."""
    s = 3; im = Image.new("RGBA", (size * s, size * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = [(0.10, 0.55), (0.38, 0.82), (0.92, 0.12)]
    d.line([(x * size * s, y * size * s) for x, y in pts], fill=RED_INK + (255,), width=13 * s, joint="curve")
    for x, y in pts[::2]:
        r = 6.5 * s; d.ellipse((x * size * s - r, y * size * s - r, x * size * s + r, y * size * s + r), fill=RED_INK + (255,))
    return im.resize((size, size), Image.LANCZOS)


def stamp_img(text=STAMP_TEXT, size=42, rot=STAMP_ROT):
    """Red rubber stamp: heavy caps in a rounded border, ink texture (blotchy, speckled alpha), ~92% opacity, tilted."""
    def make():
        f = R.font("Black", size)
        tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
        tw = int(tmp.textlength(text, font=f)); pw, ph = 18, 9
        w, h = tw + 2 * pw, size + 2 * ph
        s = 2; m = Image.new("L", (w * s, h * s), 0); d = ImageDraw.Draw(m)
        d.rounded_rectangle((2 * s, 2 * s, (w - 2) * s, (h - 2) * s), 8 * s, outline=255, width=5 * s)
        d.text((w * s / 2, h * s / 2 + s), text, font=R.font("Black", size * s), fill=255, anchor="mm")
        m = m.resize((w, h), Image.LANCZOS)
        rng = np.random.default_rng(10)  # ink texture: blotchy coverage + a few bare specks
        blot = Image.fromarray((rng.random((h // 6 + 1, w // 6 + 1)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        tex = 0.8 + 0.2 * np.asarray(blot, np.float32) / 255
        tex = tex * (rng.random((h, w)) > 0.05)
        a = (np.asarray(m, np.float32) * tex * 0.92).clip(0, 255).astype(np.uint8)
        im = Image.new("RGBA", (w, h), RED_INK + (0,)); im.putalpha(Image.fromarray(a))
        return im.rotate(rot, resample=Image.BICUBIC, expand=True)
    return R.cached(("ws_stamp", text, size, rot), make)


def stamp_place(q, row, n=N_Q):
    """(stamp image, centre x, centre y). Picture rows have no room right of the text (the picture is there), so a
    smaller stamp sits on the empty answer line and lifts off as the last row's answer is written (frame())."""
    g = geo(n)
    if row_img(q, n) is None: return stamp_img(rot=g.stamp_rot), STAMP_CX, row_y(row, n) + g.stamp_dy
    im = stamp_img(size=STAMP_IMG_SIZE, rot=STAMP_IMG_ROT)
    return im, ANS_X + im.width // 2 - 4, row_y(row, n) + g.img_stamp_dy


def stamp_box(row, n=N_Q):
    """(x0, y0, x1, y1) of the stamp sprite on the page at scale 1 (its rotated bounding box)."""
    im = stamp_img(rot=geo(n).stamp_rot); cy = row_y(row, n) + geo(n).stamp_dy
    return (STAMP_CX - im.width // 2, cy - im.height // 2, STAMP_CX - im.width // 2 + im.width, cy - im.height // 2 + im.height)


def stamp_ans_max(n=N_Q):
    """Widest the last row's answer may be written so it ends left of the stamp (also at the 1.15 pulse)."""
    return int(STAMP_CX - stamp_img(rot=geo(n).stamp_rot).width * 1.15 / 2 - 14 - ANS_X)


def stamp_qmax(n=N_Q, k=1.0):
    """Last-row question width so the printed text (glyphs end at Rows.stamp_text) clears the stamp's raised right end,
    at rest (the 0.3 s pulse may graze it): the first stamp column (scaled by k about its centre) whose ink rises above that line."""
    g = geo(n); im = stamp_img(rot=g.stamp_rot); a = np.asarray(im.getchannel("A")) > 20
    for x in np.flatnonzero(a.any(0)):
        if g.stamp_dy + (np.flatnonzero(a[:, x])[0] - im.height / 2) * k < g.stamp_text:
            return min(Q_MAXW, int(STAMP_CX + (x - im.width / 2) * k - 10 - Q_X))
    return Q_MAXW


def score_img(k, n=N_Q):  # k: "Q3" style counter text or "?"
    def make():
        im = Image.new("RGBA", (220, 190), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.ellipse((14, 20, 206, 176), outline=RED_INK + (255,), width=7)
        d.arc((6, 14, 200, 172), 200, 330, fill=RED_INK + (255,), width=5)  # second loose stroke: hand-drawn look
        d.text((110, 96), f"{k}/{n}", font=hand_font({1: 84, 2: 64}.get(len(str(k)), 56)), fill=RED_INK + (255,), anchor="mm")
        return im
    return R.cached(("ws_score", k, n), make)


def ring(frac, secs=None, d=124):
    """Countdown ring with the seconds left inside: blue, orange in the last 2 s, red in the last second."""
    frac = round(frac * 48) / 48
    col = (37, 99, 235) if secs is None or secs > 2 else (234, 88, 12) if secs > 1 else RED_INK
    red = col
    def make():
        s = 3; im = Image.new("RGBA", (d * s, d * s), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
        dr.ellipse((0, 0, d * s - 1, d * s - 1), fill=(255, 255, 255, 235))
        dr.ellipse((8 * s, 8 * s, (d - 8) * s, (d - 8) * s), outline=(214, 218, 230, 255), width=13 * s)
        if frac > 0:
            dr.arc((8 * s, 8 * s, (d - 8) * s, (d - 8) * s), -90, -90 + 360 * frac, fill=col + (255,), width=13 * s)
        if secs is not None:
            dr.text((d * s / 2, d * s / 2 + 2 * s), str(secs), font=R.font("Black", 58 * s), fill=col + (255,), anchor="mm")
        return im.resize((d, d), Image.LANCZOS)
    return R.cached(("ws_ring", frac, secs, d), make)


def pen():
    """Pen sprite pointing down-left; returns (img, tip_x, tip_y) in sprite pixels, plus a soft shadow image."""
    L, wid, ang = PHONE["pen"] if PHONE else 430, 40, math.radians(58)
    ux, uy = math.cos(ang), -math.sin(ang); nx, ny = -uy, ux
    pad = 30; tx, ty = pad, pad + L * math.sin(ang)
    cw, ch = int(L * math.cos(ang) + 2 * pad + wid), int(L * math.sin(ang) + 2 * pad + wid)
    s = 3; im = Image.new("RGBA", (cw * s, ch * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)

    def P(a, off): return ((tx + ux * a + nx * off) * s, (ty + uy * a + ny * off) * s)
    d.polygon([P(0, 0), P(46, -wid * 0.32), P(46, wid * 0.32)], fill=(40, 40, 48, 255))            # metal tip
    d.polygon([P(40, -wid * 0.36), P(70, -wid / 2), P(70, wid / 2), P(40, wid * 0.36)], fill=(200, 205, 215, 255))  # grip cone
    d.polygon([P(70, -wid / 2), P(L - 40, -wid / 2), P(L - 40, wid / 2), P(70, wid / 2)], fill=(29, 78, 216, 255))  # body
    d.polygon([P(70, -wid / 2), P(L - 40, -wid / 2), P(L - 40, -wid / 6), P(70, -wid / 6)], fill=(96, 140, 245, 255))  # shine
    d.polygon([P(L - 40, -wid / 2), P(L, -wid / 2), P(L, wid / 2), P(L - 40, wid / 2)], fill=(17, 24, 39, 255))  # cap
    d.polygon([P(L - 150, wid / 2), P(L - 30, wid / 2), P(L - 30, wid / 2 + 9), P(L - 150, wid / 2 + 9)], fill=(160, 166, 180, 255))  # clip
    im = im.resize((cw, ch), Image.LANCZOS)
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * 0.35))
    shadow = Image.new("RGBA", im.size, (20, 12, 6, 0)); shadow.putalpha(a)
    return im, shadow, tx, ty


def sticky(text, sub=TIERS[N_Q], w=800, h=236, lines_max=2, rot=-3):
    """Yellow sticky note (end card) that lands over the title block, so all 10 answers stay visible."""
    def make():
        im = Image.new("RGBA", (w + 50, h + 50), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        sh = Image.new("L", im.size, 0); ImageDraw.Draw(sh).rectangle((26, 30, w + 26, h + 26), fill=110)
        im.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(10)))
        d.rectangle((14, 14, w + 14, h + 14), fill=(255, 224, 70, 255))
        f, lines = R.wrap(d, text, "Black", 56, w - 60, lines_max, min_size=40 if lines_max > 1 else 36)
        y = 14 + 70 - (len(lines) - 1) * f.size * 0.58
        for k, ln in enumerate(lines): d.text((w / 2 + 14, y + k * f.size * 1.12), ln, font=f, fill=INK, anchor="mm")
        fs = fit_font(d, sub, "Bold", 30, w - 50, 22)
        d.text((w / 2 + 14, h - 18), sub, font=fs, fill=RED_INK, anchor="mm")
        return im.rotate(rot, resample=Image.BICUBIC, expand=True)
    return R.cached(("ws_sticky", text, sub, w, h, lines_max, rot), make)


def scribble(dur, seed):
    """Pen-on-paper sound: band-passed noise, amplitude-modulated at ~11 strokes/s (48 kHz, peak ~-14 dBFS)."""
    import sfx as SFX
    n = int(SFX.SR * dur); t = np.arange(n) / SFX.SR
    x = SFX.band(SFX.noise(dur, seed), 1800, 7000)
    env = (0.55 + 0.45 * np.sin(2 * math.pi * 11 * t + seed) ** 2) * np.minimum(1, np.minimum(t, dur - t) / 0.03).clip(0, 1)
    x = x * env
    return (x / (np.abs(x).max() + 1e-9) * 0.2).astype(np.float32)


# ---------------- timeline + render ----------------
def hook_line(tts, voice, text, max_s=REAL_TEST_MAX_S):
    """The real_test spoken hook at the house speed, sped up (Kokoro speed, pitch kept) only if it runs past max_s."""
    a = tts(text, voice)
    for sp in (1.3, 1.45, 1.55):
        if len(a) / SR <= max_s: break
        try: a = tts(text, voice, speed=sp)
        except TypeError: break  # a tts without a speed knob: keep the house-speed read
    return a


def timeline(title, qs, voice, tts, hook_style="challenge", hook_say=None, ws_loop="off", end_cta="off", row1="std"):
    """The frame plan: segments, voice clips, SFX, scribbles. ws_loop="real_test" speaks real_test_say in the hook
    slot (instead of the title read) and marks the last row with the stamp; "off" is the plain worksheet."""
    n = len(qs); no_voice = voice in (None, "none")
    vclips, sfx, extra, segs, said = [], [], [], [], []
    real = ws_loop == "real_test"

    def say(text, at, hook=False):
        said.append((round(at, 3), text))
        if no_voice: return R.est_say(text)
        a = hook_line(tts, voice, text) if hook else tts(text, voice)
        r = R._rms_db(a) if len(a) else -99
        if r > -60: a = a * 10 ** ((R.VOICE_RMS_DB - r) / 20)
        vclips.append((at, a)); return len(a) / SR

    def fx(name, at): sfx.append((at, name))

    fx("impact", 0.0)
    t = 0.0
    fj = fake_row(qs)
    # v1.1 (panel): no separate intro. Row 1 is highlighted and its ring runs from frame 0; the title underline
    # draws itself meanwhile and the hook (arm "challenge") is spoken before question 1.
    # ws_loop real_test: "Number ten is the real test." takes that slot (also with hook_style question_first,
    # so the open loop is always set up by voice + stamp together).
    hook_end = 0.0
    if real:
        hl = say(real_test_say(n if n in WORDS else N_Q), 0.1, hook=True); hook_end = 0.1 + hl + 0.1
    elif hook_style != "question_first":
        hl = say(hook_say or hook_read(title), 0.1); hook_end = 0.1 + hl + 0.1
    for i, q in enumerate(qs):
        lead = 0.25 if i else max(0.25, hook_end)
        fx("pop1" if i % 2 == 0 else "pop2", t + 0.02)
        if i == n - 1: fx("stamp", t + 0.05)
        ql = say(q.get("say") or spoken(q["q"]), t + lead)
        dif = q.get("difficulty") if q.get("difficulty") in THINK else "medium"
        cdur = round(max(MIN_AFTER[dif], (q.get("think") or dict(geo(n).think))[dif] + (lead - 0.25) - (lead + ql)), 2)
        if i == 0 and row1 == "fast": cdur = min(cdur, round(max(ROW1_AFTER, ROW1_MIN - lead - ql), 2))
        think = lead + ql + cdur
        k = think - 2.0
        while k > lead + ql - 1e-6:
            fx("tick", t + k); k -= 1.0
        fx("tick_hi", t + think - 1.0); fx("tick_hi", t + think - 0.5)
        segs.append(dict(kind="q", i=i, start=t, dur=think, lead=lead, cd_from=lead + ql)); t += think
        wd = min(0.9, 0.3 + 0.045 * len(q["a"]))
        if i == fj:  # fake-out: wrong answer, pause, red scribble, then the right one next to it
            ww = min(0.9, 0.3 + 0.045 * len(q["wrong"]))
            st0 = 0.12 + ww + 0.45; r0 = st0 + 0.3 + 0.15
            strokes = [dict(what="wrong", t0=0.12, dur=ww), dict(what="strike", t0=st0, dur=0.3), dict(what="right", t0=r0, dur=wd)]
            extra += [(t + 0.12, scribble(ww, i)), (t + st0, scribble(0.3, i + 50) * 1.4), (t + r0, scribble(wd, i + 99))]
            fx("whoosh", t + st0)
            al = r0 + say(say_answer(q) or "Nope! " + spoken(q["a"]) + ".", t + st0)
        else:
            strokes = [dict(what="right", t0=0.12, dur=wd)]
            extra.append((t + 0.12, scribble(wd, i)))
            al = 0.12 + say(say_answer(q) or spoken(q["a"]) + ".", t + 0.12)
        done_at = strokes[-1]["t0"] + strokes[-1]["dur"]
        fx("correct", t + done_at + 0.02); fx("pop3", t + done_at + 0.05)
        rd = max(1.3, done_at + 0.6, al + 0.3)
        segs.append(dict(kind="reveal", i=i, start=t, dur=rd, strokes=strokes, tick_at=done_at + 0.02)); t += rd
    cl = say(CLOSING, t + 0.25)
    cta_at = None
    if end_cta == "on":  # render.END_CTAS arm: the sticky note flips to the long-form pointer, spoken after the closing
        try:
            cta_at = max(1.2, 0.25 + cl + 0.2)
            cl = cta_at - 0.25 + say(R.CTA_SAY, t + cta_at)
            fx("pop3", t + cta_at)
        except Exception as e:  # fail soft: today's ending
            print("end_cta skipped:", str(e)[:120]); cta_at = None
    end = max(1.8, 0.25 + cl + 0.3) + LOOP_FADE
    fx("riser", t); fx("stamp", t + 0.35)
    segs.append(dict(kind="end", start=t, dur=end, cta_at=cta_at)); t += end
    total = t
    return dict(segs=segs, vclips=vclips, sfx=sfx, extra=extra, total=total, hook_end=hook_end, said=said, fj=fj,
                stamp_row=n - 1 if real else None)


def build(title, qs, voice, out_path, tts, seed, music="bed", hook_style="challenge", hook_say=None, ws_loop="off",
          end_cta="off", row1="std"):
    """Render one worksheet Short. qs: [{"q", "a"}] (10 or 7). Returns the duration in seconds."""
    t_start = time.time()
    n, g = len(qs), geo(len(qs))
    tl = timeline(title, qs, voice, tts, hook_style, hook_say, ws_loop, end_cta, row1)
    segs, vclips, sfx, extra, total, hook_end, fj = (tl[k] for k in ("segs", "vclips", "sfx", "extra", "total", "hook_end", "fj"))
    end = segs[-1]["dur"]
    print(f"worksheet timeline: hook {hook_end:.1f} (over Q1) | " + " ".join(f"Q{s['i'] + 1} {s['dur']:.1f}" for s in segs if s["kind"] == "q")
          + f" | end {end:.1f} = {total:.1f} s | row {n} at {segs[-3]['start']:.2f} s | ws_loop {ws_loop} | first answer {segs[1]['start']:.1f} s")

    # ---- audio ----
    import sfx as SFX
    tmp = Path(tempfile.mkdtemp(prefix="ws"))
    voice_tr = np.zeros(int(SR * (total + 1)), np.float32)
    for at, a in vclips:
        s = int(at * SR); e = min(len(voice_tr), s + len(a)); voice_tr[s:e] += a[: e - s]
    sfx_tr = np.zeros(int(R.SR_MIX * (total + 1)), np.float32)
    for at, name in sfx:
        a = SFX.load(name) * 10 ** (R.SFX_DB.get(name, -18) / 20)
        s = int(at * R.SR_MIX); e = min(len(sfx_tr), s + len(a)); sfx_tr[s:e] += a[: e - s]
    for at, a in extra:
        s = int(at * R.SR_MIX); e = min(len(sfx_tr), s + len(a)); sfx_tr[s:e] += a[: e - s]
    if music == "none":
        mus = np.zeros_like(sfx_tr)
    else:
        mus = SFX.music("focus", total + 1, seed)
        mus = mus * 10 ** ((R.MUSIC_RMS_DB - R._rms_db(mus)) / 20)
        fo = int(0.25 * R.SR_MIX); e = int(total * R.SR_MIX); mus[e - fo:e] *= np.linspace(1, 0.4, fo)
    wav = tmp / "final.wav"
    R.master_audio(voice_tr[: int(total * SR)], sfx_tr[: int(total * R.SR_MIX)], mus[: int(total * R.SR_MIX)], wav, tmp)

    # ---- art ----
    srow = tl["stamp_row"]
    base0, hi = page(title, qs, loop=ws_loop), page(title, qs, highlight=True, loop=ws_loop)
    uy = min(page.title_bottom + 4, ROW_Y0 - 44)
    tick = tick_img()
    big = lambda im: im if g.ans_k == 1 else im.resize((int(im.width * g.ans_k), int(im.height * g.ans_k)), Image.LANCZOS)
    pieces = {}  # row -> {what: (img, x)}: hand-written parts of that row's reveal
    for j, q in enumerate(qs):
        a = big(answer_img(q["a"]))
        amax = min(ans_maxw(q, n), stamp_ans_max(n)) if j == srow and row_img(q, n) is None else ans_maxw(q, n)
        if q.get("letters"): a = a.resize((int(a.width * 0.85), int(a.height * 0.85)), Image.LANCZOS)  # clear of the big letters
        if a.width > amax:  # never write under the stamp / over the picture
            k = amax / a.width; a = a.resize((amax, int(a.height * k)), Image.LANCZOS)
        if j == fj:
            wi, a = fit_pair(big(answer_img(q["wrong"])), big(answer_img(q["a"])), min(720, ans_maxw(q, n)))
            pieces[j] = {"wrong": (wi, ANS_X), "strike": (strike_img(wi.width + 16, int(70 * g.ans_k)), ANS_X - 8), "right": (a, ANS_X + wi.width + 40)}
        else:
            pieces[j] = {"right": (a, ANS_X)}
    def paste_piece(img, j, what, frac=1.0):
        im, x = pieces[j][what]
        cw = int(im.width * frac)
        if cw > 2: c = im.crop((0, 0, cw, im.height)) if cw < im.width else im; img.paste(c, (x, row_y(j, n) + g.ans_y - im.height // 2), c)
    bases = [base0]  # bases[k]: rows < k answered and ticked
    for j in range(n):
        b = bases[-1].copy()
        for what in pieces[j]: paste_piece(b, j, what)
        b.paste(tick, (TICK_X - tick.width // 2, row_y(j, n) + g.mid - tick.height // 2), tick)
        bases.append(b)
    pen_im, pen_sh, ptx, pty = pen()
    ux, uw = underline_box(page.title_w)
    ul = Image.new("RGBA", (uw, 30), (0, 0, 0, 0))  # title underline, draws itself in the first 0.6 s
    ImageDraw.Draw(ul).line([(6, 18), (uw * 0.36, 12), (uw * 0.71, 16), (uw - 6, 10)], fill=RED_INK + (255,), width=8, joint="curve")
    q_seg = {sg["i"]: sg for sg in segs if sg["kind"] == "q"}
    if srow is not None:
        st_im, st_x, st_y = stamp_place(qs[srow], srow, n); st_lifts = row_img(qs[srow], n) is not None

    # v1.1 (panel): while the viewer thinks, the pen waits at the right paper edge (barrel off-screen), so it never
    # covers the question, ring, ticks or score; it only comes in to write.
    def pen_rest(j): return (PHONE["pen_x"] if PHONE else 1052, row_y(j, n) + g.h - 7)
    def write_tip(j, what, k):
        im, x = pieces[j][what]
        return (x + 10 + k * im.width * 0.92, row_y(j, n) + g.ans_y + (0 if what == "strike" else 8))

    def pen_at(sg, lt, T):
        """(x, y, lifted 0..1) of the pen tip."""
        if sg["kind"] == "q":
            j = sg["i"]; px, py = pen_rest(j)
            if j == 0:  # flies in from the bottom right on frame 0
                m = A.ease_out_cubic(A.prog(lt, 0, 0.5))
                return A.lerp(1250, px, m), A.lerp(1500, py, m), 1.0
            if lt < MOVE:
                fx_, fy = pen_rest(j - 1); m = A.ease_out_cubic(A.prog(lt, 0, MOVE))
                return fx_, A.lerp(fy, py, m), 1.0
            return px + 4 * math.sin(T * 2.1), py + 6 * math.sin(T * 3.3), 1.0
        if sg["kind"] == "reveal":
            j = sg["i"]; prev, prev_t = pen_rest(j), 0.0
            for st in sg["strokes"]:
                if lt < st["t0"]:  # travelling (lifted) to the start of this stroke
                    m = A.ease_out_cubic(A.prog(lt, prev_t, max(0.05, min(0.12, st["t0"] - prev_t))))
                    sx, sy = write_tip(j, st["what"], 0)
                    return A.lerp(prev[0], sx, m), A.lerp(prev[1], sy, m) - 20 * math.sin(math.pi * m), 1 - m
                if lt < st["t0"] + st["dur"]:
                    k = A.prog(lt, st["t0"], st["dur"]); wx, wy = write_tip(j, st["what"], k)
                    if st["what"] == "strike": return wx, wy + 22 * math.sin(lt * 95), 0.0
                    return wx, wy + 9 * math.sin(lt * 70) - 6 * math.sin(lt * 23), 0.0
                prev, prev_t = write_tip(j, st["what"], 1), st["t0"] + st["dur"]
            k = (A.ease_in_cubic if PHONE else A.ease_out_cubic)(A.prog(lt, prev_t, 0.3)); px, py = pen_rest(j)  # phone: slow off the paper, quick past the icons
            return A.lerp(prev[0], px, k), A.lerp(prev[1], py, k) - 30 * math.sin(math.pi * k), k
        k = A.ease_out_cubic(A.prog(lt, 0, 0.4)); px, py = pen_rest(n - 1)
        return px, A.lerp(py, 1500, k), 1.0

    def frame(sg, lt, T):
        kind = sg["kind"]
        if kind in ("q", "reveal"):
            j = sg["i"]; img = bases[j].copy(); y0 = row_y(j, n)
            sw = A.ease_out_cubic(A.prog(lt, 0, 0.3)) if kind == "q" else 1.0
            x0, x1 = PAPER[0] + 20, PAPER[2] - 20
            cw = int((x1 - x0) * sw)
            if cw > 2: img.paste(hi.crop((x0, y0 + 2, x0 + cw, y0 + g.h - 2)), (x0, y0 + 2))  # highlighter sweep
        else:
            img = bases[n].copy()
        if PHONE: pass  # the title stands on the wood, not on the paper: no underline
        elif T < 0.9:  # title underline draws itself on the first question
            cw = int(ul.width * A.ease_out_cubic(A.prog(T, 0.15, 0.6)))
            if cw > 2: c = ul.crop((0, 0, cw, ul.height)); img.paste(c, (ux, uy), c)
        else:
            img.paste(ul, (ux, uy), ul)
        top = []
        if kind == "reveal":
            j = sg["i"]
            for st in sg["strokes"]:
                if lt > st["t0"]: paste_piece(img, j, st["what"], A.prog(lt, st["t0"], st["dur"]))
            tk = A.prog(lt, sg["tick_at"], 0.18)
            if tk > 0:
                c = tick.crop((0, 0, max(2, int(tick.width * tk)), tick.height))
                img.paste(c, (TICK_X - tick.width // 2, row_y(j, n) + g.mid - tick.height // 2), c)
            if lt < 0.25:  # the ring shrinks away as the pen comes in
                top.append(A.Sprite(ring(0.0, None, RING_D), TICK_X, row_y(j, n) + g.mid, scale=max(0.05, 1 - lt / 0.25)))
        if kind == "q":
            j = sg["i"]; frac = 1 - A.prog(lt, 0, sg["dur"]); left = sg["dur"] - lt
            secs = max(1, math.ceil(left - 1e-6))
            pop = A.ease_out_back(A.prog(lt, 0.05, 0.25))
            beat = left % 1.0  # pulse on every tick (ticks land on whole seconds before the reveal)
            pulse = 1 + 0.12 * max(0.0, 1 - (1 - beat) / 0.15) if lt >= sg["cd_from"] and left < 3.2 else 1.0
            top.append(A.Sprite(ring(frac, secs, RING_D), TICK_X + (A.shake(lt, 3, 14) if left < 1.0 else 0), row_y(j, n) + g.mid,
                                scale=max(0.05, pop * pulse)))
        # red circle: question counter, "?/10" at the end (the viewer's own score)
        cur = f"Q{sg['i'] + 1}" if kind in ("q", "reveal") else "?"
        sc_pop = 1.0
        if kind == "q": sc_pop = 1 + 0.06 * (1 - A.ease_out_cubic(A.prog(lt, 0, 0.3)))
        if kind == "end": sc_pop = 1 + 0.25 * math.sin(math.pi * A.prog(lt, 0.0, 0.5))
        sprites = [] if PHONE else [A.Sprite(score_img(cur, n), 930, 212, scale=sc_pop)]
        if srow is not None:  # real_test stamp, pulses as the pen arrives on row 10
            sp = 1.0
            if kind == "q" and sg["i"] == srow: sp = 1 + 0.15 * math.sin(math.pi * A.prog(lt, *STAMP_PULSE))
            if st_lifts and (kind == "end" or (kind == "reveal" and sg["i"] == srow)):  # picture row: clear the answer line
                sp = 0.0 if kind == "end" else 1 - A.prog(lt, 0.0, 0.12)
            if sp > 0.02: sprites.insert(0, A.Sprite(st_im, st_x, st_y, scale=sp, key=("ws_stamp", st_im.size)))
        x, y, lift = pen_at(sg, lt, T)
        off = 10 + 22 * lift
        sprites.append(A.Sprite(pen_sh, x - ptx + pen_sh.width / 2 + off, y - pty + pen_sh.height / 2 + off * 1.2, key="pensh"))
        sprites.append(A.Sprite(pen_im, x - ptx + pen_im.width / 2, y - pty + pen_im.height / 2, key="pen"))
        if kind == "end":
            cta_at = sg.get("cta_at")
            if cta_at is not None and lt >= cta_at:
                s_ = A.ease_out_back(A.prog(lt, cta_at, 0.3))
                if s_ > 0.02: sprites.append(A.Sprite(sticky(R.CTA_TEXT, sub=CTA_SUB), 455, 228, scale=s_))
            else:
                s_ = A.ease_out_back(A.prog(lt, 0.15, 0.3))
                if s_ > 0.02: sprites.append(A.Sprite(sticky(CLOSING_NOTE, TIERS.get(n, TIERS[N_Q]), 930, 146, 1, -1), *PHONE["note"], scale=s_) if PHONE else A.Sprite(sticky(CLOSING_NOTE, TIERS.get(n, TIERS[N_Q])), 455, 228, scale=s_))
        return A.compose(img, sprites + top)

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "veryfast", "-tune", "animation",
           "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
           "-movflags", "+faststart", str(out_path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    frame0, si = None, 0
    try:
        for fi in range(int(round(total * FPS))):
            T = fi / FPS
            while si + 1 < len(segs) and T >= segs[si + 1]["start"]: si += 1
            sg = segs[si]; lt = T - sg["start"]
            img = frame(sg, lt, T)
            if fi == 0: frame0 = img
            if T > total - LOOP_FADE and frame0 is not None:
                img = Image.blend(img, frame0, A.prog(T, total - LOOP_FADE, LOOP_FADE))
            p.stdin.write(img.tobytes())
        p.stdin.close(); p.wait()
    finally:
        for f in tmp.glob("*"): f.unlink()
        tmp.rmdir()
    if p.returncode: raise RuntimeError("ffmpeg failed")
    R.build.last_render_s = round(time.time() - t_start, 1)
    print(f"render: {total:.1f} s video in {R.build.last_render_s} s ({R.build.last_render_s / total:.2f}x realtime)")
    return total


# ---------------- content ----------------
def load_packs():
    return json.loads(PACKS.read_text())["packs"]


def gives_away(a, b):
    """True when one question prints the other's answer (all 10 are on screen at once): "Vitamin skin makes?" / "Skin"."""
    norm = lambda s: re.sub(r"[^a-z0-9 ]", "", str(s).lower())
    return any(len(norm(x["a"])) > 2 and re.search(rf"\b{re.escape(norm(x['a']))}s?\b", norm(y["q"])) for x, y in ((a, b), (b, a)))


def clash(a, b):
    """Two questions that cannot be on one sheet: one prints the other's answer, or both have the same answer (Sports asked for
    the 5 Olympic rings and the 5 points of a rugby try), or one answer starts with the other (Washington, Washington, DC)."""
    norm = lambda s: re.sub(r"[^a-z0-9.]", "", str(s).lower())
    x, y = (str(q["a"]).lower().replace(",", "").split() for q in (a, b)); k = min(len(x), len(y))
    if k and x[:k] == y[:k]: return True
    return norm(a["a"]) == norm(b["a"]) or gives_away(a, b)


def pick_questions(pack, rng, n=N_Q, opener=False):
    """10 questions easy -> hard: 3 easy, 4 medium, 3 hard (fewer of a level = filled from the neighbours).
    opener (the Shorts): row 1 is a medium one, so the first question is no giveaway: medium, 2 easy, 4 medium, 3 hard.
    7 rows (rows arm) with opener: medium, 1 easy, 2 medium, 3 hard."""
    by = {d: [q for q in pack["questions"] if q.get("difficulty") == d] for d in ("easy", "medium", "hard")}
    for v in by.values(): rng.shuffle(v)
    want = {"easy": 1 if n == 7 else 2, "medium": 3 if n == 7 else 5, "hard": 3} if opener else {"easy": 3, "medium": 4, "hard": 3}
    out = []
    for d in ("easy", "medium", "hard"):
        for q in by[d]:
            if sum(x.get("difficulty") == d for x in out) < want[d] and not any(clash(q, x) for x in out): out.append(q)
    rest = [q for d in ("easy", "medium", "hard") for q in by[d] if q not in out]
    while len(out) < n and rest:  # clashing ones only when nothing else is left
        out.append(rest.pop(next((i for i, q in enumerate(rest) if not any(clash(q, x) for x in out)), 0)))
    out = out[:n]
    if pack.get("balance"): out = _balance(pack, out, rng)
    order = {"easy": 0, "medium": 1, "hard": 2}
    out = sorted(out, key=lambda q: order.get(q.get("difficulty"), 1))
    k = next((i for i, q in enumerate(out) if q.get("difficulty") == "medium"), 0)
    if opener: out.insert(0, out.pop(k))
    extra = {k: pack[k] for k in ("letters", "think") if k in pack}  # unscramble: big letters, longer think times
    return [{**q, **extra} for q in out] if extra else out


def _balance(pack, out, rng, lo=0.4, hi=0.6):
    """Pack "balance": "<img key>" (real_or_fake_flags: "fake"): keep the picked rows with that key set between 40% and
    60% (4-6 of 10 FAKE), swapping a row of the majority side for an unpicked one of the same difficulty. Only packs
    with "balance" call this, so every other pack keeps the exact same questions per seed."""
    key = pack["balance"]
    has = lambda q: bool((q.get("img") or {}).get(key))
    n = len(out); lo_n, hi_n = math.ceil(lo * n), math.floor(hi * n)
    out = list(out)
    for _ in range(n):
        k = sum(map(has, out))
        if lo_n <= k <= hi_n: break
        want = k < lo_n  # True: need more rows with the key
        swaps = [(i, q) for i, q in enumerate(out) if has(q) != want
                 for q in [r for r in pack["questions"] if has(r) == want and r not in out
                           and r.get("difficulty") == out[i].get("difficulty")
                           and not any(clash(r, o) for j, o in enumerate(out) if j != i)]]
        if not swaps: break
        i, q = rng.choice(swaps); out[i] = q
    return out


# Prior weights per pack id: breakout themes from docs/quiz-design.md section 0
# (2000s kids 5.6M, Bible 2.2M, USA 950k, opposites 562k views on tiny channels).
# Picture packs 0.6: picture formats get ~2x the views of text trivia (emoji / flags vs trivia avg 497), breakouts
# "Real or Fake? famous flags" 1.9M on 8.4k subs, "Name these 10 countries by their flag" 681k on 4.8k.
PACK_PRIOR = {"bible": 0.8, "only_true_2000s_kids": 0.8, "only_true_90s_kids": 0.6, "usa": 0.6, "opposites": 0.5,
              "flags_by_sight": 0.6, "real_or_fake_flags": 0.6, "emoji_movies": 0.6, "emoji_cartoons_songs": 0.6, "emoji_words": 0.6,
              "emoji_odd_one_out": 0.6,
              "flags_world": 0.6,
              # 2026-12-23: six new emoji packs, a bit under the older picture packs until they have views of their own
              "emoji_food": 0.5, "emoji_sports": 0.5, "emoji_jobs": 0.5, "emoji_books": 0.5, "emoji_sayings": 0.5, "emoji_animals": 0.5}
# The six emoji packs of 2026-12-26 are not in the list: no views of their own yet, so they get PRIOR_OTHER and take little from the season packs.
PRIOR_OTHER = 0.2
SEASON_SHARE = 1.65 / 16.1   # each season pack weighs this part of all other packs together (1.65 when they weighed 16.1), so that new packs do not push the season out: four new ones did on 2026-12-29
SEASONAL = ("christmas", "new_year")   # Christmas Dec 1-26, New Year Dec 26-Jan 2 ("new years eve trivia" search peak); never picked the rest of the year
UNIFORM_P = 0.25    # share of picks that ignore the prior (still in-season + not recent)


def is_picture_pack(pack):
    return any(q.get("img") for q in pack["questions"])


def _renderable(pack):
    """Emoji packs need a colour emoji font (fonts-noto-color-emoji); without one they are skipped, not tofu."""
    if not any((q.get("img") or {}).get("emoji") for q in pack["questions"]): return True
    import quiz_formats as QF
    return QF.emoji_font() is not None


def _in_season(pack, today):
    pid = pack.get("id")
    if pid == "christmas": return today.month == 12 and today.day <= 26
    if pid == "new_year": return (today.month == 12 and today.day >= 26) or (today.month == 1 and today.day <= 2)
    return True


def _weight(pack):
    if pack.get("id") in SEASONAL: return _season_weight()
    return PACK_PRIOR.get(pack.get("id"), PRIOR_OTHER)


@functools.lru_cache(maxsize=1)
def _season_weight():
    return SEASON_SHARE * sum(PACK_PRIOR.get(p["id"], PRIOR_OTHER) for p in load_packs() if p["id"] not in SEASONAL)


def find_pack(pid):
    """Pack by id (make_video --pack)."""
    for p in load_packs():
        if p["id"] == pid: return p
    raise KeyError(f"no worksheet pack {pid!r}; have {[p['id'] for p in load_packs()]}")


def choose_pack(rng, recent=(), today=None, prefix=None):
    """Weighted pick over packs not used in the recent uploads (category = pack name).
    75% by PACK_PRIOR, 25% uniform; christmas only Dec 1-26, new_year only Dec 26-Jan 2. Falls back to any pack."""
    import datetime as _dt
    today = today or _dt.date.today()
    packs = [p for p in load_packs() if len(p["questions"]) >= N_Q and _renderable(p)]
    used = {r.get("category") for r in recent}
    if prefix:  # content test (learn.TESTS): one of the packs whose id starts with prefix, the one unused for longest
        last = {r.get("category"): k for k, r in enumerate(recent)}
        test = [p for p in packs if p["id"].startswith(prefix)]; rng.shuffle(test)
        if test: return min(test, key=lambda p: last.get(p["name"], -1))
    seasonal = [p for p in packs if _in_season(p, today)] or packs
    pool = [p for p in seasonal if p["name"] not in used] or seasonal
    if rng.random() < UNIFORM_P:
        return rng.choice(pool)
    try:
        return rng.choices(pool, weights=[_weight(p) for p in pool])[0]
    except Exception:  # fail soft (e.g. all weights 0)
        return rng.choice(pool)


def meta(pack, title, qs):
    tag = "".join(ch for ch in pack["name"].lower() if ch.isalnum()) or "trivia"
    desc = (f"{title}: {len(qs) or N_Q} {pack['name']} questions, the hardest ones last, the whole worksheet on one screen. "
            f"Pause, write your answers, then check them. {CLOSING}\n\n"
            f"#quiz #{tag} #trivia #shorts")
    cap = f"{title if title[-1] in '.!?' else title + '.'} {CLOSING} 👇 #quiz #{tag} #fyp"
    tags = ["quiz", f"{pack['name'].lower()} quiz", "trivia", "general knowledge", "test yourself", "shorts"]
    return f"{title} 📝"[:100], desc, cap, tags


if __name__ == "__main__":  # local preview without TTS: python src/worksheet.py out/ws.mp4
    import sys
    rng = random.Random(1); pk = choose_pack(rng); qs = pick_questions(pk, rng)
    build(for_rows(rng.choice(pk["titles"]), len(qs)), qs, "none", sys.argv[1] if len(sys.argv) > 1 else "ws.mp4", None, 1)
