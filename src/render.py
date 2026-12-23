"""Render a vertical 1080x1920 quiz Short (frames via Pillow -> ffmpeg). Design spec: docs/quiz-design.md.

Every frame is built from cached sprites (src/anim.py) over a live background, so something always moves:
hook punch-in + flash at frame 0, karaoke question, staggered option pops, breathing card, ring countdown,
3-beat reveal, slide transitions between questions, cross-fade back into frame 0 at the end (loop).
Audio: Kokoro voice (own track) + synthesised SFX + music bed (src/sfx.py), sidechain-ducked and 2-pass
loudness-normalised to -14 LUFS / -1 dBTP in ffmpeg.
"""
import json, math, random, re, subprocess, tempfile, time, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

import anim as A

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
W, H, FPS, SR = 1080, 1920, 30, 24000
CD = 3.0  # countdown seconds for rapid formats (spec 2.6); genius uses 5.0
_font_cache = {}
FONT_OVERRIDE = None  # e.g. "NotoSansDevanagari-Black.ttf" for Hindi (needs Pillow with raqm for correct shaping)

TITLE_BARS = ["hook_card", "none", "persistent"]  # legacy facts/quiz arm values (quiz no longer uses it)
THEMES = [  # legacy 6-tuples (bg top, bg bottom, card, accent, text, option bg): longform_quiz + thumbnails use these
    ((24, 16, 64), (88, 28, 135), (255, 255, 255), (250, 204, 21), (20, 20, 35), (255, 255, 255)),
    ((8, 47, 73), (14, 116, 144), (255, 255, 255), (251, 146, 60), (15, 23, 42), (240, 249, 255)),
    ((17, 24, 39), (55, 65, 81), (250, 250, 250), (52, 211, 153), (17, 24, 39), (255, 255, 255)),
    ((76, 5, 25), (190, 18, 60), (255, 255, 255), (253, 224, 71), (30, 10, 20), (255, 241, 242)),
    ((6, 78, 59), (16, 185, 129), (255, 255, 255), (253, 186, 116), (6, 40, 30), (236, 253, 245)),
    ((30, 27, 75), (67, 56, 202), (255, 255, 255), (244, 114, 182), (20, 18, 50), (238, 242, 255)),
]
GREEN, RED_DIM, RED = (34, 197, 94), (120, 120, 130), (239, 68, 68)
DIFF_COL = {"easy": (34, 197, 94), "medium": (245, 158, 11), "hard": (239, 68, 68)}

# ---------------- design v2 constants (spec 2.1-2.3) ----------------
QTHEMES = {  # bg top, bg bottom, accent (accent only for timer, active highlight and reveal).
    # v2.1 (viewer panel 19 Dec): brighter, saturated, clean (the dark striped v2 read as "muddy / dirty").
    "midnight": dict(top=(30, 46, 150), bottom=(96, 36, 186), accent=(255, 212, 0)),
    "grape": dict(top=(98, 24, 170), bottom=(196, 38, 140), accent=(0, 229, 255)),
    "ocean": dict(top=(0, 96, 178), bottom=(0, 168, 190), accent=(255, 214, 0)),
    "ember": dict(top=(196, 40, 52), bottom=(246, 120, 30), accent=(255, 236, 0)),
}
FORMAT_THEME = {"trivia": "midnight", "genius": "midnight", "emoji": "grape", "listfill": "grape",
                "flags": "ocean", "fakeflag": "ocean", "thisorthat": "ember"}
FORMAT_MUSIC = {"trivia": "focus", "genius": "focus", "emoji": "bounce", "listfill": "bounce",
                "thisorthat": "bounce", "flags": "drift", "fakeflag": "drift"}
OPT_COLS = [(37, 99, 235), (219, 39, 119), (217, 119, 6), (124, 58, 237)]  # A blue, B magenta, C amber, D violet
INK = (17, 20, 39)  # dark text on white / accent
# v2.1 layout: content fills 150-1600 (was ending at ~1290 with an empty bottom third); tiles 150 px, 72 px text
HOOK_Y = (150, 330); CARD_Y = (340, 660); OPTS_Y = (680, 1360); TIMER_Y = (1370, 1590); DEAD_Y = 1600
OPT_X = (80, 960); OPT_CX = 520; OPT_H, OPT_GAP = 150, 26
TIMER_CX, TIMER_CY, RING_D, RING_W = 520, 1480, 210, 18
CHIP_X, CHIP_CY = 60, 240
TRANS = 0.3  # slide transition between questions
LOOP_FADE = 0.3

# on-screen / spoken text per language (quiz_es passes lang="es"); difficulty keys stay English internally
UI = {"en": {"question": "QUESTION", "easy": "EASY", "medium": "MEDIUM", "hard": "HARD",
             "closing": "How many did you get?", "comment": "Comment your score!", "mid": "Keeping score? Comment it!",
             "last": "LAST",
             "answer": ["It's {a}!", "{a}! Did you get it?", "Yep, {a}.", "The answer is {a}!", "{a}!",
                        "It's {a}. Got it?", "Correct answer: {a}!", "{a}. Easy, right?"]},
      "es": {"question": "PREGUNTA", "easy": "FÁCIL", "medium": "MEDIA", "hard": "DIFÍCIL",
             "closing": "¿Cuántas acertaste?", "comment": "¡Comenta tu puntuación!", "mid": "¿Llevas la cuenta? ¡Coméntala!",
             "last": "ÚLTIMA",
             "answer": ["¡Es {a}!", "¡{a}! ¿Acertaste?", "Sí, {a}.", "¡La respuesta es {a}!"]},
      "pt": {"question": "PERGUNTA", "easy": "FÁCIL", "medium": "MÉDIA", "hard": "DIFÍCIL",
             "closing": "Quantas você acertou?", "comment": "Comenta sua pontuação!", "mid": "Contando os pontos? Comenta!",
             "last": "ÚLTIMA",
             "answer": ["É {a}!", "{a}! Acertou?", "Isso, {a}.", "A resposta é {a}!"]}}


def answer_line(ui, a, rng=random):
    """A varied reveal line (spec 2.7). ui["answer"] is a pool (a plain string still works)."""
    pool = ui["answer"]
    return (pool if isinstance(pool, str) else rng.choice(pool)).format(a=a)


def font(weight, size):
    k = (weight, size, FONT_OVERRIDE)
    if k not in _font_cache:
        if weight.startswith("JP-"):  # Noto Sans JP (OFL) for Japanese text
            _font_cache[k] = ImageFont.truetype(str(FONTS / f"NotoSansJP-{weight[3:]}.ttf"), size)
        elif FONT_OVERRIDE:
            eng = ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC
            _font_cache[k] = ImageFont.truetype(str(FONTS / FONT_OVERRIDE), size, layout_engine=eng)
        else:
            _font_cache[k] = ImageFont.truetype(str(FONTS / f"Inter-{weight}.otf"), size)
    return _font_cache[k]


