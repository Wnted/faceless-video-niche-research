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
    tank_(); [other_(i, (x, .30, 0), face="calm", gaze=(0, 0), turn=t) for i, x, t in ((0, -.30, 6), (1, .02, 0), (2, .32, -6))]; c = craig_((0, -.08, 0), face="hope", hands=HEART, claws=LOW, stalks=((-.05, -.55, .85), (.05, -.55, .85)), head=(4, 0, 8), mouth=.1, lids=(24, -50)); shoot((0, -.10, .40), .50, 0, 3, fstop=1.6); yield 0
    pose(c, (0, -.10, 0), None, face="hope", hands=HEART, claws=LOW, stalks=((-.10, -.70, .7), (.10, -.70, .7)), head=(8, 0, 12), lids=(6, -34), curve=.8, mouth=0); yield .5
def hug(dstalk=0, **k):
    c = craig_((-.115, -.02, 0), turn=62, face="joy", mouth=0, curve=.9, lids=(4, -30), claws=dict(L=((-.02, -.150, .20), (.55, -.8, .25)), R=((.130, -.120, .19), (-.1, -.95, .2))), hands=dict(L=((-.03, -.115, .16), (0, 0, 1), (0, -1, .1)), R=((.03, -.115, .16), (0, 0, 1), (0, -1, .1))), lean=(9, 0, 0), stalks=((-.1, -.05, 1), (.1, -.05, 1)), feel="back", **k)
    d = dennis_((.150, -.02, 0), turn=-62, face="fear" if dstalk else "calm", claws=LOW, stalks=((-.12 - dstalk, .2 * dstalk, 1), (.12 + dstalk, .2 * dstalk, 1)), lean=(-4 * dstalk, 0, 0), feel="back"); return c, d
@pic(7)
def p7():
    tank_(); hug(0); shoot((.02, 0, .40), .74, 0, 3); yield 0
    hug(1.1); yield .4
@pic(8)
def p8():
    tank_(); d = dennis_((.15, -.24, -.03), turn=165, face="calm", claws=LOW, feel="back"); c = craig_((-.03, 0, .03), face="joy", mouth=0, curve=1.0, lids=(0, -26), turn=6, head=(0, 0, 9), claws=LOW, blush=.5, stalks=((-.14, -.2, 1), (.14, -.2, 1))); shoot((-.05, 0, .45), .40, -6, 5, v=.42, fstop=2.8); yield 0
@pic(9)
def p9():
    tank_(); c = craig_((-.20, -.22, -.04), turn=195, claws=LOW, feel="droop"); k = dict(turn=-4, claws=LOW, lids=(44, -50), curve=-.25); d = dennis_((.05, 0, .05), face="calm", gaze=(-26, 0), **k); shoot((.04, 0, .43), .44, 0, 5, v=.40, fstop=2.8); yield 0
    pose(d, (.05, 0, .05), None, face="calm", gaze=(4, 2), **{**k, "lids": (26, -36)}); yield .52
@pic(44)
def p44():
    tank_(dark=True); box((.36, .05, .24), mat("#17181c", .4), (.44, -.75, .28), (0, 0, -.6)); area((.40, -.62, .32), (0, 0, .33), 14, .28, "#8fd0ff"); area((-.5, -.5, .8), (0, 0, .3), 2.5, .4, "#ff66b8")
    st = Clay("#cfc7b4"); st.add(ell((.03, -.185, .195), (.080, .022, .060), (-.5, 0, 0))); st.mesh(mat(None, .5), .003); text("SOMEBODY\nPICKS YOU", .021, mat("#14131f", .6), (.030, -.2120, .197), (PI / 2 - .5, 0, 0), font="PermanentMarker.ttf", line=.8)
    cyl(.007, .09, mat("#E0218A", .4), (-.028, -.235, .175), (.6, .5, 0)); d = dennis_((0, 0, 0), face="hope", mouth=0, turn=26, gaze=(24, 8), claws=LOW, hands=dict(R=((.075, -.120, .165), (-1, -.1, 0), (-.2, -.3, .9)), L=((-.030, -.145, .185), (.9, -.2, 0), (.35, -.5, .6))), stalks=((-.02, -.2, 1), (.30, -.2, 1))); shoot((0, 0, .36), .50, 8, 6, v=.36); yield 0


# ---------------------------------------------------------------- dining
def menu(at, e=(0, 0, 0), k=1.0, small=False):
    r = empty(at, e, size=k); box((.44, .012, .60), mat("#5b1626", .5, coat=.2), (0, .008, 0), parent=r, bev=.006); box((.40, .008, .56), mat("#f3ead6", .7, feel="paper"), parent=r, bev=.003); ink = mat("#1c1524", .7); red = mat("#a81e2e", .6)
    text("LOBSTER", .076, ink, (0, -.007, .155), parent=r); text("42 DOLLARS", .056, red, (0, -.007, .080), parent=r); box((.30, .004, .004), ink, (0, -.006, .225), parent=r, bev=0); box((.30, .004, .004), ink, (0, -.006, .030), parent=r, bev=0)
    for i in range(3): box((.22 - .03 * i, .004, .010), mat("#b9ab8c", .8), (0, -.006, -.05 - .05 * i), parent=r, bev=0)
    return r
