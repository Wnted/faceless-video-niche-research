"""Find-it picture puzzles for quiz Shorts: one round, 12-15 s, no intro card, puzzle on screen from frame 1.

  odd     a grid of the same drawn object, one differs in one clear feature
  hidden  find one named small object in a busy scene
  moved   two states of a scene, shown one after the other, one object has changed place
Every picture is drawn here from circles, lines and curves: no outside images, characters, logos or emoji fonts.
A puzzle is a plain dict made by make(kind, seed) and proved by check(p): exactly one answer, the difference is big enough
at phone size (360 px wide) and the answer is clear of YouTube's buttons. The first 6 uploads are the hand-picked LAUNCH list.

python src/find_it.py --sheet out.jpg   launch puzzles, question and answer (no voice, no video)
python src/find_it.py --review DIR      12 numbered first frames at phone size + answer key + solve-test.html, which times a viewer
"""
import base64, io, json, math, random, subprocess, sys, tempfile, time
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

import render as R
import anim as A

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = R.W, R.H, R.FPS
KINDS = ["odd", "hidden", "moved"]
LENGTH = {"odd": 13.0, "hidden": 13.5, "moved": 14.5}  # seconds, always 12-15
ANSWER = 2.5       # the answer is on screen for the last 2.5 s
FADE = 0.3         # cross-fade into frame 0, so the Short loops
FLIPS = (0.0, 3.6, 7.0, 9.0)  # moved: BEFORE, AFTER, BEFORE, AFTER (seconds each state starts)
CARD = (60, 350, 980, 1470)   # the picture; x 60-980, y 350-1470
SAFE = (70, 340, 960, 1480)   # the answer must sit inside: right of 960 are the like / comment buttons, below 1600 the caption
PHONE_W = 360
MIN_PX = {"odd": 70, "hidden": 220, "moved": 220}  # changed pixels at 360 px width, checked for every puzzle
FIRST_N, FIRST_PX = 15, 80  # the first 15 uploads (until the format is judged) only use puzzles with at least 80 changed pixels
STEP = 40          # a pixel counts as changed when a colour channel moves by more than this (0-255)
INK = (43, 32, 54)

# ---------------- drawing ----------------
PX = 480  # master drawing size of an object (its 100 x 100 unit box), scaled down when placed


class Pen:
    """Small drawing helper: unit box 0-100, dark outline round every shape."""
    def __init__(s):
        s.im = Image.new("RGBA", (PX + 2 * 40, PX + 2 * 40), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im); s.k = PX / 100
    def p(s, x, y): return (40 + x * s.k, 40 + y * s.k)
    def pts(s, pts): return [s.p(*q) for q in pts]
    def line(s, pts, col=INK, w=3.4):
        q = s.pts(pts); r = w * s.k / 2
        s.d.line(q, fill=col, width=max(1, int(w * s.k)), joint="curve")
        for x, y in (q[0], q[-1]): s.d.ellipse((x - r, y - r, x + r, y + r), fill=col)
    def poly(s, pts, col, o=3.4, oc=INK):
        s.d.polygon(s.pts(pts), fill=col)
        if o: s.line(list(pts) + [pts[0], pts[1]], oc, o)
    def curve(s, pts, col, o=3.4, oc=INK): s.poly(smooth(pts), col, o, oc)
    def oval(s, cx, cy, rx, ry=None, col=INK, o=3.4, rot=0, oc=INK):
        ry = rx if ry is None else ry; a = math.radians(rot); c, n = math.cos(a), math.sin(a)
        s.poly([(cx + rx * math.cos(t) * c - ry * math.sin(t) * n, cy + rx * math.cos(t) * n + ry * math.sin(t) * c)
                for t in (2 * math.pi * i / 60 for i in range(60))], col, o, oc)
    def box(s, x0, y0, x1, y1, col, r=4, o=3.4):
        n = 8; pts = []
        for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
            pts += [(cx + r * math.cos(math.radians(a0 + 90 * i / n)), cy + r * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n + 1)]
        s.poly(pts, col, o)
    def arc(s, cx, cy, rx, ry, a0, a1, col=INK, w=3.4):
        s.line([(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / 40)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / 40)))
                for i in range(41)], col, w)
    def tube(s, pts, col, w, o=3.4): s.line(pts, INK, w + 2 * o); s.line(pts, col, w)
    def eye(s, x, y, r=3.4): s.oval(x, y, r, col=INK, o=0); s.oval(x + r * .3, y - r * .35, r * .35, col=(255, 255, 255), o=0)


