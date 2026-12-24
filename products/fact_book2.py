"""KDP paperback "Why Does That Happen?": 6x9 interior PDF plus two full-wrap covers.

The text is book prose in products/book2_text/part*.md (edited from the video scripts, which stay untouched), the 20
line diagrams are in products/book2_text/figures.py. This file only sets the type: contents, running heads, numbered
references after every story, index. Launch day 2027-07-11; until then this builds the stockpile.
Run: python products/fact_book2.py -> products/out/fact-book-2/{interior,cover,cover-b}.pdf, info.json, cover-compare-160.png

Text format: "# Part", "> part intro", "@@ id | Title", "@index a; b", paragraphs, "## heading", "{fig name}",
"@refs" then "- reference | o" (o = the source was opened and the passage that supports the story was read; not printed). What was opened, and what
happened to every reference of the first edition, is in products/book2_text/sources.json.
*word* is italic and [1] is a reference mark.
"""
import itertools, json, re, sys, unicodedata
from pathlib import Path
from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFont
import fact_book as fb
from common import OUT, FONTS

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "book2_text"))
from figures import FIGS, Pen, W as FIG_W  # noqa: E402

TITLE = "Why Does That Happen?"
SUB = "{n} True Stories About Your Brain, Your Body and the Things You Use Every Day"
AUTHOR = fb.AUTHOR
D = OUT / "fact-book-2"
BLURB = ("Can you remember something that never happened? How long would it take to fall through the Earth?\n{n} true stories, from the failed wallpaper that became Bubble Wrap to the "
         "experiments that shaped psychology, including the ones that did not hold up.\n"
         "With {d} diagrams, an index, and the sources listed after every story.")
PRICE = 9.99   # the lowest list price that still earns the 60% royalty; a 100-page book does not carry more
PW, PH, TOP, BOTTOM, INNER, OUTER = 6.0, 9.0, 0.95, 0.85, 0.85, 0.65     # inches
TW = PW - INNER - OUTER
SIZE, LEAD = 12, 15.2 / 72
REF_FOOT = 0.3    # inches the small type of the sources may reach below the text
MIN_START = 2.7   # a story starts on the current page only if this many inches are left


def smart(s):
    s = re.sub(r'(^|[\s(\[])"', r"\1“", s)
    s = s.replace('"', "”")
    s = re.sub(r"(^|[\s(“])'", r"\1‘", s)
    return s.replace("'", "’")


def load():
    """[{title, intro, stories: [{id, title, index, blocks: [(kind, text)], refs: [(text, status)]}]}]"""
    parts = []
    for f in sorted((HERE / "book2_text").glob("part*.md")):
        part, story, refs = None, None, False
        for raw in f.read_text(encoding="utf-8").split("\n"):
            t = raw.strip()
            if not t:
                continue
            if t.startswith("# "):
                part = {"title": smart(t[2:]), "intro": "", "stories": []}; parts.append(part)
            elif t.startswith("> "):
                part["intro"] = smart(t[2:])
            elif t.startswith("@@ "):
                sid, title = [x.strip() for x in t[3:].split("|", 1)]
                story, refs = {"id": sid, "title": smart(title), "index": [], "blocks": [], "refs": []}, False
                part["stories"].append(story)
            elif t.startswith("@index "):
                story["index"] = [smart(x.strip()) for x in t[7:].split(";") if x.strip()]
            elif t == "@refs":
                refs = True
            elif refs:
                txt, status = t[2:].rsplit("|", 1)
                story["refs"].append((smart(txt.strip()), status.strip()))
            elif t.startswith("## "):
                story["blocks"].append(("h", smart(t[3:])))
            elif t.startswith("{fig "):
                story["blocks"].append(("fig", t[5:-1]))
            else:
                story["blocks"].append(("p", smart(t)))
    return parts


def words(story):
    return sum(len(t.split()) for k, t in story["blocks"] if k == "p")


