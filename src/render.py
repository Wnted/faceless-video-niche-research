"""Render a vertical 1080x1920 trivia quiz video (frames via Pillow -> ffmpeg)."""
import math, subprocess, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
W, H, FPS, SR = 1080, 1920, 30, 24000
CD = 2.1  # countdown seconds (was 2.4; shorter keeps 5-question Shorts near 40 s)
_font_cache = {}
FONT_OVERRIDE = None  # e.g. "NotoSansDevanagari-Black.ttf" for Hindi (needs Pillow with raqm for correct shaping)

TITLE_BARS = ["hook_card", "none", "persistent"]  # quiz A/B arm, see build()
THEMES = [  # bg top, bg bottom, card, accent, text, option bg
    ((24, 16, 64), (88, 28, 135), (255, 255, 255), (250, 204, 21), (20, 20, 35), (255, 255, 255)),
    ((8, 47, 73), (14, 116, 144), (255, 255, 255), (251, 146, 60), (15, 23, 42), (240, 249, 255)),
    ((17, 24, 39), (55, 65, 81), (250, 250, 250), (52, 211, 153), (17, 24, 39), (255, 255, 255)),
    ((76, 5, 25), (190, 18, 60), (255, 255, 255), (253, 224, 71), (30, 10, 20), (255, 241, 242)),
    ((6, 78, 59), (16, 185, 129), (255, 255, 255), (253, 186, 116), (6, 40, 30), (236, 253, 245)),
    ((30, 27, 75), (67, 56, 202), (255, 255, 255), (244, 114, 182), (20, 18, 50), (238, 242, 255)),
]
GREEN, RED_DIM = (34, 197, 94), (120, 120, 130)
DIFF_COL = {"easy": (34, 197, 94), "medium": (245, 158, 11), "hard": (239, 68, 68)}
# on-screen / spoken text per language (quiz_es passes lang="es"); difficulty keys stay English internally
UI = {"en": {"question": "QUESTION", "easy": "EASY", "medium": "MEDIUM", "hard": "HARD",
             "closing": "How many did you get?", "answer": "It's {a}."},
      "es": {"question": "PREGUNTA", "easy": "FÁCIL", "medium": "MEDIA", "hard": "DIFÍCIL",
             "closing": "¿Cuántas acertaste?", "answer": "Es {a}."},
      "pt": {"question": "PERGUNTA", "easy": "FÁCIL", "medium": "MÉDIA", "hard": "DIFÍCIL",
             "closing": "Quantas você acertou?", "answer": "É {a}."}}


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


def gradient(top, bottom, rng):
    y = np.linspace(0, 1, H)[:, None, None]
    arr = (np.array(top) * (1 - y) + np.array(bottom) * y).repeat(W, 1).astype(np.float32)
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    glow = Image.new("L", (W, H), 0); g = ImageDraw.Draw(glow)
    for _ in range(5):  # soft bokeh blobs
        x, yy, r = rng.integers(0, W), rng.integers(0, H), rng.integers(150, 380)
        g.ellipse((x - r, yy - r, x + r, yy + r), fill=int(rng.integers(25, 60)))
    glow = glow.filter(ImageFilter.GaussianBlur(90))
    return Image.composite(Image.new("RGB", (W, H), (255, 255, 255)), img, glow)