def wrap(draw, text, weight, size, max_w, max_lines, min_size=34, units=None, sep=" "):
    """units/sep: pre-split words and their joiner (Japanese passes caption units and sep="")."""
    while True:
        f, words, lines, cur = font(weight, size), units or text.split(), [], ""
        for w_ in words:
            t = (cur + sep + w_).strip()
            if draw.textlength(t, font=f) <= max_w:
                cur = t
            else:
                lines.append(cur); cur = w_
        lines.append(cur)
        if len(lines) <= max_lines or size <= min_size:
            return f, lines
        size -= 4


def center_text(d, lines, f, cx, y, fill, gap=1.18, stroke=0, stroke_fill=None):
    lh = f.size * gap
    for i, ln in enumerate(lines):
        d.text((cx, y + i * lh), ln, font=f, fill=fill, anchor="ma", stroke_width=stroke, stroke_fill=stroke_fill)
    return y + len(lines) * lh


def gradient(top, bottom, rng, w=W, h=H):
    y = np.linspace(0, 1, h)[:, None, None]
    arr = (np.array(top) * (1 - y) + np.array(bottom) * y).repeat(w, 1).astype(np.float32)
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    glow = Image.new("L", (w, h), 0); g = ImageDraw.Draw(glow)
    for _ in range(5):  # soft bokeh blobs
        x, yy, r = rng.integers(0, w), rng.integers(0, h), rng.integers(150, 380)
        g.ellipse((x - r, yy - r, x + r, yy + r), fill=int(rng.integers(25, 60)))
    glow = glow.filter(ImageFilter.GaussianBlur(90))
    return Image.composite(Image.new("RGB", (w, h), (255, 255, 255)), img, glow)


# ---------------- drawing helpers (v2) ----------------
_img_cache = {}


def cached(key, make):
    if key not in _img_cache:
        if len(_img_cache) > 2500: _img_cache.clear()
        _img_cache[key] = make()
    return _img_cache[key]


def lighten(c, k): return tuple(int(min(255, v + (255 - v) * k)) for v in c)
def darken(c, k): return tuple(int(v * (1 - k)) for v in c)


def rr_mask(w, h, r, ss=2):
    """Anti-aliased rounded-rect mask (drawn at 2x, downsampled)."""
    def make():
        m = Image.new("L", (w * ss, h * ss), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), r * ss, fill=255)
        return m.resize((w, h), Image.LANCZOS)
    return cached(("rr", w, h, r), make)


def circle_mask(d, ss=3):
    def make():
        m = Image.new("L", (d * ss, d * ss), 0); ImageDraw.Draw(m).ellipse((0, 0, d * ss - 1, d * ss - 1), fill=255)
        return m.resize((d, d), Image.LANCZOS)
    return cached(("circ", d), make)


def vgrad(w, h, top, bottom):
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    arr = np.array(top, np.float32) * (1 - y) + np.array(bottom, np.float32) * y
    return Image.fromarray(np.broadcast_to(arr, (h, w, 3)).astype(np.uint8))


def panel(w, h, color, radius=36, grad=True, outline=(255, 255, 255, 64), ow=6, shadow=0.6, sdy=10):
    """Button-like tile (spec 2.3): 2-stop vertical gradient (top 12% lighter), 6 px white outline at 25% alpha,
    hard drop shadow (0, +10 px, black 60%). Canvas is padded symmetrically (20 px) so the centre is the tile centre."""
    pad = 20; im = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    m = rr_mask(w, h, radius)
    if shadow:
        sh = Image.new("RGBA", (w, h), (0, 0, 0, int(255 * shadow))); im.paste(sh, (pad, pad + sdy), m)
    fill = vgrad(w, h, lighten(color, 0.12), color) if grad else Image.new("RGB", (w, h), color)
    im.paste(fill, (pad, pad), m)
    if outline and ow:
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(lay).rounded_rectangle((pad, pad, pad + w - 1, pad + h - 1), radius, outline=outline, width=ow)
        im.alpha_composite(lay)
    return im


def text_layer(im, xy, text, f, fill, anchor="mm", stroke=0, stroke_fill=(0, 0, 0), shadow=0):
    """Draw text onto an RGBA image through its own layer (so strokes/shadows blend instead of punching holes)."""
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    if shadow:
        d.text((xy[0], xy[1] + shadow), text, font=f, fill=(0, 0, 0, 110), anchor=anchor, stroke_width=stroke,
               stroke_fill=(0, 0, 0, 110))
    d.text(xy, text, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_fill)
    im.alpha_composite(lay)
    return im


