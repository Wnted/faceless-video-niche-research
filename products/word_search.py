"""KDP paperback: large-print word search book (8.5x11 interior PDF + full wrap cover PDF).

Run: python products/word_search.py  ->  products/out/word-search/interior.pdf, cover.pdf, cover-preview.png, info.json
100 themed puzzles (products/ws_themes.py), 15x15 grid, one per page, answer key 4 per page at the back.
Puzzles 1-50: words go right, down and diagonally down. Puzzles 51-100: also backwards and up.
Checks: every word placed and found exactly once, no blocked (rude) word readable anywhere in the grid.
"""
import json, random
from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFont
from common import OUT, FONTS
from ws_themes import THEMES

TITLE = "Large Print Word Search"
SUB = "{n} Themed Puzzles for Adults and Seniors: Animals, Space, Food, History and More, Solutions Included"
AUTHOR = "Big Brain Puzzles"
D = OUT / "word-search"
BG, ACCENT = (24, 90, 70), (255, 196, 0)
N = 15
EASY_DIRS = [(0, 1), (1, 0), (1, 1)]
ALL_DIRS = EASY_DIRS + [(0, -1), (-1, 0), (-1, -1), (1, -1), (-1, 1)]
FILL = "AAABCDEEEEFGHIIIKLLMNNOOOPRRSSTTTUWY"  # no J/Q/X/Z/V filler, letter mix like English text
BLOCK = ["FUCK", "SHIT", "CUNT", "DICK", "COCK", "PISS", "TWAT", "SLUT", "WHORE", "FAG", "NIGGER", "NIGGA", "BITCH",
         "ARSE", "ASSHOLE", "WANK", "PORN", "SEX", "TITS", "BOOB", "RAPE", "NAZI", "PUSSY", "CRAP", "PENIS", "ANAL",
         "SPIC", "KIKE", "POOP", "FART", "BUTT"]


def lines(g):
    """Every straight line of the grid in all 8 directions, as strings."""
    out = []
    for r in range(N):
        out.append("".join(g[r]))
    for c in range(N):
        out.append("".join(g[r][c] for r in range(N)))
    for k in range(-N + 1, N):
        out.append("".join(g[r][r - k] for r in range(N) if 0 <= r - k < N))
        out.append("".join(g[r][k + N - 1 - r] for r in range(N) if 0 <= k + N - 1 - r < N))
    return out + [s[::-1] for s in out]


def place(words, dirs, rnd):
    for _ in range(200):
        g = [[""] * N for _ in range(N)]
        spots = {}
        ok = True
        for w in sorted(words, key=len, reverse=True):
            opts = [(r, c, dr, dc) for dr, dc in dirs for r in range(N) for c in range(N)
                    if 0 <= r + dr * (len(w) - 1) < N and 0 <= c + dc * (len(w) - 1) < N]
            rnd.shuffle(opts)
            best = None
            for r, c, dr, dc in opts:
                cells = [(r + dr * i, c + dc * i) for i in range(len(w))]
                if all(g[y][x] in ("", w[i]) for i, (y, x) in enumerate(cells)):
                    overlap = sum(g[y][x] == w[i] for i, (y, x) in enumerate(cells))
                    if overlap < len(w) and (best is None or overlap > best[0] or rnd.random() < 0.15):
                        best = (overlap, cells)
                        if overlap and rnd.random() < 0.5:
                            break
            if not best:
                ok = False; break
            for i, (y, x) in enumerate(best[1]):
                g[y][x] = w[i]
            spots[w] = best[1]
        if not ok:
            continue
        for _ in range(60):  # fill, then reject grids with a blocked word or a theme word found twice
            h = [[ch or rnd.choice(FILL) for ch in row] for row in g]
            ls = lines(h)
            # a blocked word may only appear inside a theme word (GRAPES holds RAPE), never made by filler letters
            if any(sum(s.count(b) for s in ls) > sum(w.count(b) + w[::-1].count(b) for w in words) for b in BLOCK):
                continue
            # each word exactly once (a palindrome shows up in both directions of the same line)
            if all(sum(s.count(w) for s in ls) == (2 if w == w[::-1] else 1) for w in words):
                return h, spots
    raise RuntimeError(f"could not place {words}")


def puzzles():
    rnd = random.Random(711)
    out = []
    for k, (theme, ws) in enumerate(THEMES[:100]):
        words = ws.split()
        assert len(set(words)) == len(words) and all(3 <= len(w) <= N and w.isalpha() for w in words), theme
        # no word inside another word of the same puzzle (it would be found twice)
        assert not any(a != b and (a in b or a[::-1] in b) for a in words for b in words), theme
        g, spots = place(words, EASY_DIRS if k < 50 else ALL_DIRS, rnd)
        out.append((theme, words, g, spots))
    return out