class Scene:
    def __init__(self, theme, rng):
        self.t, self.rng, self.ui = theme, rng, UI["en"]
        self.bg = gradient(theme[0], theme[1], rng)

    def intro(self, hook, category):
        im = self.bg.copy(); d = ImageDraw.Draw(im)
        f, lines = wrap(d, hook.upper(), "Black", 120, 900, 4)
        y = center_text(d, lines, f, W // 2, 520, (255, 255, 255), stroke=6, stroke_fill=(0, 0, 0))
        tag = f"{category.upper()} QUIZ"; ft = font("Black", 64)
        tw = d.textlength(tag, font=ft)
        d.rounded_rectangle((W / 2 - tw / 2 - 40, y + 60, W / 2 + tw / 2 + 40, y + 170), 55, fill=self.t[3])
        d.text((W / 2, y + 115), tag, font=ft, fill=self.t[4], anchor="mm")
        d.text((W / 2, y + 260), f"{self.n} {self.unit}  •  EASY → HARD", font=font("Bold", 44), fill=(255, 255, 255), anchor="mm")
        return im

    def outro(self, category):
        im = self.bg.copy(); d = ImageDraw.Draw(im)
        center_text(d, ["HOW MANY", "DID YOU GET?"], font("Black", 118), W // 2, 560, (255, 255, 255), stroke=6, stroke_fill=(0, 0, 0))
        d.rounded_rectangle((140, 900, 940, 1040), 70, fill=self.t[3])
        d.text((W / 2, 970), "Comment your score!", font=font("Black", 62), fill=self.t[4], anchor="mm")
        d.text((W / 2, 1150), f"Follow for a new {category} quiz", font=font("Bold", 50), fill=(255, 255, 255), anchor="mm")
        d.text((W / 2, 1220), "every day", font=font("Bold", 50), fill=(255, 255, 255), anchor="mm")
        return im

    def banner(self, im, text):
        """Hook / closing line in the strip above the question header (same spot at start and end, so the loop is seamless)."""
        d = ImageDraw.Draw(im)
        f, lines = wrap(d, text.upper(), "Black", 76, 960, 2, min_size=50)
        y = 250 - len(lines) * f.size * 1.12
        center_text(d, lines, f, W // 2, y, (255, 255, 255), gap=1.12, stroke=5, stroke_fill=(0, 0, 0))
        return im

    def question(self, i, n, q, reveal=False, banner=None):
        th = self.t
        im = self.bg.copy(); d = ImageDraw.Draw(im)
        if banner: self.banner(im, banner)
        # header: progress + difficulty
        d.rounded_rectangle((80, 290, 520, 380), 45, fill=(255, 255, 255))
        d.text((300, 335), f"{self.ui['question']} {i}/{n}", font=font("Black", 48), fill=th[4], anchor="mm")
        dc = DIFF_COL[q["difficulty"]]
        d.rounded_rectangle((560, 290, 860, 380), 45, fill=dc)
        d.text((710, 335), self.ui[q["difficulty"]], font=font("Black", 46), fill=(255, 255, 255), anchor="mm")
        # progress dots
        for k in range(n):
            x = 100 + k * 74
            d.ellipse((x, 410, x + 34, 444), fill=th[3] if k < i else (255, 255, 255, 90) if False else (255, 255, 255) if k == i - 1 else (90, 90, 110))
        # question card
        f, lines = wrap(d, q["q"], "Black", 60, 760, 3)  # QA: keep clear of the Shorts UI (x > 918, y > 1440)
        ch = int(len(lines) * f.size * 1.2 + 80)
        d.rounded_rectangle((60, 470, 900, 470 + ch), 44, fill=th[2])
        center_text(d, lines, f, 480, 510, th[4], gap=1.2)
        # options
        y = 470 + ch + 24
        for k, opt in enumerate(q["options"]):
            correct = opt == q["answer"]
            fill, txt, badge = th[5], th[4], th[3]
            if reveal:
                fill, txt, badge = (GREEN, (255, 255, 255), (255, 255, 255)) if correct else ((70, 70, 85), (170, 170, 180), RED_DIM)
            d.rounded_rectangle((70, y, 890, y + 120), 38, fill=fill)
            d.ellipse((92, y + 19, 174, y + 101), fill=badge)
            d.text((133, y + 60), "ABCD"[k], font=font("Black", 50), fill=th[4] if not (reveal and correct) else GREEN, anchor="mm")
            fo, ol = wrap(d, opt, "Bold", 50, 590, 1, min_size=30)
            d.text((200, y + 60), ol[0], font=fo, fill=txt, anchor="lm")
            if reveal and correct:
                d.line([(820, y + 63), (840, y + 83), (867, y + 40)], fill=(255, 255, 255), width=10, joint="curve")
            y += 136
        self.timer_y = min(y - 16 + 28, 1420 - 57)
        return im

    def timer(self, base, frac, secs_left):
        im = base.copy(); d = ImageDraw.Draw(im); y = self.timer_y
        d.rounded_rectangle((80, y, 760, y + 34), 17, fill=(60, 60, 80))
        if frac > 0:
            col = self.t[3] if frac > 0.34 else (239, 68, 68)
            d.rounded_rectangle((80, y, 80 + max(34, int(680 * frac)), y + 34), 17, fill=col)
        d.ellipse((790, y - 23, 870, y + 57), fill=(255, 255, 255))
        d.text((830, y + 17), str(secs_left), font=font("Black", 56), fill=self.t[4], anchor="mm")
        return im


# ---------------- audio ----------------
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


LOUDNORM = "loudnorm=I=-14:TP=-1.5:LRA=11"  # QA: Shorts plays at about -14 LUFS


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


# ---------------- assemble ----------------
def build(questions, category, hook, voice, out_path, tts, seed, theme=0, scene_cls=None, cd=CD,
          closing=None, lang="en", title_bar="hook_card", ending=None):
    """scene_cls/cd/closing let other quiz formats (quiz_formats.py) reuse this loop-friendly timeline.
    A question may carry "say" (spoken question) and "say_answer" (spoken reveal). lang picks the UI strings.
    ending (A/B arm "comment_q", trivia): {"text", "a", "b"} = spoken comment question instead of the closing line,
    two A / B pills at 0.76 H (below the options) on the last reveal (from the question until the end, at least 2 s). None = loop (today).
    title_bar (A/B arm, trivia): "hook_card" = hook banner on Q1 (today), "none" = no banner on Q1, "persistent" = hook banner on every frame."""
    rng = np.random.default_rng(seed); ui = UI[lang]
    if closing is None: closing = ui["closing"]
    if ending: closing = ending["text"]
    pills_at = None
    sc = (scene_cls or Scene)(THEMES[theme % len(THEMES)], rng); sc.n = len(questions); sc.unit = "QUESTIONS"; sc.ui = ui
    ticks = max(3, round(cd))
    n = len(questions)
    segs, clips, t = [], [], 0.0  # segs: (start, dur, kind, data)

    def say(text, at):
        a = tts(text, voice); clips.append((at, a)); return len(a) / SR

    # no intro card: Q1 is on screen from frame 0 with the hook overlaid, and the last reveal ends
    # on the same layout (closing line in the hook's spot) so the Short loops straight back into Q1.
    hd = say(hook, 0.05) + 0.15
    t = 0.0
    for i, q in enumerate(questions, 1):
        if i > 1: clips.append((t, whoosh()))
        lead = hd if i == 1 else 0.25
        ql = say(q.get("say", q["q"]), t + lead)
        qd = ql + lead + 0.25
        segs.append((t, qd, "q", i)); t += qd
        for s in range(ticks):
            clips.append((t + s * cd / ticks, tone([1500], 0.06, 60, 0.35)))
        segs.append((t, cd, "count", i)); t += cd
        clips.append((t, tone([880, 1320, 1760], 0.7, 6, 0.3)))
        last = i == n
        if last and ending:  # answer, then the comment question as its own clip so the pills start with it
            ad = say(q.get("say_answer", ui["answer"].format(a=q["answer"])), t + 0.2)
            qtext = f"{ending['text']} A, {ending['a']}. Or B, {ending['b']}?"
            pills_at = t + 0.2 + ad + 0.15; al = ad + 0.15 + say(qtext, pills_at)
        else:
            al = say(q.get("say_answer", ui["answer"].format(a=q["answer"])) + (f" {closing}" if last and closing else ""), t + 0.2)
        rd = max(1.1, al + 0.3)
        segs.append((t, rd, "reveal", i)); t += rd
    total = t
    if pills_at is not None: pills_at = min(pills_at, total - 2.0)
    pills = None
    if pills_at is not None:  # one RGBA layer with both pills, pasted on the last reveal frames
        import facts, tempfile
        pills = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for j, (tag, txt, col) in enumerate((("A", ending["a"], (40, 120, 255)), ("B", ending["b"], (255, 60, 60)))):
            pp = Path(tempfile.gettempdir()) / f"quizpill{tag}{seed}.png"; facts.choice_png(txt, tag, pp, col)
            pi = Image.open(pp).convert("RGBA"); pills.alpha_composite(pi, (W // 2 - 490 + j * 500, int(0.76 * H) - 100))  # below the 4 options

    audio = pad(total + 1, rng)
    for at, a in clips:
        s = int(at * SR); e = min(len(audio), s + len(a)); audio[s:e] += a[: e - s]
    wav = Path(out_path).with_suffix(".wav"); write_wav(wav, audio[: int(total * SR)] * 0.9)  # loudness fixed in ffmpeg (-14 LUFS)

    cache = {}
    def base(kind, i):
        k = (kind, i)
        if k not in cache:
            if len(cache) > 6: cache.clear()
            q = questions[i - 1] if i else None
            ban = (closing if (kind == "reveal" and i == n) else hook if (kind == "q" and i == 1) or title_bar == "persistent" else None)
            if title_bar == "none" and kind == "q" and i == 1: ban = None  # A/B: no hook banner (hook still spoken)
            cache[k] = sc.question(i, n, q, kind == "reveal", ban)
        return cache[k]

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-pix_fmt", "yuv420p", "-af", LOUDNORM, "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out_path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    prev, si = None, 0
    for fi in range(int(total * FPS)):
        ft = fi / FPS
        while si + 1 < len(segs) and ft >= segs[si + 1][0]: si += 1
        st, du, kind, i = segs[si]
        if kind == "count":
            b = base("count", i); el = ft - st
            img = sc.timer(b, max(0, 1 - el / cd), ticks - min(ticks - 1, int(el / cd * ticks)))
        else:
            img = base(kind, i)
        if kind == "q" and i > 1 and ft - st < 0.25 and prev is not None:  # slide-in
            e = (ft - st) / 0.25; e = 1 - (1 - e) ** 3
            fr = prev.copy(); fr.paste(img.crop((0, 0, int(W * e) or 1, H)), (W - (int(W * e) or 1), 0))
            img_out = fr
        else:
            img_out = img
            if kind != "count": prev = img
        if pills is not None and kind == "reveal" and i == n and ft >= pills_at:
            if "pills" not in cache: cache["pills"] = Image.alpha_composite(img.convert("RGBA"), pills).convert("RGB")
            img_out = cache["pills"]
        p.stdin.write(img_out.tobytes())
    p.stdin.close(); p.wait(); wav.unlink()
    if p.returncode: raise RuntimeError("ffmpeg failed")
    return total
