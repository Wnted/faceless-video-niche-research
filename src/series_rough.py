"""Rough cut of Craig, part one: one or two stills for each picture of the script, 5 to 68 (1 to 4 are the finished film shots). To test the story and the pace; never shown as finished.
  python src/series_rough.py --out DIR [--only 5,6] [--size .5] [--samples 16]     stills  DIR/pNN-K.png and DIR/times.json (which share of its picture every still starts at)
  python src/series_rough.py --out DIR --serve        keeps the figures in memory and waits for DIR/job.json {"only": "5,6", "size": .25, "samples": 6}; reads this file again for every job
A picture is a generator: it builds the place, poses everybody, sets the camera and yields the moment (0 to 1) from which this still is shown."""
import argparse, json, traceback
from series_cast import *

P = {}
def off(*es):   # take something away again for the next still
    for e in es: [setattr(o, "hide_render", True) for o in (e, *e.children_recursive)]
def new(f, *a, **k):   # everything a call adds, so that it can be taken away
    have = set(bpy.data.objects); f(*a, **k); return [o for o in bpy.data.objects if o not in have]
def pic(n): return lambda f: P.__setitem__(n, f) or f
def shoot(p, w, az=0, el=4, lens=55, v=.38, u=.5, fstop=None, focus=None, roll=0):
    """p = the point that matters, w = how many metres the picture is wide there, v and u = where in the picture that point sits (0 = top, left)."""
    p = V(p); d = w * lens / 20.25; a, e = math.radians(az), math.radians(el); n = V(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)); r = V(math.cos(a), math.sin(a), 0); up = np.cross(n, r); at_ = p - up * (.5 - v) * w * 16 / 9 - r * (u - .5) * w; return camera(at_ + n * d, tuple(at_), lens, roll, tuple(focus if focus is not None else p), fstop)
UPC = dict(L=((-.140, -.050, .205), (-.14, -.05, 1)), R=((.140, -.050, .215), (.14, -.05, 1)))        # claws up by his shoulders
LOW = dict(L=((-.165, -.02, .125), (-.35, -.05, .7)), R=((.150, -.02, .110), (.35, -.05, .7)))         # hanging low
WIDE = dict(L=((-.190, -.030, .225), (-.75, -.05, .75)), R=((.185, -.030, .235), (.75, -.05, .75)))      # arms out
HEART = dict(L=((-.028, -.112, .195), (1, -.1, -.3), (.42, -.10, .9)), R=((-.012, -.088, .215), (.2, 1, -.1), (-.95, -.1, .25)))
SHAKE = lambda q=1: {("R" if q > 0 else "L"): ((q * .100, -.110, .170), (-q, 0, 0), (q * .5, -.85, .05))}
SAD = ((-.62, -.40, .35), (.62, -.40, .35))
GLASSC = "#dffcff"


# ---------------------------------------------------------------- tank
@pic(5)
def p5():
    tank_(wide=1.05); castle((.27, .34, 0), .95, "#9A6F72", -.2); notice(.08, .20, .80, 1.9)
    c = craig_((-.10, -.10, 0), turn=38, gaze=(6, 0), mouth=.4, claws=LOW, hands=SHAKE(), lean=(6, 0, 0)); a = other_(0, (.17, -.13, 0), turn=-32, claws=LOW, face="doubt", hands=SHAKE(-1)); other_(1, (.40, .02, 0), face="calm", turn=-10); other_(2, (.60, .06, 0), face="calm", turn=-14); shoot((.08, -.05, .40), .86, 0, 3, v=.47); yield 0
    pose(c, (.04, -.13, 0), None, face="joy", turn=38, claws=LOW, hands=SHAKE(), lean=(7, 0, 0)); pose(a, (-.22, -.02, 0), None, face="doubt", turn=10, claws=LOW, gaze=(20, 0)); other_(1, (.31, -.13, 0), face="doubt", turn=-32, claws=LOW, hands=SHAKE(-1)); yield .5
@pic(6)
def p6():
    tank_(); [other_(i, (x, .30, 0), face="calm", gaze=(0, 0), turn=t) for i, x, t in ((0, -.30, 6), (1, .02, 0), (2, .32, -6))]; c = craig_((0, -.08, 0), face="hope", hands=HEART, claws=LOW, stalks=((-.05, -.55, .85), (.05, -.55, .85)), head=(4, 0, 8), mouth=.1, lids=(74, -78), pupil=(1.35, 1.35)); shoot((0, -.10, .40), .50, 0, 3, fstop=1.6); yield 0
    pose(c, (0, -.10, 0), None, face="hope", hands=HEART, claws=LOW, stalks=((-.10, -.70, .7), (.10, -.70, .7)), head=(8, 0, 12), lids=(66, -70), roll=(30, 30), pupil=(1.55, 1.55), curve=.9, mouth=0); yield .5
def hug(dstalk=0, **k):
    c = craig_((-.115, -.02, 0), turn=62, face="proud", curve=1.0, claws=dict(L=((-.02, -.150, .20), (.55, -.8, .25)), R=((.130, -.120, .19), (-.1, -.95, .2))), hands=dict(L=((-.03, -.115, .16), (0, 0, 1), (0, -1, .1)), R=((.03, -.115, .16), (0, 0, 1), (0, -1, .1))), lean=(9, 0, 0), stalks=((-.1, -.05, 1), (.1, -.05, 1)), feel="back", **k)
    d = dennis_((.150, -.02, 0), turn=-62, face="fear" if dstalk else "calm", claws=LOW, stalks=((-.12 - dstalk, .2 * dstalk, 1), (.12 + dstalk, .2 * dstalk, 1)), lean=(-4 * dstalk, 0, 0), feel="back"); return c, d
@pic(7)
def p7():
    tank_(); hug(0); shoot((.02, 0, .40), .74, 0, 3); yield 0
    hug(1.1); yield .4
@pic(8)
def p8():
    tank_(); d = dennis_((.15, -.24, -.03), turn=165, face="calm", claws=LOW, feel="back"); k = dict(claws=LOW, turn=6); c = craig_((-.03, 0, .03), face="proud", curve=1.0, wide=1.25, head=(4, 0, 16), blush=.5, pupil=(1.5, 1.5), gaze=(14, -6), stalks=((-.05, -.45, .9), (.25, -.45, .9)), **k); shoot((-.02, 0, .45), .43, -6, 5, v=.42, fstop=2.8); yield 0
    pose(c, c.at, None, face="joy", mouth=.75, head=(-10, 0, -4), blush=1.0, reach=1.3, gaze=(0, 0), stalks=((-.14, .02, 1), (.14, .02, 1)), feel="up", **k); yield .42
@pic(9)
def p9():
    tank_(); c = craig_((-.20, -.22, -.04), turn=195, claws=LOW, feel="droop"); k = dict(turn=-4, claws=LOW); d = dennis_((.05, 0, .05), face="fear", mouth=0, curve=-.35, pupil=(.8, .8), gaze=(-28, -4), lean=(-5, 0, 0), head=(0, 0, -7), stalks=((.05, .1, 1), (.40, .1, 1)), **k); shoot((.04, 0, .43), .44, 0, 5, v=.40, fstop=2.8); yield 0
    pose(d, (.05, 0, .05), None, face="calm", curve=-.20, gaze=(5, 2), lids=(62, -66), pupil=(.8, .8), stalks=((-.14, -.05, 1), (.14, -.05, 1)), **k); yield .34
    pose(d, (.05, -.03, .03), None, face="calm", curve=-.55, wide=.8, gaze=(5, 2), lids=(8, -44), pupil=(.8, .8), head=(9, 0, 0), stalks=((-.30, -.40, .80), (.30, -.40, .80)), reach=.90, **k); yield .70
@pic(44)
def p44():   # the plant the ending pays off: every word can be read, and it is held longest
    tank_(dark=True); area((-.45, -.95, .55), (0, -.1, .25), 20, .30, "#bfe4ff"); area((.5, -.7, .5), (0, -.1, .25), 7, .35, "#ffd9e8"); st = Clay("#b9b2a0"); st.add(free(lambda P: (((P[:, 0] / .140) ** 4 + ((P[:, 2] - .182) / .098) ** 4 + ((P[:, 1] + .215) / .020) ** 2) ** .25 - 1) * .035, (-.16, -.26, .06), (.16, -.17, .31))).bump(lambda P: .0030 * wob(P * (1, 0, 1), .09, 5) + .001 * wob(P, .012, 2)).tint(free(lambda P: dots(P, .016, 5, .02, .22) - .0004, *anything), "#8d8674", .002, .8); st.mesh(mat(None, .6, coat=.15), .0032); ink = mat("#14131f", .6); W = [text(t, .044, ink, (0, -.2405, z), font="PermanentMarker.ttf") for t, z in (("ONE DAY", .224), ("SOMEBODY", .178), ("PICKS YOU", .132))]; W[2].hide_render = True; T = text("PICKS", .044, ink, (-.037, -.2405, .132), font="PermanentMarker.ttf")
    pen = lambda p, d: (tubes([(np.array([V(p) + V(d) * .012, V(p) + V(d) * .10]), .0075, "#E0218A"), (np.array([V(p), V(p) + V(d) * .014]), (.0022, .0045), "#14131f")], mat(None, .4, coat=.4), 12)); K = dict(turn=0, claws=LOW, feel="back"); H = lambda r_: dict(L=((-.112, -.200, .150), (.8, .5, 0), (.2, -.4, .8)), R=r_); d = dennis_((0, 0, 0), 1.0, face="calm", lids=(60, -80), curve=.35, pupil=(1.2, 1.2), gaze=(6, -34), head=(12, 0, 0), stalks=((-.08, -.55, .85), (.16, -.55, .85)), hands=H(((.085, -.250, .125), (-.8, .4, 0), (-.5, -.2, .7))), **K); p = pen((.055, -.240, .136), unit((.55, -.55, .60))); shoot((0, -.2, .27), .43, 0, 4, v=.40); yield 0
    p.hide_render = T.hide_render = True; W[2].hide_render = False; pose(d, d.at, None, face="hope", mouth=0, curve=.9, wide=1.15, lids=(84, -84), pupil=(1.6, 1.6), reach=1.12, gaze=(0, 2), head=(-4, 0, 6), stalks=((-.14, -.2, 1), (.14, -.2, 1)), hands=H(((.112, -.200, .150), (-.8, .5, 0), (-.2, -.4, .8))), **K); yield .34


# ---------------------------------------------------------------- dining
def menu(at, e=(0, 0, 0), k=1.0, small=False, short=False):   # short: a card that stands on a counter without going through it
    r = empty(at, e, size=k); h, zc = (.44, .08) if short else (.60, 0); box((.44, .012, h), mat("#5b1626", .5, coat=.2), (0, .008, zc), parent=r, bev=.006); box((.40, .008, h - .04), mat("#f3ead6", .7, feel="paper"), (0, 0, zc), parent=r, bev=.003); ink = mat("#1c1524", .7); red = mat("#a81e2e", .6)
    text("LOBSTER", .076, ink, (0, -.007, .155), parent=r); text("42 DOLLARS", .056, red, (0, -.007, .080), parent=r); box((.30, .004, .004), ink, (0, -.006, .225), parent=r, bev=0); box((.30, .004, .004), ink, (0, -.006, .030), parent=r, bev=0)
    for i in range(1 if short else 3): box((.22 - .03 * i, .004, .010), mat("#b9ab8c", .8), (0, -.006, -.05 - .05 * i), parent=r, bev=0)
    return r
def tongs(p, up_=(.35, .1, 1), open_=.09, L=.42):
    st = STEEL(); u = unit(up_); f = frame(y=(0, 1, 0), z=u) if abs(u[1]) < .9 else np.eye(3); T = V(p) + u * L
    for q in (-1, 1): s = f[:, 0] * q; tubes([(bez([T, V(p) + s * open_ + u * L * .45, V(p) + s * open_ * .95 + u * .03, V(p) + s * open_ * .6], 16), .0095, "#c9ced6")], mat(None, .2, metal=1), 8)
    return T
@pic(10)
def p10():   # 10a: the menu alone
    rest_(); area((-.5, -1.6, 1.0), (0, 0, .4), 34, .5, "#fff1dc"); table((0, .10), candle=.16, r=.60, z=-.10); menu((.0, .22, .36), (-.10, 0, .05), 1.35); shoot((0, .2, .47), .74, 0, 3, v=.36); yield 0
    bpy.data.objects.remove(bpy.context.scene.camera); shoot((0, .2, .50), .60, 0, 3, v=.36); yield .5
