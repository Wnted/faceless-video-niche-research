"""Long-form YouTube thumbnails: 1280x720 JPG under 2 MB.

Default styles since 2026-12-23 (no random "thumb_style" arm any more, too few impressions to learn from):
  subject   : sleep + explained. One large object on a dark clean background, 0-3 huge words with the consequence (never the
              title), the last long word in the one accent colour, no count badge.
  quiz_grid : standard quiz. 2x2 large pictures, one of them a dark shape under a big "?", at most 3 words.
Older styles, used when there is no subject and for worksheets and compilations:
  frame, split, words_portrait (2-4 huge words on the left, the clear frame on the right).

SUBJECTS. thumb_subject in a sleep header or an explained JSON is a name in assets/thumb_subjects (made by
tools/make_thumb_subjects.py) or in its folder quiz/ (emoji art), a picture path from the repo root, or a pinned clip ("px:123", "pb:456": its still at 2 s).
No subject, an unknown one or more than 3 words: SubjectError in a dry or test run (strict), the old style plus a
::warning:: in a live run. No NASA pictures here: nasa_media.py quotes NASA's rule against promotional use.
CLI: python src/thumbs.py out.jpg "NO SUNLIGHT HERE" --style subject --subject anglerfish
     python src/thumbs.py out.jpg "WHO IS HIDING?" --style quiz_grid --subject animals
"""
import os, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
import render as R

STYLES = ["frame", "split", "words_portrait"]  # the older styles
SUBJECTS = Path(__file__).resolve().parent.parent / "assets" / "thumb_subjects"
MAX_WORDS = 3  # subject and quiz_grid
ACCENT = (255, 212, 0)
# quiz_grid: four pictures from assets/thumb_subjects/quiz, the last one is the hidden one
GRIDS = {"animals": ("lion", "octopus", "elephant", "owl"), "space": ("ringed_planet", "rocket", "telescope", "satellite"),
         "body": ("brain", "anatomical_heart", "bone", "tooth"), "geography": ("mount_fuji", "world_map", "desert_island", "moai"),
         "history": ("moai", "crown", "crossed_swords", "amphora"), "inventions": ("light_bulb", "bicycle", "telephone", "camera"),
         "bible": ("scroll", "ewe", "amphora", "dove"), "bibleeasy": ("sailboat", "bread", "ewe", "lion"),
         "biblepeople": ("crown", "crossed_swords", "key", "scroll"), "biblehard": ("fire", "candle", "water_wave", "trumpet"), "food": ("hamburger", "strawberry", "pizza", "doughnut"),
         "music": ("guitar", "violin", "drum", "trumpet"), "screen": ("clapper_board", "television", "movie_camera", "popcorn"),
         "sports": ("soccer_ball", "boxing_glove", "basketball", "trophy"), "everyday": ("umbrella", "alarm_clock", "scissors", "key"),
         "christmas": ("christmas_tree", "snowman", "wrapped_gift", "deer"), "mixed": ("lion", "ringed_planet", "pizza", "crown"),
         "mixed2": ("rocket", "owl", "mount_fuji", "bicycle"), "mixed3": ("moai", "brain", "elephant", "telephone")}
# the words of every quiz theme: its own line, so that a channel page does not repeat one text. A line promises nothing the quiz does not
# have (no name, no score, no record). The mixed episode comes back again and again: five lines in turn over its three picture sets.
GRID_LINES = {"animals": "WHO IS HIDING?", "space": "READY FOR LAUNCH?", "body": "KNOW YOUR INSIDES?", "geography": "WHERE ON EARTH?",
              "history": "DID THAT HAPPEN?", "inventions": "MADE FOR WHAT?", "christmas": "BEAT THE FAMILY", "bible": "KNOW THE STORIES?",
              "bibleeasy": "REMEMBER THESE?", "biblepeople": "WHO WAS IT?", "biblehard": "TOO TOUGH?",
              "food": "ROOM FOR MORE?", "music": "HIT OR MISS?", "screen": "SEEN IT ALL?", "sports": "GOT GAME?", "everyday": "USED IT TODAY?"}
MIXED_LINES = ("KNOW THEM ALL?", "GUESS OR KNOW?", "YOUR WEAK SPOT?", "TRUST YOUR GUT?", "STUCK ALREADY?")
MIXED_LINES_ES = ("¿CUÁL TE FALLA?", "¿SABES O ADIVINAS?", "¿TU PUNTO DÉBIL?", "¿TE ATREVES?", "¿LAS SABES TODAS?")
TILES = [(226, 48, 62), (24, 140, 220), (22, 160, 96), (146, 104, 236)]  # the last one light enough to show the dark shape at 160 px
LAST_BOXES = []  # (left, top, right, bottom) of every line of text in the last thumbnail, for the tests


