"""KDP paperback: fact book (6x9 in interior PDF + full wrap cover PDF) from the facts scripts.

Run: python products/fact_book.py   ->  products/out/fact-book/interior.pdf, cover.pdf, info.json
KDP rules used: 6x9 trim, no bleed inside, margins >= 0.375 in (we use 0.75), white paper,
spine = pages * 0.002252 in, cover bleed 0.125 in, 300 dpi.
"""
import json
from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFont
from common import OUT, FONTS, load_facts

TITLE = "The Hidden Story Behind Everything"
SUB = "{n} Mind-Blowing Facts About the Things You Use, Eat and See Every Day"
AUTHOR = "Big Brain Facts"
D = OUT / "fact-book"
BG, ACCENT, BLURB = (18, 22, 38), (255, 196, 0), None  # fact_book2.py swaps these for its own look


class Book(FPDF):
    def footer(self):
        if self.page_no() > 4:
            self.set_y(-0.55)
            self.set_font("inter", "", 8)
            self.set_text_color(120)
            self.cell(0, 0.2, str(self.page_no()), align="C")


def interior(groups):
    n = sum(len(v) for v in groups.values())
    pdf = Book(unit="in", format=(6, 9))
    pdf.set_margins(0.75, 0.75, 0.75)
    pdf.set_auto_page_break(True, 0.8)
    pdf.add_font("inter", "", str(FONTS / "Inter-SemiBold.otf"))
    pdf.add_font("inter", "B", str(FONTS / "Inter-Black.otf"))

    def blank():
        pdf.add_page()

    # 1 title page, 2 copyright, 3 contents, 4 blank
    pdf.add_page(); pdf.set_y(2.6)
    pdf.set_font("inter", "B", 24); pdf.multi_cell(0, 0.42, TITLE, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(0.2); pdf.set_font("inter", "", 11); pdf.multi_cell(0, 0.22, SUB.format(n=n, new_x="LMARGIN", new_y="NEXT"), align="C")
    pdf.set_y(7.4); pdf.multi_cell(0, 0.2, AUTHOR, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.add_page(); pdf.set_y(6.6); pdf.set_font("inter", "", 7.5); pdf.set_text_color(90)
    pdf.multi_cell(0, 0.16, f"{TITLE}\nCopyright 2026 {AUTHOR}. All rights reserved.\n"
                   "No part of this book may be reproduced without permission, except short quotes in reviews.\n"
                   "Facts are checked against public sources at the time of writing. Numbers are rounded.", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0)
    pdf.add_page(); pdf.set_font("inter", "B", 16); pdf.cell(0, 0.4, "Contents", new_x="LMARGIN", new_y="NEXT")
    toc_y = pdf.get_y()
    blank()

    starts = {}
    for chap, facts in groups.items():
        if not facts:
            continue
        if pdf.page_no() % 2:  # chapters start on a right-hand (odd) page
            blank()
        pdf.add_page(); starts[chap] = pdf.page_no()
        pdf.set_y(3.4); pdf.set_font("inter", "B", 22); pdf.multi_cell(0, 0.4, chap, align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("inter", "", 10); pdf.multi_cell(0, 0.25, f"{len(facts)} facts", align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.add_page()
        for i, f in enumerate(facts):
            if pdf.get_y() > 6.2:
                pdf.add_page()
            elif i:
                pdf.ln(0.25)
            pdf.set_font("inter", "B", 13); pdf.multi_cell(0, 0.24, f["title"], new_x="LMARGIN", new_y="NEXT")
            pdf.ln(0.06); pdf.set_font("inter", "B", 10); pdf.multi_cell(0, 0.2, f["hook"], new_x="LMARGIN", new_y="NEXT")
            pdf.ln(0.06); pdf.set_font("inter", "", 10)
            for line in f["body"]:
                pdf.multi_cell(0, 0.2, line, new_x="LMARGIN", new_y="NEXT"); pdf.ln(0.05)
    while pdf.page_no() % 2:  # even page count, and KDP needs at least 24
        blank()
    # contents page filled in last (page numbers known now)
    pdf.page = 3; pdf.set_y(toc_y); pdf.set_font("inter", "", 11)
    for chap, p in starts.items():
        pdf.cell(4.0, 0.32, chap); pdf.cell(0.5, 0.32, str(p), align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.page = pdf.pages.__len__()
    D.mkdir(parents=True, exist_ok=True)
    pdf.output(str(D / "interior.pdf"))
    return n, len(pdf.pages)


def illustration(im, cx, cy, r, font):
    """Bold central icon for the front cover (v2): glowing lightbulb with a '?' plus a ringed planet and stars,
    drawn with Pillow only (no third-party art, no license questions). Reads at a 160 px wide thumbnail."""
    import math
    Y, NAVY = ACCENT, BG
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
    for k in range(10, 0, -1):  # soft halo
        rr = r * (0.55 + 0.07 * k)
        g.ellipse([cx - rr, cy - 0.25 * r - rr, cx + rr, cy - 0.25 * r + rr], fill=(*ACCENT, 10))
    im.paste(glow, (0, 0), glow)
    d = ImageDraw.Draw(im)
    bx, by, br = cx, cy - 0.25 * r, 0.62 * r  # glass
    for a in range(0, 360, 30):  # rays
        t = math.radians(a)
        if 60 < a < 120:
            continue  # no rays behind the screw base
        d.line([bx + math.cos(t) * br * 1.35, by + math.sin(t) * br * 1.35,
                bx + math.cos(t) * br * 1.75, by + math.sin(t) * br * 1.75], fill=Y, width=int(r * 0.07))
    d.polygon([(bx - br * 0.78, by + br * 0.62), (bx + br * 0.78, by + br * 0.62),
               (bx + br * 0.42, by + br * 1.25), (bx - br * 0.42, by + br * 1.25)], fill=Y)
    d.ellipse([bx - br, by - br, bx + br, by + br], fill=Y)
    for i in range(3):  # screw base
        y0 = by + br * (1.27 + 0.2 * i)
        d.rounded_rectangle([bx - br * 0.45, y0, bx + br * 0.45, y0 + br * 0.16], radius=int(br * 0.06), fill=(205, 210, 222))
    d.pieslice([bx - br * 0.2, by + br * 1.8, bx + br * 0.2, by + br * 2.1], 0, 180, fill=(205, 210, 222))
    d.text((bx, by + br * 0.05), "?", font=font, fill=NAVY, anchor="mm")
    # ringed planet (left) and stars (right)
    px, py, pr = cx - 1.45 * r, cy - 0.85 * r, 0.24 * r
    d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(70, 200, 210))
    d.arc([px - pr * 1.9, py - pr * 0.55, px + pr * 1.9, py + pr * 0.55], 160, 380, fill=(235, 235, 235), width=int(r * 0.04))

    def star(x, y, s):
        pts = [(x + math.cos(math.radians(-90 + 36 * k)) * (s if k % 2 == 0 else s * 0.42),
                y + math.sin(math.radians(-90 + 36 * k)) * (s if k % 2 == 0 else s * 0.42)) for k in range(10)]
        d.polygon(pts, fill=(255, 255, 255))
    star(cx + 1.4 * r, cy - 0.9 * r, 0.16 * r); star(cx + 1.15 * r, cy + 0.55 * r, 0.1 * r); star(cx - 1.25 * r, cy + 0.6 * r, 0.09 * r)


def cover(n, pages):
    dpi, bleed, spine = 300, 0.125, pages * 0.002252
    W, H = int((2 * 6 + spine + 2 * bleed) * dpi), int((9 + 2 * bleed) * dpi)
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    f = lambda w, s: ImageFont.truetype(str(FONTS / f"Inter-{w}.otf"), s)
    front_x = int((bleed + 6 + spine) * dpi)
    cx = front_x + 3 * dpi

    def centered(text, y, font, fill, width_in=5.0):
        words, lines, cur = text.split(), [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if d.textlength(t, font=font) > width_in * dpi and cur:
                lines.append(cur); cur = w
            else:
                cur = t
        lines.append(cur)
        for ln in lines:
            d.text((cx, y), ln, font=font, fill=fill, anchor="ma"); y += int(font.size * 1.2)
        return y

    d.rectangle([front_x, int(1.0 * dpi), W, int(1.08 * dpi)], fill=ACCENT)
    y = centered(TITLE.upper(), int(1.55 * dpi), f("Black", 175), (255, 255, 255), 5.4)
    y = centered(SUB.format(n=n), y + 70, f("SemiBold", 62), ACCENT, 4.6)
    try:  # v2: big central illustration between subtitle and author; text-only cover if anything fails
        illustration(im, cx, (y + int(7.9 * dpi)) // 2 + 40, int(1.15 * dpi), f("Black", 330))
        d = ImageDraw.Draw(im)
    except Exception as e:
        print("cover illustration skipped:", e)
    d.text((cx, int(8.2 * dpi)), AUTHOR, font=f("Bold", 70), fill=(255, 255, 255), anchor="ma")
    # back cover blurb
    bx = int((bleed + 3) * dpi)
    blurb = BLURB.format(n=n) if BLURB else (f"Why is blood blue in an octopus? Who invented the microwave by accident? "
             f"{n} short, true stories behind the things you see every day. "
             "Perfect for curious minds, long trips and the bathroom shelf.")
    words, line, y = blurb.split(), "", int(2.2 * dpi)
    fb = f("SemiBold", 56)
    for w in words + [""]:
        t = (line + " " + w).strip()
        if not w or d.textlength(t, font=fb) > 4.4 * dpi:
            d.text((bx, y), line, font=fb, fill=(235, 235, 235), anchor="ma"); y += 80; line = w
        else:
            line = t
    # spine text only when KDP allows it (>= 79 pages)
    if pages >= 79:
        sp = Image.new("RGB", (int(9 * dpi), int(spine * dpi)), BG)
        ImageDraw.Draw(sp).text((sp.width // 2, sp.height // 2), TITLE.upper(), font=f("Bold", int(spine * dpi * 0.45)),
                                fill=(255, 255, 255), anchor="mm")
        im.paste(sp.rotate(-90, expand=True), (int((bleed + 6) * dpi), int(bleed * dpi)))
    im.save(D / "cover.pdf", resolution=dpi)
    im.resize((W // 6, H // 6)).save(D / "cover-preview.png")
    fr = im.crop((front_x, 0, W, H))  # Amazon search-result size check (160 px wide front)
    fr.resize((160, round(160 * fr.height / fr.width)), Image.LANCZOS).save(D / "cover-thumb160.png")
    return W, H


if __name__ == "__main__":
    groups = load_facts()
    n, pages = interior(groups)
    w, h = cover(n, pages)
    info = {"title": TITLE, "subtitle": SUB.format(n=n), "author": AUTHOR, "facts": n, "pages": pages,
            "trim": "6x9", "paper": "white", "cover_px": [w, h], "price_usd": 9.99}
    (D / "info.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(info)