def smooth(pts, n=10):
    """Closed Catmull-Rom curve through pts."""
    out, m = [], len(pts)
    for i in range(m):
        a, b, c, d = pts[i - 1], pts[i], pts[(i + 1) % m], pts[(i + 2) % m]
        for j in range(n):
            t = j / n
            out.append(tuple(.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t
                                   + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
    return out


RED, BLUE, GREEN, YEL = (232, 62, 62), (52, 126, 226), (70, 174, 84), (255, 205, 58)
ORG, PINK, PUR, BRN = (247, 144, 46), (246, 128, 176), (142, 92, 210), (158, 100, 58)
WHT, CREAM, GREY, TEAL = (255, 255, 255), (255, 238, 206), (166, 176, 192), (38, 178, 176)
OBJ = {}  # name -> draw(pen, odd): odd=True draws the version with the one different feature


def obj(name):
    def reg(f): OBJ[name] = f; return f
    return reg


@obj("ladybug")
def _(p, odd=False):
    for y in (38, 56, 74): p.line([(8, y - 4), (92, y - 4)] if y == 56 else [(14, y - 8 + (y > 56) * 12), (86, y - 8 + (y > 56) * 12)], w=4)
    p.line([(42, 14), (34, 4)], w=3); p.line([(58, 14), (66, 4)], w=3)
    p.oval(50, 20, 19, 14, INK); p.oval(50, 56, 38, 38, RED)
    p.line([(50, 19), (50, 93)], w=3.4)
    for x, y in ((32, 42), (68, 42), (27, 63), (73, 63), (39, 80), (61, 80)):
        if not (odd and (x, y) == (73, 63)): p.oval(x, y, 9.4, col=INK, o=0)
    p.oval(43, 17, 3.2, col=WHT, o=0); p.oval(57, 17, 3.2, col=WHT, o=0)


@obj("cupcake")
def _(p, odd=False):
    p.poly([(22, 56), (78, 56), (69, 94), (31, 94)], TEAL)
    for x in (36, 45, 55, 64): p.line([(50 + (x - 50) * 1.25, 60), (x, 91)], R.darken(TEAL, .25), 2.6)
    if not odd: p.line([(52, 12), (60, 3)], (96, 60, 40), 3)
    p.curve([(16, 54), (22, 38), (32, 34), (38, 20), (50, 14), (62, 20), (68, 34), (78, 38), (84, 54), (68, 62), (50, 58), (32, 62)], PINK)
    p.arc(50, 34, 22, 8, 20, 120, R.darken(PINK, .2), 3)
    if not odd: p.oval(50, 13, 8.5, col=RED); p.oval(47, 10, 2.2, col=WHT, o=0)
    for x, y, c in ((34, 46, YEL), (50, 50, BLUE), (65, 46, YEL), (42, 32, WHT), (60, 34, BLUE)): p.oval(x, y, 2.6, col=c, o=0)


@obj("fish")
def _(p, odd=False):
    p.curve([(66, 50), (92, 26), (90, 50), (92, 74)], ORG)
    p.curve([(40, 28), (54, 12), (66, 32)], ORG)
    if not odd: p.curve([(42, 70), (50, 88), (60, 68)], ORG)
    p.oval(42, 50, 34, 24, ORG)
    for x in (42, 56): p.arc(x - 12, 50, 14, 20, -62, 62, WHT, 6)
    p.eye(23, 45, 4.6); p.arc(18, 55, 7, 5, 10, 90, w=2.6)


@obj("butterfly")
def _(p, odd=False):
    for m in (1, -1):
        q = lambda pts: [(50 + m * (x - 50), y) for x, y in pts]
        p.curve(q([(52, 48), (62, 20), (86, 12), (94, 32), (78, 50)]), BLUE)
        p.curve(q([(52, 52), (78, 52), (86, 70), (72, 88), (56, 74)]), PUR)
        p.oval(50 + m * 27, 30, 7.5, col=YEL, o=0)
        if not (odd and m == 1): p.oval(50 + m * 21, 69, 8.4, col=YEL, o=0)
        p.line(q([(51, 26), (58, 8)]), w=2.8)
    p.oval(50, 52, 5.5, 28, INK, o=0)


@obj("mushroom")
def _(p, odd=False):
    p.curve([(38, 54), (62, 54), (64, 78), (70, 92), (30, 92), (36, 78)], CREAM)
    p.curve([(8, 52), (18, 24), (50, 9), (82, 24), (92, 52), (70, 60), (50, 57), (30, 60)], RED)
    for x, y, r in ((50, 25, 7.5), (27, 37, 8.5), (73, 36, 10), (43, 45, 5), (59, 48, 4.5)):
        if not (odd and x == 73): p.oval(x, y, r, col=WHT, o=0)


@obj("die")
def _(p, odd=False):
    p.box(12, 12, 88, 88, WHT, 14)
    for x, y in ((31, 31), (69, 31), (50, 50), (31, 69), (69, 69)):
        if not (odd and x == 50): p.oval(x, y, 9.2, col=RED, o=0)


@obj("gift")
def _(p, odd=False):
    p.box(16, 42, 84, 92, PUR); p.box(10, 30, 90, 47, R.lighten(PUR, .18))
    p.poly([(43, 31), (57, 31), (57, 92), (43, 92)], YEL)
    if not odd: p.curve([(50, 29), (25, 27), (20, 7), (42, 9)], YEL)
    p.curve([(50, 29), (75, 27), (80, 7), (58, 9)], YEL); p.oval(50, 28, 5.4, col=YEL)


@obj("house")
def _(p, odd=False):
    if not odd: p.poly([(67, 12), (79, 12), (79, 42), (67, 42)], RED)
    p.box(20, 44, 80, 92, CREAM); p.poly([(8, 48), (50, 12), (92, 48)], BLUE)
    p.box(42, 62, 58, 92, BRN, 2); p.oval(54, 78, 1.8, col=YEL, o=0)
    for x in (25, 64): p.box(x, 56, x + 12, 70, (160, 220, 250), 2, 2.8)


@obj("duck")
def _(p, odd=False):
    p.curve([(14, 58), (30, 60), (44, 50), (66, 54), (92, 48), (84, 78), (56, 90), (26, 84)], YEL)
    p.oval(34, 34, 20, 20, YEL); p.curve([(18, 32), (4, 36), (6, 44), (20, 43)], ORG)
    if not odd: p.curve([(48, 62), (78, 59), (71, 78), (53, 78)], R.darken(YEL, .2))
    p.eye(29, 30, 4.4)


@obj("umbrella")
def _(p, odd=False):
    p.tube([(50, 46), (50, 84)], BRN, 3.4, 2.4)
    m = -1 if odd else 1
    pts = [(50 + m * (8 - 8 * math.cos(math.radians(a))), 84 + 8 * math.sin(math.radians(a))) for a in range(0, 181, 15)]
    p.tube(pts, BRN, 3.4, 2.4); p.line([(50, 50), (50, 84)], BRN, 3.4)
    p.curve([(6, 52), (16, 26), (50, 10), (84, 26), (94, 52), (79, 46), (64, 53), (50, 46), (36, 53), (21, 46)], RED)
    p.curve([(36, 52), (40, 26), (50, 11), (60, 26), (64, 52), (50, 46)], WHT); p.line([(50, 10), (50, 4)], w=4)


@obj("crown")
def _(p, odd=False):
    p.poly([(12, 78), (8, 32), (30, 52), (50, 20), (70, 52), (92, 32), (88, 78)], YEL); p.box(12, 72, 88, 88, ORG, 3)
    for x, y in ((8, 28), (50, 16), (92, 28)):
        if not (odd and x == 92): p.oval(x, y, 7, col=RED)
    for x in (27, 50, 73): p.oval(x, 80, 4.4, col=BLUE, o=2.4)


@obj("cactus")
def _(p, odd=False):
    if not odd: p.tube([(68, 58), (80, 56), (80, 40)], GREEN, 11)
    p.tube([(34, 50), (20, 48), (20, 34)], GREEN, 11)
    p.box(35, 12, 65, 74, GREEN, 15)
    for x in (44, 56): p.line([(x, 24), (x, 66)], R.darken(GREEN, .25), 2.6)
    p.poly([(28, 70), (72, 70), (66, 94), (34, 94)], ORG); p.oval(50, 11, 6, col=PINK)


@obj("donut")
def _(p, odd=False):
    p.oval(50, 50, 42, 40, (222, 160, 92)); p.curve([(12, 50), (22, 22), (50, 12), (78, 22), (88, 50), (76, 70), (62, 74), (50, 82), (36, 75), (22, 70)], PINK)
    p.oval(50, 48, 13, 12, R.darken(PINK, .55))
    for i, (x, y) in enumerate(((26, 40), (38, 24), (60, 23), (76, 38), (74, 58), (58, 68), (38, 67), (24, 56))):
        a = i * 1.1
        p.line([(x - 3 * math.cos(a), y - 3 * math.sin(a)), (x + 3 * math.cos(a), y + 3 * math.sin(a))], (WHT, YEL, BLUE)[i % 3], 3.6)
    if odd: p.d.ellipse((*p.p(70, 6), *p.p(104, 40)), fill=(0, 0, 0, 0)); p.arc(87, 23, 17, 17, 88, 196)


@obj("owl")
def _(p, odd=False):
    p.poly([(20, 30), (18, 6), (40, 20)], BRN); p.poly([(80, 30), (82, 6), (60, 20)], BRN)
    p.oval(50, 54, 36, 40, BRN); p.oval(50, 70, 21, 21, CREAM, 0)
    p.oval(34, 38, 14.5, col=WHT); p.oval(66, 38, 14.5, col=WHT if not odd else R.lighten(BRN, .3))
    p.eye(36, 39, 6.4)
    if odd: p.arc(66, 38, 9, 6, 10, 170, w=3.4)
    else: p.eye(64, 39, 6.4)
    p.poly([(45, 48), (55, 48), (50, 59)], ORG, 2.8)
    for x in (40, 60): p.line([(x, 93), (x, 96)], ORG, 6)


@obj("car")
def _(p, odd=False):
    p.curve([(22, 48), (32, 26), (66, 26), (80, 48)], RED); p.box(5, 46, 95, 72, RED, 9)
    p.poly([(31, 45), (36, 32), (48, 32), (48, 45)], (178, 226, 250), 2.6)
    if not odd: p.poly([(54, 45), (54, 32), (64, 32), (72, 45)], (178, 226, 250), 2.6)
    for x in (27, 73): p.oval(x, 73, 11, col=INK); p.oval(x, 73, 5, col=GREY, o=0)
    p.oval(90, 54, 3.6, col=YEL, o=2)


@obj("strawberry")
def _(p, odd=False):
    p.curve([(50, 96), (20, 66), (14, 36), (34, 24), (50, 28), (66, 24), (86, 36), (80, 66)], RED)
    for x, y in ((32, 44), (50, 46), (68, 44), (40, 62), (60, 62), (50, 78)): p.oval(x, y, 2, 3.2, YEL, 0)
    p.poly([(50, 34), (38, 40), (36, 27), (20, 24), (38, 17), (50, 6), (62, 17), (80, 24), (64, 27), (62, 40)], GREEN)


@obj("cup")
def _(p, odd=False):
    p.arc(72, 52, 17, 15, -90, 90, INK, 11); p.arc(72, 52, 17, 15, -90, 90, TEAL, 5)
    p.curve([(18, 28), (76, 28), (75, 72), (66, 86), (28, 86), (19, 72)], TEAL); p.oval(47, 28, 30, 7, (112, 66, 44)); p.oval(40, 60, 9, col=WHT, o=0)


@obj("key")
def _(p, odd=False):
    p.tube([(40, 50), (90, 50)], YEL, 6); p.tube([(74, 52), (74, 66)], YEL, 5); p.tube([(88, 52), (88, 64)], YEL, 5); p.line([(40, 50), (90, 50)], YEL, 6)
    p.oval(26, 50, 19, col=YEL); p.oval(24, 50, 8, col=INK, o=0)


@obj("star")
def _(p, odd=False):
    p.poly([(50 + r * math.sin(a), 53 - r * math.cos(a)) for i in range(10) for r, a in [((44, 20)[i % 2], i * math.pi / 5)]], YEL)


@obj("apple")
def _(p, odd=False):
    p.line([(50, 28), (54, 10)], BRN, 5); p.curve([(56, 20), (70, 6), (84, 12), (72, 24)], GREEN)
    p.curve([(50, 28), (72, 22), (88, 42), (80, 74), (62, 92), (50, 88), (38, 92), (20, 74), (12, 42), (28, 22)], RED); p.arc(34, 48, 12, 14, 180, 260, WHT, 4)


@obj("banana")
def _(p, odd=False):
    p.curve([(12, 22), (22, 18), (32, 46), (56, 66), (88, 64), (92, 74), (62, 88), (28, 72), (12, 44)], YEL); p.line([(14, 20), (19, 18)], BRN, 7); p.line([(90, 67), (91, 72)], BRN, 5)


@obj("beach ball")
def _(p, odd=False):
    p.oval(50, 50, 42, col=WHT)
    for a, c in ((-90, RED), (30, BLUE), (150, YEL)):
        t = lambda d, r: (50 + r * math.cos(math.radians(a + d)), 50 + r * math.sin(math.radians(a + d)))
        p.curve([(50, 50), t(-24, 20), t(-28, 41), t(0, 42), t(28, 41), t(24, 20)], c, 2.6)
    p.oval(50, 50, 5, col=WHT, o=2.6)


@obj("book")
def _(p, odd=False):
    p.box(18, 12, 84, 90, BLUE, 5); p.poly([(26, 78), (82, 78), (82, 88), (26, 88)], WHT, 2.6); p.line([(28, 14), (28, 76)], R.darken(BLUE, .3), 4); p.box(40, 26, 72, 44, YEL, 3, 2.6)


@obj("pencil")
def _(p, odd=False):
    p.poly([(22, 42), (76, 42), (76, 58), (22, 58)], YEL); p.line([(22, 50), (74, 50)], ORG, 3); p.poly([(76, 42), (96, 50), (76, 58)], CREAM); p.poly([(89, 47), (96, 50), (89, 53)], INK, 1)
    p.box(4, 42, 16, 58, PINK, 3); p.poly([(15, 42), (23, 42), (23, 58), (15, 58)], GREY)


@obj("candle")
def _(p, odd=False):
    p.box(36, 38, 64, 92, WHT, 4)
    for y in (50, 64, 78): p.line([(38, y + 6), (62, y - 4)], RED, 5)
    p.line([(50, 38), (50, 28)], w=3); p.curve([(50, 6), (60, 22), (50, 32), (40, 22)], ORG); p.curve([(50, 16), (54, 24), (50, 29), (46, 24)], YEL, 0)


@obj("clock")
def _(p, odd=False):
    p.line([(28, 84), (20, 95)], w=6); p.line([(72, 84), (80, 95)], w=6); p.oval(27, 17, 12, 10, ORG, rot=-35); p.oval(73, 17, 12, 10, ORG, rot=35)
    p.oval(50, 54, 38, col=ORG); p.oval(50, 54, 28, col=WHT, o=2.6)
    for i in range(12): p.oval(50 + 23 * math.sin(i * math.pi / 6), 54 - 23 * math.cos(i * math.pi / 6), 1.6, col=INK, o=0)
    p.line([(50, 54), (50, 36)], w=4); p.line([(50, 54), (63, 60)], w=4)


@obj("sailboat")
def _(p, odd=False):
    p.line([(50, 8), (50, 70)], BRN, 5); p.poly([(55, 12), (55, 62), (90, 62)], WHT); p.poly([(45, 22), (45, 62), (16, 62)], RED); p.curve([(6, 69), (50, 71), (94, 69), (78, 92), (24, 92)], BLUE)


@obj("tree")
def _(p, odd=False):
    p.box(42, 74, 58, 95, BRN, 2); p.poly([(50, 40), (86, 78), (14, 78)], GREEN); p.poly([(50, 22), (80, 56), (20, 56)], GREEN); p.poly([(50, 4), (72, 34), (28, 34)], GREEN)


@obj("flower")
def _(p, odd=False):
    p.tube([(50, 50), (50, 92)], GREEN, 4, 2.4); p.curve([(52, 82), (66, 66), (80, 70), (68, 84)], GREEN)
    for i in range(6): p.oval(50 + 19 * math.cos(i * math.pi / 3), 33 + 19 * math.sin(i * math.pi / 3), 11.5, col=WHT)
    p.oval(50, 33, 11, col=YEL)


@obj("heart")
def _(p, odd=False):
    p.curve([(50, 90), (18, 58), (10, 34), (22, 16), (40, 16), (50, 30), (60, 16), (78, 16), (90, 34), (82, 58)], RED); p.arc(30, 34, 10, 10, 180, 270, WHT, 4)


@obj("balloon")
def _(p, odd=False):
    p.line([(50, 70), (46, 80), (54, 88), (50, 97)], w=2.6); p.poly([(50, 64), (43, 74), (57, 74)], PUR); p.oval(50, 37, 29, 33, PUR); p.arc(42, 30, 12, 14, 180, 260, WHT, 4)


@obj("ice cream")
def _(p, odd=False):
    p.poly([(28, 46), (72, 46), (50, 96)], (226, 164, 90)); p.line([(38, 50), (56, 80)], BRN, 2.4); p.line([(62, 50), (44, 80)], BRN, 2.4)
    p.oval(50, 30, 27, 25, PINK); p.curve([(22, 38), (34, 34), (50, 38), (66, 34), (78, 38), (74, 50), (62, 46), (50, 54), (38, 46), (26, 50)], PINK); p.arc(42, 24, 10, 8, 180, 270, WHT, 4)


@obj("bell")
def _(p, odd=False):
    p.oval(50, 84, 9, col=ORG); p.oval(50, 13, 7, col=ORG); p.curve([(50, 14), (72, 26), (76, 58), (90, 78), (50, 82), (10, 78), (24, 58), (28, 26)], YEL); p.arc(42, 40, 9, 18, 180, 260, WHT, 4)


@obj("top hat")
def _(p, odd=False):
    p.oval(50, 82, 44, 11, (72, 66, 96)); p.poly([(26, 14), (74, 14), (70, 80), (30, 80)], (72, 66, 96)); p.poly([(29, 62), (71, 62), (70, 78), (30, 78)], RED); p.oval(50, 14, 24, 6, (96, 90, 124))


@obj("sock")
def _(p, odd=False):
    p.curve([(34, 10), (66, 10), (66, 50), (88, 70), (84, 90), (60, 92), (34, 66)], GREEN); p.box(31, 6, 69, 22, WHT, 3); p.curve([(74, 60), (90, 72), (84, 90), (70, 86)], RED, 2.8); p.line([(36, 36), (65, 36)], WHT, 5)


@obj("light bulb")
def _(p, odd=False):
    p.oval(50, 38, 30, 31, YEL); p.poly([(37, 62), (63, 62), (61, 74), (39, 74)], YEL, 2.8); p.box(38, 72, 62, 90, GREY, 4); p.line([(40, 81), (60, 81)], w=2.6)
    p.line([(42, 60), (40, 40), (50, 48), (60, 40), (58, 60)], ORG, 3)


@obj("padlock")
def _(p, odd=False):
    p.arc(50, 40, 20, 26, 180, 360, INK, 14); p.arc(50, 40, 20, 26, 180, 360, GREY, 7); p.box(18, 42, 82, 92, ORG, 8); p.oval(50, 62, 7, col=INK, o=0); p.line([(50, 64), (50, 78)], w=6)


@obj("leaf")
def _(p, odd=False):
    p.line([(24, 78), (10, 92)], BRN, 5); p.curve([(22, 80), (18, 44), (44, 16), (90, 10), (84, 56), (56, 82)], GREEN); p.line([(24, 78), (74, 26)], R.darken(GREEN, .3), 3)
    for x, y in ((38, 63), (52, 49)): p.line([(x, y), (x + 1, y - 20)], R.darken(GREEN, .3), 2.6); p.line([(x, y), (x + 20, y - 1)], R.darken(GREEN, .3), 2.6)


@obj("moon")
def _(p, odd=False):
    p.poly([(56 + 40 * math.cos(math.radians(a)), 50 + 40 * math.sin(math.radians(a))) for a in range(60, 301, 8)]
           + [(74 + 32 * math.cos(math.radians(a)), 50 + 36 * math.sin(math.radians(a))) for a in range(268, 91, -8)], (250, 226, 130))


@obj("snail")
def _(p, odd=False):
    p.curve([(8, 48), (18, 40), (30, 50), (34, 74), (86, 76), (94, 88), (20, 90), (12, 74)], (240, 200, 140)); p.line([(14, 44), (8, 28)], w=3); p.line([(22, 43), (26, 27)], w=3)
    p.oval(8, 27, 3.4); p.oval(26, 26, 3.4); p.oval(60, 52, 29, 28, PUR); p.arc(60, 52, 17, 16, 40, 330, WHT, 4); p.arc(62, 52, 7, 7, 60, 330, WHT, 4)


@obj("bee")
def _(p, odd=False):
    p.oval(42, 26, 15, 20, (206, 236, 252), rot=-18); p.oval(64, 27, 13, 18, (206, 236, 252), rot=22); p.poly([(86, 54), (98, 60), (86, 66)], INK, 1)
    p.oval(52, 60, 36, 24, YEL)
    for x, h in ((44, 22.5), (60, 23), (75, 16)): p.line([(x, 60 - h + 4), (x, 60 + h - 4)], w=7.5)
    p.eye(26, 55, 4); p.arc(24, 63, 6, 4, 20, 120, w=2.6)


@obj("carrot")
def _(p, odd=False):
    for x in (34, 50, 66): p.curve([(50, 32), (x - 7, 12), (x, 3), (x + 7, 12)], GREEN, 3)
    p.curve([(50, 98), (30, 50), (32, 32), (50, 27), (68, 32), (70, 50)], ORG)
    for y, a, b in ((44, 33, 48), (56, 54, 66), (68, 40, 50)): p.line([(a, y), (b, y + 1)], R.darken(ORG, .25), 3)


@obj("pizza slice")
def _(p, odd=False):
    p.poly([(12, 26), (88, 26), (50, 96)], YEL); p.curve([(8, 24), (28, 10), (72, 10), (92, 24), (84, 33), (50, 27), (16, 33)], (214, 148, 80))
    for x, y in ((36, 42), (62, 44), (50, 66)): p.oval(x, y, 7.6, col=RED, o=2.6)


@obj("lollipop")
def _(p, odd=False):
    p.tube([(50, 60), (50, 95)], WHT, 4, 2.6); p.oval(50, 34, 30, col=PINK)
    p.line([(50 + (4 + a / 32) * math.cos(math.radians(a)), 34 + (4 + a / 32) * math.sin(math.radians(a))) for a in range(0, 640, 12)], WHT, 5)


@obj("button")
def _(p, odd=False):
    p.oval(50, 50, 40, col=TEAL); p.arc(50, 50, 30, 30, 0, 360, R.darken(TEAL, .28), 3.4)
    for x in (39, 61):
        for y in (39, 61): p.oval(x, y, 5.6, col=INK, o=0)


@obj("scissors")
def _(p, odd=False):
    p.poly([(44, 56), (72, 6), (78, 14), (56, 62)], GREY); p.poly([(56, 56), (28, 6), (22, 14), (44, 62)], R.lighten(GREY, .3))
    for x in (32, 68): p.arc(x, 77, 13, 14, 0, 360, INK, 13); p.arc(x, 77, 13, 14, 0, 360, RED, 6.4)
    p.oval(50, 53, 3, col=INK)


@obj("spoon")
def _(p, odd=False): p.tube([(50, 44), (50, 92)], GREY, 6); p.oval(50, 26, 17, 22, GREY); p.oval(50, 27, 10, 14, R.lighten(GREY, .45), 0)


@obj("anchor")
def _(p, odd=False):
    p.arc(50, 17, 9, 9, 0, 360, INK, 11); p.arc(50, 17, 9, 9, 0, 360, BLUE, 4.6); p.tube([(50, 30), (50, 86)], BLUE, 7); p.tube([(32, 38), (68, 38)], BLUE, 6)
    p.tube([(16, 62), (22, 78), (36, 88), (50, 90), (64, 88), (78, 78), (84, 62)], BLUE, 7); p.line([(50, 30), (50, 88)], BLUE, 7)


@obj("kite")
def _(p, odd=False):
    p.line([(50, 70), (42, 80), (56, 88), (48, 98)], w=2.8); p.poly([(50, 4), (80, 34), (50, 74), (20, 34)], ORG); p.poly([(50, 4), (80, 34), (50, 34)], YEL, 2.6); p.poly([(20, 34), (50, 34), (50, 74)], RED, 2.6)


@obj("magnet")
def _(p, odd=False):
    p.line([(24, 20), (24, 54)] + [(50 - 26 * math.cos(math.radians(a)), 54 + 26 * math.sin(math.radians(a))) for a in range(0, 181, 10)] + [(76, 20)], INK, 26)
    p.line([(24, 30), (24, 54)] + [(50 - 26 * math.cos(math.radians(a)), 54 + 26 * math.sin(math.radians(a))) for a in range(0, 181, 10)] + [(76, 30)], RED, 19)
    for x in (24, 76): p.box(x - 11, 6, x + 11, 28, WHT, 2, 3)


@obj("glasses")
def _(p, odd=False):
    p.arc(50, 48, 10, 8, 200, 340, INK, 5)
    for x in (27, 73): p.oval(x, 54, 21, 19, (176, 226, 244), 6.5, oc=PUR)
    for x in (22, 68): p.line([(x - 5, 55), (x + 4, 46)], WHT, 4)


@obj("envelope")
def _(p, odd=False): p.box(8, 24, 92, 80, CREAM, 4); p.poly([(9, 26), (91, 26), (50, 58)], R.darken(CREAM, .07)); p.oval(50, 56, 7, col=RED, o=2.6)


@obj("rocket")
def _(p, odd=False):
    p.curve([(42, 78), (58, 78), (50, 98)], ORG); p.poly([(30, 56), (14, 82), (34, 76)], RED); p.poly([(70, 56), (86, 82), (66, 76)], RED)
    p.curve([(50, 2), (68, 26), (70, 58), (62, 80), (38, 80), (30, 58), (32, 26)], WHT); p.curve([(50, 2), (62, 16), (64, 26), (36, 26), (38, 16)], RED); p.oval(50, 44, 9, col=(120, 200, 240))


@obj("acorn")
def _(p, odd=False): p.line([(50, 20), (54, 6)], BRN, 6); p.curve([(20, 44), (80, 44), (74, 72), (50, 94), (26, 72)], (206, 140, 70)); p.curve([(12, 44), (22, 22), (50, 16), (78, 22), (88, 44), (50, 52)], BRN)


@obj("snowman")
def _(p, odd=False):
    p.oval(50, 71, 27, 25, WHT); p.oval(50, 31, 19, 18, WHT); p.tube([(33, 47), (67, 47)], RED, 7, 2.6); p.box(35, 3, 65, 14, (72, 66, 96), 2); p.line([(28, 15), (72, 15)], w=5)
    p.eye(43, 28, 2.6); p.eye(57, 28, 2.6); p.poly([(50, 32), (66, 36), (50, 38)], ORG, 2); p.oval(50, 62, 2.8); p.oval(50, 74, 2.8)


@obj("pumpkin")
def _(p, odd=False):
    p.line([(50, 24), (56, 8)], GREEN, 8)
    for x, r in ((26, 20), (74, 20), (38, 20), (62, 20)): p.oval(x, 57, r, 32, ORG)
    p.oval(50, 57, 16, 34, R.lighten(ORG, .12))


@obj("shell")
def _(p, odd=False):
    p.box(38, 80, 62, 93, PINK, 3); p.curve([(50, 88), (12, 58), (10, 34), (28, 14), (50, 8), (72, 14), (90, 34), (88, 58)], PINK)
    for x in (22, 36, 50, 64, 78): p.line([(50 + (x - 50) * .2, 80), (x, 22 + abs(x - 50) * .5)], R.darken(PINK, .3), 3)


@obj("watermelon")
def _(p, odd=False):
    arc = lambda r: [(50 + r * math.cos(math.radians(a)), 28 + r * math.sin(math.radians(a))) for a in range(0, 181, 6)]
    p.poly(arc(46), GREEN); p.poly(arc(38), WHT, 0); p.poly(arc(33), RED, 0)
    for x, y in ((34, 38), (50, 36), (66, 38), (42, 49), (58, 49)): p.oval(x, y, 2, 3.2, INK, 0)


@obj("trophy")
def _(p, odd=False):
    for x in (24, 76): p.arc(x, 30, 13, 13, 0, 360, INK, 10); p.arc(x, 30, 13, 13, 0, 360, YEL, 4.4)
    p.box(30, 80, 70, 93, BRN, 3); p.poly([(45, 60), (55, 60), (58, 80), (42, 80)], YEL); p.curve([(24, 12), (76, 12), (70, 48), (50, 66), (30, 48)], YEL); p.oval(50, 34, 6, col=WHT, o=0)


@obj("drum")
def _(p, odd=False):
    p.box(12, 34, 88, 84, BLUE, 10); p.line([(14, 44), (32, 78), (50, 44), (68, 78), (86, 44)], YEL, 4); p.oval(50, 34, 38, 12, WHT); p.line([(30, 6), (46, 30)], BRN, 5); p.line([(74, 6), (58, 30)], BRN, 5)


# odd puzzles: object -> (plural for the title, one-line reason). The feature itself is drawn with odd=True.
ODD = {"ladybug": "One spot is missing", "cupcake": "No cherry on top", "fish": "No fin underneath", "butterfly": "One yellow dot is missing",
       "mushroom": "One white spot is missing", "die": "It shows four, not five", "gift": "Half the bow is missing", "house": "No chimney",
       "duck": "It has no wing", "umbrella": "The handle points the other way", "crown": "One red ball is missing", "cactus": "One arm is missing",
       "donut": "One bite is missing", "owl": "One eye is closed", "car": "One window is missing"}
# never shown together with a target that a viewer could mix up with them
CONFUSE = [{"apple", "strawberry"}, {"balloon", "lollipop"}, {"button", "beach ball", "donut"}, {"star", "crown"}, {"key", "padlock"}, {"kite", "sailboat"},
           {"cupcake", "ice cream"}, {"leaf", "tree"}, {"spoon", "key"}, {"owl", "duck"}, {"bee", "butterfly", "ladybug"}, {"candle", "light bulb"},
           {"shell", "snail"}, {"heart", "strawberry"}, {"top hat", "snowman", "crown"}, {"trophy", "cup"}, {"die", "gift"}, {"acorn", "mushroom"}, {"moon", "banana"}]
TARGETS = ["key", "star", "button", "spoon", "heart", "candle", "moon", "apple", "banana", "acorn", "leaf", "bee", "snail", "shell", "bell", "pencil",
           "carrot", "scissors", "die", "ladybug", "umbrella", "glasses"]  # hidden: things everyone can name


# ---------------- sprites and surfaces ----------------
@lru_cache(maxsize=None)
def master(name, odd=False):
    p = Pen(); OBJ[name](p, odd); return p.im


@lru_cache(maxsize=1200)
def half(name, size, odd):
    im = master(name, odd); return im.resize((round(im.width * 2 * size / PX), round(im.height * 2 * size / PX)), Image.LANCZOS)


@lru_cache(maxsize=2400)
def sprite(name, size, rot=0, odd=False):
    """The object at `size` px (its 100-unit box), rotated, with a soft drop shadow. The image centre is the box centre."""
    im = half(name, size, odd); k = .5  # turned at twice the size, then halved: sharp and 8x faster than turning the master
    if rot: im = im.rotate(rot, Image.BICUBIC, expand=True)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    pad = 10; out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (20, 10, 30, 0)); a = Image.new("L", out.size, 0); a.paste(im.getchannel("A"), (pad + 3, pad + 7))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(5)).point(lambda v: v * 2 // 5))
    out.alpha_composite(sh); out.alpha_composite(im, (pad, pad)); return out


@lru_cache(maxsize=None)
def mean_color(name):
    a = np.asarray(master(name).resize((40, 40), Image.BOX), np.float32); m = a[..., 3] > 128
    m &= a[..., :3].sum(-1) > 200  # not the outline
    return a[..., :3][m].mean(0) if m.any() else np.zeros(3)


CW, CH = CARD[2] - CARD[0], CARD[3] - CARD[1]


def _planks(d, c, n, seed):
    r = random.Random(seed); h = CH / n
    for i in range(n):
        d.rectangle((0, i * h, CW, (i + 1) * h), fill=R.darken(c, .05 * (i % 2) + .03 * r.random())); d.line((0, i * h, CW, i * h), fill=R.darken(c, .22), width=4)
        for _ in range(5):
            x, y, L = r.uniform(-50, CW), i * h + r.uniform(15, h - 15), r.uniform(80, 260); d.line((x, y, x + L, y), fill=R.darken(c, .12), width=3)


@lru_cache(maxsize=32)
def surface(name, rows=0):
    """The place the objects lie on (rows > 0: a wall with that many shelves)."""
    r = random.Random(name); im = Image.new("RGB", (CW, CH)); d = ImageDraw.Draw(im)
    if name == "picnic":
        d.rectangle((0, 0, CW, CH), fill=(255, 250, 244)); n = 92
        for i in range(0, CW, n * 2): d.rectangle((i, 0, i + n, CH), fill=(250, 196, 196))
        for j in range(0, CH, n * 2):
            for i in range(0, CW, n): d.rectangle((i, j, i + n, j + n), fill=(238, 132, 136) if (i // n) % 2 == 0 else (250, 196, 196))
    elif name == "sand":
        d.rectangle((0, 0, CW, CH), fill=(246, 220, 164))
        for _ in range(900): x, y, q = r.uniform(0, CW), r.uniform(0, CH), r.uniform(1.5, 4); d.ellipse((x - q, y - q, x + q, y + q), fill=(230, 198, 136))
        for j in range(40, CH, 150): d.line([(x, j + 14 * math.sin(x / 70 + j)) for x in range(0, CW + 20, 20)], fill=(234, 204, 144), width=7)
    elif name == "grass":
        d.rectangle((0, 0, CW, CH), fill=(142, 208, 104))
        for _ in range(420): x, y = r.uniform(0, CW), r.uniform(0, CH); d.line([(x - 9, y - 14), (x, y), (x + 8, y - 16)], fill=(114, 182, 82), width=4)
    elif name == "night":
        d.rectangle((0, 0, CW, CH), fill=(44, 48, 112))
        for _ in range(170): x, y, q = r.uniform(0, CW), r.uniform(0, CH), r.uniform(1.5, 4.5); d.ellipse((x - q, y - q, x + q, y + q), fill=(120, 128, 200))
    elif name == "water":
        d.rectangle((0, 0, CW, CH), fill=(104, 200, 226))
        for j in range(30, CH, 74):
            for i in range(-40 + (j // 74 % 2) * 70, CW, 140): d.arc((i, j, i + 70, j + 30), 190, 350, fill=(158, 224, 240), width=6)
    elif name == "desk": _planks(d, (206, 154, 104), 7, name)
    else:  # wall colours
        c = {"wall blue": (150, 204, 236), "wall mint": (170, 224, 196), "wall yellow": (255, 226, 140), "wall lilac": (206, 186, 240)}[name]
        d.rectangle((0, 0, CW, CH), fill=c)
        for i in range(0, CW, 80): d.rectangle((i, 0, i + 40, CH), fill=R.lighten(c, .16))
    for k in range(rows):
        y = round((k + 1) * CH / rows) - 26
        d.rectangle((0, y, CW, y + 20), fill=(172, 112, 66)); d.rectangle((0, y, CW, y + 5), fill=(204, 144, 92)); d.rectangle((0, y + 20, CW, y + 26), fill=R.darken(tuple(im.getpixel((5, max(0, y - 30)))), .25))
    return im


PLACES = {"picnic": "picnic blanket", "sand": "beach", "grass": "lawn", "night": "night sky", "water": "pool", "desk": "desk",
          "wall blue": "shelves", "wall mint": "shelves", "wall yellow": "shelves", "wall lilac": "shelves"}
BACK = {"picnic": ((214, 48, 64), (250, 130, 70)), "sand": ((0, 120, 200), (0, 190, 200)), "grass": ((20, 120, 80), (90, 180, 60)),
        "night": ((24, 20, 84), (98, 40, 160)), "water": ((0, 84, 170), (20, 170, 200)), "desk": ((20, 88, 96), (40, 150, 130)),
        "wall blue": ((36, 64, 170), (90, 60, 200)), "wall mint": ((0, 110, 110), (30, 170, 120)), "wall yellow": ((226, 90, 30), (250, 160, 30)),
        "wall lilac": ((90, 40, 170), (190, 60, 170))}  # page colours round the picture, top and bottom
ODD_COLORS = [((255, 214, 224), (214, 40, 110), (244, 110, 90)), ((206, 236, 255), (20, 80, 190), (0, 160, 210)), ((214, 244, 206), (10, 110, 90), (90, 180, 60)),
              ((255, 236, 176), (220, 80, 30), (250, 160, 30)), ((228, 216, 255), (80, 40, 170), (170, 60, 190))]  # tile, page top, page bottom


# ---------------- puzzles ----------------
X0, X1, Y0, Y1 = 78, 954, CARD[1] + 14, CARD[3] - 14  # objects stay in here
GRIDS = [(8, 9), (7, 8), (6, 7), (5, 6), (4, 5)]  # columns, rows


def cell(c, r): return (X1 - X0) / c, (Y1 - Y0) / r


@lru_cache(maxsize=None)
def odd_px(thing, size):
    """Changed pixels at phone size between the normal and the odd drawing."""
    ims = []
    for odd in (False, True):
        s = sprite(thing, size, 0, odd); b = Image.new("RGB", (size + 60, size + 60), (236, 236, 236)); b.paste(s, ((b.width - s.width) // 2, (b.height - s.height) // 2), s); ims.append(b)
    return int(changed(*ims).sum())


def odd_grids(thing):
    """Grids that make this object about as hard as the others: a small detail gets few big tiles, a big one many small
    tiles. The two finest where the difference is big enough, without those where it would jump out."""
    ok = [(g, odd_px(thing, round(min(cell(*g)) * .82))) for g in GRIDS]; ok = [(g, n) for g, n in ok if n >= MIN_PX["odd"] * 1.1][:2]
    return [g for i, (g, n) in enumerate(ok) if i == 0 or n <= MIN_PX["odd"] * 2]


def items_odd(rng, thing=None, grid=None, colors=None):
    thing = thing or rng.choice(sorted(ODD)); c, r = grid or rng.choice(odd_grids(thing))
    dx, dy = cell(c, r); size = round(min(dx, dy) * .82)
    it = [dict(name=thing, x=round(X0 + (i % c + .5) * dx), y=round(Y0 + (i // c + .5) * dy), size=size, rot=rng.choice((-14, -9, -5, 0, 5, 9, 14)), odd=False)
          for i in range(c * r)]
    mid = [i for i in range(c * r) if not (abs(i % c - (c - 1) / 2) < 1.1 and abs(i // c - (r - 1) / 2) < 1.1)]  # the eye starts in the middle: never there
    t = rng.choice(mid); it[t]["odd"] = True
    return it, t, dict(cell=[round(dx), round(dy)], grid=[c, r], colors=rng.randrange(len(ODD_COLORS)) if colors is None else colors)


def others(target):
    """Objects that may be shown next to `target`."""
    no = {target}.union(*([g for g in CONFUSE if target in g] or [set()])); return sorted(set(OBJ) - no)


def items_hidden(rng, target=None, place=None):
    target = target or rng.choice(TARGETS); place = place or rng.choice(sorted(PLACES)); pool = others(target)
    near = sorted(pool, key=lambda n: float(np.abs(mean_color(n) - mean_color(target)).sum()))[:14]  # same colours as the target: no pop-out
    shelf = place.startswith("wall"); c, r = (8, 7) if shelf else rng.choice([(8, 9), (8, 10)])
    dx, dy = (X1 - X0) / c, (CH / r if shelf else (Y1 - Y0) / r); size = round(min(dx, dy) * (.96 if shelf else 1.0))
    names, last = [], []
    for i in range(c * r):
        opts = [n for n in (near if rng.random() < .45 else pool) if n not in last[-c - 1:]]; n = rng.choice(opts); names.append(n); last.append(n)
    ok = [i for i in range(c * r) if not (abs(i % c - (c - 1) / 2) < 1.6 and abs(i // c - (r - 1) / 2) < 1.6)]
    t = rng.choice(ok); names[t] = target; it = []
    for i, n in enumerate(names):
        if shelf: x, y, rot = X0 + (i % c + .5) * dx, CARD[1] + (i // c + 1) * dy - 26 - size * .5 + foot(n, size), 0
        else:
            x = X0 + (i % c + .5 + (.14 if i // c % 2 else -.14)) * dx + rng.uniform(-9, 9); y = Y0 + (i // c + .5) * dy + rng.uniform(-9, 9); rot = rng.choice(range(-40, 41, 10))
        z = size if shelf or i == t else round(size * rng.choice((.84, .92, 1, 1.08, 1.16)))  # a pile of things, not a table
        if not shelf: x, y = min(max(x, X0 + z * .5), X1 + 10 - z * .5), min(max(y, Y0 + z * .5), Y1 - z * .5)
        it.append(dict(name=n, x=round(x), y=round(y), size=z, rot=rot, odd=False))
    return it, t, dict(place=place, rows=r if shelf else 0)


def foot(name, size):
    """How far the lowest drawn pixel is above the bottom of the box: objects stand on the shelf instead of floating."""
    return round((PX + 80 - 40 - master(name).getbbox()[3]) * size / PX)


def items_moved(rng, place=None):
    place = place or rng.choice(sorted(PLACES)); shelf = place.startswith("wall"); c, r = 4, 5
    dx, dy = (X1 - X0) / c, CH / r; size = round(min(dx, dy) * (.84 if shelf else .78)); n = rng.choice((12, 13, 14)); pick = []
    for q in rng.sample(sorted(OBJ), len(OBJ)):  # different objects, none that look alike
        if len(pick) < n and not any(q in g and set(pick) & g for g in CONFUSE): pick.append(q)
    slots = rng.sample(range(c * r), c * r); used, free = slots[:n], slots[n:]
    def at(k, name):
        x = X0 + (k % c + .5) * dx; y = CARD[1] + (k // c + 1) * dy - 26 - size * .5 + foot(name, size) if shelf else CARD[1] + (k // c + .5) * dy
        return [round(x if shelf else x + rng.uniform(-14, 14)), round(y if shelf else y + rng.uniform(-10, 10))]
    it = [dict(name=q, odd=False, size=size, rot=0 if shelf else rng.choice(range(-20, 21, 5)), **dict(zip("xy", at(k, q)))) for q, k in zip(pick, used)]
    t = rng.randrange(n); a = used[t]
    far = [k for k in free if abs(k % c - a % c) + abs(k // c - a // c) in (2, 3)] or free
    return it, t, dict(place=place, rows=r if shelf else 0, to=at(rng.choice(far), pick[t]))


def neighbour(p):
    """The object right beside the hidden one that is in the picture only once, so "next to the X" names one place. None: no such object."""
    t = p["items"][p["target"]]; names = [q["name"] for q in p["items"]]; far = lambda q: math.hypot(q["x"] - t["x"], q["y"] - t["y"])
    near = [q for q in p["items"] if q is not t and names.count(q["name"]) == 1 and far(q) < t["size"] * 1.75]
    return min(near, key=far)["name"] if near else None


def words(p):
    """Prompt on screen, spoken prompt, one-line reason, titles. True by construction, checked by claims_lint."""
    t = p["items"][p["target"]]; n = t["name"]; many = n in ("scissors", "glasses")
    if p["kind"] == "odd":
        return dict(prompt=f"One {n} is different", say=f"One {n} is different. Can you find it?", reason=ODD[n], say_answer=f"Here! {ODD[n]}.",
                    titles=[f"Find the odd {n}", f"One {n} is different", f"Can you spot the odd {n}?"])
    if p["kind"] == "hidden":
        near = neighbour(p) or "?"  # check() refuses the puzzle when there is none
        return dict(prompt=f"Find the {n}", say=f"Can you find the {n}?", reason=f"Next to the {near}", say_answer=f"Here! Next to the {near}.",
                    titles=[f"Can you find the hidden {n}?", f"Find the hidden {n}", f"Where {'are' if many else 'is'} the {n}?"])
    dx, dy = p["to"][0] - t["x"], p["to"][1] - t["y"]  # another row or column is 200+ px away, the random nudge at most 28
    way = " and ".join(w for w in ("" if abs(dy) < 100 else "down" if dy > 0 else "up", "" if abs(dx) < 100 else "right" if dx > 0 else "left") if w)
    pl = PLACES[p["place"]]; pre = "in" if pl in ("night sky", "pool") else "on"
    return dict(prompt="What moves?", say="One thing moves. Can you catch it?", reason=f"The {n} moved {way}", say_answer=f"The {n} moved {way}!",
                titles=[f"What moved {pre} the {pl}?", f"One thing moved {pre} the {pl}", f"Spot what moved {pre} the {pl}"])


def make(kind, seed, **fixed):
    """One checked puzzle. fixed: thing / grid (odd), target / place (hidden), place (moved)."""
    for k in range(40):
        rng = random.Random(f"{kind}:{seed}:{k}")
        it, t, extra = {"odd": items_odd, "hidden": items_hidden, "moved": items_moved}[kind](rng, **fixed)
        p = dict(kind=kind, seed=seed, items=it, target=t, **extra); p.update(words(p))
        if not check(p): return p
    raise RuntimeError(f"no valid {kind} puzzle for seed {seed}: {check(p)}")


# the first 6 uploads, picked by eye to look different from each other: (kind, seed, fixed choices)
LAUNCH = [("odd", 1, dict(thing="owl", grid=(5, 6), colors=1)), ("hidden", 2, dict(target="key", place="picnic")), ("moved", 3, dict(place="wall lilac")),
          ("odd", 4, dict(thing="gift", grid=(5, 6), colors=3)), ("hidden", 5, dict(target="shell", place="desk")), ("moved", 6, dict(place="grass"))]


def nth(k, seed, avoid=()):
    """Puzzle for the k-th find-it upload (0-based): the launch list first, then new ones, taking the three kinds in turn.
    avoid: titles of recent uploads, so the same object or place does not come back at once."""
    if k < len(LAUNCH): kind, s, fixed = LAUNCH[k]; return make(kind, s, **fixed)
    p = None
    for i in range(40):
        q = make(KINDS[k % 3], seed + i)
        if k < FIRST_N and q["px"] < FIRST_PX: continue
        p = q
        if i >= 11 or not set(p["titles"]) & set(avoid): break
    if p is None: raise RuntimeError(f"no puzzle with {FIRST_PX} changed pixels from seed {seed}")
    return p


def all_titles():
    """Every title a puzzle can get (quiz_formats.HOOKS, linted in the tests)."""
    q = dict(size=100, odd=False); near = dict(q, name="cup", x=9, y=9); out = []
    ps = [dict(kind="odd", items=[dict(q, name=n)], target=0) for n in ODD] + [dict(kind="hidden", items=[dict(q, name=n, x=0, y=0), near], target=0) for n in TARGETS]
    ps += [dict(kind="moved", items=[near], target=0, to=(9, 90), place=x) for x in PLACES]
    for p in ps: out += words(p)["titles"]
    return list(dict.fromkeys(out))


# ---------------- picture ----------------
def placed(q, state=0, to=None):
    x, y = (to if state and to else (q["x"], q["y"])); im = sprite(q["name"], q["size"], q["rot"], q["odd"]); return im, x, y


def picture(p, state=0, skip=False):
    """The card alone (RGB, CARD size). state 1 = after the move. skip=True leaves the answer object out."""
    ox, oy = CARD[:2]
    if p["kind"] == "odd":
        tile, top, _ = ODD_COLORS[p["colors"]]; im = Image.new("RGB", (CW, CH), R.lighten(tile, .55)); (w, h) = p["cell"]
        t = R.panel(w - 10, h - 10, tile, 20, grad=False, outline=None, shadow=.12, sdy=4)
        for q in p["items"]: im.paste(t, (q["x"] - ox - t.width // 2, q["y"] - oy - t.height // 2), t)
    else: im = surface(p["place"], p["rows"]).copy()
    for i, q in enumerate(p["items"]):
        if skip and i == p["target"]: continue
        s, x, y = placed(q, state if i == p["target"] else 0, p.get("to")); im.paste(s, (x - ox - s.width // 2, y - oy - s.height // 2), s)
    return im


def page(p, state=0, answer=False):
    """The full 1080 x 1920 page without the timer."""
    if p["kind"] == "odd": _, top, bot = ODD_COLORS[p["colors"]]
    else: top, bot = BACK[p["place"]]
    im = R.vgrad(W, H, top, bot); m = R.rr_mask(CW + 20, CH + 20, 46); im.paste((255, 255, 255), (CARD[0] - 10, CARD[1] - 10), m)
    im.paste(picture(p, state), CARD[:2], R.rr_mask(CW, CH, 38))
    text = p["reason"] if answer else p["prompt"]; y = 240 if p["kind"] != "moved" or answer else 212
    t = R.text_img(text.upper(), "Black", 96, fill=(255, 226, 60) if answer else (255, 255, 255), stroke=9, stroke_fill=INK, max_w=920, max_lines=2, min_size=60)
    im.paste(t, (520 - t.width // 2, y - t.height // 2), t)
    if p["kind"] == "moved" and not answer:
        c = R.pill("AFTER" if state else "BEFORE", 44, (255, 144, 40) if state else (255, 255, 255)); im.paste(c, (520 - c.width // 2, 306 - c.height // 2), c)
    return im


# ---------------- proof ----------------
def phone(im): return np.asarray(im.resize((round(im.width * PHONE_W / W), round(im.height * PHONE_W / W)), Image.BOX), np.int16)


def changed(a, b): return np.abs(phone(a) - phone(b)).max(-1) > STEP


def answer_boxes(p):
    """Boxes (x0, y0, x1, y1) in page pixels round the answer: one, or two for a move."""
    q = p["items"][p["target"]]; out = []
    for st in ((0, 1) if p["kind"] == "moved" else (0,)):
        s, x, y = placed(q, st, p.get("to")); bb = s.getchannel("A").point(lambda v: 255 if v > 130 else 0).getbbox()
        out.append((x - s.width // 2 + bb[0], y - s.height // 2 + bb[1], x - s.width // 2 + bb[2], y - s.height // 2 + bb[3]))
    return out


def check(p):
    """Every reason why this puzzle must not be shown ([] = one clear answer)."""
    e, it, kind = [], p["items"], p["kind"]; t = it[p["target"]]
    for b in answer_boxes(p):
        if b[0] < SAFE[0] or b[1] < SAFE[1] or b[2] > SAFE[2] or b[3] > SAFE[3]: e.append(f"answer box {b} is outside the safe area")
    if kind == "odd":
        if len({q["name"] for q in it}) != 1 or [i for i, q in enumerate(it) if q["odd"]] != [p["target"]]: e.append("needs exactly one odd tile")
        if len({(q["x"], q["y"]) for q in it}) != len(it) or len({q["size"] for q in it}) != 1: e.append("tiles must be the same size, one per place")
        x, y = t["x"] - CARD[0], t["y"] - CARD[1]; r = p["cell"][0] // 2 + 6; a = picture(p)
        q = dict(p, items=[dict(i, odd=False) for i in it]); d = changed(a, picture(q)); n = int(d.sum())
        if n - int(changed(a.crop((x - r, y - r, x + r, y + r)), picture(q).crop((x - r, y - r, x + r, y + r))).sum()) > 25: e.append("something else differs too")
    elif kind == "hidden":
        if [i for i, q in enumerate(it) if q["name"] == t["name"]] != [p["target"]]: e.append("the target must be there exactly once")
        if any(t["name"] in g and q["name"] in g and q is not t for g in CONFUSE for q in it): e.append("an object looks too much like the target")
        if not neighbour(p): e.append("no object next to the target that is there only once")
        near = [q for q in it if abs(q["x"] - t["x"]) + abs(q["y"] - t["y"]) < 4 * t["size"]]; q = dict(p, items=near, target=near.index(t))  # only these can touch it
        n = int(changed(picture(q), picture(q, skip=True)).sum())
    else:
        if len({q["name"] for q in it}) != len(it): e.append("objects must all be different")
        old, new = (placed(t, s, p["to"])[1:] for s in (0, 1))
        if math.hypot(old[0] - new[0], old[1] - new[1]) < 240: e.append("the move is too short")
        for q in it:
            if q is not t and math.hypot(q["x"] - new[0], q["y"] - new[1]) < t["size"] * .8: e.append("the object lands on another one")
        bare = picture(p, skip=True); n = min(int(changed(picture(p, s), bare).sum()) for s in (0, 1))  # seen at both places
        d = np.asarray(ImageChops.difference(picture(p, 0), picture(p, 1)).convert("L")).copy()
        for s in (0, 1):
            im, x, y = placed(t, s, p["to"]); x -= CARD[0] + im.width // 2; y -= CARD[1] + im.height // 2; d[max(0, y):y + im.height, max(0, x):x + im.width] = 0
        if d.any(): e.append("something else changed too")
    p["px"] = n
    if n < MIN_PX[kind]: e.append(f"only {n} changed pixels at phone size, needs {MIN_PX[kind]}")
    if not 12 <= LENGTH[kind] <= 15: e.append("length must be 12-15 s")
    return e


def bank_errors(seeds=3):
    """For check_quiz.py: the launch list, a few seeds per kind, and the wording of every object."""
    import claims_lint
    e, n, names = [], 0, {x for g in CONFUSE for x in g} | set(ODD) | set(TARGETS)
    e += [f"find it: unknown object {x!r}" for x in sorted(names - set(OBJ))]
    looks = [(k, f.get("thing") or f.get("target") or "", f.get("place", "")) for k, _, f in LAUNCH]
    if len(set(looks)) != len(LAUNCH) or {k for k, _, _ in LAUNCH} != set(KINDS): e.append("find it: launch puzzles must all differ and cover every kind")
    jobs = list(LAUNCH) + [(k, s, {}) for k in KINDS for s in range(seeds)] + [("odd", 9, dict(thing=t)) for t in ODD] + [("hidden", 9, dict(target=t)) for t in TARGETS]
    for k, s, f in jobs:
        try: p = make(k, s, **f); n += 1
        except Exception as x: e.append(f"find it {k} {s} {f}: {x}"); continue
        if len(p["reason"]) > 44: e.append(f"find it {k} {s}: reason too long {p['reason']!r}")
        for t in [p["prompt"], p["say"], p["reason"], *p["titles"]]:
            if claims_lint.claims(t) or len(t) > 60: e.append(f"find it {k} {s}: bad text {t!r}")
    return e, n


# ---------------- video ----------------
def timer(im, t, think):
    """Seconds so far + a draining bar at y 1500-1570."""
    left = max(0.0, 1 - t / think); col = (255, 70, 70) if think - t < 3 else (255, 226, 60)
    n = R.text_img(f"{int(t)}", "Black", 84, stroke=8, stroke_fill=INK); im.paste(n, (135 - n.width // 2, 1536 - n.height // 2), n)
    w = 740; tr = Image.new("RGB", (w, 40), R.darken(im.getpixel((20, 1536)), .45)); tr.paste(col, (0, 0, round(w * left), 40)); im.paste(tr, (215, 1516), R.rr_mask(w, 40, 20))
    return im


def frame_maker(p):
    """frame(t) -> RGB page at time t. Frame 0 already is the whole puzzle; the last frame is frame 0 again."""
    T = LENGTH[p["kind"]]; think = T - ANSWER; moved = p["kind"] == "moved"; q = p["items"][p["target"]]
    ask = [page(p, s) for s in ((0, 1) if moved else (0,))]; done = page(p, 1 if moved else 0, answer=True)
    mask = R.rr_mask(CW, CH, 38)
    dim = Image.blend(picture(p, skip=moved), Image.new("RGB", (CW, CH), INK), .62)  # moved: the object slides in from its old place, so leave it out here
    n_last = round(T * FPS) - 1

    def first():
        im = ask[0].copy(); timer(im, 0, think); k = 1.03; w, h = round(W / k), round(H / k)  # frame 0 is a hair closer: the picture settles, something moves at once
        return im.crop(((W - w) // 2, (H - h) // 2, (W + w) // 2, (H + h) // 2)).resize((W, H), Image.BILINEAR)
    f0 = first()

    def frame(t):
        i = round(t * FPS)
        if i in (0, n_last): return f0.copy()
        if t < think:
            s = sum(t >= x for x in FLIPS) - 1 if moved else 0; im = ask[s % 2].copy(); timer(im, t, think)
            if t < .4:
                k = 1 + .03 * (1 - A.ease_out_cubic(t / .4)); w, h = W / k, H / k
                im = im.resize((W, H), Image.BILINEAR, box=((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2))
            if s and t - FLIPS[s] < .16: im = A.flash(im, .85 * (1 - (t - FLIPS[s]) / .16))  # a blink between the two states
            return im
        a = t - think; im = done.copy(); im.paste(dim, CARD[:2], mask); d = ImageDraw.Draw(im); k = A.ease_out_back(A.prog(a, 0, .3))
        big = {"odd": 1.7, "hidden": 1.5, "moved": 1.15}[p["kind"]]; x, y = q["x"], q["y"]
        if moved:
            m = A.ease_out_cubic(A.prog(a, .25, .6)); x, y = A.lerp(x, p["to"][0], m), A.lerp(y, p["to"][1], m)
            g, gx, gy = placed(q); im.paste(g, (gx - g.width // 2, gy - g.height // 2), g.getchannel("A").point(lambda v: v * 2 // 5))  # where it was
        r = q["size"] * big * .66; x = min(max(x, CARD[0] + r + 8), CARD[2] - r - 8); y = min(max(y, CARD[1] + r + 8), CARD[3] - r - 8); rr = r * A.lerp(.5, 1, k)
        c = ODD_COLORS[p["colors"]][0] if p["kind"] == "odd" else R.lighten(surface(p["place"]).getpixel((20, 20)), .35)
        d.ellipse((x - rr - 12, y - rr - 12, x + rr + 12, y + rr + 12), fill=(255, 226, 60)); d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=c)
        o = sprite(q["name"], round(q["size"] * big * A.lerp(.6, 1, k)), q["rot"], q["odd"]); im.paste(o, (round(x - o.width / 2), round(y - o.height / 2)), o)
        if p["kind"] == "odd": compare(im, q["name"])
        if a < .12: im = A.flash(im, .3 * (1 - a / .12))
        return Image.blend(im, f0, A.prog(t, T - FADE, FADE)) if t > T - FADE else im
    return frame


def compare(im, name):
    """Answer strip under the picture: the odd one, "not", the normal one."""
    a, b = sprite(name, 118), sprite(name, 118, 0, True); n = R.text_img("not", "Black", 54, stroke=6, stroke_fill=INK)
    im.paste(b, (400 - b.width // 2, 1540 - b.height // 2), b); im.paste(a, (640 - a.width // 2, 1540 - a.height // 2), a); im.paste(n, (520 - n.width // 2, 1540 - n.height // 2), n)


def fit_say(tts, text, voice, room):
    """Speech that ends within `room` seconds (spoken a little faster if needed)."""
    a = tts(text, voice)
    for sp in (1.3, 1.45, 1.6):
        if len(a) / R.SR <= room: return a
        a = tts(text, voice, speed=sp)
    if len(a) / R.SR > room: print(f"find it: {text!r} is too long to speak, text only"); a = a[:0]
    return a


def build(p, voice, out, tts, seed=0, music="bed"):
    """Render the puzzle. Returns its length in seconds."""
    t0 = time.time(); T = LENGTH[p["kind"]]; think = T - ANSWER; import sfx as SFX
    vt = np.zeros(int(R.SR * (T + 1)), np.float32); clips = []
    if voice not in (None, "none"):
        for text, at, room in ((p["say"], .12, 3.4), (p["say_answer"], think + .2, ANSWER - .35)):
            a = np.asarray(fit_say(tts, text, voice, room), np.float32)
            if not len(a): continue
            r = R._rms_db(a)
            if r > -60: a = a * 10 ** ((R.VOICE_RMS_DB - r) / 20)
            s = int(at * R.SR); vt[s:s + len(a)] += a; clips.append(round(at + len(a) / R.SR, 2))
    fx = [("impact", 0.0), ("correct", think + .05)] + [("tick", think - k) for k in (3, 2)] + [("tick_hi", think - k) for k in (1, .5)]
    if p["kind"] == "moved": fx += [("pop2", x) for x in FLIPS[1:]] + [("whoosh", think + .25)]
    st = np.zeros(int(R.SR_MIX * (T + 1)), np.float32)
    for n, at in fx:
        a = SFX.load(n) * 10 ** (R.SFX_DB.get(n, -18) / 20); s = int(at * R.SR_MIX); e = min(len(st), s + len(a)); st[s:e] += a[: e - s]
    mus = np.zeros_like(st)
    if music != "none": mus = SFX.music("bounce", T + 1, seed); mus = mus * 10 ** ((R.MUSIC_RMS_DB - R._rms_db(mus)) / 20)
    with tempfile.TemporaryDirectory(prefix="findit") as td:
        td = Path(td); wav = td / "final.wav"
        R.master_audio(vt[: int(T * R.SR)], st[: int(T * R.SR_MIX)], mus[: int(T * R.SR_MIX)], wav, td)
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(wav),
               "-c:v", "libx264", "-preset", "veryfast", "-tune", "animation", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
               "-t", str(T), "-movflags", "+faststart", str(out)]
        pr = subprocess.Popen(cmd, stdin=subprocess.PIPE); fr = frame_maker(p)
        for i in range(round(T * FPS)): pr.stdin.write(fr(i / FPS).tobytes())
        pr.stdin.close()
        if pr.wait(): raise RuntimeError("ffmpeg failed")
    build.last_render_s = R.build.last_render_s = round(time.time() - t0, 1)
    print(f"find it: {p['kind']} {p['prompt']!r}, {T} s, speech ends at {clips}, {p['px']} px at phone size, rendered in {build.last_render_s} s"); return T


build.last_render_s = None


def meta(kind, hook):
    """title, description, TikTok caption, tags"""
    how = {"odd": "One picture in the grid is different.", "hidden": "One object, a busy picture.", "moved": "The picture changes: one thing is in a new place."}[kind]
    return (f"{hook} 👀", f"{how} How many seconds did you need? Tell us in the comments!\n\n#puzzle #findit #shorts",
            f"{hook if hook[-1] in '.!?' else hook + '.'} How many seconds did you need? 👇 #puzzle #findit #fyp",
            ["find it", "picture puzzle", {"odd": "odd one out", "hidden": "hidden object", "moved": "spot the difference"}[kind], "puzzle", "brain teaser", "quiz", "shorts"])


# ---------------- review pictures ----------------
def ask_page(p, state=0): return timer(page(p, state), 0, LENGTH[p["kind"]] - ANSWER)


def sheet(ps, out, w=300):
    """One column per puzzle: question (state 1, state 2) and answer frame."""
    rows = []
    for p in ps:
        f = frame_maker(p); T = LENGTH[p["kind"]]; rows.append([f(0), f(FLIPS[1] + 1), f(T - 1)])
    h = w * H // W; im = Image.new("RGB", (len(ps) * (w + 10), 3 * (h + 10)), (30, 30, 30))
    for i, r in enumerate(rows):
        for j, x in enumerate(r): im.paste(x.resize((w, h), Image.LANCZOS), (i * (w + 10) + 5, j * (h + 10) + 5))
    im.save(out, quality=90); return out


def review(d, seed=100):
    """12 puzzles for test viewers: first frame only, 360 px wide (moved: also the second state), the answers in another file,
    and solve-test.html, which times a viewer (tap the object) and prints the median."""
    d = Path(d); d.mkdir(parents=True, exist_ok=True); key, data, seen = {}, [], set()
    for i in range(12):
        p = nth(i, seed + i, seen); seen |= set(p["titles"]); names = ["a", "b"] if p["kind"] == "moved" else [""]; ims = []
        for s, x in enumerate(names):
            im = ask_page(p, s).resize((PHONE_W, PHONE_W * H // W), Image.LANCZOS); im.save(d / f"puzzle-{i + 1:02d}{x}.png")
            b = io.BytesIO(); im.save(b, "PNG"); ims.append("data:image/png;base64," + base64.b64encode(b.getvalue()).decode())
        q = p["items"][p["target"]]; spots = [[q["x"], q["y"]]] + ([p["to"]] if "to" in p else [])
        key[i + 1] = dict(kind=p["kind"], prompt=p["prompt"], reason=p["reason"], object=q["name"], at_360px=[round(q["x"] / 3), round(q["y"] / 3)],
                          to_360px=[round(v / 3) for v in p["to"]] if "to" in p else None, changed_px=p["px"])
        data.append(dict(kind=p["kind"], ims=ims, spots=[[round(v / 3) for v in s] for s in spots], r=round(q["size"] / 6) + 5))
    (d / "answer-key.json").write_text(json.dumps(key, indent=1))
    (d / "solve-test.html").write_text(SOLVE_TEST.replace("DATA", json.dumps(data)).replace("FLIPS", json.dumps(FLIPS)), encoding="utf-8"); return key


# One file, opened on a phone: 12 puzzles, tap the answer, the time counts from the moment the picture shows. Nothing is sent anywhere.
SOLVE_TEST = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Find-it solve test</title><style>body{margin:0;background:#1b1626;color:#fff;font:17px/1.4 system-ui,sans-serif;text-align:center}
img{width:360px;height:640px;display:block;margin:0 auto;touch-action:manipulation}button{font:inherit;font-weight:700;padding:14px 26px;margin:14px;border:0;border-radius:12px;background:#ffe23c}
pre{text-align:left;max-width:340px;margin:12px auto;white-space:pre-wrap;user-select:all}</style>
<div id="a"></div><script>
const P=DATA,F=FLIPS,A=document.getElementById("a");let i=0,out=[],tm=[];
P.forEach(p=>p.ims.forEach(s=>{new Image().src=s}));
function ready(){A.innerHTML=`<p>Puzzle ${i+1} of ${P.length}.<br>Read the line at the top of the picture, then tap the answer as soon as you see it.</p><button>Show it</button>`;A.querySelector("button").onclick=show}
function show(){const p=P[i];let miss=0;A.innerHTML=`<img alt="puzzle"><button>I give up</button>`;const im=A.querySelector("img");im.src=p.ims[0];
 im.decode().catch(()=>0).then(()=>{const t0=performance.now();
 if(p.ims[1]){let n=1;const c=F[F.length-1]+3.6;for(let r=0;r<20;r++)F.forEach((x,k)=>{if(r||k)tm.push(setTimeout(()=>{im.src=p.ims[k%2]},(r*c+x)*1000))})}
 const end=s=>{tm.forEach(clearTimeout);tm=[];out.push({n:i+1,kind:p.kind,s,miss});++i<P.length?ready():done()};
 im.onclick=e=>{const b=im.getBoundingClientRect(),x=e.clientX-b.left,y=e.clientY-b.top;
  p.spots.some(q=>Math.hypot(q[0]-x,q[1]-y)<=p.r)?end((performance.now()-t0)/1000):miss++};
 A.querySelector("button").onclick=()=>end(null)})}
function done(){const v=out.map(o=>o.s===null?Infinity:o.s).sort((a,b)=>a-b),m=(v[5]+v[6])/2;
 A.innerHTML="<p>Done, thank you. Copy the text below.</p><pre></pre>";
 A.querySelector("pre").textContent=out.map(o=>`${o.n} ${o.kind}: ${o.s===null?"not found":o.s.toFixed(1)+" s"}${o.miss?`, ${o.miss} wrong taps`:""}`).join("\\n")+`\\nmedian ${isFinite(m)?m.toFixed(1)+" s":"none"} (goal 4-9), not found ${out.filter(o=>o.s===null).length} (goal 0)`}
ready()</script></html>"""


if __name__ == "__main__":
    if "--sheet" in sys.argv: print(sheet([nth(k, k) for k in range(len(LAUNCH))], sys.argv[sys.argv.index("--sheet") + 1]))
    elif "--review" in sys.argv: print(f"{len(review(sys.argv[sys.argv.index('--review') + 1]))} puzzles")
    else:
        e, n = bank_errors(); print(f"find it: {n} puzzles checked, errors: {len(e)}"); [print(" -", x) for x in e]; sys.exit(1 if e else 0)