@pic(69)
def p69():   # 10b: Craig meets the price
    rest_(); area((-.4, -1.6, .8), (0, 0, .3), 32, .6, "#fff1dc"); menu((.06, .12, .32), k=1.55); table((0, .10), candle=.12, r=.60, z=-.21); k = dict(claws=LOW, feel="back"); c = craig_((-.10, -.18, -.16), .92, turn=16, face="calm", lids=(70, -74), gaze=(16, 26), head=(-10, 0, 0), stalks=((-.05, -.1, 1), (.25, -.1, 1)), roll=(0, 0), **k); t = new(tongs, (-.13, -.30, .06), (-.62, -.10, .75), .10); shoot((.02, 0, .37), .72, 0, 2, v=.36); yield 0
    pose(c, (-.06, -.18, -.13), None, turn=18, face="hope", lids=(88, -88), pupil=(1.6, 1.6), mouth=.7, reach=1.25, gaze=(14, 24), head=(-14, 0, 5), stalks=((.05, -.1, 1), (.30, -.1, 1)), **k); [setattr(o, "location", V(o.location) + (.04, 0, .03)) for o in t if o.parent is None]; yield .42
@pic(11)
def p11():
    rest_(); area((-.6, -1.6, 1.0), (0, 0, .35), 32, .6, "#fff1dc"); r = menu((0, -.24, .06), (-.25, 0, PI), .95); table((.30, 1.35), candle=.34); cust_((.30, 1.85, FLOOR), gaze=(-6, 0)); k = dict(claws=LOW, stalks=((-.1, -.3, 1), (.1, -.3, 1))); cnt = lambda a: dict(L=((-.030, -.140, .235), (.8, -.5, 0), (.1, -.1, 1)), R=((.020 + a, -.140, .245), (-.8, -.5, 0), (-.5, -.1, .85)))
    c = craig_((-.04, 0, .06), face="doubt", hands=cnt(0), gaze=(0, 22), **k); shoot((-.02, -.05, .45), .58, 0, 4, fstop=2.2); yield 0
    pose(c, (-.04, 0, .06), None, face="joy", hands=cnt(.03), gaze=(0, 12), **k); yield .6
@pic(31)
def p31():
    rest_(); area((-.8, -1.2, .8), (0, 0, 0), 14, .5, "#fff1dc"); table((0, 0), candle=.13, wax=.5); cust_((0, .62, FLOOR)); shoot((.0, -.18, -.02), .56, 0, 9, v=.40, fstop=2.0); yield 0
FISTS = dict(L=((-.235, -.30, .86), (-1, .3, -.3), (.55, -.55, .25), (.6, .5, 0)), R=((.235, -.30, .86), (1, .3, -.3), (-.55, -.55, .25), (-.6, .5, 0)))
def fists(u):   # knife and fork standing in his hands
    for q, f in (("L", True), ("R", False)): w = u.g("hand" + q, 0)[:3]; cutlery(V(u.at) + w + V(.05 * (1 if q == "L" else -1), -.045, .06), 3, f)
def bib(u, k=1.0): b = u.r; C = Clay("#f6f3ea" if k == 1 else "#a9a498"); t = b["torso"]; C.add(free(lambda P: np.max([np.abs(t.field(P) - .022) - .006, P[:, 1] + .02, np.abs(P[:, 0]) - .085 - .10 * np.clip(.36 - P[:, 2], 0, .4), .13 - P[:, 2], P[:, 2] - .372], 0), (-.2, -.4, .12), (.2, 0, .39))); return C.mesh(mat(None, .85, feel="cloth"), .005, u.up, "bib")
@pic(32)
def p32():
    rest_(); area((-1.0, -1.6, 1.0), (0, 0, .2), 45, .7, "#fff1dc"); table((0, 0), candle=.13, wax=.5); u = cust_((0, .52, FLOOR), smile=.6, hands=FISTS, gaze=(0, 0)); fists(u); bib(u); shoot((0, .3, .48), 1.02, 0, 4, v=.30); yield 0
    pose(u, (0, .52, FLOOR), None, smile=.75, hands=FISTS, gaze=(26, 2), lids=(40, -34), head=(0, 22, 3), brow=(.012, 6, .012, 6)); yield .5
def crowbar(p, d, L=.75, parent=None): d = unit(d); f = frame(y=(0, 1, .01), z=d); p = V(p); q = p + d * L; s = f[:, 0]; return tubes([(np.vstack([bez([p, p + d * L * .5, q], 8), bez([q + d * .03 + s * .015, q + d * .05 + s * .06, q + d * .03 + s * .11], 6)]), .020, "#2f7fd8")], mat(None, .35, metal=.2, coat=.4), 10, parent)
ROB = dict(R=((.42, -.22, 1.52), (1, .2, -.5), (-.1, -.3, .95), (-.9, -.4, 0)), L=((-.46, -.10, 1.10), (-1, .2, 0), (-.2, -.5, -.8), (.8, -.4, 0)))
@pic(33)
def p33():
    rest_(); box((1.5, .06, 2.4), glowing("#9fb9e6", 1.2), (0, 2.33, .30), bev=0); [box((.09, .16, 2.5), mat("#4a2a18", .4, coat=.3), (q * .80, 2.3, .33)) for q in (-1, 1)]; box((1.7, .16, .10), mat("#4a2a18", .4), (0, 2.3, 1.60)); box((.75, .06, 2.3), mat("#5b3420", .4, coat=.3, feel="wood"), (-1.02, 1.75, .25), (0, 0, 1.0)); area((0, 2.0, 1.2), (0, 1.0, .3), 60, .8, "#a9c4ff"); area((-1.1, -1.5, .6), (0, 1.2, .5), 90, .8, "#ffe0b8")
    m = bagman_((0, 1.75, FLOOR), hands=ROB, walk=1, phase=.1, lean=(4, 0, 0)); crowbar(V(m.at) + m.g("handR", 0)[:3] - (.03, .06, .16), (.25, -.1, 1)); shoot((0, 1.4, .72), 1.75, 6, -14, 35, v=.34); yield 0
@pic(34)
def p34():
    rest_(); area((-.8, -1.4, .9), (0, 0, .45), 26, .5, "#fff1dc"); m = bagman_((0, .03, FLOOR - .24)); [setattr(o, "hide_render", True) for o in m.bag.children_recursive]; e = bag(None, (0, 0, .45), 1.0); shoot((0, 0, .47), .46, 0, 0, v=.40); yield 0
    for o in e.children_recursive: o.hide_render = True
    bag(None, (0, 0, .45), .35); yield .5
@pic(35)
def p35():
    rest_(); area((-.8, -1.6, 1.0), (0, 0, .4), 75, .6, "#fff1dc"); box((5, .6, .06), mat("#6b3f24", .3, coat=.6, feel="wood"), (0, .1, -.03)); box((5, .5, .84), mat("#4a2a18", .4, coat=.3), (0, .1, -.48)); reg = empty((-.38, .22, 0)); box((.30, .28, .18), mat("#b98a4a", .3, metal=.8), (0, 0, .09), parent=reg, bev=.03); box((.24, .05, .10), mat("#1d2630", .2, coat=1), (0, -.02, .23), (-.3, 0, 0), reg)
    m = bagman_((.40, .72, FLOOR), turn=-22, hands=dict(L=((-.24, -.42, 1.12), (-1, .2, -.6), (-.75, -.4, -.1), (0, .2, -1)), R=((.42, -.08, 1.05), (1, .2, 0), (.2, -.4, -.9), (-.8, -.4, 0)))); crowbar((.20, .16, .235), (-1, -.18, .0), .30)
    k = dict(turn=38, face="joy", claws=LOW, hands=dict(L=((.065, -.120, .175), (0, .3, 1), (.3, -.9, .2)), R=((.085, -.115, .195), (0, .3, -1), (.3, -.9, 0))), lean=(6, 0, 0)); c = craig_((-.17, .02, 0), 1.0, **k); shoot((.08, .1, .56), .98, 0, 3, v=.33); yield 0
    pose(c, (-.17, .02, .03), None, **{**k, "face": "pride", "gaze": (24, 24), "stalks": ((.0, -.2, 1), (.3, -.2, 1))}); yield .55

def snow(u, k):   # dust that has settled on shoulders and head
    m = mat("#c9c4b8", .95); r = np.random.RandomState(4); Z = u.r["Z"]
    for q in (-1, 1): C = Clay("#c9c4b8"); C.add(ell(Z((q * .155, .0, 1.238)), (.085, .062, .020 + .018 * k))).bump(lambda P: .006 * wob(P, .03, 3)); C.mesh(mat(None, .95), .005, u.up, "dust")
    C = Clay("#c9c4b8"); C.add(ell((0, .01, .150), (.095, .090, .018 + .016 * k))).bump(lambda P: .006 * wob(P, .03, 3)); C.mesh(mat(None, .95), .005, u.he, "dust")
def oldman(at, **d):
    u = cust_(at, 1.0, **d); bib(u, 0); snow(u, 1.6); return u
@pic(57)
def p57():
    rest_(1); area((-1.8, -1.0, 1.8), (0, .5, .1), 60, .5, "#8fb0d8"); area((.6, -.6, 1.7), (.1, .7, .3), 55, .3, "#ffd9a0")
    for x, y in ((-1.25, 1.2), (1.2, 1.35), (-1.0, -.35)): table((x, y), False, 0); chair((x - .16, y, .33), 20, True); chair((x + .24, y + .1, .33), 150, True)
    table((.15, .3), candle=.035, flame=True, wax=1.0); u = oldman((.15, .82, FLOOR), hands=dict(L=FISTS["L"], R=((.27, -.02, .72), (1, .5, 0), (0, -.1, -1), (-.8, -.4, 0)))); shoot((.12, .4, .40), 1.75, 0, 6, 45, v=.42); yield 0
    pose(u, u.at, None, smile=.45, hands=dict(L=FISTS["L"], R=((.21, -.20, 1.62), (1, .3, -.3), (.03, -.05, 1), (-.1, -1, 0)))); yield .4
@pic(58)
def p58():
    rest_(1); area((-1.0, -1.5, 1.2), (0, .2, .3), 34, .5, "#d8e4ff"); area((.9, -.9, .6), (0, .3, .3), 12, .3, "#ffd9a0"); table((0, 0), candle=.030, wax=1.0); k = dict(smile=.55, hands=FISTS); u = oldman((0, .52, FLOOR), **k); fists(u); w = V(u.at) + u.g("handL", 0)[:3] + V(.05, -.045, .24); ear = V(u.at) + V(-.15, -.02, 1.45)
    th = [(bez([lerp(w, ear, 0), lerp(w, ear, .5) - V(0, 0, .03), ear], 10), .0016, "#e8e6df"), (bez([w - V(0, 0, .05), lerp(w, ear, .5) - V(.02, 0, .10), ear - V(-.02, 0, .10)], 10), .0014, "#e8e6df")]; [th.append((np.array([lerp(w, ear, s), lerp(w - V(0, 0, .05), ear - V(-.02, 0, .10), s) - V(.01, 0, .04)]), .0012, "#e8e6df")) for s in (.15, .3, .45, .6, .75, .9)]; tubes(th, mat(None, .7), 5)
    shoot((0, .3, .50), .80, 0, 3, v=.34); yield 0
    pose(u, u.at, None, **k, mouth=.45, gaze=(0, 4), brow=(.012, 8, .012, 8)); yield .06
    pose(u, u.at, None, **{**k, "smile": .8}, gaze=(0, 4), brow=(.012, 8, .012, 8)); yield .70


# ---------------------------------------------------------------- kitchen
RIFLE = dict(R=((.250, -.12, 1.30), (1, .1, -.5), (-.2, -.3, .9), (-.8, -.3, 0)), L=((-.27, -.10, .92), (-1, .5, 0), (.4, -.6, .1), (0, .5, -1)))
@pic(12)
def p12():
    kit_(.7, 1.6, counter=False); area((-.8, -.6, -.1), (0, .6, .7), 34, .5, "#ffd2a0"); y = yv_((0, .75, FLOOR), hands=RIFLE, head=(6, 0, -4), gaze=(0, -10), lids=(6, -26), brow=(-.002, 0, -.002, 0), smile=-.25); w = V(y.at) + y.g("handR", 0)[:3]; tongs(w + V(.03, -.05, -.10), (.35, .25, 1), .035, .52); shoot((.05, .6, .74), .84, 0, -16, 45, v=.34); yield 0