class Book(FPDF):
    def __init__(self):
        super().__init__(unit="in", format=(PW, PH))
        self.set_auto_page_break(False)
        self.set_margins(0, 0, 0)
        self.set_title(TITLE); self.set_author(AUTHOR)
        for style, name in (("", "Regular"), ("I", "Italic"), ("B", "SemiBold")):
            self.add_font("serif", style, str(FONTS / f"CrimsonText-{name}.ttf"))
        self.add_font("sans", "", str(FONTS / "Inter-SemiBold.otf"))
        self.heads, self.text_of, self.after = {}, {}, ""

    # -- page geometry
    @property
    def left(self):
        return INNER if self.page_no() % 2 else OUTER

    def new_page(self, head=""):
        self.add_page(); self.cy = TOP; self.heads[self.page_no()] = head; self.text_of[self.page_no()] = ""

    def goto(self, page):
        """Back to an earlier page. fpdf2 only writes a font change it thinks is new, so force one on this page."""
        self.page = page
        self.set_font("sans", "", 5); self.set_font("serif", "", 6)

    def room(self):
        return PH - BOTTOM - self.cy

    def put(self, x, y, s, style="", size=SIZE, color=0, family="serif"):
        self.set_font(family, style, size); self.set_text_color(color); self.text(x, y, s)

    # -- line breaking: least total squared slack over the paragraph, so gaps between words stay even
    def tokens(self, text, size):
        """Words as lists of (style, string) runs; styles '', 'I', 'S' (raised reference number)."""
        out, italic = [], False
        for w in text.split():
            runs = []
            for piece in re.split(r"(\*|\[\d+\])", w):
                if piece == "*":
                    italic = not italic
                elif re.fullmatch(r"\[\d+\]", piece or ""):
                    sep = "," if runs and runs[-1][0] == "S" else ""
                    runs.append(("S", sep + piece[1:-1]))
                elif piece:
                    runs.append(("I" if italic else "", piece))
            out.append(runs)
        return out

    def run_w(self, st, s, size):
        self.set_font("serif", "I" if st == "I" else "", size * 0.66 if st == "S" else size)
        return self.get_string_width(s)

    def breaks(self, text, width, size, indent=0.0):
        toks = self.tokens(text, size)
        ws = [sum(self.run_w(st, s, size) for st, s in t) for t in toks]
        self.set_font("serif", "", size); sp = self.get_string_width(" ")
        n, best, prev = len(ws), [0.0] + [1e18] * len(ws), [0] * (len(ws) + 1)
        for j in range(1, n + 1):
            tot = -sp
            for i in range(j - 1, -1, -1):
                tot += ws[i] + sp
                avail = width - (indent if i == 0 else 0)
                gaps = max(1, j - i - 1)
                if tot > avail + gaps * sp * 0.14:                 # may squeeze a little
                    break
                slack = (avail - tot) / gaps
                cost = 0 if (j == n and slack >= 0) else (slack / sp) ** 2 * 10 + (20 if gaps < 3 else 0)
                if j == n and j - i == 1 and i > 0:
                    cost += 8                                       # avoid one-word last lines
                if best[i] + cost < best[j]:
                    best[j], prev[j] = best[i] + cost, i
        cuts, j = [], n
        while j > 0:
            cuts.append((prev[j], j)); j = prev[j]
        return toks, ws, sp, cuts[::-1]

    def draw_line(self, x, y, toks, ws, sp, a, b, width, size, justify, color=0, log=True):
        gap = sp
        if b - a > 1:
            free = (width - sum(ws[a:b])) / (b - a - 1)
            if justify or free < sp:
                gap = free
        for k in range(a, b):
            for i, (st, s) in enumerate(toks[k]):
                last = i == len(toks[k]) - 1 and k < b - 1
                sz = size * 0.66 if st == "S" else size
                self.put(x, y - (size * 0.33 / 72 if st == "S" else 0), s + (" " if last else ""), "I" if st == "I" else "", sz, color)
                x += self.run_w(st, s, size)
                self.text_of[self.page_no()] += s if log and st != "S" else ""
            self.text_of[self.page_no()] += " " if log else ""
            x += gap

    def para(self, text, head, size=SIZE, lead=LEAD, indent=0.0, justify=True, color=0, hang=0.0, tail=0.0, foot=0.0, log=True):
        """Sets a paragraph; never leaves one line alone at the foot or the top of a page. `tail` inches must fit after
        it (the sources of a story): if they do not, its last two lines go over with them. `foot` lowers the margin."""
        toks, ws, sp, cuts = self.breaks(text, TW - hang, size, indent)
        i, n = 0, len(cuts)
        while i < n:
            fit = int((self.room() + foot) / lead + 1e-6)
            left = n - i
            if tail and i == 0 and fit >= left and self.room() - left * lead < tail:
                if n >= 4:
                    fit = n - 2
                elif self.after == "p":
                    self.new_page(head); continue
            if fit < left:
                if left - fit < 2:
                    fit = left - 2
                if fit < 2 or (i == 0 and fit < 2):
                    self.new_page(head); continue
            take = min(fit, left)
            for k in range(i, i + take):
                a, b = cuts[k]
                ind = indent if k == 0 else 0
                self.cy += lead
                self.draw_line(self.left + hang + ind, self.cy - lead * 0.25, toks, ws, sp, a, b, TW - hang - ind, size, justify and k < n - 1, color, log)
            i += take
            if i < n:
                self.new_page(head)

    def balanced(self, text, width):
        """Lines in the current font, as few as possible and of similar length."""
        ws = text.split()
        for k in range(1, len(ws) + 1):
            best = None
            for cut in itertools.combinations(range(1, len(ws)), k - 1):
                c = (0, *cut, len(ws))
                ls = [" ".join(ws[a:b]) for a, b in zip(c, c[1:])]
                m = max(self.get_string_width(x) for x in ls)
                if m <= width and (best is None or m < best[0]):
                    best = (m, ls)
            if best:
                return best[1]
        return ws

    def heading(self, text, size, lead, before, after, need, head, style="B"):
        self.set_font("serif", style, size)
        out = self.balanced(text, TW)
        gap = before if self.cy > TOP + 0.01 else 0
        if self.room() < gap + len(out) * lead + after + need:
            self.new_page(head); gap = 0
        self.cy += gap
        for ln in out:
            self.cy += lead
            self.put(self.left, self.cy - lead * 0.25, ln, style, size)
            self.text_of[self.page_no()] += ln + " "
        self.cy += after

    def figure(self, name, head):
        h, cap, fn = FIGS[name]
        self.set_font("serif", "I", 9.5)
        lines = self.balanced(smart(cap), FIG_W - 0.2)          # no lonely word on the last line
        total = 0.16 + h + 0.1 + len(lines) * 0.17 + 0.16
        if self.room() < total:
            return False
        self.cy += 0.16
        fn(Pen(self, self.left + (TW - FIG_W) / 2, self.cy))
        self.set_line_width(0.01); self.set_draw_color(0); self.set_dash_pattern()
        self.cy += h + 0.1
        for ln in lines:
            self.cy += 0.17
            self.set_font("serif", "I", 9.5)
            self.put(self.left + (TW - self.get_string_width(ln)) / 2, self.cy - 0.04, ln, "I", 9.5, 40)
        self.cy += 0.16
        return True


