"""Drawing kit for the scenes of sleep episode 003 (ancient Rome): small SVG pieces that tools/rome_scenes.py puts together.
Everything is drawn here in code. No photograph, museum picture or AI picture is used, so there are no outside rights."""
import math, random

W, H = 1920, 1080
C = dict(paper="#efe2c6", ink="#3a2a22", terra="#b9613f", terra2="#8f4630", ochre="#d9a44c", cream="#f1dfb8", sand="#d8bd8b", stone="#cdbfa5", stone2="#a89a82",
         teal="#5d8a86", teal2="#3f6664", olive="#7d8250", olive2="#565c38", red="#8e2f28", wine="#6d2a35", blue="#5f7fa0", indigo="#26304f", night="#141a30", gold="#e8b64c", white="#f7efdf",
         brown="#6b4630", brown2="#4a3024", bronze="#7d6a3a", grey="#8b8680", skin="#b98660", skin2="#8d5f42", water="#7fa7a8")
SKY = dict(dawn=("#5f6d94", "#d99a86", "#f3cf9b"), morning=("#8fb3c4", "#c9d9d2", "#f3e6c3"), noon=("#6fa3c0", "#a9cbd2", "#e6e6cf"), gold=("#8fa0ac", "#e0b27a", "#f2c977"),
           dusk=("#33406a", "#8c5a74", "#dd8e63"), night=("#0f1530", "#1e2a50", "#38456c"))
TINT = dict(dawn=("#3a3560", .30), morning=("#fff2cf", .06), noon=("#ffffff", 0), gold=("#c96a1c", .16), dusk=("#2a2350", .42), night=("#0b1130", .62))


def el(tag, body="", **a):
    at = " ".join(f'{k.rstrip("_").replace("_", "-")}="{v}"' for k, v in a.items())
    return f"<{tag} {at}>{body}</{tag}>"


def rect(x, y, w, h, f, **a): return el("rect", x=round(x, 1), y=round(y, 1), width=round(max(w, 0), 1), height=round(max(h, 0), 1), fill=f, **a)
def circ(x, y, r, f, **a): return el("circle", cx=round(x, 1), cy=round(y, 1), r=round(r, 1), fill=f, **a)
def ell(x, y, rx, ry, f, **a): return el("ellipse", cx=round(x, 1), cy=round(y, 1), rx=round(rx, 1), ry=round(ry, 1), fill=f, **a)
def path(d, f="none", **a): return el("path", d=d, fill=f, **a)
def line(x1, y1, x2, y2, s, w=3, **a): return el("line", x1=x1, y1=y1, x2=x2, y2=y2, stroke=s, stroke_width=w, stroke_linecap="round", **a)
def poly(pts, f, **a): return el("polygon", points=" ".join(f"{x:.1f},{y:.1f}" for x, y in pts), fill=f, **a)
def g(body, x=0, y=0, s=1.0, flip=False, **a): return el("g", body, transform=f"translate({x:.1f} {y:.1f}) scale({-s if flip else s} {s})", **a)
def text(x, y, t, size=40, f=C["ink"], anchor="middle", **a): return el("text", t, x=x, y=y, font_size=size, fill=f, text_anchor=anchor, font_family="Crimson", **{"letter_spacing": 2, **a})
def many(*xs): return "".join(xs)


def defs():
    gr = "".join(f'<linearGradient id="sky_{k}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset=".6" stop-color="{b}"/><stop offset="1" stop-color="{c}"/></linearGradient>' for k, (a, b, c) in SKY.items())
    glow = "".join(f'<radialGradient id="glow{i}"><stop offset="0" stop-color="{c}" stop-opacity="{o}"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>'
                   for i, (c, o) in enumerate([("#ffcf7a", .85), ("#fff1cf", .8), ("#dfe8ff", .7), ("#ffb35a", .45)]))
    return f'<defs>{gr}{glow}<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></linearGradient>' \
           f'<filter id="soft"><feGaussianBlur stdDeviation="6"/></filter><filter id="soft2"><feGaussianBlur stdDeviation="22"/></filter></defs>'


def glow(x, y, r, i=0): return circ(x, y, r, f"url(#glow{i})")


