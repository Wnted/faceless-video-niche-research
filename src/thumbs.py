"""Long-form YouTube thumbnails: 1280x720 JPG under 2 MB, 3-5 bold words with a thick outline.

Styles, picked as the learn.py arm "thumb_style" so real CTR/views decide:
  frame : full-bleed video frame (darkened, punchy), big yellow text at the bottom, count badge top-left
  split : vivid colour panel with the text on the left, video frame (or optional cutout) framed on the right
  words_portrait : blurred dark frame, 2-4 huge white words on the left 55 % with ONE word red or yellow,
                   clear frame (or cutout) on the right 45 %. Words = the writer's thumb_text (payoff), else the first 4 title words.
make(path, text, style, frame=None, n=None, seed=0, cutout=None) never raises on a missing frame (falls back to a gradient).
CLI: python src/thumbs.py out.jpg "HOW SMART ARE YOU" --style split [--frame f.jpg] [--n 50]
"""
import subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
import render as R

STYLES = ["frame", "split", "words_portrait"]
W, H = 1280, 720
MAX_BYTES = 1_900_000
PALETTES = [((255, 60, 60), (120, 0, 40)), ((255, 170, 0), (140, 40, 0)), ((40, 120, 255), (10, 20, 100)), ((160, 60, 255), (50, 10, 100))]


WEAK = {"A", "AN", "AND", "ARE", "BUT", "CAN", "FOR", "HOW", "IN", "IS", "OF", "ON", "OR", "THAT", "THE", "TO", "WILL",
        "WITH", "YOU", "YOUR"}


def short_text(text, max_words=5, whole=0):
    """Upper-case, at most max_words words. A text of up to `whole` words is kept whole (the style's wrap shrinks the
    font), so a 6-7 word hook is never cut mid-phrase ("CAN YOU BEAT THE AVERAGE" lost "SCORE?"). A cut text drops
    dangling small words at the end ("FACTS THAT SOUND FAKE BUT" -> "FACTS THAT SOUND FAKE")."""
    words = text.upper().split()
    if len(words) <= max(max_words, whole):
        return " ".join(words)
    words = words[:max_words]
    while len(words) > 2 and words[-1].strip(",.:;!?-") in WEAK:
        words.pop()
    return " ".join(words)


def video_frame(video, path, at=8.0):
    """grab one frame with ffmpeg; returns the path or None."""
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(at), "-i", str(video), "-frames:v", "1", str(path)], check=True)
        return path if Path(path).exists() else None
    except Exception as e:
        print("thumb frame skipped:", str(e)[:150]); return None


def _bg(frame, rng):
    if frame:
        try:
            im = Image.open(frame).convert("RGB")
            s = max(W / im.width, H / im.height)
            im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1))
            l, t = (im.width - W) // 2, (im.height - H) // 2
            return im.crop((l, t, l + W, t + H))
        except Exception as e:
            print("thumb frame unreadable:", str(e)[:150])
    top, bot = PALETTES[int(rng.integers(len(PALETTES)))]
    return R.gradient(top, bot, rng).resize((W, H)).convert("RGB")


def _punch(im):
    im = ImageEnhance.Color(im).enhance(1.35)
    return ImageEnhance.Contrast(im).enhance(1.15)


def _lines(d, text, size, max_w, max_lines):
    f, lines = R.wrap(d, text, "Black", size, max_w, max_lines, min_size=70)
    return f, lines


def _left_text(d, lines, f, x, y, fill, stroke, gap=1.08):
    for i, ln in enumerate(lines):
        d.text((x, y + i * f.size * gap), ln, font=f, fill=fill, anchor="la", stroke_width=stroke, stroke_fill=(0, 0, 0))
    return y + len(lines) * f.size * gap


def _cut(cutout, box_h):
    try:
        c = Image.open(cutout).convert("RGBA"); s = box_h / c.height
        return c.resize((int(c.width * s), box_h))
    except Exception as e:
        print("thumb cutout skipped:", str(e)[:150]); return None


