"""Shared parts for the 6x9 books: page numbers, cover size and the quiz book's cover.

This used to build "The Hidden Story Behind Everything". That title is retired (2026-12-22): it was read-aloud video
text, and its best everyday-object stories are now rewritten, with sources, in "Why Does That Happen?" (fact_book2.py).
KDP rules used: 6x9 trim, no bleed inside, white paper, spine = pages * 0.002252 in, cover bleed 0.125 in, 300 dpi.
"""
from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFont
from common import FONTS

AUTHOR = "Big Brain Facts"
SPINE_IN_PER_PAGE = 0.002252   # white paper


class Book(FPDF):
    def footer(self):
        if self.page_no() > 4:
            self.set_y(-0.55)
            self.set_font("inter", "", 8)
            self.set_text_color(120)
            self.cell(0, 0.2, str(self.page_no()), align="C")


def cover_size(pages, trim_w=6, trim_h=9, dpi=300, bleed=0.125):
    """Full wrap cover in pixels: back + spine + front, with bleed on the outside."""
    return round((2 * trim_w + pages * SPINE_IN_PER_PAGE + 2 * bleed) * dpi), round((trim_h + 2 * bleed) * dpi)


def score_sheet(im, cx, cy, r, accent, bg):
    """Front art: an answer sheet with ticks, one cross and an empty last box."""
    d = ImageDraw.Draw(im)
    w, h = int(r * 1.5), int(r * 1.95)
    d.rounded_rectangle([cx - w // 2 + 26, cy - h // 2 + 30, cx + w // 2 + 26, cy + h // 2 + 30], radius=36, fill=tuple(int(c * 0.55) for c in bg))
    d.rounded_rectangle([cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2], radius=36, fill=(250, 248, 240))
    row, lw = h / 5.4, int(r * 0.075)
    for i in range(5):
        y = cy - h / 2 + row * (0.72 + i)
        b, x = row * 0.3, cx - w * 0.33
        d.rounded_rectangle([x - b, y - b, x + b, y + b], radius=14, outline=bg, width=max(6, lw // 3))
        if i == 2:
            d.line([x - b * .55, y - b * .55, x + b * .55, y + b * .55], fill=(214, 64, 69), width=lw)
            d.line([x - b * .55, y + b * .55, x + b * .55, y - b * .55], fill=(214, 64, 69), width=lw)
        elif i < 4:
            d.line([x - b * .7, y, x - b * .1, y + b * .6, x + b * 1.1, y - b * 1.0], fill=(64, 160, 60), width=lw, joint="curve")
        d.rounded_rectangle([cx - w * 0.16, y - 13, cx + w * (0.36 if i % 2 else 0.24), y + 13], radius=13, fill=(200, 196, 208))


def cover(title, sub, out, bg, accent, blurb, pages):
    dpi, bleed, spine = 300, 0.125, pages * SPINE_IN_PER_PAGE
    W, H = cover_size(pages)
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    f = lambda w, s: ImageFont.truetype(str(FONTS / f"Inter-{w}.otf"), s)
    front_x = int((bleed + 6 + spine) * dpi)
    cx = front_x + 3 * dpi

    def centered(text, y, font, fill, width_in=5.0):
        def wrap(width):
            lines, cur = [], ""
            for w in text.split():
                t = (cur + " " + w).strip()
                if d.textlength(t, font=font) > width * dpi and cur:
                    lines.append(cur); cur = w
                else:
                    cur = t
            return lines + [cur]
        n = len(wrap(width_in))
        while len(wrap(width_in - 0.1)) == n and width_in > 1:   # lines of similar length, no lonely last word
            width_in -= 0.1
        for ln in wrap(width_in):
            d.text((cx, y), ln, font=font, fill=fill, anchor="ma"); y += int(font.size * 1.2)
        return y

    d.rectangle([front_x, int(0.7 * dpi), W, int(0.78 * dpi)], fill=accent)
    y = centered(title.upper(), int(1.1 * dpi), f("Black", 210), (255, 255, 255), 5.4)
    y = centered(sub, y + 50, f("SemiBold", 62), accent, 4.6)
    score_sheet(im, cx, (y + int(8.1 * dpi)) // 2 + 20, int((8.1 * dpi - y) / 2 * 0.86), accent, bg)
    d.text((cx, int(8.35 * dpi)), AUTHOR, font=f("Bold", 70), fill=(255, 255, 255), anchor="ma")
    bx, line, y, fb = int((bleed + 3) * dpi), "", int(2.2 * dpi), f("SemiBold", 56)
    for w in blurb.split() + [""]:
        t = (line + " " + w).strip()
        if not w or d.textlength(t, font=fb) > 4.4 * dpi:
            d.text((bx, y), line, font=fb, fill=(235, 235, 235), anchor="ma"); y += 80; line = w
        else:
            line = t
    if pages > 79:   # KDP prints spine text above 79 pages
        sp = Image.new("RGB", (int(9 * dpi), int(spine * dpi)), bg)
        ImageDraw.Draw(sp).text((sp.width // 2, sp.height // 2), title.upper(), font=f("Bold", int(spine * dpi * 0.45)), fill=(255, 255, 255), anchor="mm")
        im.paste(sp.rotate(-90, expand=True), (int((bleed + 6) * dpi), int(bleed * dpi)))
    im.save(out / "cover.pdf", resolution=dpi)
    im.resize((W // 6, H // 6)).save(out / "cover-preview.png")
    fr = im.crop((front_x, int(bleed * dpi), front_x + 6 * dpi, H - int(bleed * dpi)))
    fr.resize((160, 240), Image.LANCZOS).save(out / "cover-thumb160.png")
    return W, H
