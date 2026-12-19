"""KDP paperback: large-print sudoku book (8.5x11 interior PDF + full wrap cover PDF).

Run: python products/sudoku.py  ->  products/out/sudoku/interior.pdf, cover.pdf, cover-preview.png, info.json
200 puzzles in 4 sections (Easy, Medium, Hard, Expert), 2 per page, solutions 6 per page at the back.
Every puzzle has exactly one solution (checked by the solver below). Grading: Easy/Medium are solvable with
naked + hidden singles only; Hard/Expert need more than singles. Seeded, so every build gives the same book.
KDP: 8.5x11 trim, no bleed inside, white paper, spine = pages * 0.002252 in, cover bleed 0.125 in, 300 dpi.
"""
import json, random, sys
from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFont
from common import OUT, FONTS

TITLE = "Large Print Sudoku"
SUB = "{n} Easy to Expert Puzzles for Adults and Seniors, One Solution Each, Solutions Included"
AUTHOR = "Big Brain Puzzles"
D = OUT / "sudoku"
BG, ACCENT = (20, 60, 110), (255, 196, 0)
SECTIONS = [("Easy", 50, 40), ("Medium", 50, 33), ("Hard", 50, 28), ("Expert", 50, 0)]  # name, count, target clues
ALL = 0x3FE  # bits 1..9
PEERS = [None] * 81
for i in range(81):  # build peers properly: row, column, box
    r, c = divmod(i, 9)
    s = {r * 9 + k for k in range(9)} | {k * 9 + c for k in range(9)} | \
        {(r // 3 * 3 + a) * 9 + c // 3 * 3 + b for a in range(3) for b in range(3)}
    PEERS[i] = sorted(s - {i})
UNITS = [[r * 9 + c for c in range(9)] for r in range(9)] + [[r * 9 + c for r in range(9)] for c in range(9)] + \
        [[(br * 3 + a) * 9 + bc * 3 + b for a in range(3) for b in range(3)] for br in range(3) for bc in range(3)]


def cands(g, i):
    m = ALL
    for p in PEERS[i]:
        if g[p]:
            m &= ~(1 << g[p])
    return m


def count(g, limit=2):
    """Number of solutions (stops at limit). MRV backtracking on a list of 81 ints (0 = empty)."""
    best, bm = -1, 0
    for i in range(81):
        if not g[i]:
            m = cands(g, i)
            if not m:
                return 0
            if best < 0 or bin(m).count("1") < bin(bm).count("1"):
                best, bm = i, m
                if bin(m).count("1") == 1:
                    break
    if best < 0:
        return 1
    n = 0
    for v in range(1, 10):
        if bm >> v & 1:
            g[best] = v
            n += count(g, limit - n)
            g[best] = 0
            if n >= limit:
                break
    return n


def solve(g, rnd=None):
    g = list(g)
    order = list(range(1, 10))

    def go():
        best, bm = -1, 0
        for i in range(81):
            if not g[i]:
                m = cands(g, i)
                if not m:
                    return False
                if best < 0 or bin(m).count("1") < bin(bm).count("1"):
                    best, bm = i, m
        if best < 0:
            return True
        vs = order[:]
        if rnd:
            rnd.shuffle(vs)
        for v in vs:
            if bm >> v & 1:
                g[best] = v
                if go():
                    return True
        g[best] = 0
        return False
    return g if go() else None


def singles_only(g):
    """True if naked + hidden singles alone solve the grid (our Easy/Medium grade)."""
    g = list(g)
    while 0 in g:
        moved = False
        for i in range(81):
            if not g[i]:
                m = cands(g, i)
                if m and m & (m - 1) == 0:
                    g[i] = m.bit_length() - 1; moved = True
        for u in UNITS:
            for v in range(1, 10):
                if v in (g[i] for i in u):
                    continue
                spots = [i for i in u if not g[i] and cands(g, i) >> v & 1]
                if len(spots) == 1:
                    g[spots[0]] = v; moved = True
        if not moved:
            return False
    return True


def make(rnd, target, need_singles):
    sol = solve([0] * 81, rnd)
    g = list(sol)
    cells = list(range(81)); rnd.shuffle(cells)
    for i in cells:
        if sum(1 for x in g if x) <= target:
            break
        keep = g[i]; g[i] = 0
        if count(list(g)) != 1 or (need_singles and not singles_only(g)):
            g[i] = keep
    return g, sol


def puzzles():
    rnd = random.Random(2027)
    out = []
    for name, n, target in SECTIONS:
        for k in range(n):
            while True:  # Hard/Expert must need more than singles, so the levels feel different
                g, s = make(rnd, target, name in ("Easy", "Medium"))
                if name in ("Easy", "Medium") or not singles_only(g):
                    break
            assert count(list(g)) == 1 and all(g[i] in (0, s[i]) for i in range(81))
            out.append((name, g, s))
    return out


def grid(pdf, x, y, size, g, font_size, given=None):
    cell = size / 9
    pdf.set_draw_color(0)
    for k in range(10):
        pdf.set_line_width(0.035 if k % 3 == 0 else 0.008)
        pdf.line(x, y + k * cell, x + size, y + k * cell)
        pdf.line(x + k * cell, y, x + k * cell, y + size)
    for i, v in enumerate(g):
        if v:
            r, c = divmod(i, 9)
            pdf.set_font("inter", "B" if given is None or given[i] else "", font_size)
            pdf.set_text_color(0 if given is None or given[i] else 110)
            pdf.set_xy(x + c * cell, y + r * cell)
            pdf.cell(cell, cell, str(v), align="C")
    pdf.set_text_color(0)


class Book(FPDF):
    def footer(self):
        if self.page_no() > 4:
            self.set_y(-0.6); self.set_font("inter", "", 10); self.set_text_color(120)
            self.cell(0, 0.2, str(self.page_no()), align="C"); self.set_text_color(0)


def interior(ps):
    pdf = Book(unit="in", format="letter")
    pdf.set_margins(0.75, 0.6, 0.75)
    pdf.set_auto_page_break(False)
    pdf.add_font("inter", "", str(FONTS / "Inter-SemiBold.otf"))
    pdf.add_font("inter", "B", str(FONTS / "Inter-Black.otf"))
    L = dict(new_x="LMARGIN", new_y="NEXT")
    pdf.add_page(); pdf.set_y(3.4); pdf.set_font("inter", "B", 40); pdf.multi_cell(0, 0.6, TITLE, align="C", **L)
    pdf.ln(0.2); pdf.set_font("inter", "", 16); pdf.multi_cell(0, 0.32, SUB.format(n=len(ps)), align="C", **L)
    pdf.set_y(9.0); pdf.multi_cell(0, 0.3, AUTHOR, align="C", **L)
    pdf.add_page(); pdf.set_y(8.6); pdf.set_font("inter", "", 10); pdf.set_text_color(90)
    pdf.multi_cell(0, 0.2, f"{TITLE}\nCopyright 2026 {AUTHOR}. All rights reserved.\n"
                   "Every puzzle in this book has exactly one solution.", **L)
    pdf.set_text_color(0)
    pdf.add_page(); pdf.set_font("inter", "B", 28); pdf.cell(0, 0.6, "How to play", **L); pdf.ln(0.2)
    pdf.set_font("inter", "", 16)
    for t in ["Fill every empty square with a number from 1 to 9.",
              "Each row must contain the numbers 1 to 9 once.",
              "Each column must contain the numbers 1 to 9 once.",
              "Each of the nine 3x3 boxes must contain the numbers 1 to 9 once.",
              "Every puzzle has exactly one solution. Solutions start after the last puzzle.",
              "Use a pencil, and look for the row, column or box with the fewest empty squares first."]:
        pdf.multi_cell(0, 0.36, "- " + t, **L); pdf.ln(0.12)
    pdf.add_page()  # blank left page so section 1 starts on the right
    size, x = 4.3, (8.5 - 4.3) / 2
    starts, num = {}, 0
    for name, *_ in SECTIONS:
        sec = [p for p in ps if p[0] == name]
        if pdf.page_no() % 2:
            pdf.add_page()
        pdf.add_page(); starts[name] = pdf.page_no()
        pdf.set_y(4.4); pdf.set_font("inter", "B", 44); pdf.cell(0, 0.8, name, align="C", **L)
        pdf.set_font("inter", "", 18); pdf.cell(0, 0.5, f"Puzzles {num + 1} to {num + len(sec)}", align="C", **L)
        for k in range(0, len(sec), 2):
            pdf.add_page()
            for j, (nm, g, _) in enumerate(sec[k:k + 2]):
                num += 1
                y0 = 0.55 + j * 5.05
                pdf.set_xy(0.75, y0); pdf.set_font("inter", "B", 16); pdf.cell(0, 0.35, f"Puzzle {num}  ({nm})")
                grid(pdf, x, y0 + 0.45, size, g, 26)
    if pdf.page_no() % 2:
        pdf.add_page()
    pdf.add_page(); sol_start = pdf.page_no()
    pdf.set_y(4.4); pdf.set_font("inter", "B", 44); pdf.cell(0, 0.8, "Solutions", align="C", **L)
    s_size = 2.85
    for k in range(0, len(ps), 6):
        pdf.add_page()
        for j, (nm, g, s) in enumerate(ps[k:k + 6]):
            cx, cy = 0.95 + (j % 2) * 3.75, 0.6 + (j // 2) * 3.4
            pdf.set_xy(cx, cy); pdf.set_font("inter", "B", 12); pdf.cell(0, 0.3, f"Puzzle {k + j + 1}")
            grid(pdf, cx, cy + 0.32, s_size, s, 14, given=g)
    while pdf.page_no() % 2:
        pdf.add_page()
    D.mkdir(parents=True, exist_ok=True)
    pdf.output(str(D / "interior.pdf"))
    return len(pdf.pages), {**starts, "Solutions": sol_start}


def cover(n, pages, sample):
    dpi, bleed, spine = 300, 0.125, pages * 0.002252
    W, H = int((2 * 8.5 + spine + 2 * bleed) * dpi), int((11 + 2 * bleed) * dpi)
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    f = lambda w, s: ImageFont.truetype(str(FONTS / f"Inter-{w}.otf"), s)
    front_x = int((bleed + 8.5 + spine) * dpi); cx = front_x + int(4.25 * dpi)
    d.rectangle([front_x, int(1.0 * dpi), W, int(1.1 * dpi)], fill=ACCENT)
    d.text((cx, int(1.45 * dpi)), "LARGE PRINT", font=f("Black", 150), fill=ACCENT, anchor="ma")
    d.text((cx, int(2.15 * dpi)), "SUDOKU", font=f("Black", 330), fill=(255, 255, 255), anchor="ma")
    d.text((cx, int(3.55 * dpi)), f"{n} PUZZLES  |  EASY TO EXPERT", font=f("Bold", 90), fill=(255, 255, 255), anchor="ma")
    gs = int(4.4 * dpi); gx, gy = cx - gs // 2, int(4.3 * dpi); cell = gs / 9  # sample grid as the illustration
    d.rectangle([gx, gy, gx + gs, gy + gs], fill=(255, 255, 255))
    for k in range(10):
        w = 14 if k % 3 == 0 else 4
        d.line([gx, gy + k * cell, gx + gs, gy + k * cell], fill=BG, width=w)
        d.line([gx + k * cell, gy, gx + k * cell, gy + gs], fill=BG, width=w)
    fn = f("Black", int(cell * 0.62))
    for i, v in enumerate(sample):
        if v:
            r, c = divmod(i, 9)
            d.text((gx + (c + 0.5) * cell, gy + (r + 0.5) * cell), str(v), font=fn, fill=BG, anchor="mm")
    d.text((cx, int(9.15 * dpi)), "Big numbers, easy on the eyes", font=f("SemiBold", 80), fill=ACCENT, anchor="ma")
    d.text((cx, int(10.2 * dpi)), AUTHOR, font=f("Bold", 75), fill=(255, 255, 255), anchor="ma")
    bx = int((bleed + 4.25) * dpi)
    blurb = (f"{n} sudoku puzzles printed big, two per page, with plenty of room to write. "
             "Four levels from a gentle warm-up to a real brain workout. Every puzzle has exactly one solution, "
             "and all solutions are at the back. A relaxing gift for puzzle lovers, seniors and anyone who wants "
             "to keep their mind sharp.")
    fb, line, y = f("SemiBold", 70), "", int(2.4 * dpi)
    for w in blurb.split() + [""]:
        t = (line + " " + w).strip()
        if not w or d.textlength(t, font=fb) > 6.2 * dpi:
            d.text((bx, y), line, font=fb, fill=(235, 235, 235), anchor="ma"); y += 100; line = w
        else:
            line = t
    if pages >= 79:
        sp = Image.new("RGB", (int(11 * dpi), int(spine * dpi)), BG)
        ImageDraw.Draw(sp).text((sp.width // 2, sp.height // 2), "LARGE PRINT SUDOKU", font=f("Bold", int(spine * dpi * 0.45)),
                                fill=(255, 255, 255), anchor="mm")
        im.paste(sp.rotate(-90, expand=True), (int((bleed + 8.5) * dpi), int(bleed * dpi)))
    im.save(D / "cover.pdf", resolution=dpi)
    im.resize((W // 6, H // 6)).save(D / "cover-preview.png")
    fr = im.crop((front_x, 0, W, H))
    fr.resize((160, round(160 * fr.height / fr.width)), Image.LANCZOS).save(D / "cover-thumb160.png")
    return W, H


if __name__ == "__main__":
    ps = puzzles()
    pages, starts = interior(ps)
    w, h = cover(len(ps), pages, ps[0][1])
    clues = {name: round(sum(sum(1 for v in g if v) for nm, g, _ in ps if nm == name) / cnt, 1) for name, cnt, _ in SECTIONS}
    info = {"title": TITLE, "subtitle": SUB.format(n=len(ps)), "author": AUTHOR, "puzzles": len(ps), "pages": pages,
            "avg_clues": clues, "sections": starts, "trim": "8.5x11", "paper": "white", "cover_px": [w, h],
            "price_usd": 9.99}
    (D / "info.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(info)