def tongs(p, up_=(.35, .1, 1), open_=.09, L=.42):
    st = STEEL(); u = unit(up_); f = frame(y=(0, 1, 0), z=u) if abs(u[1]) < .9 else np.eye(3); T = V(p) + u * L
    for q in (-1, 1): s = f[:, 0] * q; tubes([(bez([T, V(p) + s * open_ + u * L * .45, V(p) + s * open_ * .95 + u * .03, V(p) + s * open_ * .6], 16), .0095, "#c9ced6")], mat(None, .2, metal=1), 8)
    return T
@pic(10)
def p10():
    rest_(); area((-.3, -1.6, .8), (0, 0, .3), 30, .6, "#fff1dc"); menu((.055, .10, .32), k=1.30); k = dict(face="calm", claws=LOW, stalks=((.10, -.4, .9), (.50, -.4, .9)), feel="droop", roll=(10, 10)); c = craig_((-.30, -.16, .06), .72, turn=34, gaze=(20, 16), **k); t = tongs((-.30, -.16, .22), (-.25, 0, 1), .105); shoot((.02, 0, .46), .62, 0, 2, v=.36); yield 0
    c = craig_((-.21, -.16, .04), .72, turn=40, gaze=(26, 24), **{**k, "stalks": ((.30, -.7, .8), (.75, -.6, .8)), "face": "hope", "mouth": .5}); [setattr(o, "location", V(o.location) + (.09, 0, -.02)) for o in bpy.data.objects if o.name.startswith("tubes") and o.parent is None and not o.hide_render and o not in ALL["craig"]]; yield .42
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
@pic(41)
def p41():
    rest_(); area((-1.0, -1.6, 1.0), (0, 0, .2), 42, .7, "#fff1dc"); table((0, 0), candle=.045, wax=.8); u = cust_((0, .52, FLOOR), .55, smile=.5, gaze=(20, 0), hands=dict(L=FISTS["L"], R=((.27, -.02, .72), (1, .5, 0), (0, -.1, -1), (-.8, -.4, 0)))); bib(u); snow(u, .6); shoot((0, .3, .50), .80, 0, 3, v=.32); yield 0
    pose(u, (0, .52, FLOOR), None, smile=.7, gaze=(18, 0), lids=(16, -24), head=(-2, 6, 5), hands=dict(L=FISTS["L"], R=((.235, -.30, 1.16), (1, .3, -.7), (.05, -.1, 1), (-.1, -1, 0)))); yield .38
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
    st = kit_(0, 0, .5, counter=False); box((5, .8, .9), mat("#4a4f57", .35, metal=.7), (0, 2.1, -.45)); stove(st, .55, 2.02); bigpot((.55, 2.02, .11), st, .24, .28); area((0, .3, 2.6), (0, 1.0, FLOOR), 230, .8, "#ffc48a"); area((-1.8, -1.5, 1.6), (0, 1.0, .2), 60, .8, "#9fc0ff"); [box((.9, .7, .88), mat("#5c6066", .35, metal=.7), (q * 1.45, .4, -.46)) for q in (-1, 1)]
    y = yv_((0, 1.05, FLOOR), turn=180, head=(14, 0, 0), hands=dict(R=((.30, -.05, .90), (1, .5, 0), (0, -.1, -1), (-.8, -.4, 0)), L=((-.28, -.05, .86), (-1, .5, 0), (0, -.1, -1), (.8, -.4, 0)))); w = V(y.at) - V(.30, -.05, -.90); cyl(.21, .018, mat("#d9dde2", .4, metal=.3), w + V(-.05, -.16, -.24), (PI / 2 - .2, 0, 0)); shoot((0, 1.0, .30), 2.3, 0, 6, 45, v=.38); yield 0