def centered(pdf, y, s, style, size, color=0):
    pdf.set_font("serif", style, size)
    pdf.put((PW - pdf.get_string_width(s)) / 2, y, s, style, size, color)


def index_key(term):
    """The words to look for in the story: after "=", or the part before a comma or bracket, without a plural s."""
    k = term.split("=")[-1] if "=" in term else re.split(r"[,(]", term)[0]
    k = k.strip().lower()
    return k[:-1] if k.endswith("s") and not k.endswith("ss") else k


def fold(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower().lstrip("‘“")


FRONT = ("Before you start",
         ["This is a book for dipping into. Each story stands alone, and most take between one minute and five. You can "
          "begin in the middle, or keep it in the room where you have a few minutes to yourself.",
          "The stories come in four kinds. The first part is about ordinary objects, most of which failed before they "
          "worked. The second looks at the ground, the sky and the Moon. The third follows what your own body and brain are "
          "doing. The last retells famous experiments and says what became of them, because several of the best known have "
          "not aged well.",
          "The small numbers in the text point to the sources at the end of each story. Where researchers disagree, or a "
          "study was small, the story says so. Every source was opened and checked against the text in "
          "December 2026. For research papers that usually means the published summary, and for older studies often a later "
          "paper or an encyclopedia article that describes them, which is then the one listed. Good tales about inventors tend to improve each time they are told. Many "
          "of the ones here go back to the inventors themselves, so enjoy the details with a pinch of salt.",
          "The parts about health describe what happens in most people. They are not medical advice, and nothing in "
          "them should be tried as an experiment. If something worries you, ask a doctor."])


def toc_place(rows):
    """[(page offset, y)] for [(is_part)] contents rows, so the page count is known before the pages are."""
    out, page, y = [], 0, TOP + 0.46
    for is_part in rows:
        extra = 0.12 if is_part and y > TOP + 0.6 else 0
        if PH - BOTTOM - y < extra + 0.212 * (2.5 if is_part else 1):
            page, y, extra = page + 1, TOP, 0
        y += extra + 0.212
        out.append((page, y))
    return out


def interior(parts):
    pdf = Book()
    n = sum(len(p["stories"]) for p in parts)
    # 1 title, 2 copyright, 3+ contents, then the note to the reader
    pdf.new_page()
    y = 2.9
    for ln in ("Why Does That", "Happen?"):
        centered(pdf, y, ln, "B", 34); y += 0.56
    pdf.set_line_width(0.012); pdf.set_draw_color(0); pdf.line(PW / 2 - 0.5, y - 0.12, PW / 2 + 0.5, y - 0.12)
    y += 0.32
    for ln in (f"{n} True Stories About Your Brain, Your Body", "and the Things You Use Every Day"):
        centered(pdf, y, ln, "I", 14); y += 0.26
    centered(pdf, 7.9, AUTHOR, "", 13)
    pdf.new_page(); y = 6.3
    for ln in (TITLE, f"Copyright © 2027 {AUTHOR}. All rights reserved.", "",
               "No part of this book may be reproduced without permission,", "except for short quotations in a review.", "",
               "Product and company names belong to their owners. This book is not", "connected with or approved by any of them.", "",
               "The information about health is general and does not replace", "the advice of a doctor.", "",
               "Set in Crimson Text and Inter, both under the SIL Open Font License."):
        pdf.put(pdf.left, y, ln, "", 9.5, 40); y += 0.165
    rows = [x for p in parts for x in [True] + [False] * len(p["stories"])] + [False]   # + index
    toc_pages = toc_place(rows)[-1][0] + 1
    for _ in range(toc_pages):
        pdf.new_page("Contents")
    pdf.new_page("Before you start")
    pdf.heading(FRONT[0], 21, 0.36, 0, 0.16, 0, "")
    for i, t in enumerate(FRONT[1]):
        pdf.para(t, "", indent=0.2 if i else 0)

    toc, index, missing, openers = [], {}, [], {1, 2}
    for num, part in enumerate(parts, 1):
        pdf.new_page(); openers.add(pdf.page_no()); toc.append((part["title"], pdf.page_no(), True))
        centered(pdf, 2.75, f"Part {['One', 'Two', 'Three', 'Four'][num - 1]}", "I", 15, 60)
        pdf.set_font("serif", "B", 26)
        y = 3.3
        for ln in pdf.balanced(part["title"], 4.3):
            centered(pdf, y, ln, "B", 26); y += 0.43
        tries = [pdf.breaks(part["intro"], w / 10, 12.5) for w in range(31, 42)]
        wide = lambda t, k: sum(t[1][t[3][k][0]:t[3][k][1]]) + t[2] * (t[3][k][1] - t[3][k][0] - 1)
        toks, ws, sp, cuts = max(tries, key=lambda t: wide(t, -1) / wide(t, 0))    # no lonely word on the last line
        y += 0.15
        for a, b in cuts:
            wd = sum(ws[a:b]) + sp * (b - a - 1)
            pdf.draw_line((PW - wd) / 2, y, toks, ws, sp, a, b, wd, 12.5, False); y += 0.235
        first = True
        for s in part["stories"]:
            head = s["title"]
            if first or pdf.room() < MIN_START:
                pdf.new_page(head)
            else:
                pdf.cy += 0.3
            first = False
            pdf.heading(s["title"], 21, 0.35, 0, 0.12, 1.2, head)
            start = pdf.page_no(); toc.append((s["title"], start, False))
            waiting, fresh, blocks, pdf.after = [], True, s["blocks"], ""
            tail = 0.2 + max(2, sum(len(pdf.breaks(t, TW - 0.22, 9)[3]) for t, _ in s["refs"])) * 0.155 - REF_FOOT
            for bi, (kind, t) in enumerate(blocks):
                if kind == "p":
                    pdf.para(t, head, indent=0 if fresh else 0.2, tail=min(tail, 1.2) if bi == len(blocks) - 1 else 0); fresh = False
                elif kind == "h":
                    pdf.heading(t, 13.5, 0.25, 0.17, 0.03, 3 * LEAD, head); fresh = True
                elif not pdf.figure(t, head):                # does not fit here: goes to the top of the next page
                    waiting.append((t, pdf.page_no())); continue
                if waiting and pdf.page_no() > waiting[0][1] and kind == "p":
                    if pdf.figure(waiting[0][0], head):
                        waiting.pop(0)
                pdf.after = kind
            for t, _ in waiting:
                if not pdf.figure(t, head):
                    pdf.new_page(head); assert pdf.figure(t, head), t
            if pdf.room() + REF_FOOT < 0.18 + 0.155 * 2:
                pdf.new_page(head)
            pdf.cy += 0.13
            pdf.set_line_width(0.0105); pdf.set_draw_color(120); pdf.line(pdf.left, pdf.cy, pdf.left + 0.9, pdf.cy)
            pdf.cy += 0.05
            for i, (r, _) in enumerate(s["refs"], 1):
                toks, ws, sp, cuts = pdf.breaks(r, TW - 0.22, 9)
                if pdf.room() + REF_FOOT < len(cuts) * 0.155:
                    pdf.new_page(head)
                pdf.put(pdf.left, pdf.cy + 0.155 * 0.75, f"{i}.", "", 9, 40)
                pdf.para(r, head, 9, 0.155, justify=False, color=40, hang=0.22, foot=REF_FOOT, log=False)
            for ti, term in enumerate(s["index"]):
                key = index_key(term)
                pages = {p for p in range(start, pdf.page_no() + 1)
                         if re.search(r"\b" + re.escape(fold(key)), fold(pdf.text_of[p]))}
                if not pages:
                    missing.append((s["id"], term)); pages = {start}
                if ti == 0:                                          # the subject of the story: from its first page
                    pages.add(start)
                index.setdefault(term.split("=")[0].strip(), set()).update(pages)

    assert not missing, f"index terms not found in their story: {missing}"
    # index, two columns
    pdf.new_page("Index"); toc.append(("Index", pdf.page_no(), False))
    pdf.heading("Index", 21, 0.36, 0, 0.12, 0, "")
    col, top, y, letter = 0, pdf.cy, pdf.cy, ""
    cw = (TW - 0.25) / 2
    for term in sorted(index, key=fold):
        pages = sorted(index[term]); spans = []
        for p in pages:
            if spans and p == spans[-1][1] + 1:
                spans[-1][1] = p
            else:
                spans.append([p, p])
        txt = term + ", " + ", ".join(str(a) if a == b else f"{a}–{b}" for a, b in spans)
        pdf.set_font("serif", "", 9.5); lines, cur = [], ""
        for w in txt.split():
            t = (cur + " " + w).strip()
            if pdf.get_string_width(t) > cw - (0.12 if lines else 0) and cur:
                lines.append(cur); cur = w
            else:
                cur = t
        lines.append(cur)
        gap = 0.09 if letter and fold(term)[0] != letter else 0
        letter = fold(term)[0]
        if y + gap + len(lines) * 0.165 > PH - BOTTOM:
            col, y, gap = col + 1, top, 0
            if col == 2:
                pdf.new_page("Index"); col, top, y = 0, TOP, TOP
        y += gap
        for i, ln in enumerate(lines):
            y += 0.165
            pdf.put(pdf.left + col * (cw + 0.25) + (0.12 if i else 0), y, ln, "", 9.5)
    if pdf.page_no() % 2:                                    # KDP prints an even number of pages: useful, not blank
        pdf.new_page("Things to look up")
        pdf.heading("Things to look up", 21, 0.36, 0, 0.1, 0, "")
        pdf.para("A page for the questions this book left you with.", "")
        y = pdf.cy + 0.45
        pdf.set_draw_color(150); pdf.set_line_width(0.0105)
        while y < PH - BOTTOM:
            pdf.line(pdf.left, y, pdf.left + TW, y); y += 0.36
    last = pdf.page_no()

    # contents
    pdf.goto(3); pdf.cy = TOP
    pdf.heading("Contents", 21, 0.36, 0, 0.1, 0, "")
    for (label, p, is_part), (off, y) in zip(toc, toc_place(rows)):
        if pdf.page != 3 + off:
            pdf.goto(3 + off)
        pdf.cy = y
        st, size = ("B", 12) if is_part else ("", 11)
        x = pdf.left + (0 if is_part else 0.15)
        pdf.put(x, pdf.cy, label, st, size); lw = pdf.get_string_width(label)
        num = str(p); nw = pdf.get_string_width(num)
        pdf.put(pdf.left + TW - nw, pdf.cy, num, st, size)
        assert x + lw + nw + 0.2 < pdf.left + TW, label
        if not is_part:                                      # dot leaders
            pdf.set_font("serif", "", size); dw = pdf.get_string_width(".") * 2
            dx = pdf.left + TW - nw - 0.08 - dw
            while dx > x + lw + 0.08:
                pdf.put(dx, pdf.cy, ".", "", size, 110); dx -= dw
    # running heads and page numbers
    for p in range(1, last + 1):
        if p in openers:
            continue
        pdf.goto(p)
        even, head = p % 2 == 0, pdf.heads[p]
        pdf.set_font("serif", "I", 10)
        txt = TITLE if even else head
        assert pdf.get_string_width(txt) < TW - 0.5, txt
        num = str(p)
        if even:
            pdf.put(pdf.left, 0.62, num, "", 10, 60); pdf.set_font("serif", "I", 10)
            pdf.put(pdf.left + TW - pdf.get_string_width(txt), 0.62, txt, "I", 10, 60)
        else:
            pdf.put(pdf.left, 0.62, txt, "I", 10, 60); pdf.set_font("serif", "", 10)
            pdf.put(pdf.left + TW - pdf.get_string_width(num), 0.62, num, "", 10, 60)
    pdf.page = last
    D.mkdir(parents=True, exist_ok=True)
    pdf.output(str(D / "interior.pdf"))
    return n, last, len(index)


# ---------------------------------------------------------------- covers
def art_tunnel(im, box):
    """Cover A: a small figure falling into a tunnel through a cut-open Earth."""
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(im)
    cx, w = (x0 + x1) // 2, x1 - x0
    r = int(w * 0.72); cy = y0 + int((y1 - y0) * 0.24) + r
    for k, col in ((1.0, (68, 153, 116)), (0.955, (226, 122, 63)), (0.72, (236, 156, 62)), (0.47, (247, 197, 72)), (0.24, (255, 241, 190))):
        d.ellipse([cx - r * k, cy - r * k, cx + r * k, cy + r * k], fill=col)
    tw = int(w * 0.085)
    d.rectangle([cx - tw, cy - r - 8, cx + tw, y1 + 400], fill=(17, 24, 48))
    # the falling figure: arms and legs dragged upward by the fall
    s, fx, fy, tilt = w * 0.049, cx, cy - r * 0.6, 0.28
    white, lw = (255, 255, 255), int(w * 0.018)
    import math
    at = lambda x, y: (fx + s * (x * math.cos(tilt) - y * math.sin(tilt)), fy + s * (x * math.sin(tilt) + y * math.cos(tilt)))
    hx, hy = at(0, -1.55)
    d.ellipse([hx - s * 0.46, hy - s * 0.46, hx + s * 0.46, hy + s * 0.46], fill=white)
    for limb in ([(0, -0.9), (0, 0.55)], [(0, -0.7), (-0.75, -0.95), (-0.95, -1.8)], [(0, -0.7), (0.75, -0.95), (0.95, -1.8)],
                 [(0, 0.55), (-0.75, 0.85), (-1.15, 0.2)], [(0, 0.55), (0.6, 1.15), (1.15, 0.75)]):
        pts = [at(*q) for q in limb]
        d.line(pts, fill=white, width=lw)
        for px, py in pts:
            d.ellipse([px - lw / 2, py - lw / 2, px + lw / 2, py + lw / 2], fill=white)


def art_zipper(im, box):
    """Cover B: an ordinary zipper pulled open on a night sky."""
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(im)
    w, h = x1 - x0, y1 - y0
    cx = (x0 + x1) // 2
    tip, half = y0 + int(h * 0.76), int(w * 0.33)
    edge = lambda y: half * max(0.0, (tip - y) / (tip - y0)) ** 0.62
    ys = range(y0, tip + 1, 4)
    d.polygon([(cx - edge(y), y) for y in ys] + [(cx + edge(y), y) for y in reversed(ys)], fill=(20, 28, 64))
    import random
    rnd = random.Random(4)
    for _ in range(70):
        y = rnd.uniform(y0 + 20, tip - 60); e = edge(y) - w * 0.05
        if e > 10:
            x, r = cx + rnd.uniform(-e, e), rnd.choice([3, 4, 6, 9])
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 244, 214))
    mr, my = int(w * 0.13), y0 + int(h * 0.27)
    d.ellipse([cx - mr, my - mr, cx + mr, my + mr], fill=(255, 214, 92))
    d.ellipse([cx - mr + mr * 0.55, my - mr - mr * 0.12, cx + mr + mr * 0.55, my + mr - mr * 0.12], fill=(20, 28, 64))
    tooth, th = int(w * 0.05), int(w * 0.026)
    steel, dark = (92, 98, 110), (58, 62, 72)
    y, side = y0 + th, 1
    while y < tip - th:                                       # teeth along both open edges
        for s in (-1, 1):
            e = edge(y)
            d.rounded_rectangle(sorted([cx + s * (e - tooth * 0.35), cx + s * (e + tooth)])[:1] + [y - th / 2] + sorted([cx + s * (e - tooth * 0.35), cx + s * (e + tooth)])[1:] + [y + th / 2], radius=5, fill=steel)
        y += int(th * 1.75)
    y = tip + int(w * 0.09)
    while y < y1 + 400:                                       # closed teeth below
        d.rounded_rectangle([cx - tooth, y - th / 2, cx + tooth * 0.25, y + th / 2], radius=5, fill=steel)
        d.rounded_rectangle([cx - tooth * 0.25, y + th * 0.85 - th / 2, cx + tooth, y + th * 0.85 + th / 2], radius=5, fill=dark)
        y += int(th * 1.75)
    sw, sh = int(w * 0.085), int(w * 0.17)                    # slider and pull tab
    d.rounded_rectangle([cx - sw, tip - sh * 0.45, cx + sw, tip + sh * 0.55], radius=int(sw * 0.35), fill=(206, 62, 48))
    d.rounded_rectangle([cx - sw * 0.42, tip + sh * 0.1, cx + sw * 0.42, tip + sh * 1.65], radius=int(sw * 0.3), fill=(164, 42, 34))
    d.rounded_rectangle([cx - sw * 0.17, tip + sh * 1.05, cx + sw * 0.17, tip + sh * 1.45], radius=int(sw * 0.15), fill=(247, 238, 220))