class Book(FPDF):
    def footer(self):
        if self.page_no() > 4:
            self.set_y(-0.6); self.set_font("inter", "", 10); self.set_text_color(120)
            self.cell(0, 0.2, str(self.page_no()), align="C"); self.set_text_color(0)


def draw(pdf, x, y, cell, g, fs, mark=None):
    pdf.set_font("inter", "B", fs)
    for r in range(N):
        for c in range(N):
            hit = mark is None or (r, c) in mark
            pdf.set_text_color(0 if hit else 185)
            pdf.set_xy(x + c * cell, y + r * cell); pdf.cell(cell, cell, g[r][c], align="C")
    pdf.set_text_color(0)


def interior(ps):
    pdf = Book(unit="in", format="letter")
    pdf.set_margins(0.75, 0.6, 0.75)
    pdf.set_auto_page_break(False)
    pdf.add_font("inter", "", str(FONTS / "Inter-SemiBold.otf"))
    pdf.add_font("inter", "B", str(FONTS / "Inter-Black.otf"))
    L = dict(new_x="LMARGIN", new_y="NEXT")
    pdf.add_page(); pdf.set_y(3.4); pdf.set_font("inter", "B", 38); pdf.multi_cell(0, 0.6, TITLE, align="C", **L)
    pdf.ln(0.2); pdf.set_font("inter", "", 15); pdf.multi_cell(0, 0.3, SUB.format(n=len(ps)), align="C", **L)
    pdf.set_y(9.0); pdf.multi_cell(0, 0.3, AUTHOR, align="C", **L)
    pdf.add_page(); pdf.set_y(8.6); pdf.set_font("inter", "", 10); pdf.set_text_color(90)
    pdf.multi_cell(0, 0.2, f"{TITLE}\nCopyright 2026 {AUTHOR}. All rights reserved.", **L); pdf.set_text_color(0)
    pdf.add_page(); pdf.set_font("inter", "B", 28); pdf.cell(0, 0.6, "How to play", **L); pdf.ln(0.2)
    pdf.set_font("inter", "", 16)
    for t in ["Find every word from the list in the grid and circle it.",
              "In puzzles 1 to 50, words run left to right, top to bottom, or diagonally down.",
              "From puzzle 51 on, words can also run backwards, upwards and diagonally up.",
              "Letters can be shared by two words.",
              "All answers are at the back of the book."]:
        pdf.multi_cell(0, 0.36, "- " + t, **L); pdf.ln(0.12)
    pdf.add_page()
    cell = 0.44
    gx = (8.5 - N * cell) / 2
    for k, (theme, words, g, _) in enumerate(ps, 1):
        pdf.add_page()
        pdf.set_y(0.55); pdf.set_font("inter", "B", 24); pdf.cell(0, 0.5, f"{k}. {theme}", align="C", **L)
        pdf.set_draw_color(0); pdf.set_line_width(0.02)
        pdf.rect(gx - 0.1, 1.25 - 0.1, N * cell + 0.2, N * cell + 0.2)
        draw(pdf, gx, 1.25, cell, g, 19)
        pdf.set_font("inter", "B", 15)
        y0, colw = 1.25 + N * cell + 0.35, (8.5 - 1.5) / 3
        for i, w in enumerate(sorted(words)):
            pdf.set_xy(0.75 + (i % 3) * colw, y0 + (i // 3) * 0.36)
            pdf.cell(colw, 0.32, w, align="C")
    if pdf.page_no() % 2:
        pdf.add_page()
    pdf.add_page(); sol = pdf.page_no()
    pdf.set_y(4.4); pdf.set_font("inter", "B", 44); pdf.cell(0, 0.8, "Solutions", align="C", **L)
    sc = 0.21
    for k in range(0, len(ps), 4):
        pdf.add_page()
        for j, (theme, words, g, spots) in enumerate(ps[k:k + 4]):
            x, y = 0.85 + (j % 2) * 3.65, 0.6 + (j // 2) * 4.9
            pdf.set_xy(x, y); pdf.set_font("inter", "B", 12); pdf.cell(3.3, 0.3, f"{k + j + 1}. {theme}")
            mark = {p for cs in spots.values() for p in cs}
            draw(pdf, x, y + 0.4, sc, g, 10, mark)
            pdf.set_draw_color(200, 60, 60); pdf.set_line_width(0.012)
            for cs in spots.values():  # a line through each found word
                (r0, c0), (r1, c1) = cs[0], cs[-1]
                pdf.line(x + (c0 + 0.5) * sc, y + 0.4 + (r0 + 0.5) * sc, x + (c1 + 0.5) * sc, y + 0.4 + (r1 + 0.5) * sc)
    while pdf.page_no() % 2:
        pdf.add_page()
    D.mkdir(parents=True, exist_ok=True)
    pdf.output(str(D / "interior.pdf"))
    return len(pdf.pages), sol


def cover(n, pages, sample):
    dpi, bleed, spine = 300, 0.125, pages * 0.002252
    W, H = int((2 * 8.5 + spine + 2 * bleed) * dpi), int((11 + 2 * bleed) * dpi)
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    f = lambda w, s: ImageFont.truetype(str(FONTS / f"Inter-{w}.otf"), s)
    front_x = int((bleed + 8.5 + spine) * dpi); cx = front_x + int(4.25 * dpi)
    d.rectangle([front_x, int(1.0 * dpi), W, int(1.1 * dpi)], fill=ACCENT)
    d.text((cx, int(1.45 * dpi)), "LARGE PRINT", font=f("Black", 150), fill=ACCENT, anchor="ma")
    d.text((cx, int(2.15 * dpi)), "WORD SEARCH", font=f("Black", 230), fill=(255, 255, 255), anchor="ma")
    d.text((cx, int(3.25 * dpi)), f"{n} THEMED PUZZLES", font=f("Bold", 95), fill=(255, 255, 255), anchor="ma")
    theme, words, g, spots = sample
    m = 11  # a corner of the first puzzle, big, with one found word circled
    gs = int(4.6 * dpi); gx, gy = cx - gs // 2, int(4.05 * dpi); cell = gs / m
    d.rounded_rectangle([gx - 40, gy - 40, gx + gs + 40, gy + gs + 40], radius=60, fill=(255, 255, 255))
    fn = f("Black", int(cell * 0.6))
    hit = next((cs for cs in spots.values() if all(r < m and c < m for r, c in cs) and len(cs) >= 4), None)
    if hit:
        (r0, c0), (r1, c1) = hit[0], hit[-1]
        d.line([gx + (c0 + 0.5) * cell, gy + (r0 + 0.5) * cell, gx + (c1 + 0.5) * cell, gy + (r1 + 0.5) * cell],
               fill=ACCENT, width=int(cell * 0.8))
    for r in range(m):
        for c in range(m):
            d.text((gx + (c + 0.5) * cell, gy + (r + 0.5) * cell), g[r][c], font=fn, fill=BG, anchor="mm")
    d.text((cx, int(9.15 * dpi)), "Big letters, easy on the eyes", font=f("SemiBold", 80), fill=ACCENT, anchor="ma")
    d.text((cx, int(10.2 * dpi)), AUTHOR, font=f("Bold", 75), fill=(255, 255, 255), anchor="ma")
    bx = int((bleed + 4.25) * dpi)
    blurb = (f"{n} relaxing word search puzzles in big, clear letters, one full page each. Themes from the ocean "
             "and outer space to baking day, Ancient Egypt and Greek myths. The first half is gentle, the second half "
             "hides words backwards too. All solutions are at the back. A perfect gift for puzzle lovers and seniors.")
    fb, line, y = f("SemiBold", 70), "", int(2.4 * dpi)
    for w in blurb.split() + [""]:
        t = (line + " " + w).strip()
        if not w or d.textlength(t, font=fb) > 6.2 * dpi:
            d.text((bx, y), line, font=fb, fill=(235, 235, 235), anchor="ma"); y += 100; line = w
        else:
            line = t
    if pages >= 79:
        sp = Image.new("RGB", (int(11 * dpi), int(spine * dpi)), BG)
        ImageDraw.Draw(sp).text((sp.width // 2, sp.height // 2), "LARGE PRINT WORD SEARCH",
                                font=f("Bold", int(spine * dpi * 0.45)), fill=(255, 255, 255), anchor="mm")
        im.paste(sp.rotate(-90, expand=True), (int((bleed + 8.5) * dpi), int(bleed * dpi)))
    im.save(D / "cover.pdf", resolution=dpi)
    im.resize((W // 6, H // 6)).save(D / "cover-preview.png")
    fr = im.crop((front_x, 0, W, H))
    fr.resize((160, round(160 * fr.height / fr.width)), Image.LANCZOS).save(D / "cover-thumb160.png")
    return W, H


if __name__ == "__main__":
    ps = puzzles()
    pages, sol = interior(ps)
    w, h = cover(len(ps), pages, ps[0])
    info = {"title": TITLE, "subtitle": SUB.format(n=len(ps)), "author": AUTHOR, "puzzles": len(ps), "pages": pages,
            "words": sum(len(p[1]) for p in ps), "solutions_page": sol, "trim": "8.5x11", "paper": "white",
            "cover_px": [w, h], "price_usd": 9.99}
    (D / "info.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(info)