@pic(13)
def p13():
    st = kit_(1.2, .8); stove(st, 0, .1); bigpot((0, .1, .11), st, .27, .30); area((0, -.3, 2.0), (0, .1, .3), 45, .8, "#fff1dc"); k = dict(turn=0, face="hope", head=(-34, 0, 0), stalks=((-.35, -.75, .5), (.35, -.75, .5)), gaze=(0, 34), hands=dict(L=((-.095, -.09, .17), (0, -.4, 1), (-.9, -.3, .2)), R=((.095, -.09, .17), (0, -.4, 1), (.9, -.3, .2))), claws=WIDE, feel="back"); c = craig_((0, .08, .42), .80, **k); arm((.10, .52, .86), (-.2, -.8, -.55), (0, .5, -.8), "hold", 1); tongs((0, .16, .70), (.12, .55, .75), .10, .34); shoot((0, .1, .75), 1.0, 0, 72, 45, v=.42); yield 0
@pic(14)
def p14():
    st = kit_(1.0, 1.3); stove(st, 0, .12); bigpot((0, .12, .11), st, .26, .28); steam((0, .15, .42), 7, a=.12, s=.07); k = dict(claws=dict(L=((-.21, -.02, .245), (-1, -.05, -.15)), R=((.21, -.02, .245), (1, -.05, -.15))), feel="droop", hands=dict(L=((-.05, -.115, .22), (0, 1, -.2), (-.5, -.3, .8)), R=((.05, -.115, .22), (0, 1, -.2), (.5, -.3, .8)))); c = craig_((0, .06, .115), 1.0, face="hope", **k)
    l = empty((0, -.012, .075), (.12, .10, 0), c.he); cyl(.060, .012, mat("#f2c928", .4, coat=.4), parent=l, n=32); cyl(.053, .0135, mat("#fbf0b0", .4), parent=l, n=32); [box((.050, .003, .0148), mat("#f2c928", .4), (.024 * math.cos(a), .024 * math.sin(a), .0068), (0, 0, a), l, bev=0) for a in np.arange(8) * PI / 4]
    shoot((0, .06, .52), .98, 0, 5, v=.36); yield 0
    pose(c, (0, .06, .10), None, face="joy", mouth=0, curve=.9, wide=1.1, lids=(-2, -22), stalks=((-.55, -.2, .7), (.55, -.2, .7)), **k); yield .45
@pic(15)
def p15():
    st = kit_(1.0, 1.3); bigpot((0, .1, 0), st, .30, .30, "#e8b56a"); steam((.05, .25, .30), 6, a=.10, s=.07); p = potato((0, -.04, .205), size=1.0, worry=1.1, gaze=(0, 0)); water2 = cyl(.283, .004, mat("#e8b56a", .08, coat=1, emit=.12), (0, .1, .285)); [ball((q, q, q * .6), mat("#f3d9a4", .1, coat=1), (x, -.13, .291), n=12) for x, q in ((-.17, .010), (-.12, .007), (.13, .011), (.18, .007))]; g = mat(GLASSC, .03, trans=1, ior=1.3)
    dr = ball((.009, .007, .013), mat("#c9f0ff", .05, coat=1, emit=.35), (.056, -.120, .455), n=16); [ball((.005, .004, .006), mat("#c9f0ff", .05, coat=1, emit=.35), q, n=12) for q in ((-.07, -.105, .470), (-.02, -.138, .465), (.085, -.100, .420))]; shoot((0, -.04, .405), .38, 0, 14, v=.38, fstop=5.6); yield 0
    dr.location = (.066, -.152, .350); yield .5
@pic(16)
def p16():
    st = kit_(1.0, 1.3); bigpot((0, .10, 0), st, .34, .28); steam((.0, .35, .28), 6, a=.10, s=.07); k = dict(turn=42, claws=dict(L=((-.21, .02, .20), (-.9, .1, .3)), R=((.16, -.10, .235), (.9, -.45, .05))), feel="back"); c = craig_((-.13, .10, .05), .95, face="calm", mouth=.3, gaze=(16, -4), **k); p = potato((.17, .04, .17), -14, gaze=(-24, 6), tilt=4, worry=1.1); shoot((.02, .05, .42), .74, 0, 9, v=.38); yield 0
    c = craig_((-.07, .09, .05), .95, face="hope", mouth=.7, lean=(12, 0, 0), gaze=(16, -4), stalks=((.25, -.55, .8), (.45, -.55, .8)), **k)
    for o in [p, *p.children_recursive]: o.hide_render = True
    potato((.19, .04, .17), -14, gaze=(-30, 10), tilt=22, worry=1.2); yield .42
@pic(17)
def p17():
    ambient("#3a2a20", .35); R = .5; n = lathe([(R, 0), (R, 1.0), (R * 1.03, 1.02)], STEEL(), (0, 0, -.3)); ball(.24, glowing("#ffb060", 7), (.12, .55, 2.6), n=24); area((-.2, .2, 2.4), (0, .2, 1.0), 60, .6, "#ffb870"); area((.3, -.6, .3), (0, .30, 1.6), 20, .4, "#ffd9a0"); box((6, 6, .05), mat("#1c1a1c", .8), (0, 0, 3.2))
    y = yv_((0, .98, .08), lean=(48, 0, 0), head=(12, 0, 0), gaze=(0, -14), lids=(16, -30), smile=-.05, hands=dict(L=((-.36, -.42, .98), (-1, .3, 0), (.4, -.7, 0), (0, 0, -1)), R=((.32, -.35, 1.0), (1, .3, 0), (-.4, -.7, 0), (0, 0, -1)))); lid = cyl(.56, .03, mat("#565b62", .35, metal=.8), (-.90, .0, .74)); area((.35, -.25, .2), (.05, .42, 1.5), 17, .35, "#ffe0b8", spread=70); camera((0, -.12, -.24), (.02, .22, 1.2), 36); yield 0
    lid.location = (-.55, .0, .74); yield .5
@pic(18)
def p18():
    ambient("#2a1c14", .22); lathe([(.36, -.1), (.36, .75)], STEEL(), (0, .10, 0)); cyl(.34, .004, mat("#c98f45", .06, coat=1, emit=.08), (0, .10, .17)); craig_((0, .05, 0), face="hope", mouth=0, curve=.6, gaze=(0, 26), head=(-16, 0, 0), claws=LOW, stalks=((-.14, -.25, 1), (.14, -.25, 1)))
    a = area((0, -.18, 1.3), (0, -.03, .42), 7, .5, "#ffb870", .06); a.data.spread = math.radians(24); area((.1, -.2, .7), (0, 0, .4), 1.0, .2, "#ff9a5a"); shoot((0, 0, .43), .44, 0, 2, v=.40); bpy.context.scene.camera.data.clip_start = .96; yield 0
@pic(19)
def p19():
    st = kit_(0, 0, .5, counter=False); box((5, .8, .9), mat("#4a4f57", .35, metal=.7), (0, 2.1, -.45)); stove(st, .55, 2.02); oven(.55, 2.04, True, False); bigpot((.55, 2.02, .11), st, .24, .28); area((0, .3, 2.6), (0, 1.0, FLOOR), 230, .8, "#ffc48a"); area((-1.8, -1.5, 1.6), (0, 1.0, .2), 60, .8, "#9fc0ff"); [box((.9, .7, .88), mat("#5c6066", .35, metal=.7), (q * 1.45, .4, -.46)) for q in (-1, 1)]
    y = yv_((0, 1.05, FLOOR), turn=180, head=(10, 0, 0), hands=dict(R=((.30, -.05, .90), (1, .5, 0), (0, -.1, -1), (-.8, -.4, 0)), L=((-.28, -.05, .86), (-1, .5, 0), (0, -.1, -1), (.8, -.4, 0))))
    H = Clay("#1d1512"); H.add(ell((0, .070, -.055), (.112, .075, .085))).add(ell((0, .150, -.045), (.052, .046, .050)), k=.02); H.bump(lambda P: .0022 * np.sin(P[:, 0] * 260 + 3 * np.sin(P[:, 2] * 30))); hair = [H.mesh(mat(None, .45, feel="hair"), .004, y.he, "nape")]; Clay("#6a2447").add(ring((0, .128, -.045), .040, .010, (PI / 2 - .3, 0, 0))).mesh(mat(None, .8, feel="cloth"), .003, y.he, "band")   # hair in a bun over the bare neck
    q = V(y.he0) + (0, .042, -.249); lathe([(.112, -.050), (.100, -.015), (.082, .020), (.074, .062), (.066, .064), (.072, .020), (.090, -.018), (.100, -.050)], mat("#3a3032", .7, feel="cloth"), q, (.10, 0, 0), y.up)   # the collar of her jacket stands up round her neck
    w = V(y.at) - V(.30, -.05, -.90); potlid(w + V(.02, -.075, -.17), (PI / 2 - .12, 0, 0), .21); shoot((0, 1.0, .22), 1.9, 0, 6, 45, v=.40); yield 0
@pic(20)
def p20():
    kit_(.6, 1.4, counter=False); area((-.7, -.4, 1.1), (0, .7, .72), 22, .3, "#fff1dc"); k = dict(lids=(24, -16), gaze=(0, -24), brow=(.010, -14, .010, -14), smile=-.55); y = yv_((0, .85, FLOOR), head=(9, 0, -3), **k); s = y.r["s"]; t = mat("#d8f2ff", .03, coat=1, emit=.35); ex = s["eye"][0] * s["w"] / 2; yy = float(y.r["base"].front(ex, -.030)); ball((.0055, .005, .008), t, (ex + .006, yy - .003, -.030), parent=y.he, n=16); [ball((.004, .003, .005), t, (ex + .003, float(y.r["base"].front(ex, -.012)) - .002, -.014), parent=y.he, n=12)]
    lid = cyl(.24, .02, STEEL(), (.0, .42, .26), (-.35, 0, 0)); ball(.03, mat("#1b1d22", .4), (0, .40, .30), n=16); shoot((0, .72, .70), .42, 0, 2, v=.40); yield 0
    pose(y, y.at, None, head=(9, 0, -3), mouth=.45, **k); yield .52
    pose(y, y.at, None, head=(13, 0, -3), **{**k, "smile": -.8, "lids": (12, -14)}); yield .93
@pic(21)
def p21():
    st = kit_(1.0, 1.0); fl, kn = stove(st, 0, .15); oven(0, .15); pot_ = bigpot((0, .15, .11), st, .25, .28); area((-.6, -1.5, -.2), (0, -.2, -.4), 13, .5, "#ffe0b8"); a = arm((.055, -.40, -.045), (-.85, -.08, -.02), (0, .95, -.1), "hold", 1, long=.5); shoot((-.02, -.25, .06), .66, 14, 12, v=.42); yield 0
    for o in fl: o.hide_render = True
    kn[1].rotation_euler = (0, 1.4, 0); point((0, .15, .09), .4, "#4aa8ff"); a.location = (0, 0, -.015); yield .45
@pic(22)
def p22():
    kit_(1.1, 1.0); P = Clay("#cfe2ea"); w = mat("#bcd8e4", .03, coat=1, trans=.5); C = Clay("#bcd8e4"); C.add(ell((0, -.02, 0), (.26, .17, .008))).add(ell((.22, -.10, 0), (.10, .06, .007)), k=.03).add(ell((-.24, .02, 0), (.09, .06, .007)), k=.03); C.mesh(w, .004); t = mat("#d8f2ff", .03, coat=1, emit=.2)
    k = dict(claws=LOW, feel="droop"); c = craig_((0, .05, .004), face="calm", hands=dict(L=((-.030, -.125, .125), (1, 0, 0), (.4, -.4, .7)), R=((.034, -.125, .125), (-1, 0, 0), (-.4, -.4, .7))), gaze=(0, -18), head=(10, 0, 0), **k); r = np.random.RandomState(1); [ball((.006, .005, .009), t, (x, y - .01, z), n=10) for x, y, z in ((-.17, -.03, .07), (.16, -.03, .05), (.0, -.10, .285), (-.06, -.09, .30), (.09, -.07, .02), (-.10, -.08, .16), (.07, -.10, .22))]; shoot((0, 0, .40), .74, 0, 7, v=.36); yield 0
    pose(c, (0, .05, .004), None, face="pride", hands=HAND["clasp"], **k); yield .55
@pic(23)
def p23():
    kit_(1.0, 1.3); y = yv_((-.27, 1.05, FLOOR), turn=8, gaze=(6, -10), smile=-.35, brow=(.008, -8, .008, -8), hands=RIFLE and {}); g = guy_((.30, 1.15, FLOOR), turn=-8, gaze=(-8, -12), smile=-.45, brow=(.012, -10, .012, -10), lids=(30, -34)); p1 = potato((.31, .42, 0), -16, .95, gaze=(-8, 0), worry=1.0, towel=True, arms="towel"); c = craig_((-.13, -.42, .0), .9, face="pride", claws=LOW, turn=6); shoot((.05, .5, .52), 1.05, 0, 8, 50, v=.36, fstop=1.8, focus=(.3, .42, .2)); yield 0
    for o in [p1, *p1.children_recursive]: o.hide_render = True
    potato((.31, .42, 0), -48, .95, gaze=(24, 0), worry=1.1, towel=True, arms="towel"); yield .5