def text_img(text, weight, size, fill=(255, 255, 255), stroke=6, stroke_fill=(0, 0, 0), max_w=960, max_lines=2,
             min_size=44, gap=1.08, balance=False):
    """Tight RGBA image of centred, wrapped, stroked text. balance: 2 lines break where their widths are most equal."""
    def make():
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        f, lines = wrap(d, text, weight, size, max_w, max_lines, min_size=min_size)
        if balance and len(lines) == 2:
            ws = text.split(); lines = min(((" ".join(ws[:k]), " ".join(ws[k:])) for k in range(1, len(ws))), key=lambda p: max(d.textlength(l, font=f) for l in p))
        lh = int(f.size * gap); w = int(max(d.textlength(l, font=f) for l in lines)) + 2 * stroke + 8
        im = Image.new("RGBA", (w, lh * len(lines) + 2 * stroke + int(f.size * 0.3)), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        for k, l in enumerate(lines):
            dd.text((w / 2, stroke + 2 + k * lh), l, font=f, fill=fill, anchor="ma", stroke_width=stroke, stroke_fill=stroke_fill)
        return im.crop(im.getbbox() or (0, 0, 1, 1))
    return cached(("txt", text, weight, size, fill, stroke, stroke_fill, max_w, max_lines, min_size, gap, balance), make)


def pill(text, size, bg, fg=INK, padx=28, h=None):
    def make():
        f = font("Black", size); d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        w = int(d.textlength(text, font=f)) + 2 * padx; hh = h or int(size * 1.6)
        im = panel(w, hh, bg, radius=hh // 2, grad=False, outline=None, shadow=0.5, sdy=6)
        return text_layer(im, (im.width / 2, im.height / 2), text, f, fg)
    return cached(("pill", text, size, bg, fg, padx, h), make)


def check_icon(d=110, color=GREEN):
    def make():
        ss = 3; im = Image.new("RGBA", (d * ss, d * ss), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
        dr.ellipse((0, 0, d * ss - 1, d * ss - 1), fill=(255, 255, 255))
        dr.ellipse((8 * ss, 8 * ss, (d - 8) * ss, (d - 8) * ss), fill=color)
        dr.line([(0.27 * d * ss, 0.52 * d * ss), (0.44 * d * ss, 0.69 * d * ss), (0.75 * d * ss, 0.34 * d * ss)],
                fill=(255, 255, 255), width=int(0.11 * d * ss), joint="curve")
        return im.resize((d, d), Image.LANCZOS)
    return cached(("check", d, color), make)


def glow(im, color, blur=30, grow=1.0):
    """Blurred, coloured silhouette of `im` (for the reveal glow), padded by 2*blur."""
    def make():
        pad = blur * 2; a = im.getchannel("A")
        base = Image.new("L", (im.width + 2 * pad, im.height + 2 * pad), 0); base.paste(a, (pad, pad))
        base = base.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: min(255, int(v * 1.6 * grow)))
        g = Image.new("RGBA", base.size, color + (0,)); g.putalpha(base); return g
    return cached(("glow", id(im), color, blur, grow), make)


def ring_img(frac, color, track=(255, 255, 255, 50)):
    """Countdown ring: dark disc, faint track, accent arc for the time left (drains clockwise from 12 o'clock)."""
    q = round(frac * 180) / 180
    def make():
        ss, d = 2, RING_D + 40; im = Image.new("RGBA", (d * ss, d * ss), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
        o = 20 * ss; box = (o, o, (d - 20) * ss, (d - 20) * ss)
        dr.ellipse((o - 6 * ss, o - 6 * ss, (d - 20 + 6) * ss, (d - 20 + 6) * ss), fill=(8, 10, 24, 170))
        dr.ellipse(box, outline=track, width=RING_W * ss)
        if q > 0:
            dr.arc(box, -90 + (1 - q) * 360, 270, fill=color, width=RING_W * ss)
        return im.resize((d, d), Image.LANCZOS)
    return cached(("ring", q, color), make)


def short_fact(text):
    """First sentence of a fact (a full stop followed by a capital), so the card stays 1-2 lines."""
    m = re.match(r"(.+?[.!?])\s+[A-Z]", str(text))
    return m.group(1) if m else str(text)


def explain_img(text, accent, w=920):
    """Fact card under the options at the reveal: dark panel, accent outline, 62 px Black text (max 2 lines).
    v2.2: only the first sentence (panel: nobody reads a 3-line paragraph in a Short)."""
    text = short_fact(text)
    def make():
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        f, lines = wrap(d, text, "Black", 62, w - 70, 2, min_size=48)
        lh = int(f.size * 1.15); h = lh * len(lines) + 56
        im = panel(w, h, (14, 16, 34), radius=34, grad=False, outline=accent + (255,), ow=5)
        for k, l in enumerate(lines):
            text_layer(im, (im.width / 2, 20 + 28 + k * lh + lh / 2), l, f, (255, 255, 255))
        return im
    return cached(("explain", text, accent, w), make)


# ---------------- live background (spec 2.4) ----------------
class LiveBg:
    """Bright theme gradient + soft sunburst rays rotating slowly behind the card + 3 drifting light blobs + an edge
    vignette, computed at quarter resolution per frame and upscaled (smooth, cheap: a few ms per frame).
    v2.1: replaces the scrolling 4% diagonal stripes, which the viewer panel read as a muddy template."""
    S = 4

    def __init__(self, top, bottom, accent, rng):
        h, w = H // self.S, W // self.S
        y = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
        self.grad = np.array(top, np.float32) * (1 - y) + np.array(bottom, np.float32) * y  # (h,1,3)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        cx, cy = w / 2, 760 / self.S
        self.theta = np.arctan2(yy - cy, xx - cx)
        r = np.hypot(xx - cx, yy - cy) / (h * 0.9)
        self.ray_w = (np.clip(1.2 - r, 0, 1) * 0.10)[..., None]  # rays fade out towards the edges
        ex = np.abs(xx / w - 0.5) * 2; ey = np.abs(yy / h - 0.5) * 2
        self.vig = (1 - 0.28 * np.clip(np.maximum(ex, ey) ** 2.5, 0, 1))[..., None]
        self.xx, self.yy = xx, yy
        self.blobs = [dict(x0=float(rng.uniform(w * 0.2, w * 0.8)), y0=float(rng.uniform(h * 0.15, h * 0.75)),
                           ax=float(rng.uniform(30, 55)), ay=float(rng.uniform(40, 75)), r=float(rng.uniform(70, 105)),
                           px=float(rng.uniform(8, 12)), py=float(rng.uniform(8, 12)), ph=float(rng.uniform(0, 6.28)),
                           col=np.array(lighten(accent if k == 0 else bottom, 0.35), np.float32), a=0.16 if k else 0.12)
                      for k in range(3)]
        for b in self.blobs:  # gaussian on a 2x canvas, sliced per frame (no per-frame exp)
            gy, gx = np.mgrid[-h:h, -w:w].astype(np.float32)
            b["g"] = (np.exp(-(gx ** 2 + gy ** 2) / b["r"] ** 2) * b["a"])[..., None]

    def frame(self, t):
        h, w = H // self.S, W // self.S
        rays = 0.5 + 0.5 * np.cos(12 * (self.theta + t * 0.09))
        rays = np.clip((rays - 0.55) * 4, 0, 1)[..., None] * self.ray_w
        arr = self.grad * (1 - rays) + 255 * rays
        for b in self.blobs:
            x = b["x0"] + b["ax"] * math.sin(2 * math.pi * t / b["px"] + b["ph"])
            y = b["y0"] + b["ay"] * math.sin(2 * math.pi * t / b["py"] + b["ph"] * 1.7)
            ox, oy = int(np.clip(round(x), 0, w - 1)), int(np.clip(round(y), 0, h - 1))
            m = b["g"][h - oy:2 * h - oy, w - ox:2 * w - ox]
            arr = arr * (1 - m) + b["col"] * m
        arr = arr * self.vig
        return Image.fromarray(arr.clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)


def resolve_theme(theme, fmt="trivia"):
    """Theme name / dict / legacy 6-tuple / int arm -> v2 theme dict. Ints map to the format's fixed theme."""
    if isinstance(theme, dict): return theme
    if isinstance(theme, str) and theme in QTHEMES: return QTHEMES[theme]
    if isinstance(theme, (tuple, list)) and len(theme) >= 4 and isinstance(theme[0], (tuple, list)):
        return dict(top=tuple(theme[0]), bottom=tuple(theme[1]), accent=tuple(theme[3]))
    return QTHEMES[FORMAT_THEME.get(fmt, "midnight")]


def vignette(color=RED, alpha=0.15):
    def make():
        yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
        dx = np.abs(xx / (W / 4) - 0.5) * 2; dy = np.abs(yy / (H / 4) - 0.5) * 2
        e = np.clip(np.maximum(dx, dy) ** 3, 0, 1)
        a = Image.fromarray((e * 255 * alpha * 2.2).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
        im = Image.new("RGBA", (W, H), color + (0,)); im.putalpha(a); return im
    return cached(("vig", color, alpha), make)


CONFETTI_COLS = [(255, 212, 0), (34, 197, 94), (0, 229, 255), (255, 107, 154), (255, 255, 255), (249, 115, 22)]


def _conf_img(col, w, h, rot):
    im = Image.new("RGBA", (w, h), col + (255,)).rotate(rot, expand=True); im.info["behind"] = True; return im


def confetti(lt, cx, cy, seed=0, n=34, dur=1.0):
    """Reveal burst: n small rotated rectangles shot out of (cx, cy), falling with gravity, fading over `dur` s."""
    if lt < 0 or lt > dur: return []
    r = random.Random(seed); out = []
    for k in range(n):
        ang = r.uniform(0, 2 * math.pi); v = r.uniform(500, 1100); col = CONFETTI_COLS[k % len(CONFETTI_COLS)]
        w, h, rot = r.randint(12, 22), r.randint(22, 36), r.randint(0, 5) * 30
        img = cached(("conf", col, w, h, rot), lambda: _conf_img(col, w, h, rot))
        x = cx + math.cos(ang) * v * lt; y = cy + math.sin(ang) * v * lt * 0.8 + 900 * lt * lt
        if y > DEAD_Y - 30: continue  # keep the platform UI zone clean
        out.append(A.Sprite(img, x, y, 1.0, 1 - A.prog(lt, dur * 0.55, dur * 0.45)))
    return out


def answer_stamp(text, accent):
    """Big answer text for the reveal when a format has no fact card (fills the timer zone with the payoff)."""
    return text_img(str(text).upper(), "Black", 104, fill=accent, stroke=8, max_w=900, max_lines=1, min_size=56)


# end_cta arm (quiz Shorts, English only): "on" = a spoken + on-screen pointer to the channel's long-form quizzes after the
# closing line (Shorts description links are not clickable; quiz_long had 12 views vs ~800 per Short). learn.py scores it
# like any arm, so the retention part of the reward guards against the ~2 s it adds to the end.
END_CTAS = ["off", "on"]
CTA_SAY = "Want more? Full-length quizzes are on our channel."
CTA_TEXT = "Full-length quizzes on our channel!"


# ---------------- phase info handed to Scene.frame ----------------
class P:
    """Where we are on the timeline: kind in q / count / reveal, i (1-based), lt = seconds into the phase."""
    def __init__(self, **kw): self.__dict__.update(kw)

    def at(self, **kw):
        d = dict(self.__dict__); d.update(kw); return P(**d)


def word_times(text, start, dur):
    """Karaoke: estimated (start, end) per word from character counts over the spoken clip (no Whisper needed)."""
    words = text.split(); w = [len(x) + 2 for x in words]; tot = sum(w) or 1; out, t = [], start
    for x in w:
        d = dur * x / tot; out.append((t, t + d)); t += d
    return out


class Scene:
    """Default 4-option quiz layout (trivia / genius). Formats subclass and override layers()/body()."""
    fmt = "trivia"
    karaoke = False      # v2.2: off (estimated word times highlighted the wrong words; spec 2.5 marked it a guess)
    min_after = 2.0      # v2.2: seconds of countdown left after the voice stops (2-option formats use less)
    opts_after_audio = True
    has_options = True

    def __init__(self, theme, rng):
        self.th = resolve_theme(theme, self.fmt); self.acc = self.th["accent"]
        self.t = (self.th["top"], self.th["bottom"], (255, 255, 255), self.acc, INK, (255, 255, 255))  # legacy tuple
        self.rng, self.ui = rng, UI["en"]
        self.bg = LiveBg(self.th["top"], self.th["bottom"], self.acc, rng)
        self.n, self.unit = 0, "QUESTIONS"
        self._L = {}

    # ---- cached layers per question ----
    def layers(self, i, n, q):
        k = ("L", i)
        if k not in self._L:
            if len(self._L) > 8: self._L.clear()
            self._L[k] = self.make_layers(i, n, q)
        return self._L[k]

    def make_layers(self, i, n, q):
        L = {"chip": pill(f"Q{i}/{n}" if n > 1 else "GENIUS LEVEL", 44, self.acc)}
        L["card"], L["card_words"] = self.card(q["q"], -1), q["q"].split()
        opts = q.get("options", [])
        L["tiles"] = [self.option_tile(k, o) for k, o in enumerate(opts)]
        L["tiles_ok"] = [self.option_tile(k, o, GREEN) for k, o in enumerate(opts)]
        L["glow"] = [glow(t, GREEN, 26) for t in L["tiles_ok"]]
        why = q.get("why")
        if why: L["explain"] = explain_img(why, self.acc)
        return L

    def card(self, text, hi=-1, w=960, size=84, min_size=68, max_lines=2):
        """White question card hugging the text; word `hi` gets an accent highlighter box (karaoke).
        84 px on 2 lines, down to 68; longer questions get 3 lines (72 -> 56 px) rather than tiny text."""
        def make():
            d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
            f, lines = wrap(d, text, "Black", size, w - 70, max_lines, min_size=min_size)
            if len(lines) > max_lines and max_lines > 1: f, lines = wrap(d, text, "Black", 72, w - 70, 3, min_size=52)
            if max_lines == 1 and len(lines) > 1: lines = [" ".join(lines)]  # one-line card at min size: let it run (rare)
            lh = int(f.size * 1.16); h = lh * len(lines) + 70
            im = panel(w, h, (255, 255, 255), radius=40, grad=False, outline=None, shadow=0.55, sdy=12)
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay); idx = 0
            for k, l in enumerate(lines):
                ws = l.split(); x = im.width / 2 - d.textlength(l, font=f) / 2; y = 20 + 35 + k * lh
                for wd in ws:
                    tw = d.textlength(wd, font=f)
                    if idx == hi:
                        dl.rounded_rectangle((x - 10, y - 4, x + tw + 10, y + f.size * 1.08), 14, fill=self.acc)
                    dl.text((x, y), wd, font=f, fill=INK, anchor="la")
                    x += tw + d.textlength(" ", font=f); idx += 1
            im.alpha_composite(lay); return im
        return cached(("card", text, hi, w, size, min_size, max_lines, self.acc), make)

    def option_tile(self, k, text, color=None, w=880, h=OPT_H):
        col = color or OPT_COLS[k % 4]
        def make():
            im = panel(w, h, col, radius=34)
            cx, cy = 20 + 62, im.height / 2
            badge = Image.new("RGBA", (84, 84), (0, 0, 0, 0)); badge.paste(Image.new("RGBA", (84, 84), (0, 0, 0, 70)), (0, 0), circle_mask(84))
            im.alpha_composite(badge, (int(cx - 42), int(cy - 42)))
            text_layer(im, (cx, cy), "ABCD"[k % 4], font("Black", 50), (255, 255, 255))
            d = ImageDraw.Draw(im)
            f, lines = wrap(d, text, "Black", 70, w - 310, 1, min_size=54)  # text stops before the reveal check mark
            if len(lines) > 1: f, lines = wrap(d, text, "Black", 54 if h >= 140 else 48, w - 310, 2, min_size=34)  # long: 2 lines, not tiny letters
            for j, l in enumerate(lines):
                text_layer(im, (20 + 140, cy + (j - (len(lines) - 1) / 2) * f.size * 1.08), l, f, (255, 255, 255), anchor="lm", shadow=3)
            return im
        return cached(("opt", k, text, col, w, h), make)

    # ---- timing hooks used by build() ----
    def opts_at(self, q, lead, ql):
        """Seconds into the q phase when the answer tiles show. v2.1: 0 = the whole puzzle is on screen from the
        first frame of every question (Q1 frame 0, later ones ride in with the slide). The panel's #1 swipe cause
        was 3-5 s of question-only screen while the options waited for the voice."""
        return 0.0

    def pop_times(self, q, opts_at):
        if opts_at <= 0: return []
        return [opts_at + k * 0.08 for k in range(len(q.get("options", [])))]

    def pop_span(self, q):
        return 0.0

    # ---- frame ----
    def frame(self, p):
        L = self.layers(p.i, p.n, p.q)
        sp = self.strip(p, L) + self.body(p, L) + self.timer_sprites(p) + self.reveal_extra(p, L)
        # v2.2: confetti / sparkles behind everything else, never over the answer text
        return [s for s in sp if s.img.info.get("behind")] + [s for s in sp if not s.img.info.get("behind")]

    def strip(self, p, L):
        """Hook strip: Q1 hook punch-in then shrink into the chip; chip on later questions; closing on the last reveal."""
        out = []; chip = L["chip"]
        if p.n > 1 and p.i == p.n:  # final question: red chip ("pays off" hooks like "Question 4 is the hard one")
            hard = p.q.get("difficulty") == "hard" or "hard" in str(p.hook or "").lower()
            word = self.ui.get("hard" if hard else "last", "LAST")
            chip = cached(("chipfinal", p.i, p.n, word), lambda: pill(f"Q{p.i}/{p.n} {word}", 44, RED, (255, 255, 255)))
        ccx = CHIP_X + chip.width / 2
        if p.kind == "reveal" and p.n >= 4 and p.i == p.n // 2 and not p.last and not getattr(p, "ask", None):  # mid-video comment beat
            k = A.ease_out_back(A.prog(p.lt, 0.35, 0.22))
            if k > 0:
                out.append(A.Sprite(self.strip_text(self.ui.get("mid", "Keeping score? Comment it!")), W / 2,
                                    (HOOK_Y[0] + HOOK_Y[1]) / 2 - 8, A.lerp(1.4, 1.0, k), min(1, k * 1.5)))
            if p.lt < 0.4: out.append(A.Sprite(chip, ccx, CHIP_CY, 1, 1 - A.prog(p.lt, 0.2, 0.2)))
            return out
        if p.kind == "reveal" and p.last and p.closing_text:
            cta_at = getattr(p, "cta_at", None)  # end_cta "on": the closing line pops out, the channel pointer pops in
            cta = cta_at is not None and p.lt >= cta_at
            k = A.ease_out_back(A.prog(p.lt, cta_at if cta else 0.35, 0.22))
            if k > 0:
                img = self.strip_text(CTA_TEXT if cta else p.closing_text)
                out.append(A.Sprite(img, W / 2, (HOOK_Y[0] + HOOK_Y[1]) / 2 - 8, A.lerp(1.4, 1.0, k), min(1, k * 1.5)))
            if p.lt < 0.4: out.append(A.Sprite(chip, ccx, CHIP_CY, 1, 1 - A.prog(p.lt, 0.2, 0.2)))
            return out
        if p.i == 1 and p.kind in ("q", "count") and p.hook:  # v2.2: hook stays up for the whole first question
            img = self.strip_text(p.hook); hcy = (HOOK_Y[0] + HOOK_Y[1]) / 2 - 8
            lt = p.lt if p.kind == "q" else 9.0
            s = A.lerp(min(1.12, 1000 / img.width), 1.0, A.ease_out_back(A.prog(lt, 0, 0.25), 2.0))
            out.append(A.Sprite(img, W / 2, hcy, s, 1.0)); return out
        if p.i == 1 and p.kind == "reveal" and p.hook:
            img = self.strip_text(p.hook); hcy = (HOOK_Y[0] + HOOK_Y[1]) / 2 - 8
            k = A.ease_out_cubic(A.prog(p.lt, 0.5, 0.25))
            if k < 1:
                out.append(A.Sprite(img, A.lerp(W / 2, ccx, k), A.lerp(hcy, CHIP_CY, k),
                                    A.lerp(1.0, chip.height / img.height, k), 1 - k))
            out.append(A.Sprite(chip, ccx, CHIP_CY, A.lerp(0.6, 1, k), k)); return out
        out.append(A.Sprite(chip, ccx, CHIP_CY)); return out

    def strip_text(self, text):
        """Hook / closing line in the accent colour, sized to fit the 150-325 strip (2 lines never touch the card)."""
        def make():
            img = text_img(text.upper(), "Black", 92, fill=self.acc, stroke=7, max_w=940, min_size=56, balance=True)  # 60 px side margins
            s = min(1.0, 170 / img.height); return img if s >= 1 else A.scaled(img, s)
        return cached(("strip", text, self.acc), make)

    def card_sprite(self, p, L, cy=None, punch=True):
        hi = -1
        if self.karaoke and p.kind == "q" and p.words:
            for k, (a, b) in enumerate(p.words):
                if a <= p.lt < b: hi = k; break
        img = self.card(p.q["q"], hi) if hi >= 0 else L["card"]
        cy = cy if cy is not None else (CARD_Y[0] + CARD_Y[1]) / 2
        s = 1.0
        if p.kind == "q" and p.i == 1 and punch:  # small punch only: 1.12 made the 960 px card bleed off both edges
            s = A.lerp(1.04, 1.0, A.ease_out_cubic(A.prog(p.lt, 0, 0.2)))
        elif self.idle(p): s = 1.0 + 0.0075 * (1 - math.cos(2 * math.pi * p.T / 1.6))
        return A.Sprite(img, W / 2, cy, s)

    def idle(self, p):
        """Breathing is on while nothing else animates (countdown, after the reveal pop)."""
        return p.kind == "count" or (p.kind == "reveal" and p.lt > 0.6)

    def tile_y(self, k): return OPTS_Y[0] + OPT_H / 2 + 10 + k * (OPT_H + OPT_GAP)

    def option_sprites(self, p, L, ys=None, cx=OPT_CX):
        out, q = [], p.q; ys = ys or [self.tile_y(k) for k in range(len(L["tiles"]))]
        for k, (t, y) in enumerate(zip(L["tiles"], ys)):
            correct = q["options"][k] == q["answer"]
            if p.kind == "q":
                if p.opts_at <= 0:  # on screen from the first frame of the question (Q1: small punch)
                    s = A.lerp(1.04, 1.0, A.ease_out_cubic(A.prog(p.lt, k * 0.04, 0.2))) if p.i == 1 else 1.0
                    out.append(A.Sprite(t, cx, y, s)); continue
                e = A.ease_out_cubic(A.prog(p.lt, p.opts_at + k * 0.08, 0.18))
                if e > 0: out.append(A.Sprite(t, cx, y + 60 * (1 - e), 1, e))
                continue
            if p.kind == "count" or p.lt < 0.15:
                out.append(A.Sprite(t, cx, y)); continue
            lt = p.lt - 0.15
            if correct:
                s = 1 + 0.10 * A.ease_out_cubic(A.prog(lt, 0, 0.12)) - 0.05 * A.ease_out_cubic(A.prog(lt, 0.12, 0.13))
                g = L["glow"][k]
                out.append(A.Sprite(g, cx, y, s, 0.55 + 0.25 * math.sin(p.T * 5)))
                out.append(A.Sprite(L["tiles_ok"][k], cx, y, s))
                cs = A.lerp(2.0, 1.0, A.ease_out_cubic(A.prog(lt, 0, 0.15)))
                out.append(A.Sprite(check_icon(), cx + t.width / 2 * s - 125, y, cs, min(1, A.prog(lt, 0, 0.06) * 2)))
                out += confetti(lt, cx, y, seed=p.i * 7 + k)
            else:
                a = A.lerp(1, 0.35, A.prog(lt, 0, 0.15))
                dx = 8 * math.sin(2 * math.pi * lt / 0.1) * (1 - A.prog(lt, 0, 0.2)) if lt < 0.2 else 0
                out.append(A.Sprite(t, cx, y, 1, a, dx=dx))
        return out

    def body(self, p, L):
        return [self.card_sprite(p, L)] + self.option_sprites(p, L)

    def timer_sprites(self, p):
        if p.kind not in ("q", "count"): return []
        # v2.2: the ring is up from the first frame of every question and drains over the whole think window
        # (voice + countdown); the panel saw a frozen frame until the old post-voice countdown popped in at ~2 s.
        tot = getattr(p, "think", p.cd); el = p.lt if p.kind == "q" else getattr(p, "qd", 0.0) + p.lt
        last = el >= tot - 1.0; col = RED if last else self.acc
        frac = max(0.0, 1 - el / tot); secs = max(1, math.ceil(tot - el - 1e-6))
        dx = A.shake(el, 6, 12) if last else 0
        pop = A.ease_out_back(A.prog(el, 0, 0.18))
        # visible from the very first frame (frame 0 is the thumbnail / first impression): pop 0.85 -> 1, never invisible
        ring = A.Sprite(ring_img(frac, col), TIMER_CX, TIMER_CY, A.lerp(0.85, 1, pop), min(1, 0.6 + pop), dx=dx)
        since = (tot - el) - (secs - 1)  # 1 -> 0 within the current number
        ns = A.lerp(1.25, 1.0, A.ease_out_cubic(A.prog(1 - since, 0, 0.15)))
        num = text_img(str(secs), "Black", 130, fill=(255, 255, 255) if not last else (255, 235, 235), stroke=6)
        return [ring, A.Sprite(num, TIMER_CX, TIMER_CY + 6, ns * A.lerp(0.85, 1, pop), min(1, 0.6 + pop), dx=dx)]

    def explain_y(self, img, top=None):
        """Fact card under the content, inside the timer zone (1370-1600); canvas has 20 px padding."""
        top = TIMER_Y[0] if top is None else top
        return min(DEAD_Y + 20 - img.height / 2, top - 20 + img.height / 2)

    def reveal_extra(self, p, L):
        if p.kind != "reveal": return []
        if "explain" not in L:  # no fact: the answer itself stamps in big where the timer was
            if p.last and p.closing_text and p.lt > 1.6: return []
            k = A.ease_out_back(A.prog(p.lt, 0.2, 0.25), 2.0)
            if k <= 0: return []
            return [A.Sprite(answer_stamp(p.q["answer"], self.acc), W / 2, TIMER_CY, A.lerp(1.6, 1, k), min(1, k * 2))]
        k = A.ease_out_back(A.prog(p.lt, 0.4, 0.25))
        if k <= 0: return []
        img = L["explain"]
        return [A.Sprite(img, OPT_CX, self.explain_y(img), A.lerp(0.8, 1, k), min(1, k * 2))]

    # ---- legacy static API (thumbnails / QA) ----
    def question(self, i, n, q, reveal=False, banner=None):
        """Static frame: the question with options shown (count start), or its settled reveal."""
        p = P(kind="reveal" if reveal else "count", i=i, n=n, q=q, lt=1.5 if reveal else 0.0, T=0.0, cd=CD, hook=None,
              hook_until=0, words=[], opts_at=0, lead=0, last=False, closing_text=banner if reveal else None,
              think=CD, qd=0.0)
        return A.compose(self.bg.frame(0), self.frame(p))

    def timer(self, base, frac, secs_left):
        im = base.copy(); r = ring_img(frac, self.acc if secs_left > 1 else RED)
        im.paste(r, (int(TIMER_CX - r.width / 2), int(TIMER_CY - r.height / 2)), r)
        n = text_img(str(secs_left), "Black", 130); im.paste(n, (int(TIMER_CX - n.width / 2), int(TIMER_CY - n.height / 2)), n)
        return im

    def intro(self, hook, category):
        im = self.bg.frame(0); t = text_img(hook.upper(), "Black", 120, max_lines=4, max_w=900)
        im.paste(t, (int(W / 2 - t.width / 2), 520), t); return im

    def outro(self, category):
        im = self.bg.frame(0); t = text_img("HOW MANY DID YOU GET?", "Black", 118, max_lines=2, max_w=900)
        im.paste(t, (int(W / 2 - t.width / 2), 560), t); return im


# ---------------- audio (legacy synth, still used by facts / longform / scene) ----------------
def tone(freqs, dur, decay, vol):
    t = np.arange(int(SR * dur)) / SR
    s = sum(np.sin(2 * math.pi * f * t) for f in freqs) / len(freqs)
    return (s * np.exp(-t * decay) * vol).astype(np.float32)


def whoosh(dur=0.3, vol=0.18, rng=np.random.default_rng(0)):
    n = int(SR * dur); noise = rng.standard_normal(n).astype(np.float32)
    k = np.ones(25) / 25; noise = np.convolve(noise, k, "same")
    env = np.sin(np.linspace(0, math.pi, n)) ** 2
    return noise * env * vol * 3


def pad(total, rng):
    """Soft ambient chord bed, slowly changing every 4 s."""
    root = 110 * 2 ** (rng.integers(0, 7) / 12)
    prog = [[0, 4, 7, 11], [-3, 0, 4, 7], [5, 9, 12, 16], [7, 11, 14, 17]]
    out = np.zeros(int(SR * total), np.float32); seg = 4.0
    t = np.arange(int(SR * seg)) / SR
    env = np.minimum(1, np.minimum(t / 1.2, (seg - t) / 1.2))
    for i in range(int(total // seg) + 1):
        chord = prog[i % 4]
        s = sum(np.sin(2 * math.pi * root * 2 ** (c / 12) * t) for c in chord) / len(chord)
        s = (s * env * 0.035).astype(np.float32)
        a = int(i * seg * SR); b = min(len(out), a + len(s))
        out[a:b] += s[: b - a]
    return out


LOUDNORM = "loudnorm=I=-14:TP=-1.5:LRA=11"  # QA: Shorts plays at about -14 LUFS (facts / longform single pass)
VOICE_CHAIN = "highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,equalizer=f=3000:t=q:w=1:g=2"
SR_MIX = 48000
# mix levels (spec 2.9): SFX files are peak-normalised to -1 dBFS, so gain = target peak + 1 dB
SFX_DB = {"tick": -19, "tick_hi": -17, "pop1": -17, "pop2": -17, "pop3": -17, "pop4": -17, "whoosh": -17,
          "correct": -9, "stamp": -12, "impact": -7, "heartbeat": -13, "riser": -20}
# v2.1: bed 2 dB lower, reveal / impact SFX 2 dB higher (panel: flat wall of sound, SFX must stand 6-10 dB out)
VOICE_RMS_DB, MUSIC_RMS_DB = -19.0, -25.0  # music ~6-8 dB under the voice in the countdown, ducked ~10 dB more under speech


def write_wav(path, x, sr=SR):
    x = np.clip(x, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def _ff(args):
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-nostats"] + args, capture_output=True, text=True)
    if r.returncode: raise RuntimeError("ffmpeg failed: " + r.stderr[-800:])
    return r.stderr


def master_audio(voice, sfx_track, music_track, out_wav, tmp):
    """voice (24 kHz) + sfx + music (48 kHz) -> voice chain, music sidechain-ducked under the voice (10 dB,
    20/250 ms), 2-pass loudnorm to -14 LUFS / -1 dBTP, alimiter -1 dBFS. Writes 48 kHz stereo out_wav."""
    vw, sw, mw = tmp / "v.wav", tmp / "s.wav", tmp / "m.wav"
    write_wav(vw, voice, SR); write_wav(sw, sfx_track, SR_MIX); write_wav(mw, music_track, SR_MIX)
    mix = tmp / "mix.wav"
    _ff(["-i", str(vw), "-i", str(mw), "-i", str(sw), "-filter_complex",
         f"[0:a]aresample={SR_MIX},{VOICE_CHAIN},asplit=2[v][key];"
         "[1:a][key]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=250[m];"
         "[v][m][2:a]amix=inputs=3:normalize=0:duration=longest[mix]",
         "-map", "[mix]", "-ar", str(SR_MIX), "-c:a", "pcm_s16le", str(mix)])
    ln = "loudnorm=I=-14:TP=-1:LRA=11"
    st = _ff(["-i", str(mix), "-af", ln + ":print_format=json", "-f", "null", "-"])
    m = json.loads(st[st.rindex("{"): st.rindex("}") + 1])
    ln2 = (f"{ln}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
           f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    _ff(["-i", str(mix), "-af", f"{ln2},aresample={SR_MIX},alimiter=limit=0.89:level=false", "-ar", str(SR_MIX),
         "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)])


def _rms_db(x): return 20 * math.log10(float(np.sqrt(np.mean(x.astype(np.float64) ** 2))) + 1e-9)


# ---------------- assemble ----------------
def est_say(text):
    """Reading time for the no-voice arm (text still drives pacing; ~3.8 words/s silent reading)."""
    return 0.2 + len(str(text).split()) / 3.8


def read_time(text):
    """Seconds a fact card needs on screen (~4 words/s plus a beat), capped so the reveal never drags."""
    return min(3.5, 0.8 + len(short_fact(text).split()) / 4.0) if text else 0.0  # the card shows the first sentence


def build(questions, category, hook, voice, out_path, tts, seed, theme=0, scene_cls=None, cd=CD,
          closing=None, lang="en", title_bar="hook_card", ending=None, *, fmt=None, music="bed",
          hook_style="challenge", reveal_min=1.6, end_cta="off", ask=None):
    """Render one quiz Short. Returns its duration in seconds.
    scene_cls/cd/closing let other quiz formats (quiz_formats.py, flags.py) reuse this timeline.
    A question may carry "say" (spoken question), "say_answer" (spoken reveal) and "why" (fact card at the reveal).
    voice "none" (A/B arm) = no voice: pacing from text length, music + SFX + text only.
    music "bed" | "none"; hook_style "challenge" (hook spoken + shown over Q1) | "question_first" (Q1 is the hook).
    ending (trivia comment_q arm): {"text", "a", "b"} spoken comment question + A / B pills at y 1320-1520.
    theme: legacy int arm / name / dict; the look is fixed per format (FORMAT_THEME). title_bar: ignored (legacy).
    ask: the format's own closing question, on screen in the last reveal instead of "Comment your score!"; the mid-video
    "Keeping score?" strip is then left out. None (es / pt, trivia) = as before.
    A question may also carry "cd": its own think time instead of cd.
    end_cta "on" (English, not with `ending`): CTA_SAY after the closing line + CTA_TEXT in the strip (END_CTAS)."""
    t_start = time.time()
    rng = np.random.default_rng(seed); prng = random.Random(seed); ui = UI[lang]
    fmt = fmt or getattr(scene_cls, "fmt", "trivia")
    if closing is None: closing = ui["closing"]
    if ending: closing = ending["text"]
    sc = (scene_cls or Scene)(QTHEMES[FORMAT_THEME.get(fmt, "midnight")], rng)
    sc.n = n = len(questions); sc.ui = ui
    no_voice = voice in (None, "none")
    # v2.1: the hook text is always on screen for the first ~2 s (panel: no on-screen reason to stay = swipe);
    # the hook arm now only decides whether it is also spoken ("challenge") or not ("question_first").
    show_hook = hook or None; speak_hook = bool(hook) and hook_style != "question_first"
    vclips, sfx, segs, t = [], [], [], 0.0  # vclips: (at, samples 24k); sfx: (at, name)

    def say(text, at):
        if no_voice: return est_say(text)
        a = tts(text, voice)
        r = _rms_db(a) if len(a) else -99
        if r > -60: a = a * 10 ** ((VOICE_RMS_DB - r) / 20)
        vclips.append((at, a)); return len(a) / SR

    def fx(name, at): sfx.append((at, name))

    fx("impact", 0.0)
    hook_until = 0.0
    for i, q in enumerate(questions, 1):
        q_start = t
        if i == 1:
            lead = 0.12
            if show_hook: hook_until = 2.2
            if speak_hook:
                hl = say(hook, 0.12); hook_until = max(2.0, min(2.6, 0.12 + hl + 0.15)); lead = 0.12 + hl + 0.12
        else:
            lead = 0.3 if getattr(sc, "slide_between", True) else 0.15
            fx("whoosh" if getattr(sc, "slide_between", True) else "pop1", t)
        qtext = q.get("say", q["q"]); sc.cur_i = i
        ql = say(qtext, t + lead)
        oa = sc.opts_at(q, lead, ql)
        for pt in sc.pop_times(q, oa): fx(f"pop{1 + int(round((pt - oa) / 0.08)) % 4}", t + pt)
        for at_, name in getattr(sc, "extra_sfx", lambda q, lead, i: [])(q, lead, i): fx(name, t + at_)
        qd = max(oa + sc.pop_span(q) + 0.1, lead + ql + 0.1)
        words = word_times(q["q"], lead, ql) if sc.karaoke and not no_voice and q.get("say", q["q"]) == q["q"] else []
        # v2.2: cd = minimum think time from the first frame of the question (ring drains from there);
        # after the voice there is always at least sc.min_after s of countdown.
        cdur = round(max(sc.min_after, q.get("cd", cd) - qd), 2); think = qd + cdur
        if i == n and n > 1: fx("stamp", t + 0.05)  # sting on the final (hard) question
        segs.append(dict(start=t, dur=qd, kind="q", i=i, opts_at=oa, words=words, lead=lead, think=think, qd=qd)); t += qd
        k = cdur - 2.0
        while k > -1e-6:
            fx("tick", t + k); k -= 1.0
        fx("tick_hi", t + cdur - 1.0); fx("tick_hi", t + cdur - 0.5)
        if cd >= 4.5:  # genius: heartbeat under the ticks
            for b in np.arange(0, cdur - 0.3, 1.0): fx("heartbeat", t + b)
        segs.append(dict(start=t, dur=cdur, kind="count", i=i, think=think, qd=qd)); t += cdur
        last = i == n
        fx("correct", t + 0.15)
        line = q.get("say_answer") or answer_line(ui, q["answer"], prng)
        pills_at = cta_at = None
        if last and ending:
            ad = say(line, t + 0.4)
            pills_at = t + max(1.6, 0.4 + ad + 0.15)
            al = ad + 0.15 + say(f"{ending['text']} A, {ending['a']}. Or B, {ending['b']}?", pills_at)
        else:
            al = say(line + (f" {closing}" if last and closing else ""), t + 0.4)
            if last and end_cta == "on" and lang == "en":
                try:  # fail soft: a TTS error here just leaves today's ending
                    cta_at = max(1.6, 0.4 + al + 0.2, 0.65 + read_time(q.get("why")))
                    al = cta_at - 0.4 + say(CTA_SAY, t + cta_at)
                except Exception as e:
                    print("end_cta skipped:", str(e)[:120]); cta_at = None
        rd = max(reveal_min, 0.4 + al + (0.15 if last and ask else 0.35), 0.65 + read_time(q.get("why"))) + (LOOP_FADE if last else 0.0)
        segs.append(dict(start=t, dur=rd, kind="reveal", i=i, pills_at=pills_at, cta_at=cta_at)); t += rd
    total = t
    print("timeline: " + " | ".join(f"Q{segs[k]['i']} {segs[k]['dur']:.1f}+{segs[k + 1]['dur']:.1f}+{segs[k + 2]['dur']:.1f}"
                                     for k in range(0, len(segs), 3)) + f" = {total:.1f} s")
    pills_at = segs[-1].get("pills_at")
    if pills_at is not None: pills_at = min(pills_at, total - 2.0)

    # ---- audio ----
    tmp = Path(tempfile.mkdtemp(prefix="quiz"))
    voice_tr = np.zeros(int(SR * (total + 1)), np.float32)
    for at, a in vclips:
        s = int(at * SR); e = min(len(voice_tr), s + len(a)); voice_tr[s:e] += a[: e - s]
    import sfx as SFX
    sfx_tr = np.zeros(int(SR_MIX * (total + 1)), np.float32)
    for at, name in sfx:
        a = SFX.load(name) * 10 ** (SFX_DB.get(name, -18) / 20)
        s = int(at * SR_MIX); e = min(len(sfx_tr), s + len(a)); sfx_tr[s:e] += a[: e - s]
    if music == "none":
        mus = np.zeros_like(sfx_tr)
    else:
        mus = SFX.music(FORMAT_MUSIC.get(fmt, "focus"), total + 1, seed)
        mus = mus * 10 ** ((MUSIC_RMS_DB - _rms_db(mus)) / 20)
        fo = int(0.25 * SR_MIX); end = int(total * SR_MIX); mus[end - fo:end] *= np.linspace(1, 0.4, fo)
    wav = tmp / "final.wav"
    master_audio(voice_tr[: int(total * SR)], sfx_tr[: int(total * SR_MIX)], mus[: int(total * SR_MIX)], wav, tmp)

    # ---- pills (comment_q ending) ----
    pills = None
    if pills_at is not None:
        import facts
        pills = []
        for j, (tag, txt, col) in enumerate((("A", ending["a"], (40, 120, 255)), ("B", ending["b"], (255, 60, 60)))):
            pp = tmp / f"pill{tag}.png"; facts.choice_png(txt, tag, pp, col)
            pills.append(Image.open(pp).convert("RGBA").resize((422, 176), Image.LANCZOS))

    # ---- video ----
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "veryfast", "-tune", "animation",
           "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
           "-movflags", "+faststart", str(out_path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    frame0, si, trans_cache = None, 0, {}
    nframes = int(round(total * FPS))

    def ctx(sg, lt, T):
        q = questions[sg["i"] - 1]
        return P(kind=sg["kind"], i=sg["i"], n=n, q=q, lt=lt, T=T, dur=sg["dur"], cd=cd, hook=show_hook,
                 hook_until=hook_until, words=sg.get("words", []), opts_at=sg.get("opts_at", 0), lead=sg.get("lead", 0),
                 think=sg.get("think", cd), qd=sg.get("qd", 0.0),
                 last=sg["i"] == n, closing_text=ending["text"] if ending else ask or (ui["comment"] if n > 1 else closing), ask=ask,
                 cta_at=sg.get("cta_at"))
    seg_q = {(s["kind"], s["i"]): s for s in segs}
    try:
        for fi in range(nframes):
            T = fi / FPS
            while si + 1 < len(segs) and T >= segs[si + 1]["start"]: si += 1
            sg = segs[si]; lt = T - sg["start"]
            pc = ctx(sg, lt, T)
            sprites = sc.frame(pc)
            if sg["kind"] == "reveal" and 0.15 <= lt < 0.45:  # reveal impact: short decaying screen shake
                k = 1 - A.prog(lt, 0.15, 0.3)
                sprites = [s.moved(10 * k * math.sin(lt * 90), 6 * k * math.cos(lt * 70)) for s in sprites]
            if sg["kind"] == "q" and sg["i"] > 1 and lt < TRANS and getattr(sc, "slide_between", True):  # slide out previous layout, slide in the new one
                pk = sg["i"] - 1
                if pk not in trans_cache:
                    trans_cache.clear(); pr = seg_q[("reveal", pk)]
                    trans_cache[pk] = sc.frame(ctx(pr, pr["dur"], pr["start"] + pr["dur"]))
                out_dx = -W * A.ease_in_cubic(A.prog(lt, 0, 0.18)) * 1.05
                in_dx = W * (1 - A.ease_out_cubic(A.prog(lt, 0.08, 0.22)))
                sprites = [s.moved(out_dx) for s in trans_cache[pk]] + [s.moved(in_dx) for s in sprites]
            img = A.compose(sc.bg.frame(T), sprites)
            if pills is not None and sg["kind"] == "reveal" and sg["i"] == n and T >= pills_at:
                k = A.ease_out_back(A.prog(T, pills_at, 0.25))
                for j, pi in enumerate(pills):
                    s = A.lerp(0.7, 1, k); im = A.scaled(pi, s)
                    img.paste(im, (int(OPT_CX - 230 + j * 460 - im.width / 2), int(1420 - im.height / 2)), im)
            # v2.1: no red full-screen pulse in the last second (read as a glitch) and no white flash on frame 0
            # (washed-out grey first frame / thumbnail); the ring turning red + shaking carries the urgency.
            if sg["kind"] == "reveal" and lt < 0.15:
                img = A.flash(img, 0.3 * (1 - A.prog(lt, 0, 0.15)))
            if fi == 0: frame0 = img
            if T > total - LOOP_FADE and frame0 is not None:  # loop: cross-fade into frame 0
                img = Image.blend(img, frame0, A.prog(T, total - LOOP_FADE, LOOP_FADE))
            p.stdin.write(img.tobytes())
        p.stdin.close(); p.wait()
    finally:
        for f in tmp.glob("*"): f.unlink()
        tmp.rmdir()
    if p.returncode: raise RuntimeError("ffmpeg failed")
    build.last_render_s = round(time.time() - t_start, 1)
    print(f"render: {total:.1f} s video in {build.last_render_s} s ({build.last_render_s / total:.2f}x realtime)")
    return total


build.last_render_s = None