@pic(20)
def p20():
    kit_(.6, 1.4, counter=False); area((-.7, -.4, 1.1), (0, .7, .72), 22, .3, "#fff1dc"); k = dict(lids=(24, -16), gaze=(0, -24), brow=(.010, -14, .010, -14), smile=-.55); y = yv_((0, .85, FLOOR), head=(9, 0, -3), **k); s = y.r["s"]; t = mat("#d8f2ff", .03, coat=1, emit=.35); ex = s["eye"][0] * s["w"] / 2; yy = float(y.r["base"].front(ex, -.030)); ball((.0055, .005, .008), t, (ex + .006, yy - .003, -.030), parent=y.he, n=16); [ball((.004, .003, .005), t, (ex + .003, float(y.r["base"].front(ex, -.012)) - .002, -.014), parent=y.he, n=12)]
    lid = cyl(.24, .02, STEEL(), (.0, .42, .26), (-.35, 0, 0)); ball(.03, mat("#1b1d22", .4), (0, .40, .30), n=16); shoot((0, .72, .70), .42, 0, 2, v=.40); yield 0
    pose(y, y.at, None, head=(9, 0, -3), mouth=.45, **k); yield .52
    pose(y, y.at, None, head=(13, 0, -3), **{**k, "smile": -.8, "lids": (12, -14)}); yield .93
@pic(21)
def p21():
    st = kit_(1.0, 1.0); fl, kn = stove(st, 0, .15); pot_ = bigpot((0, .15, .11), st, .25, .28); a = arm((.055, -.40, -.045), (-.85, -.08, -.02), (0, .95, -.1), "hold", 1, long=.5); shoot((-.05, -.25, .13), .68, 14, 14, v=.36); yield 0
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
def p24():
    kit_(1.0, 1.0, counter=False); box((1.2, .05, 1.4), tiles("#24414a", "#2c4c56", .10, "#101c20", .25, False), (0, .30, .3)); r = menu((0, .12, .34), (0, 0, .25), 1.0); arm((.335, .02, .30), (-.95, .10, .15), (0, 1, .1), "flat", 1, long=.5); shoot((0, .1, .40), .62, 0, 2, v=.42); yield 0
    for o in [r, *r.children_recursive]: o.hide_render = True
    r = menu((0, .12, .34), (0, 0, 1.95), 1.0); yield .36
    off(r)
    menu((0, .12, .34), (0, 0, PI), 1.0); yield .62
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
    kit_(0, 0, .42, shelf=True); stove(STEEL(), .62, .2, on=False); bigpot((.62, .2, .11), STEEL(), .22, .26, None); lathe([(.03, .20), (.06, .16), (.17, 0), (.163, 0), (.05, .15)], mat("#c8702a", .3, metal=.6), (0, .55, 1.32)); ball(.05, glowing("#ffc27a", 8), (0, .55, 1.36), n=20); spot((0, .55, 1.34), (0, .25, -.3), 90, 260, "#ffc27a", .8, .06); area((-.9, -1.6, 1.1), (0, .3, .3), 26, .6, "#ffd9a0"); area((-1.4, -1.5, .6), (0, .2, .2), 12, .8, "#8fb0ff")
    craig_((-.34, .06, 0), 1.0, turn=10, face="calm", curve=-.5, stalks=SAD, feel="droop", gaze=(0, -16), claws=LOW, head=(10, 0, 0)); b = empty((-.68, .05, 0), (0, 0, .2)); [box(z, mat("#b98a52", .8), p, parent=b, bev=.003) for z, p in (((.26, .012, .18), (0, -.10, .09)), ((.26, .012, .18), (0, .10, .09)), ((.012, .20, .18), (-.13, 0, .09)), ((.012, .20, .18), (.13, 0, .09)))]; cyl(.03, .10, mat(PINK, .4), (-.72, .05, .14)); W = weed((-.64, .06, .10), 5, .20)
    area((.5, -1.2, .9), (.12, .6, .45), 22, .4, "#ffd9a0"); yv_((.14, .66, FLOOR - .30), turn=-6, head=(12, 0, 0), gaze=(0, -14), lids=(10, -26), smile=-.4, brow=(.006, -8, .006, -8)); shoot((-.10, .2, .40), 1.35, 0, 7, 50, v=.40); yield 0
@pic(56)
def p56():
    st = kit_(0, 0, .42); fl, k = stove(st, 0, .15, on=False); bigpot((0, .15, .11), st, .26, .30, None); spot((0, .0, 2.0), (0, .15, .2), 26, 480, "#ffd9a0", .6, .06); area((-.7, -1.3, .9), (0, .1, .3), 20, .5, "#ffd9a0"); area((-1.2, -1.2, .5), (0, 0, .2), 8, .6, "#8fb0ff"); shoot((0, .1, .27), .82, 0, 9, v=.40); yield 0
@pic(59)
def p59():
    kit_(.25, .5, .25); area((-.4, -1.2, 1.2), (.05, .5, .7), 26, .4, "#ffd9a0"); k = dict(turn=-52, lids=(16, -28), smile=-.15); y = yv_((.10, .55, FLOOR), gaze=(0, 0), **k); shoot((.02, .45, .70), .54, 0, 1, v=.38); yield 0
    pose(y, y.at, None, gaze=(-8, -34), **{**k, "lids": (4, -40)}); yield .42