@pic(24)
def p24():   # she pulls the menu in between, so that he only ever sees its back
    kit_(1.0, 1.2); front(None); area((-.4, -1.5, .8), (.05, .1, .45), 20, .5, "#fff1dc"); K = dict(claws=LOW, feel="back"); c = craig_((-.10, .10, 0), .95, turn=24, face="proud", gaze=(18, 20), head=(-6, 0, 0), stalks=((-.02, -.1, 1), (.26, -.1, 1)), **K); Y = dict(turn=-14, smile=-.10, brow=(.012, -10, .012, -10), head=(4, 0, 6)); y = yv_((.24, .72, FLOOR), gaze=(-16, -20), lids=(40, -34), **Y); m = new(menu, (.30, -.12, .13), (.05, 0, -.75), .84, short=True); a = arm((.44, -.10, .06), (-.80, .25, .20), (0, 1, .1), "flat", 1, long=.5); shoot((.05, .1, .40), .94, 0, 5, v=.44); yield 0
    for o in m: o.hide_render = True
    menu((-.02, -.20, .15), (-.04, .03, .03), .92, short=True); a.location = (-.185, -.095, .05); pose(c, c.at, None, turn=6, face="hope", mouth=0, lids=(80, -84), pupil=(1.3, 1.3), gaze=(0, -24), reach=1.3, stalks=((-.12, -.35, 1), (.12, -.35, 1)), **K); pose(y, y.at, None, gaze=(26, 8), lids=(44, -34), **{**Y, "smile": .15, "head": (-3, 0, -5)}); yield .34
@pic(28)
def p28():
    kit_(1.2, .8, counter=False, amb=.7); box((1.15, 3.2, .06), STEEL(), (0, .5, -.03)); box((1.0, 3.0, .8), mat("#30343b", .4, metal=.5), (0, .5, -.48)); area((0, -.6, 2.4), (0, .6, 0), 70, 1.2, "#fff1dc"); mug = lambda x, y: (cyl(.030, .065, mat("#ffffff", .3, coat=.5), (x, y, 0), n=20), box((.062, .062, .018), mat(PINK, .4), (x, y, .034), bev=.008))
    for i in range(5): y = -.62 + .44 * i; [(chicken("shirt", (q * .52, y, -.10), -q * 66, 1.0), mug(q * .25, y)) for q in (-1, 1)]
    chicken("shirt", (0, 2.05, .0), 0, 1.1); mug(0, 1.75); k = dict(claws=UPC, face="joy", feel="up"); c = craig_((-.74, .75, .04), 1.0, turn=30, **k); shoot((0, .45, .24), 1.75, 0, 24, 40, v=.42); yield 0
    pose(c, (-.74, 1.30, .04), None, **{**k, "face": "pride"}, turn=26); yield .5
@pic(29)
def p29():
    kit_(1.1, .5, amb=.7, shelf=False); box((1.55, .04, .95), mat("#b9bec4", .4, metal=.4), (0, 1.72, .75), bev=.01); box((1.48, .045, .88), mat("#f8f8f6", .25, coat=.8), (0, 1.715, .75), bev=.002); m = mat("#1d2fae", .6); text("ANY QUESTIONS?", .150, m, (0, 1.685, 1.04), font="PermanentMarker.ttf"); text("NO?  GREAT.", .150, mat("#c4202e", .6), (0, 1.685, .84), font="PermanentMarker.ttf")
    k = dict(hands=dict(R=((.33, -.18, 1.25), (1, .2, -.4), (.1, -.5, .8), (-.6, -.8, 0)), L=((-.10, -.24, 1.14), (-1, .2, -.4), (.5, -.3, .7), (.5, .5, 0)))); g = guy_((.0, 1.25, FLOOR), smile=.2, lids=(48, -40), brow=(.014, -12, .014, -12), **k); [chicken("shirt", (x, -.12, 0), 180 + t, 1.05) for x, t in ((-.36, 8), (0, 0), (.36, -8))]; shoot((0, .8, .62), 1.22, 0, 8, 50, v=.38); yield 0
    pose(g, g.at, None, smile=.55, lids=(56, -44), brow=(.018, -16, .018, -16), gaze=(-20, -10), head=(0, -8, 4), **k); yield .5
@pic(30)
def p30():
    kit_(1.2, .9, amb=.65); [chicken("shirt", (x, .05, 0), t, 1.0) for x, t in ((-.44, 6), (-.02, 0), (.40, -5), (.82, 3))]; [cyl(.030, .065, mat("#ffffff", .3, coat=.5), (x, -.24, 0), n=20) for x in (-.30, .12, .54)]; shoot((-.24, .0, .27), .78, 0, 5, v=.42); yield 0
    bpy.data.objects.remove(bpy.context.scene.camera); shoot((.20, .0, .27), .74, 0, 5, v=.42); yield .5
@pic(36)
def p36():
    kit_(1.0, 1.0, counter=False); box((1.1, .55, .05), mat("#6b3f24", .35, coat=.4, feel="wood"), (0, .15, -.13)); box((1.0, .45, .72), mat("#4a2a18", .4), (0, .15, -.52)); T = -.105; crowbar((-.42, .02, T + .016), (1, .12, 0), .34); box((.045, .15, .035), mat("#c4202e", .3, coat=.6), (.40, .06, T + .028), (.12, 0, .1), bev=.01); box((.24, .30, .006), mat("#f8f8f6", .7), (.03, .02, T + .003), bev=0);
    hd = lambda z: dict(R=((.14, -.44, z), (1, .3, -.3), (-.25, -.3, -.9), (-.8, .2, 0)), L=((-.27, -.40, .86), (-1, .3, -.3), (.6, -.7, -.2), (0, 0, -1))); m = bagman_((0, .56, FLOOR), True, hands=hd(1.10)); st = lambda z: (cyl(.022, .10, mat("#5b3420", .4, coat=.4), (.09, .06, z + .03), n=20), box((.10, .07, .03), mat("#1b1d22", .5), (.09, .06, z + .015)))
    a = st(.10); shoot((0, .4, .58), 1.0, 0, 6, v=.32); yield 0
    for o in a: o.hide_render = True
    pose(m, m.at, None, hands=hd(.93)); st(T + .006); yield .5
@pic(55)
def p55():
    kit_(0, 0, .42, shelf=True); front(None, towel_=None); stove(STEEL(), .62, .2, on=False); bigpot((.62, .2, .11), STEEL(), .22, .26, None); lathe([(.03, .20), (.06, .16), (.17, 0), (.163, 0), (.05, .15)], mat("#c8702a", .3, metal=.6), (0, .55, 1.32)); ball(.05, glowing("#ffc27a", 8), (0, .55, 1.36), n=20); spot((0, .55, 1.34), (0, .25, -.3), 90, 260, "#ffc27a", .8, .06); area((-.9, -1.6, 1.1), (0, .3, .3), 26, .6, "#ffd9a0"); area((-1.4, -1.5, .6), (0, .2, .2), 12, .8, "#8fb0ff"); area((-.2, -1.9, -.1), (-.1, -.3, -.5), 20, .6, "#ffcf9a")
    cb = mat("#b98a52", .8)
    def carton(p, t, k=1.0): b = empty(p, (0, 0, t), size=k); [box(z, cb, q, parent=b, bev=.003) for z, q in (((.26, .012, .18), (0, -.10, .09)), ((.26, .012, .18), (0, .10, .09)), ((.012, .20, .18), (-.13, 0, .09)), ((.012, .20, .18), (.13, 0, .09)))]; return b
    craig_((-.30, .06, 0), 1.0, turn=10, face="calm", lids=(50, -60), curve=-.5, stalks=SAD, feel="droop", gaze=(0, -16), claws=LOW, head=(10, 0, 0)); carton((-.60, .05, 0), .2); cyl(.03, .10, mat(PINK, .4), (-.64, .05, .14)); weed((-.56, .06, .10), 5, .20)
    carton((-.36, -.52, FLOOR + .24), -.25, 1.5); carton((.30, -.50, FLOOR + .24), .3, 1.35); g = sign("STAFF PARKING:\nDARK SIDE", .40, .20, "#1d4f8a", "#ffffff", (-.33, -.50, FLOOR + .56), (0, .22, -.1), size=.045); chicken("shirt", (.30, -.50, FLOOR + .42), -20, 1.0)
    area((.5, -1.2, .9), (.12, .6, .45), 22, .4, "#ffd9a0"); yv_((.16, .66, FLOOR - .30), turn=-6, head=(12, 0, 0), gaze=(0, -14), lids=(10, -26), smile=-.4, brow=(.006, -8, .006, -8)); shoot((-.06, .2, .33), 1.20, 0, 7, 50, v=.38); yield 0
@pic(56)
def p56():
    st = kit_(0, 0, .42); fl, k = stove(st, 0, .15, on=False); oven(0, .15); bigpot((0, .15, .11), st, .26, .30, None); spot((0, .0, 2.0), (0, .15, .2), 26, 480, "#ffd9a0", .6, .06); area((-.7, -1.3, .9), (0, .1, .3), 20, .5, "#ffd9a0"); area((-1.2, -1.2, .5), (0, 0, .2), 8, .6, "#8fb0ff"); area((.5, -1.7, -.1), (0, -.3, -.35), 12, .5, "#ffcf9a"); shoot((0, .1, .27), .74, 0, 8, v=.36); yield 0
@pic(59)
def p59():
    kit_(.25, .5, .25); area((-.4, -1.2, 1.2), (.05, .5, .7), 26, .4, "#ffd9a0"); k = dict(turn=-52, lids=(16, -28), smile=-.15); y = yv_((.10, .55, FLOOR), gaze=(0, 0), **k); shoot((.02, .45, .70), .54, 0, 1, v=.38); yield 0
    pose(y, y.at, None, gaze=(-8, -34), **{**k, "lids": (4, -40)}); yield .42
@pic(60)
def p60():
    st = kit_(.6, .8, .5); stove(st, .16, .75, on=False); bigpot((.16, .75, .11), st, .24, .30, None); spot((.16, .4, 1.9), (.16, .75, .2), 34, 420, "#ffd9a0", .6, .06); area((.6, -.6, 1.0), (.16, .7, .3), 40, .5, "#ffe0b8"); k = dict(turn=180, claws=LOW, feel="droop"); c = craig_((-.02, -.30, .02), 1.0, stalks=((-.14, -.1, 1), (.14, -.1, 1)), gaze=(0, 0), **k); shoot((.05, .0, .42), .70, 0, 12, v=.42, fstop=4, focus=(.16, .6, .3)); yield 0
    pose(c, c.at, None, stalks=((-.50, -.45, .75), (-.18, -.45, .75)), head=(0, -14, 0), **k); yield .45
def lastface():   # two takes of one picture; the pot in his eyes is a real one, standing behind us, seen only as a reflection
    kit_(.0, .3, .22); area((-.55, -1.1, .80), (0, 0, .42), 17, .35, "#ffe0b8").visible_glossy = False; area((.6, .4, .8), (0, 0, .4), 9, .3, "#ffb870"); area((.5, -.9, .3), (0, 0, .4), 2.5, .4, "#9fc0ff").visible_glossy = False; shoot((0, 0, .44), .38, 0, 2, 62, v=.40)
def eyepot(c):
    have = set(bpy.data.objects); st = mat("#c3c9d0", .30, metal=.4, emit=.12); r, H = .30, .40; P = empty((0, -.66, .46), (-.14, 0, 0)); lathe([(1e-3, 0), (r * .94, 0), (r, .03), (r, H), (r * 1.10, H + .010), (r * 1.10, H + .026), (r * .95, H + .026), (r * .94, .05), (1e-3, .04)], st, (0, 0, -.18), parent=P); cyl(r * .94, .004, mat("#e8953a", .1, coat=1, emit=.9), (0, 0, -.18 + H * .82), parent=P)
    for q in (-1, 1): h = Clay("#c3c9d0").add(path([V(q * r * .98, 0, H * .84 - .18), V(q * r * 1.34, 0, H * .84 - .18), V(q * r * 1.34, 0, H * .50 - .18), V(q * r * .98, 0, H * .50 - .18)], .030, .01)).mesh(mat("#dfe3e8", .35, metal=.2, emit=.28), .006, P)
    for x, z in ((-.7, .9), (.7, .9)): spot(V(x, .05, z), (0, -.66, .36), 50, 42, "#ffd9a0", .5, .08).visible_glossy = False
    [ball(.012 + .010 * (i % 3), mat("#ffd9a0", .1, coat=1, emit=.8), (.17 * math.cos(i * 2.4), .17 * math.sin(i * 2.4) * (.4 + .1 * i), -.18 + H * .84), parent=P, n=12) for i in range(7)]
    for o in bpy.data.objects:
        if o not in have and o.type == "MESH": o.visible_camera = o.visible_shadow = o.visible_diffuse = False
    N = Nodes("wet"); fr = N.n("LayerWeight", {"Blend": .35}).outputs["Facing"]; m = N.done(N.n("MixShader", {0: N.n("MapRange", {0: fr, 3: .50, 4: .70}).outputs[0], 1: N.n("BsdfTransparent").outputs[0], 2: N.n("BsdfGlossy", {"Color": (1, 1, 1, 1), "Roughness": .02}).outputs[0]}))
    for q in "LR": e = c.eye[q][0]; o = ball(.0296, m, parent=c.he, n=64); o.matrix_basis = Matrix.LocRotScale(e.matrix_basis.translation, None, (.0296,) * 3); o.visible_shadow = False
