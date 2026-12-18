"""Big Brain Quiz branding v2: Noto 3D brain emoji (Apache 2.0, googlefonts/noto-emoji) + yellow question mark.
Writes assets/branding/quiz_profile_v2.png (800x800) and quiz_banner_v2.png (2560x1440, safe area 1546x423 centered)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
B = Path(__file__).resolve().parent.parent / "assets"
F = lambda w, s: ImageFont.truetype(str(next((B / "fonts").glob(f"*{w}*"))), s)
YEL, PUR1, PUR2 = (255, 214, 0), (36, 18, 92), (120, 40, 200)
def grad(w, h):
    im = Image.new("RGB", (w, h)); d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / h; d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(PUR1, PUR2)))
    return im
def qmark(size):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((size // 2, size // 2), "?", font=F("Black", int(size * .9)), fill=YEL, anchor="mm", stroke_width=size // 14, stroke_fill=(20, 10, 40))
    return im
def glow(im, r, col):
    """Soft halo, padded so the blur never hits the layer edge. Returns (layer, pad)."""
    pad = r * 3; a = Image.new("L", (im.width + 2 * pad, im.height + 2 * pad), 0); a.paste(im.split()[3], (pad, pad))
    g = Image.new("RGBA", a.size, col + (0,)); g.putalpha(a.filter(ImageFilter.GaussianBlur(r)).point(lambda v: min(255, int(v * 1.6)))); return g, pad
def put(base, im, x, y, r):
    g, pad = glow(im, r, (255, 120, 200)); base.alpha_composite(g, (x - pad, y - pad)); base.alpha_composite(im, (x, y))
brain = Image.open(B / "branding/noto_brain_3d.png").convert("RGBA")
# profile: brain centered, big ? bottom right (YouTube crops to a circle)
p = grad(800, 800).convert("RGBA"); b = brain.resize((560, 560))
put(p, b, 110, 95, 30)
p.alpha_composite(qmark(330), (430, 380)); p.convert("RGB").save(B / "branding/quiz_profile_v2.png")
# banner: brain left, name + promise in the safe area
w, h = 2560, 1440; ban = grad(w, h).convert("RGBA"); d = ImageDraw.Draw(ban)
for x, y, s, t in [(330, 380, 200, "?"), (2200, 300, 170, "?"), (420, 1050, 140, "?"), (2150, 1100, 210, "?")]:
    q = qmark(s); q.putalpha(q.split()[3].point(lambda v: v // 4)); ban.alpha_composite(q, (x, y))
b = brain.resize((330, 330)); put(ban, b, 470, 555, 22)
d.text((1440, 665), "BIG BRAIN QUIZ", font=F("Black", 128), fill=YEL, anchor="mm", stroke_width=10, stroke_fill=(15, 8, 35))
d.text((1440, 785), "Can you get 5 out of 5?  New quiz every day", font=F("Black", 46), fill=(255, 255, 255), anchor="mm", stroke_width=5, stroke_fill=(15, 8, 35))
ban.convert("RGB").save(B / "branding/quiz_banner_v2.png"); print("ok")