@pic(60)
def p60():
    st = kit_(.6, .8, .5); stove(st, .16, .75, on=False); bigpot((.16, .75, .11), st, .24, .30, None); spot((.16, .4, 1.9), (.16, .75, .2), 34, 420, "#ffd9a0", .6, .06); area((.6, -.6, 1.0), (.16, .7, .3), 40, .5, "#ffe0b8"); k = dict(turn=180, claws=LOW, feel="droop"); c = craig_((-.02, -.30, .02), 1.0, stalks=((-.14, -.1, 1), (.14, -.1, 1)), gaze=(0, 0), **k); shoot((.05, .0, .42), .70, 0, 12, v=.42, fstop=4, focus=(.16, .6, .3)); yield 0
    pose(c, c.at, None, stalks=((-.50, -.45, .75), (-.18, -.45, .75)), head=(0, -14, 0), **k); yield .45
def lastface(hired):
    kit_(.0, .3, .22); area((-.55, -1.1, .80), (0, 0, .42), 17, .35, "#ffe0b8"); area((.6, .4, .8), (0, 0, .4), 9, .3, "#ffb870"); area((.5, -.9, .3), (0, 0, .4), 2.5, .4, "#9fc0ff")
    k = dict(claws=LOW, face="joy", curve=.55, reach=1.12, stalks=((-.13, -.02, 1), (.13, -.02, 1)), feel="up", blush=1.0, gaze=(0, 4)) if hired else dict(claws=LOW, face="fear", mouth=0, curve=-.55, wide=.8, pupil=(.9, .9), lids=(30, -46), roll=(24, 24), stalks=((-.50, -.45, .52), (.50, -.45, .52)), reach=.86, feel="droop", gaze=(0, 0), head=(7, 0, 0))
    c = craig_((0, 0, 0), 1.0, **k)
    if not hired:   # a small pot shines in each eye
        for q in "LR": e = c.eye[q][0]; p = empty(parent=c.he); p.matrix_basis = e.matrix_basis.copy(); p.scale = (1, 1, 1); g = glowing("#ffd9a0", 1.8); box((.0110, .001, .0068), g, (0, -.0302, -.0012), parent=p, bev=.001); box((.0140, .001, .0013), g, (0, -.0302, .0030), parent=p, bev=0); [box((.0024, .001, .0016), g, (s * .0070, -.0302, .0008), parent=p, bev=0) for s in (-1, 1)]
    shoot((0, 0, .44), .38, 0, 2, 62, v=.40)
@pic(61)
def p61():
    kit_(.0, .3, .22); hide(); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if not any(o in L for L in ALL.values())]; lastface(False); craig_((0, 0, 0), 1.0, claws=LOW, face="calm", gaze=(8, 0), stalks=((-.15, -.10, 1), (.15, -.10, 1))); [setattr(o, "hide_render", True) for o in CAST["craig"].he.children_recursive if o.name.startswith("box")]; yield 0
    [setattr(o, "hide_render", False) for o in CAST["craig"].he.children_recursive if o.name.startswith("box")]; pose(CAST["craig"], (0, 0, 0), None, claws=LOW, face="fear", mouth=0, curve=-.55, wide=.8, pupil=(.9, .9), lids=(30, -46), roll=(24, 24), stalks=((-.50, -.45, .52), (.50, -.45, .52)), reach=.86, feel="droop", gaze=(0, 0), head=(7, 0, 0)); yield .26
@pic(62)
def p62(): lastface(True); yield 0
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
def p37():
    street_(); e = bank((0, 0, .08), "#8a8f98", .45); shoot((0, -.1, 3.3), 4.6, 0, -4, 45, v=.40); yield 0
    for o in [e, *e.children_recursive]: o.hide_render = True
    bank((0, 0, .08), "#8a8f98", 1.0); yield .5
@pic(38)
def p38():
    street_(); row(); shoot((0, 0, 4.2), 15.5, 0, 4, 35, v=.52); yield 0
    t = new(tower, (0, 1.5, 3.6), h=7); yield .40
    off(*t)
    tower((0, 1.5, 3.6), h=26); yield .60
def moon_():
    ambient("#05060c", .25); sun((62, 0, 48), 4.2, "#fff6e8"); n = 160; x, y = np.meshgrid(np.linspace(-60, 60, n), np.linspace(-14, 90, n), indexing="ij"); z = .22 * wob(np.stack([x.ravel(), y.ravel(), 0 * x.ravel()], 1), 9, 2) * np.clip((y.ravel() + 2) / 12, 0, 1); r = np.random.RandomState(3)
    for _ in range(46): cx, cy, q = r.uniform(-45, 45), r.uniform(6, 80), r.uniform(.8, 4.5); d = np.hypot(x.ravel() - cx, y.ravel() - cy) / q; z += np.where(d < 1, -.30 * q * (1 - d ** 2) + .10 * q, .10 * q * np.exp(-(d - 1) * 4)) * np.clip((np.abs(cx) + cy) / 20, 0, 1)
    i = np.arange(n * n).reshape(n, n); mesh("moon", np.stack([x.ravel(), y.ravel(), z], 1), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4), mat("#a6a7aa", .95))
    m = [((r.uniform(-60, 60), 95, r.uniform(2, 70)), .06 + .10 * r.rand()) for _ in range(150)]; many([p for p, _ in m], glowing("#ffffff", 3), .13)