def style_frame(text, frame, n, rng, cutout):
    im = _punch(_bg(frame, rng))
    shade = Image.linear_gradient("L").resize((W, H))  # black to white top to bottom
    dark = Image.new("RGB", (W, H), (0, 0, 0))
    im = Image.composite(dark, im, shade.point(lambda v: int(max(0, v - 70) * 0.85)))  # darker towards the bottom
    d = ImageDraw.Draw(im)
    f, lines = _lines(d, text, 190, W - 120, 2)
    y = H - 60 - len(lines) * f.size * 1.08
    _left_text(d, lines, f, 60, y, (255, 235, 0), 14)
    if n:
        nb = str(n).split()[0]
        d.rounded_rectangle((40, 40, 40 + 150 + 40 * len(nb), 190), 30, fill=(220, 20, 20), outline=(255, 255, 255), width=8)
        d.text((40 + (150 + 40 * len(nb)) // 2, 115), nb, font=R.font("Black", 120), fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
    if cutout and (c := _cut(cutout, 560)):
        im.paste(c, (W - c.width - 20, H - c.height), c)
    return im


def style_split(text, frame, n, rng, cutout):
    top, bot = PALETTES[int(rng.integers(len(PALETTES)))]
    im = R.gradient(top, bot, rng).resize((W, H)).convert("RGB")
    d = ImageDraw.Draw(im)
    bx, by, bw, bh = 700, 90, 540, 540  # framed picture on the right
    pic = _punch(_bg(frame, rng)).resize((int(H * 1.0 * W / H * 0.9), int(H * 0.9)))
    pic = pic.crop(((pic.width - bw) // 2, (pic.height - bh) // 2, (pic.width + bw) // 2, (pic.height + bh) // 2))
    d.rounded_rectangle((bx - 12, by - 12, bx + bw + 12, by + bh + 12), 36, fill=(255, 255, 255))
    mask = Image.new("L", (bw, bh), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw, bh), 28, fill=255)
    im.paste(pic, (bx, by), mask)
    if cutout and (c := _cut(cutout, 620)):
        im.paste(c, (bx + bw - c.width + 30, H - c.height), c)
    for size in range(170, 90, -10):  # four lines at 170 px ran off the top and bottom edge
        f, lines = _lines(d, text, size, 640, 4)
        if len(lines) * f.size * 1.08 <= H - (160 if n else 100): break
    h = len(lines) * f.size * 1.08
    y = _left_text(d, lines, f, 40, (H - h) / 2 - (60 if n else 0), (255, 255, 255), 12)
    if n:
        d.text((40, y + 6), f"{n} QUESTIONS" if str(n).isdigit() else str(n), font=R.font("Black", 78), fill=(255, 235, 0), anchor="la", stroke_width=8, stroke_fill=(0, 0, 0))
    return im


def style_words_portrait(text, frame, n, rng, cutout):
    base = _bg(frame, rng)
    im = Image.blend(base.filter(ImageFilter.GaussianBlur(18)), Image.new("RGB", (W, H), (0, 0, 0)), 0.6)
    rx = int(W * 0.55)
    if frame:  # the clear frame on the right 45 %, soft left edge
        pic = _punch(base); pw = W - rx
        pic = pic.crop(((W - pw) // 2, 0, (W + pw) // 2, H))
        a = np.full((H, pw), 255, np.uint8); a[:, :120] = np.linspace(0, 255, 120, dtype=np.uint8)
        full = Image.fromarray(a, "L")
        im.paste(pic, (rx, 0), full)
    if cutout and (c := _cut(cutout, 660)):
        im.paste(c, (W - c.width - 10, H - c.height), c)
    d = ImageDraw.Draw(im)
    words = text.upper().split()[:5] or ["?"]; maxw = rx - 70
    def fit(size):
        f = R.font("Black", size); lines, cur = [], []
        for w in words:
            if cur and d.textlength(" ".join(cur + [w]), font=f) > maxw: lines.append(cur); cur = []
            cur.append(w)
        lines.append(cur)
        return f, lines, all(d.textlength(" ".join(l), font=f) <= maxw for l in lines)
    # 2 lines at 210-140 px; long words: 3 lines before the text gets small
    for size, most in [(z, 2) for z in range(210, 130, -10)] + [(z, 3) for z in range(210, 80, -10)]:
        f, lines, ok = fit(size)
        if ok and len(lines) <= most: break
    accent = [(255, 40, 40), (255, 220, 0)][int(rng.integers(2))]
    hi = max(range(len(words)), key=lambda i: (len(words[i]) > 3, i))  # the payoff: last word longer than 3 letters
    gap = 1.02; y = (H - len(lines) * f.size * gap) / 2; k = 0
    for ln in lines:
        x = 50
        for w in ln:
            d.text((x, y), w, font=f, fill=accent if k == hi else (255, 255, 255), anchor="la", stroke_width=12, stroke_fill=(0, 0, 0))
            x += d.textlength(w + " ", font=f); k += 1
        y += f.size * gap
    return im


FN = {"frame": style_frame, "split": style_split, "words_portrait": style_words_portrait}


def make(path, text, style="frame", frame=None, n=None, seed=0, cutout=None, thumb_text=None):
    """Render the thumbnail to `path` (JPG, <2 MB). Returns the path. thumb_text (writer field) feeds words_portrait."""
    rng = np.random.default_rng(seed)
    words = ((short_text(thumb_text, 5) if thumb_text else short_text(text, 4)) if style == "words_portrait"
             else short_text(text, 5, whole=9 if style == "split" else 7))  # split has 4 lines, frame 2
    im = FN.get(style, style_frame)(words, frame, n, rng, cutout).convert("RGB")
    for q in (92, 85, 78, 70, 60):
        im.save(path, "JPEG", quality=q, optimize=True)
        if Path(path).stat().st_size < MAX_BYTES: break
    return path


def safe_make(path, text, style, video=None, n=None, seed=0, tmp=None, thumb_text=None, frame=None):
    """Used by the long-form builders: never raises, returns True if a thumbnail exists afterwards.
    frame = a clean still (no captions) to use instead of grabbing one from `video`. A failing style falls back to "frame"."""
    try: frame = frame if frame and Path(frame).exists() else video_frame(video, Path(tmp or Path(path).parent) / "thumb-frame.jpg") if video else None
    except Exception as e: print("thumb frame failed:", str(e)[:200])
    for st in dict.fromkeys((style, "frame")):
        try:
            make(path, text, st, frame, n, seed, thumb_text=thumb_text)
            return True
        except Exception as e:
            print(f"thumbnail {st} failed:", str(e)[:200])
    return False


def pick_style(rng, channel):
    """bandit arm 'thumb_style' (learn.choose) on the channel's long-form weights; falls back to random."""
    try:
        import learn
        channel = channel if channel.endswith("_long") else channel + "_long"
        return learn.choose({"thumb_style": STYLES}, rng, channel)["thumb_style"]
    except Exception as e:
        print("thumb_style fallback:", str(e)[:150]); return rng.choice(STYLES)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("text")
    ap.add_argument("--style", default="frame", choices=STYLES); ap.add_argument("--frame"); ap.add_argument("--n"); ap.add_argument("--cutout")
    ap.add_argument("--thumb-text")
    a = ap.parse_args(); make(a.out, a.text, a.style, a.frame, a.n, 1, a.cutout, a.thumb_text); print("wrote", a.out)