COVERS = {   # background, title colour, accent, small text, art, title lines
    "cover": ((17, 24, 48), (255, 255, 255), (255, 200, 70), (225, 230, 240), art_tunnel, ("WHY DOES", "THAT", "HAPPEN?")),
    "cover-b": ((247, 238, 220), (28, 32, 58), (206, 62, 48), (60, 62, 80), art_zipper, ("Why Does", "That", "Happen?")),
}


def cover(name, n, pages):
    bg, ink, accent, small, art, title = COVERS[name]
    dpi, bleed, spine = 300, 0.125, pages * fb.SPINE_IN_PER_PAGE
    W, H = fb.cover_size(pages)
    im = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(im)
    sans = lambda w, s: ImageFont.truetype(str(FONTS / f"Inter-{w}.otf"), s)
    serif = lambda s, st="SemiBold": ImageFont.truetype(str(FONTS / f"CrimsonText-{st}.ttf"), s)
    fx = int((bleed + 6 + spine) * dpi); cx = fx + 3 * dpi
    big = sans("Black", 278) if name == "cover" else serif(350)
    lead = 285 if name == "cover" else 318
    y = int((0.62 if name == "cover" else 0.36) * dpi)
    art_top = y + lead * 3 + (30 if name == "cover" else 400)
    front = Image.new("RGB", (6 * dpi + int(bleed * dpi), H), bg)
    art(front, (0, art_top, 6 * dpi, H - int(bleed * dpi)))
    if name == "cover-b":
        ImageDraw.Draw(front).rectangle([0, 0, front.width, art_top - 1], fill=bg)
    im.paste(front, (fx, 0)); d = ImageDraw.Draw(im)
    for ln in title:
        d.text((cx, y), ln, font=big, fill=ink, anchor="ma"); y += lead
    if name == "cover":                                       # subtitle on the dark sky, author on the ground
        d.text((cx, y + 40), f"{n} true stories about your brain, your", font=sans("Bold", 60), fill=accent, anchor="ma")
        d.text((cx, y + 118), "body and the things you use every day", font=sans("Bold", 60), fill=accent, anchor="ma")
        d.rectangle([fx, H - int((bleed + 0.62) * dpi), W, H], fill=bg)
        d.text((cx, H - int((bleed + 0.34) * dpi)), AUTHOR, font=sans("Bold", 64), fill=(255, 255, 255), anchor="mm")
    else:
        d.text((cx, y + 175), f"{n} true stories about your brain,", font=serif(98), fill=accent, anchor="mm")
        d.text((cx, y + 278), "your body and the things you use every day", font=serif(80), fill=accent, anchor="mm")
        d.text((fx + int(5.55 * dpi), H - int((bleed + 0.5) * dpi)), AUTHOR, font=serif(84), fill=ink, anchor="rm")
    # back cover
    bx, y = int((bleed + 0.7) * dpi), int(1.5 * dpi)
    d.text((bx, y), "Why does the tab stay on the can?", font=serif(100), fill=ink, anchor="ls"); y += 130
    fb_ = serif(66, "Regular")
    for para in BLURB.format(n=n, d=len(FIGS)).split("\n"):
        line = ""
        for w in para.split() + [""]:
            t = (line + " " + w).strip()
            if not w or d.textlength(t, font=fb_) > 4.6 * dpi:
                d.text((bx, y), line, font=fb_, fill=small, anchor="ls"); y += 88; line = w
            else:
                line = t
        y += 40
    d.rectangle([bx, y - 40, bx + 240, y - 32], fill=accent)
    if pages > 79:                                            # KDP prints spine text above 79 pages
        sp = Image.new("RGB", (9 * dpi, int(spine * dpi)), bg); s = ImageDraw.Draw(sp)
        size = int(min(spine - 2 * 0.0625, 0.2) * dpi * 0.92)
        s.text((int(0.55 * dpi), sp.height // 2), TITLE, font=sans("Bold", size), fill=ink, anchor="lm")
        s.text((sp.width - int(0.55 * dpi), sp.height // 2), AUTHOR, font=sans("SemiBold", int(size * 0.8)), fill=accent, anchor="rm")
        im.paste(sp.rotate(-90, expand=True), (int((bleed + 6) * dpi), int(bleed * dpi)))
    im.save(D / f"{name}.pdf", resolution=dpi, quality=93)
    im.resize((W // 4, H // 4), Image.LANCZOS).save(D / f"{name}-preview.png")
    trim = im.crop((fx, int(bleed * dpi), fx + 6 * dpi, H - int(bleed * dpi)))
    trim.resize((160, 240), Image.LANCZOS).save(D / f"{name}-thumb160.png")
    return W, H


def compare():
    """Both fronts at 160 px on white, as in a row of search results."""
    im = Image.new("RGB", (400, 280), "white")
    for i, name in enumerate(COVERS):
        im.paste(Image.open(D / f"{name}-thumb160.png"), (20 + i * 200, 20))
    im.save(D / "cover-compare-160.png")


def main():
    parts = load()
    n, pages, terms = interior(parts)
    for name in COVERS:
        w, h = cover(name, n, pages)
    compare()
    refs = [r for p in parts for s in p["stories"] for r in s["refs"]]
    info = {"title": TITLE, "subtitle": SUB.format(n=n), "author": AUTHOR, "stories": n,
            "words": sum(words(s) for p in parts for s in p["stories"]), "diagrams": len(FIGS), "references": len(refs),
            "references_opened": sum(st == "o" for _, st in refs), "index_terms": terms,
            "parts": {p["title"]: len(p["stories"]) for p in parts}, "pages": pages, "trim": "6x9", "paper": "white",
            "spine_in": round(pages * fb.SPINE_IN_PER_PAGE, 4), "cover_px": [w, h], "price_usd": PRICE,
            "blurb": BLURB.format(n=n, d=len(FIGS))}
    (D / "info.json").write_text(json.dumps(info, indent=1, ensure_ascii=False), encoding="utf-8")
    print(info)


if __name__ == "__main__":
    main()