def earth(at, R):
    N = Nodes("earth"); t = N.n("TexCoord").outputs["Object"]; f = N.n("TexNoise", {"Vector": t, "Scale": 1.7, "Detail": 6.0}).outputs[0]; g = N.n("TexNoise", {"Vector": t, "Scale": 3.2, "Detail": 8.0, "Distortion": .8}).outputs[0]; st = lambda v, a, b: N.n("MapRange", {0: v, 1: a, 2: b}, clamp=True).outputs[0]; mx = lambda k, a, b: N.n("Mix", {0: k, 6: a, 7: b}, data_type="RGBA").outputs[2]; c = mx(st(f, .52, .55), (*col("#1c5fb0"), 1), (*col("#4f8f4a"), 1)); c = mx(st(g, .55, .68), c, (1, 1, 1, 1)); ball(R, N.done(N.n("BsdfPrincipled", {"Base Color": c, "Roughness": .5, "Emission Color": c, "Emission Strength": .10})), at, (.3, .2, .4), n=64)
def cone(at, s=1.0): e = empty(at, size=s); m = mat("#ffc61a", .4, coat=.3); lathe([(.17, .03), (.05, .50), (.03, .52), (1e-3, .52)], m, parent=e, n=28); box((.42, .42, .035), m, (0, 0, .018), parent=e, bev=.01); lathe([(.132, .17), (.098, .31), (.096, .31), (.130, .17)], mat("#ffffff", .5), parent=e, n=28); return e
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
@pic(42)
def p42():
    ambient("#2a1450", 1.0); n = 0; at_ = []; r = np.random.RandomState(1)
    for i in range(46): R = 16 + i * 1.05; z = .2 + i * .52; m = int(R * 5.2); a = np.linspace(0, 2 * PI, m) + r.rand(); at_.append(np.stack([R * np.cos(a) * 1.0, R * np.sin(a) * 1.15, z + 0 * a + r.uniform(-.1, .1, m)], 1))
    at_ = np.concatenate(at_); fl = np.stack([r.uniform(-14, 14, 1500), r.uniform(-15, 8, 1500), np.full(1500, .8)], 1); fl = fl[np.hypot(fl[:, 0], fl[:, 1]) < 14]; many(np.vstack([at_, fl]), mat(None, .8, emit=.30), .42, ("#d8a98a", "#a5714e", "#6f4a34", "#3a2a22", "#e8c7a8")); print("heads in the stadium:", len(at_) + len(fl), flush=True); lathe([(15, 0), (64, 24.5)], mat("#1a1430", .9), (0, 0, -.7), n=64); cyl(16, .05, mat("#1a1430", .9))
    cyl(3.2, 1.2, mat("#2a2440", .5), (0, 10.5, 0)); craig_((0, 9.2, 1.25), 5.0, face="joy", claws=WIDE); spot((0, -8, 34), (0, 9.5, 2), 9, 52000, "#ffffff", .3, .1); tubes([(np.array([(q * 17, 14, 33), (0, 9.3, 2.2)]), (.25, 2.2), "#ffffff") for q in (-1, 1)], mist("#fff6e0", .10), 24)
    scr = Path(OUT) / "screen.png"; box((17, .6, 14.8), mat("#0c0c12", .5), (0, 22, 17.8)); N = Nodes("screen"); im = N.n("TexImage"); im.image = bpy.data.images.load(str(scr), check_existing=True); m = N.done(N.n("Emission", {"Color": im.outputs[0], "Strength": 1.25})); o = plane(16.2, 14.0, m, (0, 21.6, 17.8), (PI / 2, 0, 0)); uv = o.data.uv_layers.new(); [setattr(uv.data[i], "uv", q) for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
    for x in (-20, -10, 10, 20): spot((x, 20, 30), (x * .8, -12, 6), 50, 26000, "#E0218A", .8, .3); spot((x, -30, 34), (-x, 10, 8), 50, 9000, "#7a4aff", .8, .3)
    camera((0, -46, 23), (0, 8, 10.0), 37); yield 0
@pic(43)
def p43():
    ambient("#2a1c40", .45); area((0, -2.2, 1.8), (0, 0, .7), 70, 1.0, "#fff1dc"); area((-2, 1.5, 1.6), (0, 0, .6), 90, .8, "#E0218A"); area((2, 1.5, 1.6), (0, 0, .6), 60, .8, "#7a4aff"); r = np.random.RandomState(2); many([(x + r.uniform(-.1, .1), 1.6 + .7 * j, .62 + .16 * j) for j in range(6) for x in np.arange(-3, 3.1, .42)], mat(None, .8), .17, ("#a5714e", "#6f4a34", "#3a2a22", "#c49070"))
    S = [("#c98f62", "#2a1a12", "#3a6ea8", .0, .96), ("#8a5a3e", "#17100c", "#d8d4c8", .0, 1.02), ("#e0b090", "#7a6248", "#4a7a5a", .15, .98), ("#b98058", "#4a3a30", "#8a3a4a", .0, 1.0)]; t = mat("#d8f2ff", .03, coat=1, emit=.35)
    for i, (sk, hr, sh, bald, z) in enumerate(S):
        x = -.60 + .40 * i; q = 1 if i < 2 else -1; sp = dict(w=.28 + .01 * i, h=.32 + .01 * (i % 2), skin=sk, top=sh, hc=1.48, stubble=hr if i in (0, 3) else None); L_ = (-.30, -.16, 1.10); R_ = (.30, -.16, 1.10)
        def extra(r, hr=hr, bald=bald):
            cap_hair(hr, d=.022 + .008 * (i % 2), bald=bald or None)(r); b, Z = r["torso"], r["Z"]; L = Clay(PINK); zz = np.linspace(1.24, 1.02, 7)
            for k in (-1, 1): X = k * np.linspace(.070, .008, 7); Y = np.array([float(b.front(a, Z((0, 0, c))[2])) for a, c in zip(X, zz)]) - .008; L.add(path([(a, y, Z((0, 0, c))[2]) for a, y, c in zip(X, Y, zz)], .008))
            L.mesh(mat(None, .5), .004, r["up"], "lanyard"); box((.085, .006, .11), mat("#ffffff", .4), (0, float(Y[-1]) - .008, Z((0, 0, .96))[2]), parent=r["up"], bev=.004); a, c = r["s"]["w"] / 2, r["s"]["h"] / 2
            for k in (-1, 1): X = k * np.array([.44, .47, .50, .50]) * a; ZZ = np.array([-.10, -.30, -.52, -.68]) * c; tubes([(np.stack([X, r["base"].front(X, ZZ) - .002, ZZ], 1), (.005, .007, .008, .006), "#d8f2ff")], t, 8, r["head"])
        human(sp, dict(head=(4 if i % 3 else -4, q * 14, q * 12), lean=(0, q * 4, 0), hands=dict(L=((-.34, -.10, 1.24), (-1, .3, -.6), (-.5, .2, .4), (0, 1, 0), "open") if i else (L_, (-1, .5, 0), (.3, -.3, 1), (.5, .5, 0), "relax"), R=((.34, -.10, 1.24), (1, .3, -.6), (.5, .2, .4), (0, 1, 0), "open") if i < 3 else (R_, (1, .5, 0), (-.3, -.3, 1), (-.5, .5, 0), "relax"))), dict(up=-10 if i != 2 else 30, lo=-10 if i != 2 else -20, brow=(.012, -20), open=.030 if i in (1, 3) else .006, smile=-.6, wide=1.1, gaze=(0, 14)), (x, .06 * (i % 2), FLOOR + (z - 1) * 1.2), 0, .007, extra=extra)
    box((4, .10, 1.2), mat(PINK, .4, coat=.4), (0, -.42, -.52)); box((4, .16, .05), mat("#f4f2ee", .3, coat=.5), (0, -.42, .10)); shoot((0, 0, .60), 1.42, 0, 3, 50, v=.47); yield 0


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
def p46():
    office_(); craig_((-.34, .10, 0), 1.0, turn=30, claws=LOW, gaze=(20, 0)); a = potato((.02, 0, .0), -26, 1.2, gaze=(-14, 10), worry=1.2, sprouts=True, mouth="frown", arms="lap"); t = mat("#d8f2ff", .03, coat=1, emit=.35); shoot((.02, 0, .27), .50, -6, 3, v=.42, fstop=2.8, focus=(.0, -.08, .25)); yield 0
    for o in [a, *a.children_recursive]: o.hide_render = True
    b = potato((.02, 0, .0), -30, 1.2, gaze=(-16, 12), worry=1.4, sprouts=True, mouth="open", arms="lap"); [ball((.006, .005, .009), t, (x, -.098, z), parent=b, n=12) for x, z in ((-.048, .172), (.050, .168))]; yield .10
    for o in [b, *b.children_recursive]: o.hide_render = True
    b = potato((.02, 0, .0), -30, 1.2, gaze=(-16, 12), worry=1.5, sprouts=True, mouth="frown", arms="lap"); [ball((.006, .005, .010), t, (x, -.100, z), parent=b, n=12) for x, z in ((-.050, .150), (.052, .145), (-.046, .176))]; yield .74
@pic(47)
def p47():
    office_(); k = dict(turn=22, claws=dict(L=((-.165, -.02, .125), (-.35, -.05, .7)), R=((.17, .05, .16), (.4, .6, .6)))); c = craig_((-.17, 0, 0), 1.0, face="calm", gaze=(18, -4), **k); potato((.21, 0, 0), -12, 1.15, gaze=(0, 0), worry=1.2, sprouts=True, arms="lap"); shoot((.02, 0, .36), .82, 0, 4, v=.38); yield 0
    pose(c, (-.13, 0, 0), None, face="pride", curve=.6, lids=(10, -28), roll=(10, 10), gaze=(18, -4), head=(4, 0, -6), hands=dict(R=((.115, -.095, .20), (-.2, .8, 0), (.8, -.2, .1))), **k); yield .42
@pic(48)
def p48():
    office_(); a = potato((0, 0, .0), 0, 1.2, gaze=(0, 0), worry=.9, sprouts=True, mouth="flat", arms="lap"); shoot((0, 0, .24), .44, 0, 3, v=.44); yield 0
    for o in [a, *a.children_recursive]: o.hide_render = True
    potato((0, 0, .0), 0, 1.2, gaze=(0, 4), worry=-.35, sprouts=True, mouth="teeth", arms="lap"); yield .40
def lobby_():
    ambient("#e8ecf4", .75); box((8, .1, 4), mat("#f4f2ee", .6), (0, 2.2, 1.0)); box((8, 6, .05), mat("#e4e2de", .15, coat=.6), (0, 0, FLOOR)); lathe([(.62, .0), (.74, .0), (.74, .06), (.62, .06), (.62, 0)], mat(PINK, .35, coat=.5, emit=.2), (0, 2.14, 1.0), (PI / 2, 0, 0)); box((2.6, .7, .05), mat("#ffffff", .2, coat=.8), (0, .1, -.025)); box((2.5, .6, .85), mat(PINK, .35, coat=.5), (0, .12, -.47)); area((-1.4, -1.8, 1.8), (0, 0, .3), 70, 1.2, "#fff6ea"); area((1.6, -.8, 1.0), (0, .3, .3), 24, .9, "#dfe8ff"); cyl(.10, .20, mat("#ffffff", .4), (.95, .15, 0)); weed((.95, .15, .18), 7, .4)
CLIP = dict(L=((-.13, -.27, .92), (-1, .3, -.4), (.5, -.5, .3), (.2, .5, .5)), R=((.13, -.26, .98), (1, .3, -.4), (-.6, -.5, .1), (0, .6, -.6)))
def clipboard(at, e, k=1.0, form=False):
    r = empty(at, e, size=k); box((.23, .008, .32), mat("#7a4a2a", .5, coat=.2), parent=r, bev=.004); box((.205, .006, .28), mat("#fdfcf7", .7), (0, -.005, -.008), parent=r, bev=0); box((.09, .02, .03), mat("#c9ced6", .2, metal=1), (0, -.008, .150), parent=r)
    if form: ink = mat("#1c1524", .7); text("WHAT DO YOU\nSERVE?", .0265, ink, (0, -.0092, .070), parent=r); [box(z, ink, p, parent=r, bev=0) for z, p in (((.16, .002, .0025), (0, -.009, .020)), ((.16, .002, .0025), (0, -.009, -.050)), ((.0025, .002, .070), (-.08, -.009, -.015)), ((.0025, .002, .070), (.08, -.009, -.015)))]
    return r
@pic(49)
def p49():
    lobby_(); u = inspector_((.40, .62, FLOOR), turn=-40, hands=CLIP, gaze=(-14, -10), head=(4, 0, 0)); clipboard((.24, .42, .13), (.5, 0, -.7), .9); k = dict(turn=40, claws=LOW, feel="up"); c = craig_((-.26, .06, 0), 1.0, face="calm", **k); shoot((.06, .3, .46), 1.12, 0, 4, v=.36); yield 0
    pose(c, (-.13, .06, 0), None, **{**k, "face": "joy", "lean": (12, 0, 0), "gaze": (18, 4)}); yield .45
@pic(50)
def p50():
    lobby_(); clipboard((0, 0, .32), (-.12, .03, 0), 1.6, True); hd = lambda: arm((.20, -.17, .235), (-.75, .28, .35), (0, 1, 0), "pinch", 1, "#7fb7c9", "#8b9097", long=.5, nail=None, L=.15, bare=.06); a = hd(); p = cyl(.009, .20, mat("#1d3fae", .3, coat=.6), (.095, -.070, .275), (.45, .75, 0)); shoot((0, 0, .42), .44, 0, 2, v=.42); yield 0
@pic(51)
def p51():
    lobby_(); craig_((0, .05, 0), 1.0, face="pride", stalks=((-.06, .05, 1), (.06, .05, 1)), reach=1.25, claws=UPC, lean=(-6, 0, 0), head=(-6, 0, 0), feel="up"); shoot((0, 0, .42), .60, 0, 3, v=.40); yield 0
    pose(CAST["craig"], (0, .05, 0), None, face="joy", stalks=((-.06, .05, 1), (.06, .05, 1)), reach=1.25, claws=UPC, lean=(-6, 0, 0), head=(-6, 0, 0), feel="up"); yield .45
    pose(CAST["craig"], (0, .05, 0), None, face="pride", stalks=((-.06, .05, 1), (.06, .05, 1)), reach=1.25, claws=UPC, lean=(-8, 0, 0), head=(-8, 0, 0), feel="up"); yield .85
@pic(52)
def p52():
    lobby_(); k = dict(turn=-6, hands=CLIP, head=(8, 0, 0), smile=-.1); u = inspector_((0, .62, FLOOR), gaze=(0, -26), **k); clipboard((-.02, .30, .16), (.4, 0, 0), .9); shoot((0, .5, .44), .44, 0, 1, v=.40); yield 0
    pose(u, u.at, None, gaze=(-26, -4), lids=(40, -34), brow=(.004, 0, .004, 0), **k); yield .52
@pic(53)
def p53():
    street_(); row(); tower((0, 1.5, 3.6), 1.0, 22); w = mat("#f4f4f2", .35, coat=.6)
    for x, y, t in ((-3.4, -5, 20), (2.6, -4.6, -14), (5.6, -7, 12)): e = empty((x, y, 0), (0, 0, math.radians(t))); box((4.6, 1.9, 1.7), w, (0, 0, 1.25), parent=e, bev=.15); box((1.0, 1.7, .7), mat("#1d2630", .1, coat=1), (-1.85, 0, 1.55), parent=e, bev=.1); box((4.62, 1.92, .22), mat("#1d4f8a", .4), (0, 0, .95), parent=e, bev=.02); [box((.3, .5, .16), glowing("#3a8bff", 9), (-1.2, q * .4, 2.2), parent=e) for q in (-1, 1)]; [cyl(.36, .2, mat("#16161a", .7), (q, -.9, .36), (PI / 2, 0, 0), e, n=24) for q in (-1.4, 1.4)]
    shoot((1.5, 0, 8.2), 15, 0, 0, 35, v=.42); yield 0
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
def p65():
    rest_(1); ledge(); area((-1.0, -1.4, 1.3), (0, .3, .4), 46, .6, "#ffe0b8"); area((1.2, -.6, .5), (.1, .3, .4), 16, .5, "#7fe0c8"); u = cust_((.32, .66, FLOOR), 1.0, turn=-24, gaze=(-12, -26), head=(10, 0, 0), smile=.5); snow(u, 1.2); k = dict(turn=30, claws=LOW, hands=HEART); c = craig_((-.20, .04, 0), 1.0, tie=True, face="hope", gaze=(14, 22), stalks=((.0, -.2, 1), (.28, -.2, 1)), head=(-8, 0, 0), **k); shoot((.02, .3, .52), 1.0, 0, 4, v=.36); yield 0
    pose(c, c.at, None, face="hope", mouth=.7, lids=(12, -36), gaze=(14, 22), stalks=((.0, -.35, 1), (.28, -.35, 1)), head=(-12, 0, 6), **k); yield .5
STONE = dict(R=((.034, -.120, .180), (-.9, .1, .3), (-.2, -.6, .6)), L=((-.034, -.120, .180), (.9, .1, .3), (.2, -.6, .6)))
@pic(66)
def p66():
    tank_(wide=1.05); st = Clay("#cfc7b4"); st.add(ell((0, -.245, .165), (.060, .020, .046), (.4, 0, 0))); st.mesh(mat(None, .5), .003); d = dennis_((0, -.10, 0), 1.0, face="hope", mouth=0, claws=LOW, hands=STONE); k = dict(claws=dict(L=((-.120, -.05, .19), (-.1, -.1, 1)), R=((.120, -.05, .19), (.1, -.1, 1)))); O = [other_(i, (x, -.04, 0), .85, face="calm", gaze=(0, 0), **k) for i, x in enumerate((-.31, .30, .58))]; shoot((0, -.1, .40), .92, 0, 3, v=.40); yield 0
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
    for n in ([int(k) for k in str(j["only"]).split(",")] if j.get("only") else sorted(P)):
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