FALL = dict(claws=LOW, face="fear", mouth=0, roll=(24, 24), gaze=(0, 0))
@pic(61)
def p61():   # it reaches him in three steps
    c = craig_((0, 0, 0), 1.0, claws=LOW, face="calm", lids=(80, -80), pupil=(1.7, 1.9), gaze=(0, 0), curve=.35, stalks=((-.15, -.10, 1), (.15, -.10, 1))); lastface(); eyepot(c); yield 0
    c = pose(c, (0, 0, 0), None, **{**FALL, "roll": (6, 6)}, curve=-.15, wide=.8, pupil=(1.8, 2.1), lids=(88, -88), stalks=((-.26, -.16, .95), (.26, -.16, .95)), reach=1.0, head=(2, 0, 0)); fit_(c); yield .22
    pose(c, (0, 0, 0), None, **FALL, curve=-.75, wide=.85, pupil=(1.8, 2.1), lids=(52, -66), stalks=((-.50, -.42, .55), (.50, -.42, .55)), reach=.88, feel="droop", head=(9, 0, 0)); fit_(c); yield .50
def fit_(c):   # the wet shells follow the eyes
    L = [o for o in c.he.children if o.type == "MESH" and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith("wet")]
    for o, q in zip(L, "LR"): o.matrix_basis = Matrix.LocRotScale(c.eye[q][0].matrix_basis.translation, None, (.0296,) * 3)
@pic(62)
def p62():   # up, a breath, and out with it
    K = dict(claws=LOW, gaze=(0, 4)); c = craig_((0, 0, 0), 1.0, face="calm", lids=(88, -88), pupil=(.9, .9), curve=0, wide=.8, reach=1.35, stalks=((-.09, .02, 1), (.09, .02, 1)), feel="up", **K); lastface(); yield 0
    pose(c, (0, 0, 0), None, face="joy", mouth=.9, curve=.55, reach=1.15, lids=(88, -88), pupil=(1.6, 1.6), blush=1.0, head=(-7, 0, 5), stalks=((-.18, -.02, 1), (.18, -.02, 1)), feel="up", gaze=(0, 0), claws=dict(L=((-.150, -.060, .235), (-.02, -.12, 1)), R=((.146, -.060, .250), (.02, -.12, 1)))); yield .20
    pose(c, (0, 0, 0), None, face="proud", curve=1.0, wide=1.28, reach=1.10, blush=1.0, head=(-9, 0, -6), feel="up", gaze=(0, -2), claws=UPC); yield .72
@pic(63)
def p63():
    kit_(1.0, 1.2); k = dict(claws=LOW, head=(-6, 0, 0), hands=dict(L=((-.075, -.095, .150), (1, 0, 0), (.3, -.5, -.8)), R=((.075, -.095, .130), (-1, 0, 0), (-.3, -.5, -.8)))); c = craig_((0, .05, 0), 1.0, tie=True, face="hope", mouth=0, gaze=(0, 14), **k); a = arm((.21, -.15, .24), (-.95, -.05, -.15), (0, .8, -.5), "point", 1, long=.5, L=.16); shoot((0, 0, .37), .52, 0, 3, v=.40); yield 0
    a.location = (-.022, .01, -.015); craig_((0, .05, 0), 1.0, tie=True, face="pride", **k); yield .5


# ---------------------------------------------------------------- freezer
def freezer_():
    ambient("#5a86b8", .55); st = mat("#b9cbe0", .35, metal=.6, feel="brushed"); fr = mat("#e4f1ff", .6); box((3.2, .1, 3), st, (0, 2.2, .6)); [box((.1, 5, 3), st, (q * 1.45, 0, .6)) for q in (-1, 1)]; box((3.2, 5, .05), mat("#9fb4cc", .3, coat=.3), (0, 0, FLOOR - .02)); box((3.2, 5, .05), st, (0, 0, 2.0)); area((0, .2, 1.9), (0, .4, 0), 60, 1.2, "#bfe0ff"); return st, fr
def shelves(kind, q=(-1, 1), n=3, y0=.15):
    st = mat("#8fa3bd", .3, metal=.8); k = 0
    for s in q:
        for z in (-.22, .42): box((.52, 2.0, .035), st, (s * .80, y0 + .75, z)); [box((.42, 1.8, .02), mat("#eef7ff", .7), (s * .78, y0 + .75, z + .022), bev=.01)]
        for z in (-.20, .44):
            for i in range(n if not (s > 0 and z > 0) else n - 1): chicken(kind, (s * .72, y0 + .1 + .56 * i, z + .02), -s * 34, 1.12); k += 1
        [box((.035, .035, 1.8), st, (s * .56, y0 - .24 + 1.98 * j, FLOOR + .9)) for j in (0, 1)]
    return k
@pic(25)
def p25():
    freezer_(); print("chickens on the shelves:", shelves("frost"), flush=True); box((.86, .06, 1.95), glowing("#ffb060", 2.4), (0, 2.14, .075), bev=0); [box((.10, .12, 2.05), mat("#dfe9f5", .4, metal=.4), (q * .47, 2.10, .10)) for q in (-1, 1)]; box((1.04, .12, .10), mat("#dfe9f5", .4, metal=.4), (0, 2.10, 1.12)); d = box((.86, .10, 1.95), mat("#c9d6e6", .35, metal=.6), (.80, 1.78, .075), (0, 0, -1.05), bev=.02); area((0, 2.0, .4), (0, .6, -.6), 60, .7, "#ff9a4a"); k = dict(claws=UPC); c = craig_((0, 1.55, FLOOR), 1.35, face="calm", **k); area((0, .3, .2), (0, 1.55, -.4), 14, .4, "#fff1dc"); shoot((0, 1.0, .10), 1.72, 0, 5, 38, v=.46); yield 0
    pose(c, (0, 1.40, FLOOR), None, **{**k, "face": "fear", "stalks": ((-.35, -.1, 1), (.35, -.1, 1)), "gaze": ((-22, 0), (22, 0))}); yield .5
@pic(26)
def p26():
    freezer_(); [chicken("frost", (x, 1.2, z), 0, 1.1) for x in (-.45, 0, .45) for z in (.05, .55)]; area((-.5, -1.2, .85), (0, 0, .42), 20, .4, "#e8f4ff"); area((.6, .4, .8), (0, 0, .4), 10, .3, "#9fd0ff")
    c = craig_((0, 0, 0), 1.0, face="doubt", stalks=((-.16, -.95, .32), (.16, -.95, .32)), lids=((14, -40), (14, -40)), roll=(-26, -26), pupil=(.75, .75), curve=-.9, skew=0, wide=1.1, mouth=.55, claws=UPC, gaze=(0, 4), lean=(5, 0, 0)); fr = mat("#eef7ff", .8)
    for q in "LR": m = c.eye[q][0]; [ball((.012, .010, .0065), fr, V(m.matrix_basis.translation) + (x, -.012, .031 - 12 * x * x), parent=c.he, n=10) for x in (-.018, -.006, .006, .018)]
    [tubes([(np.array([(x, -.075, .052 - abs(x) * .5), (x, -.077, .052 - abs(x) * .5 - l)]), (.0045, .0006), "#dff1ff")], mat(None, .1, coat=1), 8, c.he) for x, l in ((-.05, .026), (-.02, .02), (.03, .03), (.055, .018))]; shoot((0, -.05, .42), .44, 0, 2, v=.40, fstop=2.0); yield 0
@pic(27)
def p27():
    freezer_(); box((1.2, .05, 1.2), mat("#b9cbe0", .35, metal=.6), (-.20, .52, .35)); e = empty((.00, .47, .50)); cyl(.115, .03, mat("#f4f7fa", .3, coat=.6), e=(PI / 2, 0, 0), parent=e); t18 = text("-18", .085, mat("#1c3f8a", .5), (0, -.034, .030), parent=e); hand_ = box((.012, .012, .055), mat("#e23b2e", .4), (0, -.036, -.045), (0, -.7, 0), e, bev=.003); [box((.004, .006, .014), mat("#17130e", .6), (.098 * math.sin(a), -.032, .098 * math.cos(a)), (0, a, 0), e, bev=0) for a in np.linspace(-2.3, 2.3, 11)]
    box((.6, .5, .03), mat("#8fa3bd", .3, metal=.8), (.60, .62, .10)); [chicken("scarf", p, t, 1.0) for p, t in (((.42, .52, .115), -10), ((.70, .54, .115), -16), ((.42, .50, -.38), -12), ((.70, .54, -.38), -16))]; box((.6, .5, .03), mat("#8fa3bd", .3, metal=.8), (.60, .62, -.395)); area((-.6, -1.2, 1.0), (0, .3, .35), 26, .5, "#fff1dc"); k = dict(turn=118, claws=dict(L=((-.10, -.17, .27), (.1, -1, .5)), R=LOW["R"]), feel="droop"); c = craig_((-.17, .26, .03), .95, face="doubt", stalks=((-.1, -.3, 1), (.1, -.3, 1)), hands=dict(L=((-.04, -.115, .235), (1, 0, 0), (0, -.4, .9)), R=((.04, -.12, .245), (-1, 0, 0), (0, -.4, .9))), **k); box((.5, .5, .5), mat("#a9bfd8", .4, metal=.3), (-.27, .22, -.23)); shoot((.10, .4, .40), 1.12, 0, 6, v=.38); yield 0
    hand_.rotation_euler = (0, .9, 0); t18.data.body = "+21"; yield .5


# ---------------------------------------------------------------- street, moon, stadium
def street_(night=False): sky("#dfeaf0" if not night else "#1c2340", "#5f9fd8" if not night else "#0a0d1c", .9); sun((48, 0, -32), 3.6, "#fff1dc"); plane(90, 16, mat("#3a3d42", .8), (0, -8.5, 0)); box((90, 3, .16), mat("#a9a59a", .8), (0, -1.4, .0)); [box((2.2, .16, .02), mat("#f4efe4", .6), (x, -8, .01), bev=0) for x in range(-20, 21, 4)]
def row(shut=1): bistro((0, 0, .08)); [bank((x, 0, .08), c, shut) for x, c in ((-4.6, "#8a8f98"), (4.6, "#a8937a"), (-9.9, "#7d8a80"), (9.9, "#93808a"))]
@pic(37)
def p37():   # finance comes home from work
    kit_(1.1, 1.0); front(None); box((1.9, .06, .10), mat("#5a5f66", .3, metal=.8), (0, -.27, -.03)); hd = lambda z, x: dict(L=((-.21, -.40, z), (-1, .2, -.2), (.75, -.4, .1), (0, .3, -1)), R=((.21, -.40, z), (1, .2, -.2), (-.75, -.4, .1), (0, .3, -1))); m = bagman_((.02, .74, FLOOR), True, hands=hd(1.33, 0), head=(12, 0, 0)); [sack((x, y, 0), t, k) for x, y, t, k in ((-.40, .14, 12, 1.15), (.42, .16, -14, 1.2), (-.33, -.10, 8, .85))]
    sk = sack((.02, .22, .53), 0, 1.0, (18, 158), .9); r = np.random.RandomState(3); heap = lambda n, h: [(r.normal(.03, .13), r.normal(.0, .07), .012 + abs(r.normal(0, h)) * math.exp(-(r.normal(0, .5)) ** 2)) for _ in range(n)]; notes(heap(60, .03), 1); fall = lambda z, n: [(r.normal(.10, .035), .12 + r.normal(0, .03), q) for q in np.linspace(.08, z, n)]; a = new(notes, fall(.24, 9), 2); shoot((.02, .2, .43), 1.02, 0, 7, v=.40); yield 0
    off(*[o for o in a if o.parent is None]); notes(heap(130, .065), 5); notes(fall(.27, 15), 6); sk.rotation_euler = (math.radians(18), math.radians(172), .05); yield .45