def sky(t, stars=0, seed=1):
    r = random.Random(seed); o = rect(0, 0, W, H, f"url(#sky_{t})")
    for _ in range(stars): o += circ(r.uniform(0, W), r.uniform(0, H * .62), r.choice([1.2, 1.6, 2.2, 3]), "#fff6dd", opacity=round(r.uniform(.35, .95), 2))
    if t not in ("night",) and not stars:
        for _ in range(5):
            x, y, w = r.uniform(0, W), r.uniform(60, 420), r.uniform(200, 520)
            o += el("g", "".join(ell(x + r.uniform(-w / 2, w / 2), y + r.uniform(-14, 14), w * r.uniform(.18, .4), r.uniform(9, 22), "#fff6e4") for _ in range(6)), opacity=.38, filter="url(#soft)")
    return o


def tint(t): c, o = TINT[t]; return rect(0, 0, W, H, c, opacity=o, style="mix-blend-mode:multiply") if o else ""


def ridge(y, amp, f, seed, step=60):
    r = random.Random(seed); ph = [r.uniform(0, 6.28) for _ in range(3)]
    pts = [(x, y + amp * (.6 * math.sin(x / 340 + ph[0]) + .3 * math.sin(x / 130 + ph[1]) + .1 * math.sin(x / 47 + ph[2]))) for x in range(-20, W + 60, step // 3)]
    return poly([(-20, H + 20)] + pts + [(W + 60, H + 20)], f)


def pine(x, y, s=1, f=C["olive2"]):
    o = path("M-6 0 C-4 -60 -10 -110 0 -170 C8 -110 6 -60 8 0 Z", C["brown2"]) + path("M0 -120 L-55 -178 M0 -130 L58 -182", stroke=C["brown2"], stroke_width=7)
    for dx, dy, rx, ry in ((-60, -185, 62, 26), (58, -190, 66, 27), (0, -210, 92, 34), (-20, -228, 60, 22)): o += ell(dx, dy, rx, ry, f)
    o += ell(-10, -222, 70, 14, "#fff", opacity=.10)
    return g(o, x, y, s)


def cypress(x, y, s=1, f=C["olive2"]): return g(rect(-4, -14, 8, 14, C["brown2"]) + path("M0 -230 C26 -160 34 -70 22 -10 C10 2 -10 2 -22 -10 C-34 -70 -26 -160 0 -230 Z", f) + path("M4 -215 C22 -150 26 -70 18 -14 C10 -60 8 -140 4 -215Z", "#fff", opacity=.08), x, y, s)


def bush(x, y, s, f, seed=0):
    r = random.Random(seed); return g("".join(circ(r.uniform(-50, 50), r.uniform(-44, -8), r.uniform(18, 34), f) for _ in range(12)), x, y, s)


def tiles(x, y, w, h, f=C["terra"], slope=0, gable=False):
    """A tiled roof seen from the side: a long low trapezium with rows of tile lines."""
    o = poly([(x - 14, y), (x + (w * .5 if gable else 26 + slope), y - h), (x + w - (w * .5 if gable else 26 + slope), y - h), (x + w + 14, y)], f)
    if not gable:
        for i in range(1, int(w / 15)): o += line(x - 14 + i * (w + 28) / int(w / 15), y - 1, x + 26 + slope + i * (w - 52 - 2 * slope) / int(w / 15), y - h + 1, C["terra2"], 1.6, opacity=.6)
    return o + rect(x - 16, y - 3, w + 32, 7, C["terra2"])


def insula(x, y, w, floors, f=C["sand"], seed=0, lit=0.0, fh=74, shops=True):
    """An apartment block: shops with wide doors below, windows above, balcony, tiled roof."""
    r = random.Random(seed); h = floors * fh; o = rect(x, y - h, w, h, f) + rect(x + w * .82, y - h, w * .18, h, "#000", opacity=.10)
    for i in range(floors):
        yy = y - (i + 1) * fh
        if i: o += rect(x, yy + fh - 3, w, 4, "#000", opacity=.14)
        n = max(2, int(w / 62))
        for k in range(n):
            cx = x + (k + .5) * w / n
            if i == 0 and shops:
                dw = w / n * .66; o += rect(cx - dw / 2, yy + 14, dw, fh - 14, C["brown2"]) + rect(cx - dw / 2 - 3, yy + 10, dw + 6, 6, C["brown"])
                if r.random() < .5: o += poly([(cx - dw / 2 - 6, yy + 14), (cx + dw / 2 + 6, yy + 14), (cx + dw / 2 + 12, yy + 32), (cx - dw / 2 - 12, yy + 32)], r.choice([C["cream"], C["ochre"], C["teal"], C["terra"]]))
            else:
                on = r.random() < lit; o += rect(cx - 11, yy + 20, 22, 32, "#ffce7a" if on else C["brown2"]) + rect(cx - 14, yy + 52, 28, 4, "#000", opacity=.2)
                if on: o += glow(cx, yy + 36, 60)
                elif r.random() < .4: o += rect(cx - 21, yy + 20, 10, 32, C["brown"]) + rect(cx + 11, yy + 20, 10, 32, C["brown"])
        if i == 1 and floors > 3 and r.random() < .7: o += rect(x + 8, yy + fh - 14, w - 16, 7, C["brown"]) + "".join(rect(x + 10 + j * 13, yy + fh - 34, 3, 22, C["brown"]) for j in range(int((w - 20) / 13)))
    return o + tiles(x, y - h, w, 26 + w * .06)


def column(x, y, h, w=None, f=C["white"], fluted=True):
    w = w or h * .1; o = poly([(x - w * .5, y - h * .05), (x - w * .42, y - h * .93), (x + w * .42, y - h * .93), (x + w * .5, y - h * .05)], f)
    if fluted:
        for k in (-.28, -.1, .1, .28): o += line(round(x + k * w, 1), round(y - h * .06, 1), round(x + k * w * .86, 1), round(y - h * .92, 1), C["stone2"], max(1, w * .05), opacity=.6)
    o += rect(x + w * .2, y - h * .93, w * .26, h * .88, "#000", opacity=.10)
    return o + rect(x - w * .66, y - h * .05, w * 1.32, h * .05, C["stone"]) + poly([(x - w * .44, y - h * .93), (x - w * .7, y - h * .985), (x + w * .7, y - h * .985), (x + w * .44, y - h * .93)], C["cream"]) + rect(x - w * .74, y - h, w * 1.48, h * .018, C["stone"])


def temple(x, y, w, n=6, h=None, f=C["white"], steps=4, door=True):
    h = h or w * .34; o = ""
    for i in range(steps): o += rect(x - 10 - i * 9, y - (steps - i) * 10, w + 20 + i * 18, 11, C["stone"] if i % 2 else C["cream"])
    b = y - steps * 10; o += rect(x + w * .08, b - h, w * .84, h, C["terra"]) + rect(x + w * .08, b - h, w * .84, h, "#000", opacity=.25)
    if door: o += rect(x + w * .43, b - h * .72, w * .14, h * .72, C["brown2"])
    for i in range(n): o += column(x + w * .05 + i * w * .9 / (n - 1), b, h, h * .13, f)
    o += rect(x - 4, b - h - h * .15, w + 8, h * .15, C["cream"]) + rect(x - 10, b - h - h * .17, w + 20, 6, C["stone2"])
    o += poly([(x - 14, b - h * 1.17), (x + w / 2, b - h * 1.17 - w * .15), (x + w + 14, b - h * 1.17)], C["terra2"]) + poly([(x + 22, b - h * 1.19), (x + w / 2, b - h * 1.17 - w * .125), (x + w - 22, b - h * 1.19)], C["cream"])
    return o + circ(x + w / 2, b - h * 1.22 - w * .035, w * .025, C["ochre"])


def aqueduct(x0, x1, y, h, n, f=C["sand"]):
    """A row of arches one can look through, with the water channel on top."""
    w, top, rims = (x1 - x0) / n, y - h, ""
    d = f"M{x0} {top} H{x1} V{y + 4} H{x0} Z"
    for i in range(n):
        a, b = x0 + i * w + w * .16, x0 + (i + 1) * w - w * .16; r = (b - a) / 2; s = top + h * .16 + r
        d += f" M{a:.0f} {y + 6} V{s:.0f} A{r:.0f} {r:.0f} 0 0 1 {b:.0f} {s:.0f} V{y + 6} Z"
        rims += path(f"M{a:.0f} {s:.0f} A{r:.0f} {r:.0f} 0 0 1 {b:.0f} {s:.0f}", stroke=C["stone2"], stroke_width=max(4, w * .05)) + rect(b, s, w * .1, y - s, "#000", opacity=.12)
    return path(d, f, fill_rule="evenodd") + rims + rect(x0, top - h * .07, x1 - x0, h * .08, C["stone"]) + rect(x0, top + h * .06, x1 - x0, 5, "#000", opacity=.15)


def person(x, y, h=150, robe=C["cream"], kind="tunic", skin=C["skin"], flip=False, hair=C["brown2"], carry=None, belt=C["brown"], stripe=None, arm=0):
    """A plain standing or walking figure, no face, about `h` tall. kind: tunic | toga | long | sit | recline"""
    u = h / 160; o = ""
    if kind in ("tunic", "short"):
        o += path("M-10 -46 L-13 -4 L-22 0 L-6 0 L-3 -44 Z M4 -46 L12 -6 L6 0 L22 0 L18 -8 L13 -46 Z", skin)
        o += path("M-19 -118 C-24 -90 -25 -66 -26 -42 L25 -42 C24 -66 23 -90 18 -118 C8 -126 -8 -126 -19 -118 Z", robe) + rect(-22, -86, 43, 5, belt) + path("M8 -122 C16 -100 18 -70 18 -42 L25 -42 C24 -66 23 -90 18 -118Z", "#000", opacity=.13)
        if stripe: o += rect(-9, -121, 5, 79, stripe) + rect(5, -121, 5, 79, stripe)
        o += path("M-18 -114 C-30 -100 -32 -84 -26 -68" if not arm else f"M-16 -112 C-26 -104 -40 -{104 + arm} -52 -{108 + arm}", stroke=skin, stroke_width=9, stroke_linecap="round") + path("M18 -114 C28 -100 30 -84 22 -70", stroke=skin, stroke_width=9, stroke_linecap="round")
    elif kind in ("toga", "long"):
        o += path("M-14 -4 L-20 0 L-2 0 L-4 -8 Z M6 -6 L4 0 L22 0 L14 -8 Z", skin)
        o += path("M-20 -118 C-32 -80 -32 -40 -28 -5 L26 -5 C32 -40 30 -84 20 -118 C8 -127 -10 -127 -20 -118 Z", robe)
        if kind == "toga":
            o += path("M-20 -118 C4 -100 24 -78 28 -44 M-24 -104 C0 -84 18 -62 26 -28 M-28 -84 C-8 -62 8 -40 14 -6 M-29 -56 C-18 -40 -10 -24 -8 -6", stroke="#000", stroke_width=2.4, opacity=.22)
            if stripe: o += path("M-21 -116 C6 -98 26 -76 29 -40", stroke=stripe, stroke_width=7)
        else: o += path("M-12 -90 L-16 -8 M0 -92 L0 -6 M12 -90 L16 -8", stroke="#000", stroke_width=2.4, opacity=.18) + path("M-20 -96 L21 -96", stroke=belt, stroke_width=4)
        o += path("M20 -112 C32 -96 26 -78 8 -74", stroke=skin, stroke_width=9, stroke_linecap="round")
    elif kind == "sit":
        o += path("M-18 -92 C-26 -70 -24 -52 -22 -40 L34 -40 L40 -4 L52 0 L30 0 L24 -30 L-24 -30 C-28 -60 -26 -80 -18 -92Z", robe) + path("M16 -92 C24 -74 24 -58 20 -40 L-20 -40 L-20 -92 C-6 -100 6 -100 16 -92 Z", robe) + path("M12 -86 C26 -74 34 -66 44 -64", stroke=skin, stroke_width=8, stroke_linecap="round")
        o = g(o, 0, 0) + ""; o += circ(-2, -110, 13, skin) + path("M-16 -110 C-16 -128 12 -130 12 -112 C4 -118 -8 -118 -16 -110Z", hair)
        return g(o, x, y, u, flip)
    elif kind == "recline":
        o += path("M-70 -30 C-40 -52 0 -44 40 -34 C70 -28 96 -20 110 -8 L-66 -4 C-78 -12 -78 -24 -70 -30 Z", robe) + path("M-40 -36 C0 -34 40 -24 80 -8 M-52 -26 C-16 -22 16 -14 40 -6", stroke="#000", stroke_width=2.4, opacity=.2) + path("M-74 -34 C-90 -60 -70 -78 -52 -70 C-42 -58 -44 -40 -44 -28 Z", robe)
        o += path("M-72 -60 C-84 -40 -86 -24 -80 -6", stroke=skin, stroke_width=8, stroke_linecap="round") + circ(-62, -88, 13, skin) + path("M-76 -88 C-76 -106 -48 -108 -48 -90 C-56 -96 -68 -96 -76 -88Z", hair)
        return g(o, x, y, u, flip)
    o += rect(-5, -130, 10, 12, skin) + circ(0, -140, 13, skin) + path("M-14 -140 C-15 -158 14 -160 14 -141 C6 -149 -6 -149 -14 -140Z", hair)
    if carry == "amphora": o += g(amphora(0, 0, .5), 24, -108)
    if carry == "sack": o += ell(8, -146, 34, 15, C["sand"], transform="rotate(-8)")
    if carry == "basket": o += path("M-24 -160 L24 -160 L17 -178 L-17 -178Z", C["ochre"], transform="translate(0 6)") + ell(0, -174, 18, 6, C["olive"])
    if carry == "torch": o += line(-27, -70, -40, -128, C["brown"], 6) + glow(-42, -142, 70) + flame(-41, -128, .7)
    return g(o, x, y, u, flip)


def flame(x, y, s=1): return g(path("M0 0 C-16 -8 -14 -28 0 -52 C14 -28 16 -8 0 0Z", "#ffb545") + path("M0 -2 C-8 -8 -7 -20 0 -34 C7 -20 8 -8 0 -2Z", "#fff0b8"), x, y, s)


def lamp(x, y, s=1, lit=True, f=C["terra"]):
    """A small Roman clay lamp seen from the side: round body, spout on the left, ring handle on the right."""
    o = ell(0, 2, 92, 9, "#000", opacity=.25) + path("M96 -40 C140 -70 140 -14 92 -20", stroke=f, stroke_width=13)
    o += path("M-150 -40 C-120 -44 -100 -46 -70 -50 C-40 -62 50 -62 88 -46 C104 -36 92 -10 56 0 L-40 0 C-76 -8 -112 -22 -148 -26 C-160 -30 -160 -38 -150 -40Z", f)
    o += path("M-140 -30 C-100 -18 -70 -6 -40 0 L56 0 C92 -10 104 -36 88 -46 C80 -20 20 -10 -40 -14 C-80 -18 -110 -26 -140 -30Z", "#000", opacity=.18)
    o += ell(10, -52, 56, 9, C["terra2"]) + ell(10, -53, 20, 4, C["brown2"]) + path("M-30 -28 C0 -22 40 -24 62 -32", stroke=C["cream"], stroke_width=3, opacity=.4)
    if lit: o = glow(-146, -78, 330) + o + flame(-146, -38, 1.25)
    return g(o, x, y, s)


def amphora(x, y, s=1, f=C["terra"]):
    o = path("M-16 -200 L16 -200 L14 -186 L12 -160 C44 -148 54 -110 40 -66 C32 -36 14 -14 6 0 L-6 0 C-14 -14 -32 -36 -40 -66 C-54 -110 -44 -148 -12 -160 L-14 -186 Z", f)
    o += path("M-13 -188 C-46 -190 -46 -156 -34 -140 M13 -188 C46 -190 46 -156 34 -140", stroke=f, stroke_width=9) + path("M12 -160 C44 -148 54 -110 40 -66 C32 -36 14 -14 6 0 C18 -50 30 -110 12 -160Z", "#000", opacity=.16)
    return g(o + path("M-30 -120 C-34 -100 -32 -80 -24 -60", stroke="#fff", stroke_width=5, opacity=.2), x, y, s)


def bowl(x, y, w, f=C["red"], fill=None):
    return (ell(x, y - w * .28, w * .5, w * .1, f) + (ell(x, y - w * .28, w * .43, w * .075, fill) if fill else ell(x, y - w * .28, w * .44, w * .075, "#000", opacity=.2)) +
            path(f"M{x - w * .5} {y - w * .28} C{x - w * .45} {y - w * .05} {x - w * .2} {y} {x - w * .14} {y} L{x + w * .14} {y} C{x + w * .2} {y} {x + w * .45} {y - w * .05} {x + w * .5} {y - w * .28} C{x + w * .3} {y - w * .17} {x - w * .3} {y - w * .17} {x - w * .5} {y - w * .28}Z", f))


def loaf(x, y, s=1):
    """The round loaf of Pompeii from above and a little to the side, cut in eight, with a waist round the side."""
    o = ell(0, 10, 150, 26, "#000", opacity=.25) + ell(0, -26, 150, 44, "#a56a35") + ell(0, -56, 140, 48, "#c98a48") + ell(0, -62, 128, 40, "#d9a05c")
    for k in range(4): a = math.pi * k / 4 + .2; o += line(round(-124 * math.cos(a)), round(-62 - 38 * math.sin(a)), round(124 * math.cos(a)), round(-62 + 38 * math.sin(a)), "#8f5a2c", 6)
    return g(o + ell(0, -62, 14, 6, "#8f5a2c"), x, y, s)


def floor(y, f, f2="#000", rows=6, cols=14, op=.12):
    """A floor in simple perspective from y down to the bottom edge."""
    o = rect(0, y, W, H - y, f)
    for i in range(1, rows): yy = y + (H - y) * (i / rows) ** 1.7; o += line(0, round(yy), W, round(yy), f2, 2 + 3 * i / rows, opacity=op)
    for k in range(-cols, 2 * cols + 1): o += line(round(W / 2 + (k - cols / 2) * 60), y, round(W / 2 + (k - cols / 2) * 330), H, f2, 3, opacity=op)
    return o


def paving(y, seed=3, f="#8d857b", f2="#6f675f"):
    """Big many-sided paving stones in perspective."""
    r = random.Random(seed); o = rect(0, y, W, H - y, f2); yy = y
    while yy < H:
        d = (yy - y) / (H - y); hh = 16 + 70 * d; x = -r.uniform(0, 80)
        while x < W:
            w = hh * r.uniform(1.5, 2.6); j = hh * .14
            o += poly([(x + r.uniform(2, j + 3), yy + r.uniform(1, j)), (x + w * .5, yy + r.uniform(0, 3)), (x + w - r.uniform(2, j + 3), yy + r.uniform(1, j)), (x + w - 3, yy + hh * .6), (x + w * .8, yy + hh - 3), (x + w * .25, yy + hh - 4), (x + 3, yy + hh * .55)], f, opacity=round(r.uniform(.72, 1), 2)); x += w
        yy += hh
    return o


def water(y, h, f=C["water"], seed=1, lights=None):
    r = random.Random(seed); o = rect(0, y, W, h, f) + rect(0, y, W, h, "url(#fade)")
    for _ in range(int(h / 5)):
        yy = y + r.uniform(4, h); w = r.uniform(40, 240) * (.4 + (yy - y) / h); x = r.uniform(0, W); o += line(round(x), round(yy), round(x + w), round(yy), "#fff" if not lights else lights, round(1.5 + 2.5 * (yy - y) / h, 1), opacity=round(r.uniform(.12, .42), 2))
    return o


def bird(x, y, s=1, f=C["ink"]): return path(f"M{x - 16 * s} {y - 5 * s} Q{x - 7 * s} {y - 11 * s} {x} {y} Q{x + 7 * s} {y - 11 * s} {x + 16 * s} {y - 5 * s}", stroke=f, stroke_width=3 * s, stroke_linecap="round")


def moon(x, y, r, full=True): return glow(x, y, r * 5, 2) + circ(x, y, r, "#f4eedb") + circ(x - r * .3, y - r * .2, r * .18, "#000", opacity=.07) + circ(x + r * .25, y + r * .3, r * .24, "#000", opacity=.06) + ("" if full else circ(x + r * .55, y - r * .1, r * .95, "#1b2446"))


def frame(body, f=C["paper"], border=True):
    """A drawn plate: plain plaster ground with a thin painted line, as on a Roman wall."""
    o = rect(0, 0, W, H, f)
    if border: o += el("rect", x=60, y=52, width=W - 120, height=H - 104, fill="none", stroke=C["red"], stroke_width=10) + el("rect", x=82, y=74, width=W - 164, height=H - 148, fill="none", stroke=C["ochre"], stroke_width=3)
    return o + body


def wall(f=C["red"], y=760, dado=C["wine"]):
    """An indoor wall in the Pompeian manner: painted panels, thin lines, a darker foot."""
    o = rect(0, 0, W, y, f) + rect(0, y - 150, W, 150, dado) + rect(0, y - 156, W, 8, C["ochre"])
    for i in range(5):
        x = 30 + i * 380; o += el("rect", x=x, y=70, width=340, height=y - 260, fill="none", stroke=C["ochre"], stroke_width=4) + el("rect", x=x + 14, y=84, width=312, height=y - 288, fill="none", stroke=C["cream"], stroke_width=1.5, opacity=.6)
    return o
