"""The 20 line diagrams of "Why Does That Happen?", drawn as vectors straight into the PDF (sharp at any size).

Each entry in FIGS is (height in inches, caption, function). A function gets a Pen whose origin is the top left of a
W-inch wide box. Everything is black, white and two greys: the interior is printed in black ink.
"""
import math

W = 4.5
LIGHT, MID, DARK = 226, 200, 150            # KDP asks for at least a 10% grey (229 or darker)


class Pen:
    def __init__(self, pdf, x0, y0):
        self.p, self.x0, self.y0 = pdf, x0, y0

    def _style(self, w, color=0, fill=None, dash=None):
        self.p.set_line_width(max(w, 0.0105) if w else w)      # KDP: no line thinner than 0.75 pt / 0.01 in
        self.p.set_draw_color(color)
        self.p.set_dash_pattern(dash=dash[0], gap=dash[1]) if dash else self.p.set_dash_pattern()
        if fill is not None:
            self.p.set_fill_color(fill)

    def line(self, *pts, w=0.014, color=0, dash=None):
        self._style(w, color, dash=dash)
        self.p.polyline([(self.x0 + x, self.y0 + y) for x, y in pts], style="D")
        self.p.set_dash_pattern()

    def poly(self, *pts, fill=None, w=0.014, color=0):
        self._style(w, color, fill)
        self.p.polygon([(self.x0 + x, self.y0 + y) for x, y in pts], style="D" if fill is None else ("DF" if w else "F"))

    def rect(self, x, y, wd, h, fill=None, w=0.014, color=0):
        self._style(w, color, fill)
        self.p.rect(self.x0 + x, self.y0 + y, wd, h, style="D" if fill is None else ("DF" if w else "F"))

    def circle(self, cx, cy, r, fill=None, w=0.014, color=0, dash=None):
        self.ellipse(cx, cy, r, r, fill, w, color, dash)

    def ellipse(self, cx, cy, rx, ry, fill=None, w=0.014, color=0, dash=None):
        self._style(w, color, fill, dash)
        self.p.ellipse(self.x0 + cx - rx, self.y0 + cy - ry, 2 * rx, 2 * ry, style="D" if fill is None else ("DF" if w else "F"))
        self.p.set_dash_pattern()

    def arc(self, cx, cy, r, a0, a1, w=0.014, color=0, n=40, dash=None, ry=None):
        """Angles in degrees, 0 = right, clockwise (y grows downward)."""
        pts = [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                cy + (ry or r) * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        self.line(*pts, w=w, color=color, dash=dash)
        return pts

    def arrow(self, *pts, w=0.016, color=0, head=0.085, dash=None):
        self.line(*pts, w=w, color=color, dash=dash)
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        a = math.atan2(y2 - y1, x2 - x1)
        tri = [(x2 + 0.01 * math.cos(a), y2 + 0.01 * math.sin(a))] + [
            (x2 - head * math.cos(a + s * 0.42), y2 - head * math.sin(a + s * 0.42)) for s in (-1, 1)]
        self.poly(*tri, fill=color, w=0.004, color=color)

    def text(self, x, y, s, size=8.5, align="l", italic=False, color=0, font="sans"):
        """y is the middle of the line. align l / c / r. Several lines with \\n."""
        p = self.p
        p.set_font("serif" if italic else font, "I" if italic else "", size + (1.5 if italic else 0))
        p.set_text_color(color)
        lines = s.split("\n")
        lead = size * 1.22 / 72
        y -= lead * (len(lines) - 1) / 2
        for ln in lines:
            wd = p.get_string_width(ln)
            xx = x - (wd / 2 if align == "c" else wd if align == "r" else 0)
            p.text(self.x0 + xx, self.y0 + y + size * 0.35 / 72, ln)
            y += lead
        p.set_text_color(0)

    def label(self, x, y, s, tx, ty, align="l", size=8.5):
        """Text at (x, y) with a thin leader to the thing at (tx, ty)."""
        self.p.set_font("sans", "", size)
        wd = max(self.p.get_string_width(t) for t in s.split("\n"))
        sx = x - 0.05 if (align == "l" and tx < x) else x + wd + 0.05 if align == "l" else \
            x + 0.05 if tx > x else x - wd - 0.05
        if align == "c":
            sx = x
            y0 = y + (0.12 if ty > y else -0.12) * len(s.split("\n"))
        else:
            y0 = y
        self.line((sx, y0), (tx, ty), w=0.007, color=70)
        self.text(x, y, s, size, align)


def zipper(d):
    cx, step = 1.55, 0.2
    d.poly((0.35, 0.05), (cx, 0.05), (cx, 2.6), (0.35, 2.6), fill=LIGHT, w=0)
    d.poly((cx, 0.05), (2.75, 0.05), (2.75, 2.6), (cx, 2.6), fill=LIGHT, w=0)
    d.poly((cx - 0.62, 0.05), (cx - 0.02, 1.02), (cx + 0.02, 1.02), (cx + 0.62, 0.05), fill=255, w=0)

    def tooth(x, y, side, ang=0.0):
        c, s = math.cos(ang), math.sin(ang)
        base = [(0, -0.05), (0.15, -0.05), (0.2, -0.075), (0.27, -0.05), (0.27, 0.05), (0.2, 0.075), (0.15, 0.05), (0, 0.05)]
        d.poly(*[(x + side * (px * c - py * s), y + px * s + py * c) for px, py in base], fill=255, w=0.011)
    for i in range(6):                                 # closed part, teeth interleaved
        y = 1.62 + i * step * 0.85
        tooth(cx - 0.2, y, 1); tooth(cx + 0.2, y + step * 0.42, -1)
    for i in range(5):                                 # open part, following the two edges
        t = i / 5
        y = 0.12 + i * 0.17
        off = 0.62 - (y - 0.05) * 0.62 / 0.97
        tooth(cx - off - 0.17, y, 1, 0.5); tooth(cx + off + 0.17, y, -1, 0.5)
    d.poly((cx - 0.42, 0.86), (cx + 0.42, 0.86), (cx + 0.42, 1.2), (cx + 0.24, 1.52), (cx - 0.24, 1.52), (cx - 0.42, 1.2), fill=MID, w=0.02)
    d.poly((cx - 0.12, 0.86), (cx + 0.12, 0.86), (cx, 1.2), fill=255, w=0.012)   # wedge
    d.poly((cx - 0.36, 0.9), (cx - 0.17, 0.9), (cx - 0.02, 1.27), (cx + 0.02, 1.27), (cx + 0.17, 0.9), (cx + 0.36, 0.9),
           (cx + 0.36, 1.18), (cx + 0.18, 1.5), (cx - 0.18, 1.5), (cx - 0.36, 1.18), fill=LIGHT, w=0.008)
    d.label(3.0, 0.3, "Open: the rows\nare apart", cx + 0.66, 0.3)
    d.label(3.0, 0.98, "The wedge parts\nthe teeth when the\nslider goes down", cx + 0.03, 1.02)
    d.label(3.0, 1.62, "The narrow end\npresses them\ntogether going up", cx + 0.21, 1.46)
    d.label(3.0, 2.27, "Closed: each tooth\nis held by the two\nopposite it", cx + 0.24, 2.27)


def postit(d):
    for x0, title, name in ((0.1, "Ordinary tape", "tape"), (2.4, "Sticky note", "note")):
        gap = 0.18 if x0 < 1 else 0.34
        d.text(x0 + 1.0, 0.1, title, 9.5, "c")
        if x0 < 1:
            d.rect(x0, 0.48, 2.0, gap, fill=DARK)
        else:                                          # spheres hang from the note, only the largest reach the paper
            for i, r in enumerate((0.11, 0.17, 0.09, 0.12, 0.17, 0.1, 0.13, 0.17, 0.08, 0.12)):
                d.circle(x0 + 0.12 + i * 0.195, 0.48 + r, r * 0.93, fill=DARK, w=0.008)
        d.rect(x0, 0.3, 2.0, 0.18, fill=255); d.text(x0 + 1.0, 0.39, name, 7.5, "c")
        d.rect(x0, 0.48 + gap, 2.0, 0.3, fill=LIGHT); d.text(x0 + 1.0, 0.63 + gap, "paper", 7.5, "c")
    d.text(1.1, 1.38, "A smooth film touches\nthe paper everywhere.", 8.5, "c")
    d.text(3.4, 1.38, "Only the largest spheres\ntouch it, and only at a point.", 8.5, "c")


def qr(d):
    # A version-1 sized pattern: real finder and timing patterns, the rest is filler and does not scan
    n, s, x0, y0 = 21, 0.092, 0.1, 0.1
    import random
    rnd = random.Random(7)
    g = [[rnd.random() < 0.47 for _ in range(n)] for _ in range(n)]
    for (r0, c0) in ((0, 0), (0, 14), (14, 0)):
        for r in range(-1, 8):
            for c in range(-1, 8):
                if 0 <= r0 + r < n and 0 <= c0 + c < n:
                    ring = max(abs(r - 3), abs(c - 3))
                    g[r0 + r][c0 + c] = ring in (0, 1, 3)
    for i in range(8, 13):
        g[6][i] = g[i][6] = i % 2 == 0
    for r in range(n):
        c = 0
        while c < n:
            if g[r][c]:
                e = c
                while e < n and g[r][e]:
                    e += 1
                d.rect(x0 + c * s, y0 + r * s, (e - c) * s, s * 1.02, fill=0, w=0)
                c = e
            else:
                c += 1
    ym = y0 + 3.5 * s
    d.line((x0 - 0.08, ym), (x0 + 7 * s + 0.08, ym), w=0.022, color=DARK)
    # enlarged strip
    bx, by, u = 2.55, 0.42, 0.24
    d.text(bx + 3.5 * u, 0.12, "A line through any corner square", 8.5, "c")
    x = bx
    for k, wd in enumerate((1, 1, 3, 1, 1)):
        d.rect(x, by, wd * u, 0.3, fill=0 if k % 2 == 0 else 255)
        d.text(x + wd * u / 2, by + 0.44, str(wd), 9, "c"); x += wd * u
    d.text(bx + 3.5 * u, by + 0.64, "always 1 : 1 : 3 : 1 : 1", 9.5, "c")
    d.label(2.55, 1.5, "Three corner squares:\nwhere it is and which\nway is up", x0 + 21 * s + 0.0, 0.62)
    d.text(2.55, 1.94, "Everything else: the message,\nplus spare data for repairs", 8.5)


def microwave(d):
    x0, x1, y0, y1 = 0.4, 4.1, 0.3, 1.5
    d.rect(x0, y0, x1 - x0, y1 - y0, w=0.03)
    mid, amp, lam = 0.86, 0.36, (x1 - x0) / 1.5
    f = lambda x, s: mid + s * amp * math.sin(2 * math.pi * (x - x0) / lam)
    xs = [x0 + (x1 - x0) * i / 120 for i in range(121)]
    for s in (1, -1):
        d.line(*[(x, f(x, s)) for x in xs], w=0.016, color=0 if s == 1 else 110, dash=None if s == 1 else (0.05, 0.035))
    d.rect(x0 + 0.15, 1.3, x1 - x0 - 0.3, 0.12, fill=LIGHT)
    hot = [x0 + lam * (0.25 + 0.5 * k) for k in range(3)]
    for h in hot:
        d.ellipse(h, 1.36, 0.17, 0.05, fill=80, w=0)
        d.arrow((h, 0.18), (h, 0.42), w=0.012)
        d.text(h, 0.1, "hot", 8.5, "c")
    for k in (1, 2):
        d.text(x0 + lam * 0.5 * k, 0.1, "cold", 8.5, "c", color=90)
    y = 1.72
    d.arrow((hot[0] + 0.4, y), (hot[0], y), w=0.012); d.arrow((hot[1] - 0.4, y), (hot[1], y), w=0.012)
    for h in hot[:2]:
        d.line((h, 1.45), (h, y + 0.07), w=0.007, color=70)
    d.text((hot[0] + hot[1]) / 2, y, "6 cm", 9, "c")
    d.text((hot[0] + hot[1]) / 2, y + 0.2, "half a wavelength", 8.5, "c")
    d.label(hot[2], y + 0.14, "melted patches\nin the chocolate", hot[2], 1.43, "c")


L_CODE = {0: "0001101", 1: "0011001", 2: "0010011", 3: "0111101", 4: "0100011", 5: "0110001", 6: "0101111", 7: "0111011", 8: "0110111", 9: "0001011"}


def upc_bits(eleven):
    """Digits + check digit -> (12 digits, 95 modules). Standard UPC-A: right half = left half with colours swapped."""
    dg = [int(c) for c in eleven]
    total = 3 * sum(dg[0::2]) + sum(dg[1::2])
    dg.append(-total % 10)
    inv = lambda s: "".join("1" if c == "0" else "0" for c in s)
    return dg, "101" + "".join(L_CODE[x] for x in dg[:6]) + "01010" + "".join(inv(L_CODE[x]) for x in dg[6:]) + "101"


def barcode(d):
    dg, bits = upc_bits("01234567890")
    m, x0, y0, h = 0.026, 1.02, 0.42, 0.95
    i = 0
    while i < len(bits):
        if bits[i] == "1":
            e = i
            while e < len(bits) and bits[e] == "1":
                e += 1
            guard = i < 3 or i >= 92 or 45 <= i < 50
            d.rect(x0 + i * m, y0, (e - i) * m, h + (0.12 if guard else 0), fill=0, w=0)
            i = e
        else:
            i += 1
    for k, n in enumerate(dg):
        x = x0 + m * (3 + 7 * k + 3.5 + (5 if k > 5 else 0))
        d.text(x, y0 + h + 0.08, str(n), 8.5, "c")
    L, C, R = x0 + 1.5 * m, x0 + 47.5 * m, x0 + 93.5 * m
    d.text(C, 0.1, "guard bars: start, middle, stop", 8.5, "c")
    for t in (L, C, R):
        d.arrow((C + (t - C) * 0.75, 0.2), (t, 0.38), w=0.009, head=0.06)
    d.text(x0 + m * 19, 1.8, "left half:\nlight, dark, light, dark", 8.5, "c")
    d.text(x0 + m * 76, 1.8, "right half:\nthe same with dark\nand light swapped", 8.5, "c")
    cx = x0 + m * (8 + 7 * 11 + 3.5)
    d.label(3.72, 1.4, "check\ndigit", cx + 0.06, y0 + h + 0.08)


def sodatab(d):
    for k, (x0, title) in enumerate(((0.05, "At rest"), (2.35, "Lifting the tab"))):
        d.text(x0 + 1.05, 0.08, title, 9.5, "c")
        ly, rx = 1.0, x0 + 1.05
        d.line((x0, ly), (x0 + 0.45, ly), w=0.03); d.line((x0 + 0.95, ly), (x0 + 2.1, ly), w=0.03)
        d.rect(rx - 0.045, ly - 0.14, 0.09, 0.14, fill=0, w=0)
        if k == 0:
            d.line((x0 + 0.45, ly), (x0 + 0.95, ly), w=0.03, color=110)
            d.poly((x0 + 0.72, ly - 0.13), (x0 + 1.95, ly - 0.13), (x0 + 1.95, ly - 0.07), (x0 + 0.72, ly - 0.07), fill=255)
        else:
            d.line((x0 + 0.95, ly), (x0 + 0.62, ly + 0.36), w=0.03, color=110)
            a = math.radians(-38)
            rot = lambda px, py: (rx + px * math.cos(a) - py * math.sin(a), ly - 0.1 + px * math.sin(a) + py * math.cos(a))
            d.poly(*[rot(*q) for q in ((-0.33, -0.03), (0.9, -0.03), (0.9, 0.03), (-0.33, 0.03))], fill=255)
            d.arrow((x0 + 1.95, 0.72), (x0 + 1.95, 0.32))
            d.arrow((x0 + 0.56, 0.9), (x0 + 0.56, 1.24))
    d.label(0.62, 0.52, "rivet (pivot)", 1.1, 0.84, "c")
    d.label(0.75, 1.3, "scored flap", 0.75, 1.03, "c")
    d.text(1.45, 0.72, "tab", 8.5, "c")
    d.text(4.24, 0.22, "lift", 8.5, "c")
    d.text(2.76, 1.2, "push\ndown", 8.5, "r")
    d.text(3.2, 1.52, "the flap folds in and stays attached", 8.5, "c")


def floatglass(d):
    d.poly((0.1, 0.35), (0.95, 0.35), (0.95, 0.72), (1.25, 0.86), (1.25, 0.95), (0.1, 0.95), fill=MID)
    d.text(0.55, 0.65, "molten\nglass", 8.5, "c")
    d.poly((1.15, 1.0), (3.35, 1.0), (3.35, 1.45), (1.15, 1.45), fill=DARK)
    d.text(2.25, 1.24, "bath of molten tin", 8.5, "c")
    d.poly((1.2, 0.86), (1.45, 0.93), (4.45, 0.93), (4.45, 1.0), (1.2, 1.0), fill=255)
    d.line((1.3, 0.8), (1.3, 0.4), (3.35, 0.4), (3.35, 0.88), w=0.02)
    d.text(2.32, 0.6, "nitrogen and hydrogen,\nto keep air off the tin", 8.5, "c")
    for x in (3.55, 3.85, 4.15):
        d.circle(x, 1.09, 0.085, fill=255)
    d.arrow((3.55, 0.75), (4.35, 0.75)); d.text(3.95, 0.6, "flat glass", 8.5, "c")
    d.text(3.95, 1.32, "rollers", 8.5, "c")
    d.text(1.2, 1.62, "about 1,100 °C", 8.5, "c"); d.text(3.3, 1.62, "about 600 °C", 8.5, "c")


def _lens_curve(R, h, y):
    return math.sqrt(R * R - y * y) - math.sqrt(R * R - h * h)


def fresnel(d):
    cy, h, R = 1.0, 0.72, 0.82
    ys = [-h + 2 * h * i / 60 for i in range(61)]
    # solid lens
    x0 = 0.75
    d.poly((x0, cy - h), *[(x0 + _lens_curve(R, h, y), cy + y) for y in ys], (x0, cy + h), fill=LIGHT)
    d.text(x0 + 0.2, 0.08, "Solid lens", 9.5, "c")
    # stepped lens: same slopes, each ring moved back to the flat side
    x1, n = 2.75, 5
    edges = [h * k / n for k in range(n + 1)]
    right = []
    for sgn in (-1, 1):
        for k in (range(n - 1, -1, -1) if sgn < 0 else range(n)):
            a, b = edges[k], edges[k + 1]
            base = _lens_curve(R, h, b)
            seg = [b + (a - b) * i / 10 for i in range(11)] if sgn < 0 else [a + (b - a) * i / 10 for i in range(11)]
            right += [(x1 + 0.07 + _lens_curve(R, h, y) - base, cy + sgn * y) for y in seg]
    d.poly((x1, cy - h), *right, (x1, cy + h), fill=LIGHT)
    d.text(x1 + 0.12, 0.08, "Fresnel lens", 9.5, "c")
    for lx, out in ((x0, x0 + 1.2), (x1, x1 + 1.6)):
        src = (lx - 0.6, cy)
        d.circle(*src, 0.05, fill=0, w=0)
        for y in (-0.52, -0.23, 0, 0.23, 0.52):
            t = _lens_curve(R, h, y)                         # glass thickness where the ray leaves
            if lx == x1:
                t += 0.07 - _lens_curve(R, h, edges[int(abs(y) * n / h) + 1])
            yi = y
            for _ in range(20):                              # bent at the flat face (index 1.5), then at the curve
                yi = y - t * math.tan(math.asin(math.sin(math.atan2(yi, 0.6)) / 1.5))
            d.line(src, (lx, cy + yi), (lx + t, cy + y), w=0.011, color=70)
            d.arrow((lx + t, cy + y), (out, cy + y), w=0.011, color=70, head=0.06)
    d.text(0.13, 1.3, "lamp", 8.5, "c"); d.text(2.15, 1.3, "lamp", 8.5, "c")
    d.text(1.1, 1.92, "thick and heavy", 8.5, "c"); d.text(3.2, 1.92, "same slopes, most of the glass gone", 8.5, "c")


def elevator(d):
    for x0, title, slack in ((0.35, "Rope tight", False), (2.6, "Rope cut", True)):
        cx = x0 + 0.75
        d.text(cx, 0.08, title, 9.5, "c")
        for rx, s in ((x0, 1), (x0 + 1.5, -1)):          # notched rails
            pts = [(rx, 0.25)]
            for k in range(11):
                y = 0.25 + k * 0.16
                pts += [(rx + s * 0.1, y + 0.02), (rx, y + 0.16)]
            d.poly((rx - s * 0.08, 0.25), *pts, (rx - s * 0.08, 2.01), fill=MID, w=0.009)
        d.rect(x0 + 0.22, 1.05, 1.06, 0.85, fill=255, w=0.02)
        d.text(cx, 1.5, "platform", 8.5, "c")
        if not slack:
            d.line((cx, 0.25), (cx, 0.72), w=0.025)
            d.line((x0 + 0.27, 1.0), (cx - 0.25, 0.76), (cx, 0.72), (cx + 0.25, 0.76), (x0 + 1.23, 1.0), w=0.03)
        else:
            d.line((cx, 0.25), (cx + 0.02, 0.36), (cx - 0.03, 0.44), w=0.025)
            d.line((x0 + 0.05, 0.88), (cx - 0.3, 0.93), (cx, 0.95), (cx + 0.3, 0.93), (x0 + 1.45, 0.88), w=0.03)
            d.arrow((cx - 0.12, 0.8), (x0 + 0.22, 0.8), w=0.011, head=0.06); d.arrow((cx + 0.12, 0.8), (x0 + 1.28, 0.8), w=0.011, head=0.06)
    d.text(1.1, 2.18, "The pull of the rope\nholds the catch in.", 8.5, "c")
    d.text(3.35, 2.18, "The catch springs out\nand locks in the rails.", 8.5, "c")
    d.text(2.22, 0.62, "catch", 8.5, "c")
    d.line((1.97, 0.63), (1.38, 0.76), w=0.007, color=70); d.line((2.47, 0.63), (3.0, 0.93), w=0.007, color=70)


def crumple(d):
    def car(x, y, crushed):
        nose = 0.28 if crushed else 0.0
        b = [(x, y), (x, y - 0.24), (x + 0.38, y - 0.3), (x + 0.62, y - 0.52), (x + 1.2, y - 0.52), (x + 1.42, y - 0.28)]
        b += [(x + 1.52, y - 0.36), (x + 1.56, y - 0.2), (x + 1.64, y - 0.3), (x + 1.68, y - 0.04), (x + 1.62, y)] if crushed else \
             [(x + 1.92, y - 0.22), (x + 1.96, y)]
        d.poly(*b, fill=LIGHT)
        d.poly((x + 0.42, y - 0.02), (x + 0.42, y - 0.3), (x + 0.63, y - 0.49), (x + 1.18, y - 0.49), (x + 1.38, y - 0.28), (x + 1.38, y - 0.02), fill=255, w=0.03)
        for wx in (x + 0.3, x + (1.48 if crushed else 1.62)):
            d.circle(wx, y, 0.12, fill=90)
    d.rect(4.28, 0.1, 0.12, 0.74, fill=DARK); d.rect(4.28, 1.2, 0.12, 0.74, fill=DARK)
    car(0.9, 0.74, False)
    d.arrow((3.05, 0.5), (3.55, 0.5)); d.text(3.3, 0.34, "moving", 8.5, "c")
    d.text(0.05, 0.5, "Before", 9.5); d.text(0.05, 1.6, "After", 9.5)
    car(2.55, 1.84, True)
    d.label(0.75, 1.35, "stiff cell:\nkeeps its shape", 2.98, 1.62)
    d.text(3.35, 1.13, "folded: the stop takes longer", 8.5, "c")
    d.line((4.0, 1.22), (4.12, 1.52), w=0.007, color=70)
    d.text(1.88, 0.07, "crumple zones", 8.5, "c")
    d.line((1.4, 0.1), (1.1, 0.5), w=0.007, color=70); d.line((2.36, 0.1), (2.6, 0.5), w=0.007, color=70)


def coffeering(d):
    y = 0.95
    d.line((0.2, y), (4.3, y), w=0.025)
    xs = [0.9 + 2.7 * i / 60 for i in range(61)]
    top = lambda x: y - 0.55 * (1 - ((x - 2.25) / 1.35) ** 2)
    d.poly(*[(x, top(x)) for x in xs], (3.6, y), (0.9, y), fill=LIGHT)
    for s in (-1, 1):
        for a in (0.25, 0.75):
            d.arrow((2.25 + s * a, y - 0.13), (2.25 + s * (a + 0.38), y - 0.11), w=0.016)
        for k in range(9):
            d.circle(2.25 + s * (1.28 - (k % 5) * 0.045), y - 0.025 - (k // 5) * 0.045, 0.02, fill=0, w=0)
        for a, l in ((1.28, 0.34), (1.12, 0.28), (0.85, 0.16), (0.45, 0.1)):
            x = 2.25 + s * a
            d.arrow((x, top(x) - 0.05), (x + s * 0.05, top(x) - 0.05 - l), w=0.009, color=80, head=0.055)
    d.text(2.25, 0.12, "evaporation, fastest at the thin edge", 8.5, "c")
    d.text(2.25, 0.66, "liquid flows outward", 8.5, "c")
    d.label(0.05, 1.2, "coffee grains\npile up here", 0.96, 0.95)
    d.label(3.75, 1.26, "the edge is stuck\nand cannot move", 3.6, 0.97, "c")


def damper(d):
    base, top = 2.35, 0.3
    d.line((0.2, base), (4.3, base), w=0.025)
    for x0, lean, ball in ((1.1, 0.0, 0.0), (3.1, 0.34, -0.17)):
        f = lambda y: lean * ((base - y) / (base - top)) ** 1.6
        ys = [base - (base - top) * i / 20 for i in range(21)]
        lft, rgt = [(x0 - 0.3 + f(y), y) for y in ys], [(x0 + 0.3 + f(y), y) for y in ys]
        d.poly(*lft, *rgt[::-1], fill=LIGHT)
        hx = x0 + f(0.42)
        bx = hx + ball
        d.line((hx - 0.09, 0.42), (bx - 0.07, 0.86), w=0.01); d.line((hx + 0.09, 0.42), (bx + 0.07, 0.86), w=0.01)
        d.circle(bx, 0.95, 0.13, fill=60, w=0)
        if lean:
            d.line((x0 - 0.3, base), (x0 - 0.3, top), w=0.008, color=110, dash=(0.04, 0.03)); d.line((x0 + 0.3, base), (x0 + 0.3, top), w=0.008, color=110, dash=(0.04, 0.03))
            d.arrow((x0 + 0.85, 0.42), (x0 + 1.2, 0.42)); d.text(x0 + 1.02, 0.27, "tower", 8.5, "c")
            d.arrow((x0 - 0.36, 0.95), (x0 - 0.72, 0.95)); d.text(x0 - 0.55, 0.8, "ball", 8.5, "c")
    d.text(1.1, 0.12, "Calm day", 9.5, "c"); d.text(3.1, 0.12, "In a storm", 9.5, "c")
    d.label(0.02, 1.3, "steel ball\non cables", 0.98, 1.0)
    d.text(2.25, 2.5, "(sway greatly exaggerated)", 8, "c", italic=True)


def earth(d):
    cx, cy, R = 1.55, 1.5, 1.4
    d.circle(cx, cy, R, fill=LIGHT, w=0.03)
    d.circle(cx, cy, R * 3480 / 6371, fill=MID)
    d.circle(cx, cy, R * 1220 / 6371, fill=255)
    d.rect(cx - 0.035, cy - R - 0.02, 0.07, 2 * R + 0.04, fill=255, w=0.009)
    d.arrow((cx, cy - R - 0.0), (cx, cy - 0.85), w=0.014, head=0.09)
    d.label(3.15, 0.35, "Crust: thinner than\nthis outer line", cx + R * 0.74, cy - R * 0.68)
    d.label(3.15, 0.95, "Mantle: solid rock\nthat slowly flows,\n1,800 miles deep", cx + 0.98, 1.12)
    d.label(3.15, 1.6, "Outer core:\nliquid iron and nickel", cx + 0.56, 1.62)
    d.label(3.15, 2.1, "Inner core: solid,\n1,500 miles across", cx + 0.16, 1.6)
    d.label(3.15, 2.62, "The tunnel: about\n40 minutes end to end", cx + 0.04, 2.6)


def sunset(d):
    # Observer on top of a big circle; the air is the grey band
    R, cx, cy = 3.6, 2.0, 5.05
    air = 0.42
    ang = [-122 + 64 * i / 80 for i in range(81)]
    outer = [(cx + (R + air) * math.cos(math.radians(a)), cy + (R + air) * math.sin(math.radians(a))) for a in ang]
    inner = [(cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a))) for a in ang]
    clip = lambda pts: [(min(max(x, 0), W), y) for x, y in pts]
    d.poly(*clip(outer), *clip(inner)[::-1], fill=LIGHT, w=0)
    d.line(*[p for p in inner if 0 <= p[0] <= W], w=0.03)
    d.line(*[p for p in outer if 0 <= p[0] <= W], w=0.008, color=130, dash=(0.04, 0.03))
    ox, oy = cx, cy - R
    d.circle(ox, 0.24, 0.13, fill=255); d.text(ox + 0.2, 0.24, "noon Sun", 8.5)
    d.arrow((ox, 0.4), (ox, oy - 0.2), w=0.014)
    sx = 4.2
    d.circle(sx, oy - 0.12, 0.13, fill=255); d.text(sx + 0.2, oy - 0.36, "evening Sun", 8.5, "r")
    d.arrow((sx - 0.16, oy - 0.12), (ox + 0.1, oy - 0.12), w=0.014)
    for x in (3.35, 2.95, 2.55):
        d.arrow((x, oy - 0.14), (x - 0.12, oy - 0.36), w=0.009, color=90, head=0.055)
    d.text(2.98, 0.88, "blue is scattered away", 8.5, "c")
    d.circle(ox, oy - 0.12, 0.045, fill=0, w=0); d.line((ox, oy - 0.08), (ox, oy), w=0.03)
    d.text(ox, 1.58, "you", 8.5, "c")
    d.text(0.15, 0.95, "Short path:\nlittle blue is lost", 8.5)
    d.text(ox + 0.1, 1.85, "Long path: mostly\norange and red are left", 8.5, "c")


def moontides(d):
    cx, cy, r = 1.35, 0.75, 0.42
    d.ellipse(cx, cy, 0.78, 0.5, fill=MID)
    d.circle(cx, cy, r, fill=255)
    d.text(cx, cy, "Earth", 8.5, "c")
    d.circle(3.75, cy, 0.16, fill=LIGHT); d.text(3.75, cy + 0.3, "Moon", 8.5, "c")
    d.arrow((2.3, cy), (3.45, cy), w=0.014); d.text(2.88, cy - 0.15, "pull", 8.5, "c")
    d.text(2.9, 0.12, "high tide on this side", 8.5, "c"); d.line((2.25, 0.18), (2.0, 0.6), w=0.007, color=70)
    d.text(0.05, 0.12, "and high tide here", 8.5); d.line((0.45, 0.2), (0.68, 0.62), w=0.007, color=70)
    d.text(cx, 1.42, "low tide here, and opposite", 8.5, "c"); d.line((cx, 1.34), (cx, 1.24), w=0.007, color=70)
    d.text(3.4, 1.42, "(not to scale)", 8, "c", italic=True)


def memoryloop(d):
    cx, cy, rx, ry = 2.25, 1.05, 1.35, 0.75
    boxes = [(0.0, "Stored memory", "loose pieces"), (90, "You recall it", "the pieces are rebuilt"),
             (180, "It is open", "new details can slip in"), (270, "Saved again", "as the new version")]
    pos = [(cx, 0.24), (3.65, cy), (cx, 1.86), (0.85, cy)]
    for (x0, y0), (x1, y1) in ((( 3.02, 0.34), (3.62, 0.78)), ((3.62, 1.32), (3.02, 1.76)), ((1.48, 1.76), (0.88, 1.32)), ((0.88, 0.78), (1.48, 0.34))):
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        ox, oy = (mx - cx) * 0.1, (my - cy) * 0.22
        pts = [((1 - t) ** 2 * x0 + 2 * t * (1 - t) * (mx + ox) + t * t * x1, (1 - t) ** 2 * y0 + 2 * t * (1 - t) * (my + oy) + t * t * y1) for t in [i / 12 for i in range(13)]]
        d.arrow(*pts, w=0.018, head=0.1)
    for (x, y), (_, a, b) in zip(pos, boxes):
        d.rect(x - 0.74, y - 0.22, 1.48, 0.44, fill=LIGHT if a != "It is open" else 255, w=0.016)
        d.text(x, y - 0.075, a, 9, "c"); d.text(x, y + 0.095, b, 8, "c", color=50)
    d.text(cx, cy, "every time\nyou remember", 9, "c", italic=True)


def sleep(d):
    x0, x1, y0, y1 = 0.55, 3.3, 0.25, 1.55
    t2x = lambda h: x0 + (h - 7) / 24 * (x1 - x0)          # 7 am to 7 am
    d.rect(t2x(23), y0, t2x(31) - t2x(23), y1 - y0, fill=LIGHT, w=0)
    d.line((x0, y0), (x0, y1), (x1, y1), w=0.014)
    up = [(t2x(7 + 16 * i / 40), y1 - 0.1 - 0.95 * (1 - math.exp(-1.6 * i / 40)) / (1 - math.exp(-1.6))) for i in range(41)]
    dn = [(t2x(23 + 8 * i / 40), y1 - 0.1 - 0.95 * (math.exp(-3 * i / 40) - math.exp(-3)) / (1 - math.exp(-3))) for i in range(41)]
    d.line(*up, *dn, w=0.026)
    clock = lambda h: 0.98 - 0.42 * math.cos(2 * math.pi * (h - 4.5) / 24)
    d.line(*[(t2x(7 + 24 * i / 80), clock(7 + 24 * i / 80)) for i in range(81)], w=0.018, color=90, dash=(0.06, 0.04))
    for h, s in ((7, "7 am"), (13, "1 pm"), (19, "7 pm"), (23, "11 pm"), (31, "7 am")):
        d.line((t2x(h), y1), (t2x(h), y1 + 0.05), w=0.01); d.text(t2x(h), y1 + 0.15, s, 8, "c")
    d.text((t2x(23) + t2x(31)) / 2, y0 + 0.1, "asleep", 8.5, "c", color=60)
    d.text(x1 + 0.1, clock(31), "the body clock’s\npush for sleep", 8.5)
    d.text(x1 + 0.1, y1 - 0.12, "sleep pressure", 8.5)
    d.text(0.42, 0.9, "stronger", 8, "r"); d.arrow((0.3, 0.78), (0.3, 0.45), w=0.01, head=0.06)


def fear(d):
    box = lambda x, y, w, t, f=255: (d.rect(x, y - 0.17, w, 0.34, fill=f, w=0.016), d.text(x + w / 2, y, t, 8.5, "c"))
    box(0.0, 1.0, 0.72, "a shape"); box(1.02, 1.0, 0.85, "thalamus", LIGHT)
    box(1.95, 0.25, 1.15, "cortex: “a stick”", LIGHT); box(2.7, 1.0, 0.85, "amygdala", MID)
    box(3.85, 1.0, 0.65, "alarm")
    d.arrow((0.74, 1.0), (1.0, 1.0)); d.arrow((3.57, 1.0), (3.83, 1.0))
    d.arrow((1.89, 1.0), (2.68, 1.0), w=0.03, head=0.11)
    d.arrow((1.45, 0.81), (1.45, 0.25), (1.93, 0.25)); d.arrow((3.12, 0.25), (3.3, 0.25), (3.3, 0.81))
    d.text(2.28, 1.27, "low road:\nfast and rough", 8.5, "c"); d.text(1.35, 0.42, "high road:\nslower, detailed", 8.5, "r")


def thirst(d):
    box = lambda x, y, w, h, t, f=255: (d.rect(x, y, w, h, fill=f, w=0.016), d.text(x + w / 2, y + h / 2, t, 8.5, "c"))
    box(1.3, 0.05, 1.9, 0.36, "blood gets more concentrated", LIGHT)
    box(1.3, 0.72, 1.9, 0.36, "sensors in the brain notice", LIGHT)
    box(0.15, 1.42, 1.7, 0.5, "thirst:\nyou go and drink"); box(2.65, 1.42, 1.7, 0.5, "vasopressin:\nthe kidneys keep water")
    d.arrow((2.25, 0.43), (2.25, 0.7)); d.arrow((1.8, 1.1), (1.1, 1.4)); d.arrow((2.7, 1.1), (3.4, 1.4))
    d.arrow((0.35, 1.4), (0.35, 0.23), (1.28, 0.23), dash=(0.05, 0.035)); d.arrow((4.15, 1.4), (4.15, 0.23), (3.22, 0.23), dash=(0.05, 0.035))
    d.text(0.42, 0.72, "puts\nwater back", 8.5); d.text(4.08, 0.72, "loses\nless", 8.5, "r")


def peakend(d):
    for x0, title, long in ((0.35, "Short trial", False), (2.55, "Long trial", True)):
        y0, y1, sc = 0.3, 1.4, 1.65 / 95
        d.line((x0, y0), (x0, y1), (x0 + 1.75, y1), w=0.014)
        d.text(x0 + 0.85, 0.1, title, 9.5, "c")
        body = [(x0, 1.15), (x0 + 12 * sc, 0.72), (x0 + 30 * sc, 0.55), (x0 + 60 * sc, 0.47)]
        end = body + ([(x0 + 75 * sc, 0.62), (x0 + 90 * sc, 0.8)] if long else [])
        d.poly((x0, y1), *end, (end[-1][0], y1), fill=LIGHT, w=0); d.line((x0, y0), (x0, y1), (x0 + 1.75, y1), w=0.014); d.line(*end, w=0.026)
        d.circle(*end[-1], 0.045, fill=0, w=0)
        for t in ((0, 60, 90) if long else (0, 60)):
            d.text(x0 + t * sc, y1 + 0.12, f"{t}", 8, "c")
        d.text(x0 + 0.85, y1 + 0.28, "seconds", 8, "c")
        d.text(end[-1][0] + (-0.08 if long else 0.08), end[-1][1] + (0.12 if long else 0), "ends here", 8, "r" if long else "l")
    d.text(0.25, 0.75, "pain", 8.5, "r")
    d.text(2.25, 1.86, "(shape of the curves is a sketch, not data)", 8, "c", italic=True)


FIGS = {
    "zipper": (2.65, "Inside the slider. One Y-shaped channel closes the teeth going up and parts them going down.", zipper),
    "postit": (1.52, "Why tape grips and a sticky note lets go, seen from the side and much enlarged.", postit),
    "qr": (2.1, "How a scanner finds a QR code. (The pattern is made up and leads nowhere.)", qr),
    "microwave": (2.05, "Waves trapped between the walls make hot spots half a wavelength apart.", microwave),
    "barcode": (2.0, "An American product code, with the last digit worked out from the other eleven.", barcode),
    "sodatab": (1.62, "The tab is a lever. Lifting the long end drives the short end down on the flap.", sodatab),
    "floatglass": (1.72, "The float process, seen from the side.", floatglass),
    "fresnel": (2.0, "Two lenses that bend light in the same way.", fresnel),
    "elevator": (2.32, "A safety catch of the kind Otis showed, much simplified.", elevator),
    "crumple": (2.0, "In a head-on crash the front folds and the middle does not.", crumple),
    "coffeering": (1.42, "A drying drop of coffee, cut through the middle.", coffeering),
    "damper": (2.58, "The ball swings against the building.", damper),
    "earth": (2.95, "The layers of the Earth, to scale.", earth),
    "sunset": (2.05, "At sunset the light has crossed far more air. (The thickness of the air is exaggerated.)", sunset),
    "moontides": (1.52, "The Moon stretches the oceans into two bulges.", moontides),
    "memoryloop": (2.12, "The idea in short: a memory that has been used has to be stored again.", memoryloop),
    "sleep": (1.8, "The two systems over one day and night. Sleep comes easily when both are high. (A sketch.)", sleep),
    "fear": (1.48, "LeDoux’s two roads. How much the low road matters in people is disputed.", fear),
    "thirst": (1.95, "Two answers to the same signal. Drinking puts water back. The kidneys only slow the loss.", thirst),
    "peakend": (1.95, "The long trial holds more pain and has a milder ending.", peakend),
}