@pic(38)
def p38():   # the proudest boss alive
    kit_(1.1, 1.0); front(None); area((-.5, -1.4, .9), (0, 0, .4), 16, .4, "#fff1dc"); [sack((x, y, 0), t, k) for x, y, t, k in ((-.30, .22, 14, 1.35), (.33, .24, -12, 1.4), (.36, -.06, -10, .9), (-.36, -.04, 14, .8))]; r = np.random.RandomState(9); notes([(r.normal(0, .22), r.normal(-.08, .07), .008 + .03 * r.rand()) for _ in range(110)], 3)
    shut = dict(L=((-.120, -.090, .185), (.80, -.50, .30)), R=((.110, -.095, .195), (-.80, -.50, .30))); apart = dict(L=((-.190, -.050, .215), (-.55, -.30, .85)), R=((.185, -.050, .225), (.55, -.30, .85))); k = dict(feel="up"); c = craig_((0, .04, .02), 1.05, badge=False, face="proud", curve=1.0, wide=1.25, head=(-7, 0, 6), claws=apart, **k); h = empty((.016, -.086, .070), (.95, .12, .10), c.he); notes([(0, 0, 0, (0, 0, 0))], 1, h, (.110, .055)); shoot((0, 0, .42), .64, 0, 4, v=.42); yield 0
    pose(c, c.at, None, face="joy", mouth=.8, head=(-9, 0, -5), claws=shut, **k); yield .28
    pose(c, c.at, None, face="proud", curve=1.0, wide=1.28, head=(-7, 0, 5), claws=apart, **k); yield .52
    pose(c, c.at, None, face="joy", mouth=.8, head=(-9, 0, -5), claws=shut, **k); yield .76
@pic(39)
def p39():
    moon_(); earth((-3.0, 40, 12.5), 5.2); H = Clay("#a6a7aa"); H.add(ell((0, 6, -1.4), (6, 3.5, 2.6))).bump(lambda P: .10 * wob(P, .9, 4)); H.mesh(mat(None, .95), .12); area((-4, -3, 5), (0, 4.6, 2), 900, 2, "#fff6e8"); k = dict(size=3.8, turn=22, claws=WIDE, feel="up"); c = craig_((-.75, 4.6, .98), face="hope", gaze=(10, -20), lean=(10, 0, 0), **k); a = cone((1.05, 4.2, 1.60), 1.5); shoot((0, 5, 2.0), 6.2, 0, 2, 40, v=.46); yield 0
    a.location = (1.05, 4.2, 1.0); craig_((-.75, 4.6, .98), face="pride", **k); yield .5
@pic(40)
def p40():
    moon_(); earth((5, 60, 19), 5.0); w = mat("#f4f4f0", .6, emit=.15); r = np.random.RandomState(1); cs = ("#c4202e", "#2b6cb0", "#e8e4da", "#3f8f5a", "#e0a020", "#6a4a8a")
    for j in range(9):
        for q in (-1, 1): [box((.09, 4.6, .03), w, (q * (2.6 + 2.6 * i), 6 + 6.4 * j, .02), (0, 0, 0), bev=0) for i in range(5)]; [car((q * (3.9 + 2.6 * i), 6 + 6.4 * j, 0), 0 if r.rand() < .5 else 180, cs[r.randint(6)]) for i in range(4)]
    b = empty((-1.75, 1.0, 1.05)); box((.36, .36, 1.25), mat("#e0a020", .4), (-1.75, 1.0, .62)); [box((.37, .13, .16), mat("#e23b2e" if i % 2 else "#ffffff", .4), (.18 + .37 * i, 0, 0), parent=b, bev=0) for i in range(9)]; s = sign("STAFF PARKING:\nDARK SIDE", 3.1, 1.25, "#1d4f8a", "#ffffff", (.32, 2.2, 3.55), size=.39, rim="#ffffff"); [cyl(.06, 3.6, mat("#c9ced6", .3, metal=.8), (.2 + q * 1.2, 2.28, 0)) for q in (-1, 1)]
    shoot((0, 1.5, 3.0), 4.6, 0, 6, 32, v=.40); yield 0
    b.rotation_euler = (0, -1.47, 0); yield .5
@pic(99)
def p99():   # what is on the television in 42 and 43 (never a picture of its own)
    ambient("#3a1840", .6); box((6, .1, 6), mat("#7a1c5a", .7, emit=.25), (0, .9, .5)); [ball(.10 + .05 * (i % 3), glowing("#ff8ad0" if i % 2 else "#ffd27a", 1.6), (-.75 + .3 * i, .84, .42 + .17 * ((i * 2) % 3)), n=20) for i in range(6)]; area((-.5, -1.4, 1.0), (0, 0, .4), 24, .4, "#fff1dc"); area((.7, .4, .8), (0, 0, .4), 14, .3, "#ff8ad0"); craig_((0, 0, 0), 1.0, face="joy", mouth=.7, head=(-6, 0, 4), claws=UPC, feel="up"); shoot((0, 0, .415), .50, 0, 2, v=.50); yield 0
def screen(w, at, e=(0, 0, 0), strength=1.5, alpha=1.0, flip=False, ratio=.80):   # a picture of p99, cut to the shape of a television
    scr = Path(OUT) / "p99-0.png"; N = Nodes("screen"); im = N.n("TexImage"); im.image = bpy.data.images.load(str(scr), check_existing=True); g = N.n("Emission", {"Color": im.outputs[0], "Strength": strength}); m = N.done(g if alpha == 1 else N.n("MixShader", {0: alpha, 1: N.n("BsdfTransparent").outputs[0], 2: g.outputs[0]})); o = plane(w, w * ratio, m, at, (PI / 2 + e[0], e[1], e[2])); uv = o.data.uv_layers.new(); h = ratio * 9 / 16 / 2; a, b = (1, 0) if flip else (0, 1); [setattr(uv.data[i], "uv", q) for i, q in enumerate(((a, .50 - h), (b, .50 - h), (b, .50 + h), (a, .50 + h)))]; return o
def tv(at, w=.70, e=(0, 0, 0), pic_=True):   # an old set with a wooden rim and two aerials
    r = empty(at, e); h = w * .80; box((w * 1.22, .22, h * 1.18), mat("#4a2a18", .4, coat=.5, feel="wood"), (0, .12, 0), parent=r, bev=.03); box((w * 1.06, .03, h * 1.06), mat("#0c0d10", .3), (0, .0, 0), parent=r, bev=.02)
    if pic_: screen(w, (0, -.018, 0)).parent = r
    [box((.018, .02, .018), glowing("#ff3b30", 5), (w * .565, -.0, h * .40), parent=r, bev=.004)]; tubes([(np.array([(0, .12, h * .59), (q * w * .28, .12, h * .59 + w * .36)]), .008, "#c9ced6") for q in (-1, 1)], mat(None, .2, metal=1), 8, r); return r
@pic(42)
def p42():
    rest_(1); area((-1.0, -1.5, 1.0), (0, .3, .2), 34, .6, "#ffe0b8"); area((0, .95, .95), (-.1, .5, .3), 14, .5, "#ff9ad0"); tv((.06, 1.35, 1.17), .92); box((1.4, .36, .05), mat("#5b3420", .4, coat=.4, feel="wood"), (.06, 1.5, .70)); table((0, .0), candle=.045, wax=.8, r=.50); u = cust_((-.06, .52, FLOOR), .55, smile=.45, turn=0, head=(-14, 22, 0), gaze=(16, 26), hands=FISTS); fists(u); bib(u); snow(u, .6); shoot((0, .8, .60), 1.30, 0, 3, v=.44); yield 0
@pic(43)
def p43():   # Dennis thinks this is about him
    tank_(dark=True); area((-.42, -.80, .40), (0, 0, .36), 26, .30, "#a8dcff"); area((.5, -.4, .7), (0, 0, .35), 4, .3, "#ff8ad0"); K = dict(claws=LOW, feel="back"); d = dennis_((.05, -.06, 0), 1.0, turn=-8, face="calm", lids=(70, -74), curve=0, pupil=(1.0, 1.0), gaze=(-4, 24), head=(-6, 0, 0), stalks=((-.20, -.15, 1), (.10, -.15, 1)), **K); screen(.150, (-.030, -.515, .578), (0, 0, 0), 1.0, .62, True); shoot((.0, 0, .41), .56, 0, 3, v=.45, fstop=5.6); yield 0
    pose(d, (.03, -.10, 0), None, turn=-6, head=(-10, 0, 4), face="hope", lids=(88, -88), pupil=(1.6, 1.6), mouth=.45, curve=.7, reach=1.15, gaze=(-4, 26), lean=(-2, 0, 0), stalks=((-.16, -.25, 1), (.14, -.25, 1)), blush=.6, **K); yield .42


