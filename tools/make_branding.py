"""Profile pictures (800x800) and YouTube banners (2560x1440, text inside the 1546x423 safe area) per channel."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import render as R
OUT = Path(__file__).resolve().parent.parent / "assets/branding"
CH = {  # name, icon text, tagline, bg top, bg bottom, accent
 "quiz": ("BIG BRAIN QUIZ", "BB", "NEW QUIZ EVERY DAY  ·  LONG QUIZ EVERY SATURDAY", (40, 20, 110), (120, 40, 200), (255, 220, 0)),
 "facts": ("MIND BLOWN FACTS", "?!", "NEW FACTS EVERY DAY  ·  LONG VIDEOS WED + SAT", (10, 30, 70), (0, 120, 160), (0, 255, 170)),
 "motivation": ("STOIC MINDSET", "Σ", "DAILY STOIC WISDOM  ·  MARCUS AURELIUS · SENECA · EPICTETUS", (8, 8, 10), (45, 40, 35), (212, 175, 90)),
 "motivation_es": ("ESTOICISMO DIARIO", "Σ", "SABIDURÍA ESTOICA CADA DÍA  ·  MARCO AURELIO · SÉNECA · EPICTETO", (8, 8, 10), (45, 40, 35), (212, 175, 90)),
 "motivation_pt": ("MENTE ESTOICA", "Σ", "SABEDORIA ESTOICA TODO DIA  ·  MARCO AURÉLIO · SÊNECA · EPICTETO", (8, 8, 10), (45, 40, 35), (212, 175, 90)),
}
def grad(size, top, bot):
    w, h = size; im = Image.new("RGB", size); d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / (h - 1); d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bot)))
    return im
OUT.mkdir(parents=True, exist_ok=True)
for ch, (name, icon, tag, top, bot, acc) in CH.items():
    im = grad((800, 800), top, bot); d = ImageDraw.Draw(im)
    d.ellipse((90, 90, 710, 710), outline=acc, width=26)
    d.text((400, 400), icon, font=R.font("Black", 300), fill=(255, 255, 255), anchor="mm", stroke_width=12, stroke_fill=(0, 0, 0))
    im.save(OUT / f"{ch}_profile.png")
    b = grad((2560, 1440), top, bot); d = ImageDraw.Draw(b)
    f, lines = R.wrap(d, name, "Black", 190, 1500, 1)
    R.center_text(d, lines, f, 1280, 560, acc, stroke=10, stroke_fill=(0, 0, 0))
    f2, l2 = R.wrap(d, tag, "Black", 58, 1500, 1)
    R.center_text(d, l2, f2, 1280, 800, (255, 255, 255), stroke=5, stroke_fill=(0, 0, 0))
    b.save(OUT / f"{ch}_banner.png")
print("ok")