class SubjectError(ValueError):
    """The subject style cannot be drawn: no picture, an unknown one, or too many words."""


def strict_run():
    """Dry and test runs (the workflows set DRY / TEST) must fail on a missing subject, live runs must not lose the upload."""
    return "true" in (os.environ.get("DRY"), os.environ.get("TEST"))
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
    while f.size > 24 and any(d.textlength(l, font=f) > max_w for l in lines): f = R.font("Black", f.size - 4)  # one very long word
    return f, lines


def _say(d, xy, text, f, fill, anchor="la", stroke=12):
    d.text(xy, text, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0))
    LAST_BOXES.append(d.textbbox(xy, text, font=f, anchor=anchor))


def _left_text(d, lines, f, x, y, fill, stroke, gap=1.08):
    for i, ln in enumerate(lines):
        _say(d, (x, y + i * f.size * gap), ln, f, fill, "la", stroke)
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
    for size in range(190, 60, -10):  # the text ends below the badge
        f, lines = _lines(d, text, size, W - 120, 2)
        y = H - 60 - len(lines) * f.size * 1.08
        if len(lines) <= 2 and y >= (214 if n else 40): break
    _left_text(d, lines, f, 60, y, (255, 235, 0), 14)
    if n:
        nb = str(n).split()[0]
        d.rounded_rectangle((40, 40, 40 + 150 + 40 * len(nb), 190), 30, fill=(220, 20, 20), outline=(255, 255, 255), width=8)
        _say(d, (40 + (150 + 40 * len(nb)) // 2, 115), nb, R.font("Black", 120), (255, 255, 255), "mm", 6)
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
        _say(d, (40, y + 6), f"{n} QUESTIONS" if str(n).isdigit() else str(n), R.font("Black", 78), (255, 235, 0), "la", 8)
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
    words = text.upper().split() or ["?"]; maxw = rx - 70
    def fit(size):
        f = R.font("Black", size); lines, cur = [], []
        for w in words:
            if cur and d.textlength(" ".join(cur + [w]), font=f) > maxw: lines.append(cur); cur = []
            cur.append(w)
        lines.append(cur)
        return f, lines, all(d.textlength(" ".join(l), font=f) <= maxw for l in lines)
    # 2 lines at 210-140 px; long words: 3 lines before the text gets small; a whole hook: up to 6 lines
    for size, most in [(z, 2) for z in range(210, 130, -10)] + [(z, 3) for z in range(210, 80, -10)] + [(z, 6) for z in range(110, 40, -5)]:
        f, lines, ok = fit(size)
        if ok and len(lines) <= most: break
    accent = [(255, 40, 40), (255, 220, 0)][int(rng.integers(2))]
    hi = max(range(len(words)), key=lambda i: (len(words[i]) > 3, i))  # the payoff: last word longer than 3 letters
    gap = 1.02; y = (H - len(lines) * f.size * gap) / 2; k = 0
    for ln in lines:
        x = 50
        for w in ln:
            _say(d, (x, y), w, f, accent if k == hi else (255, 255, 255))
            x += d.textlength(w + " ", font=f); k += 1
        y += f.size * gap
    return im


def find_subject(spec, tmp=None):
    """Picture file for a thumb_subject: a name in assets/thumb_subjects, a path, or a pinned clip (needs tmp). A list = first
    that works. None when there is none."""
    for x in ([spec] if isinstance(spec, (str, Path)) else spec or []):
        x = str(x).strip()
        if not x: continue
        if x.split(":")[0] in ("px", "pb"):
            if tmp is None: continue
            import scene
            p = scene.pinned_frame([x], Path(tmp) / "thumb-subject.jpg")
            if p: return Path(p)
            continue
        for p in (SUBJECTS / f"{x}.webp", SUBJECTS / "quiz" / f"{x}.webp", SUBJECTS.parent.parent / x, Path(x)):
            if p.is_file(): return p
    return None


def grid_for(theme, n):
    """Four pictures for episode n: another one is hidden every time, and the mixed episode has three sets, so that uploads
    in a row do not look the same. n = the episode number."""
    if theme not in GRIDS: theme = ("mixed", "mixed2", "mixed3")[n % 3]
    k = n % 4; return GRIDS[theme][k:] + GRIDS[theme][:k]


def grid_line(theme, n, es=False):
    """The words of quiz episode n: the theme's own line, else the next one of the mixed episode."""
    lines = MIXED_LINES_ES if es else MIXED_LINES
    return lines[n % len(lines)] if es or theme not in GRID_LINES else GRID_LINES[theme]


def check_subject(spec, words):
    """Raises SubjectError when a script cannot get a subject thumbnail. Called before a dry render starts, not hours later."""
    specs = [spec] if isinstance(spec, str) else list(spec or [])
    if not [x for x in specs if str(x).strip()]:
        raise SubjectError("no thumb_subject: name a picture in assets/thumb_subjects (or a clip px:/pb:), see src/thumbs.py")
    if not any(x.split(":")[0] in ("px", "pb") for x in specs) and not find_subject(specs):
        raise SubjectError(f"thumb_subject {spec!r} is not in assets/thumb_subjects")
    if len(str(words or "").split()) > MAX_WORDS: raise SubjectError(f"thumb_text {words!r} is over {MAX_WORDS} words")


def _backdrop(cx, cy, tint=(38, 62, 120)):
    """Almost black, with a soft light behind the object so that a dark object keeps its outline."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.exp(-(((x - cx) / 430) ** 2 + ((y - cy) / 330) ** 2))[..., None]
    return Image.fromarray((np.array((7, 9, 18), np.float32) + g * np.array(tint, np.float32)).clip(0, 255).astype(np.uint8), "RGB")


def _stack(d, text, x, max_w, max_h=600, most=210):
    """1-3 huge words from the left edge, vertically centred; the last word over 3 letters is the accent."""
    words = text.upper().split()
    if not words: return
    if len(words) > MAX_WORDS: raise SubjectError(f"{text!r} is over {MAX_WORDS} words")
    for size in range(most, 50, -6):
        f = R.font("Black", size); lines = [[words[0]]]
        for w in words[1:]:
            if d.textlength(" ".join(lines[-1] + [w]), font=f) <= max_w: lines[-1].append(w)
            else: lines.append([w])
        if all(d.textlength(" ".join(l), font=f) <= max_w for l in lines) and len(lines) * size * 1.06 <= max_h: break
    hi = max(range(len(words)), key=lambda i: (len(words[i].strip("?!.,")) > 3, i)); k = 0; y = (H - len(lines) * f.size * 1.06) / 2
    for ln in lines:
        cx = x
        for w in ln:
            _say(d, (cx, y), w, f, ACCENT if k == hi else (255, 255, 255)); cx += d.textlength(w + " ", font=f); k += 1
        y += f.size * 1.06


def style_subject(text, subject, *_):
    """One object, 50-60 % of the frame, on the right; the words get what is left of it."""
    if not subject: raise SubjectError("no subject picture")
    try: src = Image.open(subject); pic = src.convert("RGBA")
    except Exception as e: raise SubjectError(f"subject picture {subject}: {str(e)[:100]}") from e
    has_words = bool(text.split())
    if pic.getchannel("A").getextrema()[0] > 250:  # a photo or clip still: the right 60 %, its left edge fades into the dark
        pw = int(W * .6) if has_words else W; s = max(pw / pic.width, H / pic.height)
        pic = _punch(pic.convert("RGB").resize((round(pic.width * s), round(pic.height * s)), Image.LANCZOS))
        l, t = (pic.width - pw) // 2, (pic.height - H) // 2; pic = pic.crop((l, t, l + pw, t + H))
        a = np.full((H, pw), 255, np.uint8)
        if has_words: a[:, :160] = np.linspace(0, 255, 160, dtype=np.uint8)
        im = _backdrop(W * .7, H / 2); im.paste(pic, (W - pw, 0), Image.fromarray(a, "L")); left = W - pw + 60
    else:
        if max(pic.size) <= 300:  # emoji art, drawn almost three times as large: with a hard edge again
            pic = pic.resize((pic.width * 3, pic.height * 3), Image.BICUBIC); pic.putalpha(pic.getchannel("A").point(lambda v: max(0, min(255, int((v - 128) * 3 + 128)))))
        pic = pic.crop(pic.getchannel("A").getbbox()); s = min((716 if has_words else 1100) / pic.width, 672 / pic.height)
        pic = pic.resize((round(pic.width * s), round(pic.height * s)), Image.LANCZOS)
        left = W - 16 - pic.width if pic.width > 520 else W - 16 - 260 - pic.width // 2  # a narrow object stands in the right 41 %
        if not has_words: left = (W - pic.width) // 2
        top = (H - pic.height) // 2; im = _backdrop(left + pic.width / 2, H / 2); im.paste(pic, (left, top), pic)
    _stack(ImageDraw.Draw(im), text, 44, left - 44 - 26)
    return im


def style_quiz_grid(text, pics, *_):
    """2x2 pictures on the right, the last one a dark shape under a "?"; the words on the left."""
    names = GRIDS.get(pics, pics) if isinstance(pics, str) else pics
    files = [find_subject(f"quiz/{x}") or find_subject(x) for x in ([] if not names or isinstance(names, str) else names)]
    if len(files) != 4 or None in files: raise SubjectError(f"quiz_grid needs four pictures, got {pics!r}")
    im = _backdrop(300, H / 2); d = ImageDraw.Draw(im); t, gap = 338, 12; x0, y0 = W - 2 * t - gap - 16, (H - 2 * t - gap) // 2
    for i, p in enumerate(files):
        x, y = x0 + i % 2 * (t + gap), y0 + i // 2 * (t + gap)
        d.rounded_rectangle((x, y, x + t, y + t), 34, fill=TILES[i])
        pic = Image.open(p).convert("RGBA"); pic = pic.crop(pic.getchannel("A").getbbox()); s = 286 / max(pic.size)
        pic = pic.resize((round(pic.width * s), round(pic.height * s)), Image.LANCZOS); at = (x + (t - pic.width) // 2, y + (t - pic.height) // 2)
        if i == 3: im.paste((24, 12, 52), at, pic); _say(d, (x + t / 2, y + t / 2), "?", R.font("Black", 290), ACCENT, "mm", 12)
        else: im.paste(pic, at, pic)
    _stack(d, text, 44, x0 - 44 - 26, most=190)
    return im


FN = {"frame": style_frame, "split": style_split, "words_portrait": style_words_portrait}
NEW = {"subject": style_subject, "quiz_grid": style_quiz_grid}


def make(path, text, style="frame", frame=None, n=None, seed=0, cutout=None, thumb_text=None, subject=None):
    """Render the thumbnail to `path` (JPG, <2 MB). Returns the path. thumb_text (writer field) feeds words_portrait.
    subject / quiz_grid: only thumb_text is printed (never the title in `text`), `subject` = picture file / GRIDS name."""
    rng = np.random.default_rng(seed); LAST_BOXES.clear()
    if style in NEW: im = NEW[style](thumb_text or "", subject)
    else:
        words = ((short_text(thumb_text, 5) if thumb_text else text.upper()) if style == "words_portrait"
                 else short_text(text, 5, whole=9 if style == "split" else 7))  # split has 4 lines, frame 2
        im = FN.get(style, style_frame)(words, frame, n, rng, cutout)
    im = im.convert("RGB")
    for q in (92, 85, 78, 70, 60):
        im.save(path, "JPEG", quality=q, optimize=True)
        if Path(path).stat().st_size < MAX_BYTES: break
    return path


def safe_make(path, text, style, video=None, n=None, seed=0, tmp=None, thumb_text=None, frame=None):
    """Used by the long-form builders: never raises, returns the style that was drawn, or False.
    frame = a clean still (no captions) to use instead of grabbing one from `video`. A failing style falls back to "frame"."""
    try: frame = frame if frame and Path(frame).exists() else video_frame(video, Path(tmp or Path(path).parent) / "thumb-frame.jpg") if video else None
    except Exception as e: print("thumb frame failed:", str(e)[:200])
    for st in dict.fromkeys((style, "frame")):
        try:
            make(path, text, st, frame, n, seed, thumb_text=thumb_text)
            return st
        except Exception as e:
            print(f"thumbnail {st} failed:", str(e)[:200])
    return False


def try_subject(path, spec, thumb_text, tmp=None, style="subject", strict=None):
    """The default thumbnail. Returns the style, or None: then the caller draws the old one (live runs, logged).
    strict (default: strict_run()) raises SubjectError instead."""
    try:
        if style == "subject":
            check_subject(spec, thumb_text); found = find_subject(spec, tmp)
            if not found: raise SubjectError(f"thumb_subject {spec!r} could not be fetched")
            spec = found
        make(path, "", style, thumb_text=thumb_text, subject=spec); return style
    except Exception as e:
        if strict_run() if strict is None else strict: raise e if isinstance(e, SubjectError) else SubjectError(str(e)[:200]) from e
        print(f"::warning::{style} thumbnail not made, old style instead: {str(e)[:200]}"); return None


def pick_style(rng=None, channel=None):
    """Old styles only: always words_portrait. The random thumb_style arm is off since 2026-12-23: a handful of impressions
    cannot tell three styles apart. Turn it on again (learn.choose) once state/reach_*.json shows enough of them."""
    return "words_portrait"


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("text")
    ap.add_argument("--style", default="frame", choices=[*STYLES, *NEW]); ap.add_argument("--frame"); ap.add_argument("--n"); ap.add_argument("--cutout")
    ap.add_argument("--thumb-text"); ap.add_argument("--subject")
    a = ap.parse_args()
    if a.style in NEW: try_subject(a.out, a.subject, a.text, Path(a.out).parent, a.style, strict=True)
    else: make(a.out, a.text, a.style, a.frame, a.n, 1, a.cutout, a.thumb_text)
    print("wrote", a.out)