# ---------------------------------------------------------------- office, lobby, the end of the company
def city(y=6, dense=1400, z0=-5.2):
    r = np.random.RandomState(4); B = []
    for i in range(40): w, h = r.uniform(.8, 1.8), r.uniform(2, 7); x = -11 + 22 * r.rand(); yy = y + r.uniform(0, 5); box((w, w, h), mat("#0d1226", .6), (x, yy, z0 + h / 2), bev=0); [B.append((x + r.uniform(-.42, .42) * w, yy - w / 2 - .02, z0 + h * r.uniform(.05, .97))) for _ in range(dense // 40)]
    many(B, glowing("#ffd08a", 2.6), .045, sq=(1, .2, 1.3))
def office_():
    ambient("#1c2444", .45); box((8, 4, .05), mat("#3a2a30", .7), (0, 0, FLOOR)); fr = mat("#d8dbe2", .4, metal=.3); [box((.07, .10, 3.4), fr, (x, 1.35, .75)) for x in (-1.5, 1.5)]; [box((3.2, .10, .07), fr, (0, 1.35, z)) for z in (-.45, 2.05)]; [box((2.6, .10, 3.4), mat("#2b2f4a", .7), (q * 2.83, 1.38, .75)) for q in (-1, 1)]; box((8, .1, .5), mat("#2b2f4a", .7), (0, 1.38, -.70)); box((8, .1, 1), mat("#2b2f4a", .7), (0, 1.38, 2.6)); city(); ball(.75, mat("#f4f0e2", .9, emit=1.1), (1.15, 9, 3.2), n=48); [ball(q, mat("#cfcab8", .9, emit=.75), p, n=20) for q, p in ((.16, (.95, 8.33, 3.4)), (.11, (1.35, 8.32, 3.05)), (.09, (1.0, 8.32, 2.9)))]
    box((1.7, .7, .06), mat("#6b3f24", .3, coat=.6, feel="wood"), (0, 0, -.03)); box((1.5, .6, .82), mat("#4a2a18", .4, coat=.3), (0, .02, -.47)); area((-.9, -1.4, 1.0), (0, 0, .3), 44, .5, "#ffd9a8"); area((.9, 1.0, 1.1), (0, 0, .3), 22, .5, "#9fb8ff")
@pic(45)
def p45():
    office_(); k = dict(turn=180, claws=LOW, feel="up"); craig_((-.24, .14, -.03), 1.0, stalks=((-.14, -.1, 1), (.14, -.1, 1)), **k); potato((.20, .14, .0), 180, 1.15, sprouts=True, arms="lap"); shoot((0, .1, .42), 1.45, 0, 5, 38, v=.46); yield 0
    bpy.data.objects.remove(bpy.context.scene.camera); shoot((0, .1, .40), 1.20, 0, 5, 38, v=.44); yield .55
@pic(46)
def p46():   # four years of holding it in: away, out with it, empty
    office_(); craig_((-.34, .10, 0), 1.0, turn=30, claws=LOW, gaze=(20, 0), lids=(66, -70), curve=.5); t = mat("#d8f2ff", .03, coat=1, emit=.35); shoot((.02, 0, .27), .52, -6, 3, v=.42, fstop=2.8, focus=(.0, -.08, .25)); a = potato((.06, 0, .0), 24, 1.2, gaze=(18, -20), worry=1.2, sprouts=True, mouth="frown", tilt=5, arms="lap"); yield 0
    off(a); b = potato((-.01, -.01, .0), -40, 1.22, gaze=(-16, 14), worry=1.5, sprouts=True, mouth="open", tilt=-9, arms="up"); [ball((.007, .005, .011), t, (x, -.098, z), parent=b, n=12) for x, z in ((-.048, .172), (.050, .168))]; yield .13
    off(b); b = potato((.02, 0, -.012), -4, 1.16, gaze=(0, -6), worry=1.6, sprouts=True, mouth="frown", tilt=3, arms="lap"); [ball((.007, .005, .012), t, (x, -.100, z), parent=b, n=12) for x, z in ((-.050, .150), (.052, .135), (-.046, .180))]; yield .72
@pic(47)
def p47():   # he listens, he pats, and the potato looks at us
    office_(); k = dict(turn=22, claws=dict(L=((-.165, -.02, .125), (-.35, -.05, .7)), R=((.17, .05, .16), (.4, .6, .6)))); c = craig_((-.19, 0, 0), 1.0, face="calm", lids=(74, -78), curve=-.05, gaze=(20, -10), head=(4, 0, 12), stalks=((.10, -.25, 1), (.45, -.25, 1)), **k); p = potato((.21, 0, 0), -26, 1.15, gaze=(-16, 14), worry=1.4, sprouts=True, arms="lap"); shoot((.03, 0, .32), .70, 0, 9, v=.42); yield 0
    P_ = dict(face="proud", curve=.9, wide=1.15, gaze=(16, -4), head=(-3, 0, -8), hands=dict(R=((.115, -.095, .20), (-.2, .8, 0), (.8, -.2, .1)))); pose(c, (-.12, 0, 0), None, **P_, **k); off(p); p = potato((.22, 0, -.006), -8, 1.12, gaze=(-10, 12), worry=1.2, sprouts=True, tilt=6, arms="lap"); yield .30
    off(p); potato((.22, 0, -.010), 0, 1.10, gaze=(0, 0), worry=.4, sprouts=True, mouth="flat", tilt=4, arms="lap"); pose(c, (-.12, 0, 0), None, **{**P_, "gaze": (0, 20), "head": (-10, 0, -4)}, **k); yield .68
@pic(48)
def p48():   # a thought, the word, then all thirty-two of them
    office_(); a = potato((.02, 0, .0), 22, 1.18, gaze=(20, 16), worry=.7, sprouts=True, mouth="flat", tilt=6, arms="lap"); shoot((0, 0, .24), .45, 0, 3, v=.44); yield 0
    off(a); a = potato((0, 0, .0), 6, 1.2, gaze=(-4, 4), worry=.2, sprouts=True, mouth="open", tilt=0, arms="lap"); yield .16
    off(a); potato((0, -.03, .0), 0, 1.27, gaze=(0, 4), worry=-.08, sprouts=True, mouth="teeth", tilt=-4, arms="up"); yield .44
def lobby_():
    ambient("#e8ecf4", .75); box((8, .1, 4), mat("#f4f2ee", .6), (0, 2.2, 1.0)); box((8, 6, .05), mat("#e4e2de", .15, coat=.6), (0, 0, FLOOR)); lathe([(.62, .0), (.74, .0), (.74, .06), (.62, .06), (.62, 0)], mat(PINK, .35, coat=.5, emit=.2), (0, 2.14, 1.0), (PI / 2, 0, 0)); box((2.6, .7, .05), mat("#ffffff", .2, coat=.8), (0, .1, -.025)); box((2.5, .6, .85), mat(PINK, .35, coat=.5), (0, .12, -.47)); area((-1.4, -1.8, 1.8), (0, 0, .3), 70, 1.2, "#fff6ea"); area((1.6, -.8, 1.0), (0, .3, .3), 24, .9, "#dfe8ff"); cyl(.10, .20, mat("#ffffff", .4), (.95, .15, 0)); weed((.95, .15, .18), 7, .4)
CLIP = dict(L=((-.13, -.27, .92), (-1, .3, -.4), (.5, -.5, .3), (.2, .5, .5)), R=((.13, -.26, .98), (1, .3, -.4), (-.6, -.5, .1), (0, .6, -.6)))
def clipboard(at, e, k=1.0, form=False):
    r = empty(at, e, size=k); box((.23, .008, .32), mat("#7a4a2a", .5, coat=.2), parent=r, bev=.004); box((.205, .006, .28), mat("#fdfcf7", .7), (0, -.005, -.008), parent=r, bev=0); box((.09, .02, .03), mat("#c9ced6", .2, metal=1), (0, -.008, .150), parent=r)
    if form: ink = mat("#1c1524", .7); text("WHAT DO YOU\nSERVE?", .0265, ink, (0, -.0092, .070), parent=r); [box(z, ink, p, parent=r, bev=0) for z, p in (((.16, .002, .0025), (0, -.009, .020)), ((.16, .002, .0025), (0, -.009, -.050)), ((.0025, .002, .070), (-.08, -.009, -.015)), ((.0025, .002, .070), (.08, -.009, -.015)))]
    return r
@pic(49)
def p49():
    lobby_(); area((0, -1.9, .4), (0, -.4, -.1), 16, .7, "#fff6ea"); [chicken("shirt", (x, -.52, -.52), 180 + t, 1.25) for x, t in ((-.34, 10), (.05, -4), (.44, -12))]; u = inspector_((.36, .62, FLOOR), turn=-40, hands=CLIP, gaze=(-14, -10), head=(4, 0, 0)); clipboard((.20, .42, .13), (.5, 0, -.7), .9); k = dict(turn=40, claws=LOW, feel="up"); c = craig_((-.26, .06, 0), 1.0, face="proud", **k); shoot((.05, .3, .42), 1.04, 0, 6, v=.37); yield 0
    pose(c, (-.14, .06, 0), None, **{**k, "face": "joy", "lean": (12, 0, 0), "gaze": (18, 4)}); yield .45
@pic(50)
def p50():
    lobby_(); clipboard((0, 0, .32), (-.12, .03, 0), 1.6, True); hd = lambda: arm((.20, -.17, .235), (-.75, .28, .35), (0, 1, 0), "pinch", 1, "#7fb7c9", "#8b9097", long=.5, nail=None, L=.15, bare=.06); a = hd(); p = cyl(.009, .20, mat("#1d3fae", .3, coat=.6), (.095, -.070, .275), (.45, .75, 0)); shoot((0, 0, .42), .44, 0, 2, v=.42); yield 0
@pic(51)
def p51():
    lobby_(); craig_((0, .05, 0), 1.0, face="pride", stalks=((-.06, .05, 1), (.06, .05, 1)), reach=1.25, claws=UPC, lean=(-6, 0, 0), head=(-6, 0, 0), feel="up"); shoot((0, 0, .42), .60, 0, 3, v=.40); yield 0
    pose(CAST["craig"], (0, .05, 0), None, face="joy", stalks=((-.06, .05, 1), (.06, .05, 1)), reach=1.25, claws=UPC, lean=(-6, 0, 0), head=(-6, 0, 0), feel="up"); yield .45
    pose(CAST["craig"], (0, .05, 0), None, face="pride", stalks=((-.06, .05, 1), (.06, .05, 1)), reach=1.25, claws=UPC, lean=(-8, 0, 0), head=(-8, 0, 0), feel="up"); yield .85
@pic(52)
def p52():   # she writes it down, letter by letter
    lobby_(); clipboard((0, 0, .32), (-.12, .03, 0), 1.6, True); ink = mat("#1d3fae", .6); X = (-.104, -.066, -.024, .014, .052, .088); L = [text(c, .062, ink, (x, -.0165 - .007, .296), (PI / 2 - .12, 0, .03), font="PermanentMarker.ttf") for c, x in zip("PEOPLE", X)]; a = arm((.20, -.17, .235), (-.75, .28, .35), (0, 1, 0), "pinch", 1, "#7fb7c9", "#8b9097", long=.5, nail=None, L=.15, bare=.06); p = cyl(.009, .20, mat("#1d3fae", .3, coat=.6), (.095, -.070, .275), (.45, .75, 0)); shoot((0, 0, .42), .44, 0, 2, v=.42); D = lambda i: [setattr(o, "location", (X[i] - .066, 0, 0) if o is a else (X[i] + .030, -.070, .275)) for o in (a, p)]
    for i, w in ((1, 0), (3, .24), (5, .48)):
        [setattr(o, "hide_render", j > i) for j, o in enumerate(L)]; D(i); yield w
    a.location, p.location = (.10, 0, -.02), (.196, -.070, .255); yield .72
@pic(53)
def p53():   # everybody out: the managers carry their boxes past the tape
    ambient("#cdd8e6", .8); sun((48, 0, -32), 2.6, "#fff1dc"); box((8, .16, 4.4), mat("#f1efe9", .6), (0, 1.6, 1.3)); box((1.36, .20, 2.05), mat(PINK, .4, coat=.4), (0, 1.55, .12)); box((1.14, .24, 1.92), mat("#1a1c22", .5), (0, 1.54, .06), bev=0); lathe([(.50, .0), (.60, .0), (.60, .06), (.50, .06), (.50, 0)], mat(PINK, .35, coat=.5, emit=.2), (0, 1.50, 1.75), (PI / 2, 0, 0)); area((0, 1.30, 1.0), (0, 1.5, -.2), 6, .5, "#ffd9ec"); plane(9, 8, mat("#8d9096", .85), (0, -1.6, FLOOR)); box((3.0, .9, .10), mat("#c9c6bf", .7), (0, 1.05, FLOOR + .05))
    for q, z in ((.28, .38), (-.24, .06), (.05, .70)):   # tape across the door
        e = empty((0, 1.36 - .02 * (q > 0), z), (0, q, 0)); box((2.0, .004, .13), mat("#ffd21a", .5, emit=.15), parent=e, bev=0); text("CLOSED   CLOSED   CLOSED", .080, mat("#14131f", .6), (0, -.004, 0), parent=e)
    area((.4, -2.0, 1.6), (0, .2, -.4), 60, 1.0, "#fff1dc")
    def crew(q):
        for i, (x, y) in enumerate(((-.42, -.55), (.02, -.10), (.36, .38), (.10, .92), (-.10, 1.25))):
            z = FLOOR + (.11 if y > .6 else 0) + .035 * ((i + q) % 2); x, y = x - .10 * q * (y < .6), y - .10 * q; t = -14; r_ = empty((x, y, z), (0, math.radians(5 * (1 if (i + q) % 2 else -1)), math.radians(t)), size=1.75); c = chicken("shirt", (0, 0, 0), 0, 1.0); c.parent = r_; B = empty((0, -.185, .145), parent=r_); cb = mat("#b98a52", .8); [box(s_, cb, p, parent=B, bev=.002) for s_, p in (((.19, .010, .11), (0, -.06, 0)), ((.19, .010, .11), (0, .06, 0)), ((.010, .12, .11), (-.09, 0, 0)), ((.010, .12, .11), (.09, 0, 0)), ((.19, .12, .008), (0, 0, -.05)))]; [cyl(.018, .05, mat("#ffffff", .3, coat=.5), (-.05, 0, .035), parent=B, n=16), box((.05, .02, .07), mat(PINK, .5), (.03, 0, .05), (.1, .2, 0), B, bev=.004)]
    [box((.17, .24, .003), mat("#fdfcf7", .7), (x, y, FLOOR + .004), (0, 0, t), bev=0) for x, y, t in ((.30, -.75, .4), (-.05, -.95, -.3), (.46, -1.05, 1.1), (.12, -1.25, .2), (-.30, -1.15, .8))]
    a = new(crew, 0); shoot((.0, .2, -.24), 1.38, 0, 8, 45, v=.43); yield 0
    for o in a: o.hide_render = True
    crew(1); yield .33
@pic(54)
def p54():
    sky("#f2dcc0", "#7fb4dc", .95); sun((52, 0, -40), 3.0); r = np.random.RandomState(6)
    for i in range(30): x = -16 + 1.1 * i; h = r.uniform(1.0, 2.6); y = r.uniform(4, 8); box((1.6, 1.5, h + 8), mat(("#a8937a", "#8a5a4a", "#7d8a80", "#8a8f98")[i % 4], .8), (x, y, h / 2 - 4), bev=.02); [box((.34, .05, .5), glowing("#ffd99a", .8), (x + q * .38, y - .77, h - 1.1 - 1.2 * j), bev=0) for q in (-1, 1) for j in range(4)]; roof = box((1.25, 1.6, 1.25), mat("#5a3a38", .8), (x, y, h), (0, PI / 4, 0), bev=.02)
    M = Clay("#d9d6cc"); M.add(ell((0, 0, 0), (2.1,) * 3)); [M.cut(ell(2.1 * unit(V(a, -1, b)) * 1.05, (q,) * 3), "#b5b1a5", .05) for a, b, q in ((-.4, .4, .42), (.35, .1, .30), (-.1, -.45, .34), (.55, .6, .24), (-.75, -.2, .22))]; mo = M.mesh(mat(None, .9, emit=.25), .06); y_ = mat("#ffc61a", .35, coat=.5)
    def rig(x):
        mo.location = (x - 3.6, 3, 7.4); e = empty((x + 2.3, 3, 7.0)); box((1.5, .9, .28), mat("#22242a", .5), (0, 0, .30), parent=e, bev=.05); box((.75, .92, .85), y_, (.70, 0, .72), parent=e, bev=.12); box((.42, .94, .36), mat("#1d2630", .1, coat=1), (.86, 0, .92), parent=e, bev=.06); box((.9, .9, .25), y_, (-.35, 0, .45), parent=e, bev=.04); box((1.25, .10, .12), y_, (-.72, 0, 1.02), (0, .62, 0), e, bev=.02); [box((.16, .16, .10), glowing("#ff8a1a", 8), (.6, q * .22, 1.18), parent=e, bev=.03) for q in (-1, 1)]; [cyl(.24, .16, mat("#16161a", .7), (q, -.40, .20), (PI / 2, 0, 0), e, n=24) for q in (-.5, .72)]
        a, b = V(x + 2.3 - 1.25, 3, 7.0 + 1.36), V(x - 3.6 + 2.0, 2.4, 7.55); c = mat("#4a4f57", .3, metal=.8); [setattr(ring_(lerp(a, b, k) - V(0, 0, .5 * math.sin(PI * k)), i % 2, c), "parent", None) for i, k in enumerate(np.linspace(0, 1, 13))]; return e
    def ring_(p, odd, c): return lathe([(.085 + .022 * math.cos(t), .022 * math.sin(t)) for t in np.linspace(0, 2 * PI, 9)], c, p, (PI / 2 if odd else 0, PI / 2, 0), n=16)
    n0 = set(bpy.data.objects); rig(-.7); shoot((0, 3, 7.4), 10.0, 0, -4, 35, v=.36); yield 0
    for o in set(bpy.data.objects) - n0 - {bpy.context.scene.camera}: o.hide_render = True
    rig(.7); yield .5


# ---------------------------------------------------------------- back at the tank
def through():   # the dining room seen from inside the tank
    ambient("#3a5a4c", .42); rest_(1); [setattr(o, "hide_render", True) for o in ()]; N = Nodes("green"); g = N.done(N.n("MixShader", {0: .20, 1: N.n("BsdfTransparent").outputs[0], 2: N.n("Emission", {"Color": (*col("#2f8a70"), 1), "Strength": .55}).outputs[0]})); mesh("glass", [(-3, -.4, -.4), (3, -.4, -.4), (3, -.4, 2), (-3, -.4, 2)], [(0, 1, 2, 3)], g, smooth=False)
def ledge(): box((4, .42, .05), mat("#6b3f24", .35, coat=.4, feel="wood"), (0, .12, -.025)); box((4, .36, .85), mat("#4a2a18", .4, coat=.3), (0, .14, -.48))
@pic(64)
def p64():
    through(); ledge(); pebbles(900, (-.8, .8), (-.95, -.45), z=-.12, cs=("#6f6a60", "#4d4f50", "#8b8171")); weed((-.60, -.60, -.12), 6, .34, ("#1b4a33", "#5f8f45")); weed((.60, -.62, -.12), 6, .30, ("#1b4a33", "#5f8f45"), 3); Bubbles(16, 3, (.05, .40), (-.9, -.5)).apply(.4); area((-1.0, -.35, 1.6), (0, .8, .4), 150, .6, "#ffe0b8"); area((1.2, .2, 1.4), (0, .8, .4), 60, .5, "#ffd0a0")
    f = dict(claws=LOW, feel="back", stalks=((-.1, -.2, 1), (.1, -.2, 1))); c = craig_((-.44, .10, 0), 1.25, tie=True, turn=50, face="calm", walk=1, phase=.12, **f); u = cust_((.10, 1.05, FLOOR), 1.0, turn=38, walk=1, phase=.1, smile=.6); snow(u, 1.2); shoot((-.03, .5, .42), 1.22, 0, 3, 45, v=.42); yield 0
    pose(c, (-.22, .10, 0), None, turn=44, face="pride", walk=1, phase=.62, **f); pose(u, (.30, 1.05, FLOOR), None, turn=26, walk=1, phase=.6, smile=.6); yield .5
@pic(65)
def p65():   # he brushes the sleeve clean: the mustard cuff that points in the last picture
    rest_(1); ledge(); area((-1.0, -1.4, 1.3), (0, .3, .4), 46, .6, "#ffe0b8"); area((1.2, -.6, .5), (.1, .3, .4), 7, .5, "#bfe8dc"); area((0, -1.6, -.1), (0, -.1, -.3), 14, .6, "#ffcf9a"); lib("customer", lambda: None) if "customer" in CAST else cust_((0, 0, 0)); new_ = colours(ALL["customer"]); [box((.36, .02, .50), mat("#5b3420", .4, coat=.4, feel="wood"), (x, -.05, -.36), bev=.012) for x in (-.62, -.21, .20, .61)]; [box((.30, .02, .42), mat("#74452a", .4, coat=.4, feel="wood"), (x, -.058, -.36), bev=.010) for x in (-.62, -.21, .20, .61)]; tubes([(np.array([(-1, -.11, -.10), (1, -.11, -.10)]), .012, "#d9a441")], mat(None, .25, metal=1), 10)
    HA = dict(L=((-.27, -.46, 1.005), (.1, .1, -1), (-.55, -.80, -.12), (.1, .1, -1)), R=((.20, -.36, .96), (1, .1, -.6), (-.5, -.7, -.1), (0, 0, -1))); u = cust_((.30, .54, FLOOR), 1.0, turn=0, gaze=(-22, -28), head=(12, -8, 4), smile=.6, hands=HA); snow(u, 1.2); bpy.context.view_layer.update(); w = V(u.at) + u.g("handL", 0)[:3]; print("WRIST", w, flush=True)
    k = dict(turn=48, claws=dict(L=((-.165, -.02, .125), (-.35, -.05, .7)), R=((.16, .05, .13), (.35, .4, .7)))); T = lambda x: dict(L=((x - .020, -.135, .130), (.2, .1, -1), (.35, -.9, 0)), R=((x + .045, -.135, .135), (0, .1, -1), (.2, -.95, 0))); c = craig_((-.135, .06, 0), 1.0, tie=True, badge=False, face="proud", gaze=(6, -34), hands=T(.0), stalks=((.0, -.60, .8), (.28, -.60, .8)), head=(8, 0, 0), **k); shoot((.06, .2, .31), .80, 0, 9, v=.40); clean(ALL["customer"], w + (.03, .05, .02), (.07, .07, .08), new_); yield 0
    clean(ALL["customer"], w + (.05, .13, .09), (.17, .26, .19), new_); r = np.random.RandomState(2); many([w + V(.03 + r.normal(0, .07), -.05 + r.normal(0, .03), -.02 + r.normal(0, .035)) for _ in range(70)], mat("#d8d2c4", .9), .0045); pose(c, c.at, None, face="hope", mouth=.6, lids=(82, -84), gaze=(16, 26), hands=T(.03), stalks=((.0, -.10, 1), (.28, -.10, 1)), head=(-12, 0, 6), **k); yield .5
STONE = dict(R=((.034, -.120, .180), (-.9, .1, .3), (-.2, -.6, .6)), L=((-.034, -.120, .180), (.9, .1, .3), (.2, -.6, .6)))
@pic(66)
def p66():
    tank_(wide=1.05); st = Clay("#cfc7b4"); st.add(ell((0, -.250, .165), (.100, .024, .070), (.4, 0, 0))); st.mesh(mat(None, .5), .003); text("ONE DAY\nSOMEBODY\nPICKS YOU", .033, mat("#14131f", .6), (0, -.2760, .166), (PI / 2 - .4, 0, 0), font="PermanentMarker.ttf", line=.8); d = dennis_((0, -.10, 0), 1.0, face="hope", mouth=0, claws=LOW, hands=STONE); k = dict(claws=dict(L=((-.120, -.05, .19), (-.1, -.1, 1)), R=((.120, -.05, .19), (.1, -.1, 1)))); O = [other_(i, (x, -.04, 0), .85, face="calm", gaze=(0, 0), **k) for i, x in enumerate((-.31, .30, .58))]; shoot((0, -.1, .40), .92, 0, 3, v=.40); yield 0
    [pose(o, (x, .34, 0), None, face="fear", gaze=(-10 * np.sign(x), 0), lean=(-6, 0, 0), **k) for o, x in zip(O, (-.33, .32, .60))]; yield .4
@pic(67)
def p67():
    tank_(); d = dennis_((0, -.02, 0), 1.0, face="calm", claws=LOW, gaze=(0, -14), stalks=((-.12, -.35, 1), (.12, -.35, 1))); b = empty((.015, -.42, .235), (0, .04, 0), size=1.0); box((.250, .006, .165), mat("#ffffff", .35, coat=.5), parent=b, bev=.006); box((.250, .007, .036), mat(PINK, .35, coat=.5), (0, -.0006, .066), parent=b, bev=.003); text("DENNIS", .062, mat("#14131f", .6), (0, -.0045, -.018), (PI / 2, -.03, 0), b, "PermanentMarker.ttf")
    C = Clay(CREAM); hand(C, (.175, -.455, .150), (-.75, .15, .55), (0, 1, 0), "flat", 1, .062, k=.0008, spread=1.5); C.add(cap((.175, -.455, .150), (.30, -.50, .05), .0080, .010)); C.mesh(mat(None, .38, coat=.4, sss=.15), .0013); shoot((0, -.15, .36), .46, 0, 2, v=.40); yield 0
    pose(d, d.at, None, face="hope", claws=LOW, gaze=(0, -10), stalks=((-.12, -.45, 1), (.12, -.45, 1)), mouth=.35); yield .5
@pic(68)
def p68():
    ambient("#2c5560", .22); aquarium(n=2600); haze(); water(.90, 2.4, 1.0, .15); k = dict(turn=2, claws=FACEUP); d = dennis_((-.020, 0, 0), 1.0, face="hope", mouth=0, gaze=(12, 12), **k); e, big = pointing((-.66, .16, -.76), 1.0); e.location = (.050, -.268, .575); tank_light(); area((.10, -1.0, .95), (.10, -.27, .50), 7, .25, "#fff0dc"); cam_ = lambda: camera((0, -1.44, .30), (0, 0, .421), 71, 0, (0, -.06, .42), 2.8); cam_(); yield 0
    e.location = (.022, -.268, .522); pose(d, (-.020, 0, 0), None, face="hope", gaze=(18, 18), **k); yield .22
    pose(d, (-.020, 0, 0), None, face="joy", reach=1.35, stalks=((-.10, .02, 1), (.10, .02, 1)), feel="up", blush=1.0, turn=2, claws=UPC, gaze=(0, 0)); yield .48


# ---------------------------------------------------------------- making the stills
OUT = "."
def shot(n, D, size, samples):
    global OUT; OUT = str(D); t = time.time(); hide(); keep = {o for L in ALL.values() for o in L}; [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o not in keep]; T = []
    for a in ("actions", "meshes", "lights", "cameras", "curves"): [getattr(bpy.data, a).remove(x) for x in list(getattr(bpy.data, a)) if not x.users]
    for i, f in enumerate(P[n]()):
        T.append(f); setup(size, samples); s = bpy.context.scene; s.render.use_persistent_data = False; s.render.filepath = str(D / f"p{n:02d}-{i}.png"); bpy.context.view_layer.update(); bpy.ops.render.render(write_still=True)
    print(f"PIC {n} {len(T)} stills {time.time() - t:.0f}s", flush=True); q = D / "times.json"; J = json.loads(q.read_text()) if q.exists() else {}; J[str(n)] = T; q.write_text(json.dumps(J))
def job(j, D):
    for n in ([int(k) for k in str(j["only"]).split(",")] if j.get("only") else sorted(P, key=lambda n: (n != 99, n))):   # 99 first: it is on the television in 42
        if (D / "stop").exists(): return
        try: shot(n, D, j.get("size", .5), j.get("samples", 16))
        except Exception: print(f"BROKEN {n}\n{traceback.format_exc()[-900:]}", flush=True)
if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--out", required=True); p.add_argument("--only", default=""); p.add_argument("--size", type=float, default=.5); p.add_argument("--samples", type=int, default=16); p.add_argument("--serve", action="store_true"); a = p.parse_args(); D = Path(a.out); D.mkdir(parents=True, exist_ok=True); reset()
    if not a.serve: job(vars(a), D)
    while a.serve:
        f = D / "job.json"
        if f.exists():
            time.sleep(.2); j = json.loads(f.read_text()); f.unlink(); src = Path(__file__).read_text().split("# ---------------------------------------------------------------- making the stills")[0]
            try: exec(compile(src, __file__, "exec"), globals()); job(j, D)
            except Exception: print("BROKEN file\n" + traceback.format_exc()[-900:], flush=True)
            print("READY", flush=True)
        time.sleep(.5)
