"""Redbubble/TeePublic: typographic fact designs (4500x5400 transparent PNG, light and dark versions).

Run: python products/designs.py [count]  ->  products/out/designs/*.png + listings.json
Picks fact hooks short enough for a shirt. Listings hold title, tags and description per design.
"""
import json, re, sys
from PIL import Image, ImageDraw, ImageFont
from common import OUT, FONTS, load_facts

D = OUT / "designs"
W, H = 4500, 5400
INK = {"dark": (255, 255, 255, 255), "light": (20, 22, 30, 255)}  # dark = for dark shirts
ACCENT = (255, 196, 0, 255)


def wrap(d, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) > maxw and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    return lines + [cur]


def design(text, sub, variant, path):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    size = 560
    while True:
        f = ImageFont.truetype(str(FONTS / "Inter-Black.otf"), size)
        lines = wrap(d, text, f, W - 500)
        if len(lines) * size * 1.08 < 3000 or size < 260:
            break
        size -= 30
    y = (H - len(lines) * size * 1.08) / 2 - 300
    d.rectangle([W / 2 - 600, y - 260, W / 2 + 600, y - 200], fill=ACCENT)
    for ln in lines:
        d.text((W / 2, y), ln, font=f, fill=INK[variant], anchor="ma"); y += size * 1.08
    fs = ImageFont.truetype(str(FONTS / "Inter-SemiBold.otf"), 190)
    d.text((W / 2, y + 160), sub, font=fs, fill=ACCENT, anchor="ma")
    im.save(path)


def main(count):
    facts = [f for fs in load_facts().values() for f in fs]
    # a shirt needs a fact that stands alone: a short full sentence, not a video teaser
    picks, seen = [], set()
    for f in sorted(facts, key=lambda f: len(f["hook"])):
        h = f["hook"].rstrip(".")
        if 15 <= len(h) <= 44 and f["hook"].endswith(".") and h.lower() not in seen and "?" not in h and not h.lower().startswith(("this ", "these ")):
            seen.add(h.lower()); picks.append(dict(f, line=h))
    D.mkdir(parents=True, exist_ok=True)
    listings = []
    for f in picks[:count]:
        slug = re.sub(r"[^a-z0-9]+", "-", f["line"].lower()).strip("-")[:60]
        for v in ("dark", "light"):
            design(f["line"].upper(), "it's true. look it up.", v, D / f"{slug}-{v}.png")
        words = [w for w in re.findall(r"[a-z]+", f["title"].lower()) if len(w) > 3][:6]
        listings.append({"file": slug, "title": f"{f['line']} - Fun Fact Shirt",
                         "description": f"{f['hook']} {f['body'][0] if f['body'] else ''}".strip(),
                         "tags": list(dict.fromkeys(["fun fact", "nerd", "trivia", "science", "gift for nerds",
                                                    "did you know", "facts", *words]))[:15]})
    (D / "listings.json").write_text(json.dumps(listings, indent=1), encoding="utf-8")
    print(f"{len(listings)} designs x 2 variants")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 20)
