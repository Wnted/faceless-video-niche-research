"""Make the thumbnail pictures of the themed quiz long-form: assets/quiz_themes/<slug>_<frame|portrait>.jpg (1280x720).

No text in the pictures: src/thumbs.py prints it. "frame" leaves the bottom and the top left corner free, "portrait" has the
subject in the middle ~580 px, the part that style shows. Sources, all free to use:
  animals   great horned or long-eared owl on a launch pad, NASA/KSC, KSC-05pd2449
  space     Saturn from Cassini, NASA/JPL/Space Science Institute, PIA06193
  geography Blue Marble 2012, NASA/NOAA/GSFC/Suomi NPP/VIIRS/Norman Kuring, GSFC_20171208_Archive_e001386
  all the others   Noto Emoji drawings (Google, Apache 2.0)
Usage: python tools/make_quiz_theme_art.py <download dir> [slug ...]   (downloads what is missing, then draws; no slug = all)
"""
import subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

OUT = Path(__file__).resolve().parent.parent / "assets" / "quiz_themes"
W, H = 1280, 720
NASA = "https://images-assets.nasa.gov/image/{0}/{0}~large.jpg"
NOTO = "https://raw.githubusercontent.com/googlefonts/noto-emoji/main/2D/png/512/emoji_u{0}.png"
# slug: (nasa id, centre x, centre y, visible height, all as a share of the source) -> photo
PHOTOS = {"animals": ("KSC-05pd2449", 0.47, 0.43, 0.80), "space": ("PIA06193", 0.55, 0.42, 0.80),
          "geography": ("GSFC_20171208_Archive_e001386", 0.5, 0.5, 1.06)}
FRAME = {"animals": ((930, 235), 1.05), "space": ((760, 250), 0.86), "geography": ((1000, 270), 0.88)}  # centre, zoom
DRAWN = {"body": ("1fac0", (32, 70, 150), (8, 16, 60)), "history": ("1f5ff", (214, 120, 30), (90, 30, 8)),
         "inventions": ("1f4a1", (70, 40, 160), (18, 8, 60)), "bible": ("1f54a", (40, 90, 170), (10, 24, 70)),
         "food": ("1f354", (200, 50, 50), (80, 10, 20)), "music": ("1f3b8", (20, 130, 140), (5, 40, 60)),
         "screen": ("1f37f", (50, 50, 80), (10, 10, 24)), "sports": ("1f3c6", (20, 120, 70), (4, 44, 28)),
         "everyday": ("1f511", (150, 50, 130), (50, 10, 50)), "bibleeasy": ("26f5", (20, 120, 150), (6, 34, 66)),
         "biblepeople": ("1f451", (110, 50, 150), (32, 10, 64)), "biblehard": ("1f525", (60, 60, 90), (14, 12, 30))}


def get(url, path):
    if not path.exists(): subprocess.run(["curl", "-sSf", "-m", "120", "-o", str(path), url], check=True)
    return Image.open(path)


def photo(src, cx, cy, share, at, zoom=1.0, mirror=False):
    """Crop `src` so that (cx, cy) lands on `at`; parts outside the source are black, as space is, or `mirror` the picture on the left."""
    im = src.convert("RGB"); s = H / (im.height * share) * zoom
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    x, y = int(at[0] - cx * im.width), int(at[1] - cy * im.height)
    base = Image.new("RGB", (W, H))
    if mirror and x > 0: base.paste(im.transpose(Image.FLIP_LEFT_RIGHT), (x - im.width, y))
    base.paste(im, (x, y)); return base


def drawn(emoji, top, bottom, at, size):
    y = np.linspace(0, 1, H)[:, None, None]
    im = Image.fromarray((np.array(top) * (1 - y) + np.array(bottom) * y).repeat(W, 1).astype(np.uint8))
    yy, xx = np.mgrid[0:H, 0:W]
    glow = np.clip(1 - np.hypot(xx - at[0], yy - at[1]) / 520, 0, 1) ** 1.6 * 150
    im = Image.composite(Image.new("RGB", (W, H), (255, 240, 200)), im, Image.fromarray(glow.astype(np.uint8)))
    e = emoji.convert("RGBA"); e = e.crop(e.getbbox()); s = size / max(e.size)
    e = e.resize((int(e.width * s), int(e.height * s)), Image.LANCZOS)
    pos = (int(at[0] - e.width / 2), int(at[1] - e.height / 2))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh.paste((0, 0, 0, 170), (pos[0] + 14, pos[1] + 18), e.getchannel("A"))
    im = Image.alpha_composite(im.convert("RGBA"), sh.filter(ImageFilter.GaussianBlur(14)))
    im.paste(e, pos, e); return im.convert("RGB")


if __name__ == "__main__":
    tmp, only = Path(sys.argv[1]), sys.argv[2:]; tmp.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    for slug, (nid, cx, cy, share) in PHOTOS.items():
        if only and slug not in only: continue
        src = get(NASA.format(nid), tmp / f"{nid}.jpg")
        photo(src, cx, cy, share, *FRAME[slug], mirror=slug == "animals").save(OUT / f"{slug}_frame.jpg", quality=90)
        photo(src, cx, cy, share, (640, 360), 1.0 if slug != "space" else 0.8).save(OUT / f"{slug}_portrait.jpg", quality=90)
    for slug, (code, top, bottom) in DRAWN.items():
        if only and slug not in only: continue
        e = get(NOTO.format(code), tmp / f"emoji_u{code}.png")
        drawn(e, top, bottom, (1040, 230), 420).save(OUT / f"{slug}_frame.jpg", quality=90)
        drawn(e, top, bottom, (640, 360), 540).save(OUT / f"{slug}_portrait.jpg", quality=90)
