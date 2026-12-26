"""Castle, short version: 14, 15 and 16, the ruling (docs/castle-short.md). Rough stills at the moment that tells each picture:
    python3 src/castle_short_court.py --pic 14 --out DIR [--at 20.8,21.5] [--scale .5625] [--samples 10]
Every function builds its picture once and returns frame(t); t = seconds of the short version.
"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from castle_base import *
import castle_people as P
import castle_props as Q
from castle_short_end import one_brow, reach
X14 = .02                       # the farmer in 14
TOP = 2.2                       # top of the bench
TOY = (-.475, .02)              # where the toy castle stands on it, the same in 13 to 16
PLATE = (-.475, -.135, 2.44)    # middle of the plate JUST FINISHED
FLOOR = ((-.95, -.78, .4), (-.62, -1.02, -.5), (-.22, -.80, 1.2), (.02, -1.06, .1))   # the four bales he swept off in 13: x, y, turn

FACE = (-.40, .055, 3.12)        # his head in 15 and 16
REST = ((-.875, .15, TOP + .10), (0, -.45, -1), (-.10, -1, -.55))   # his other hand, on the bench beside the board of the toy


def toy():   # the two towers and the front between them, with a flat back and no flag: his chest has to fit behind it and his nose over it
    g = Q.toy_castle((*TOY, TOP), 0, w=.54, tag=False, wings=(0, 0), flags=()); g.scale.y = .58; return g


def takes(j, b, k, lift=0.0, **kw):   # the judge over the toy with the last bale in his left hand. b: middle of the bale; k: 0 = he reaches in from the side, past the tower, 1 = he holds it up. His chest is turned so that this shoulder comes forward
    up = lambda p, q: tuple(blend(p, q, k)); tip = V(b) + blend((.095, .0, .040), (.0, -.01, .056), k)
    return j.over_bench(tuple(V(FACE) + [0, .01 * lift, .04 * lift]), **{**dict(lean=55, yaw=-31, work="l", hand=j.pinch("l", tuple(tip), up((-.45, .10, -1), (-1, .15, -.05)), up((-1, -.10, -.60), (-.12, -.25, -1))), elbow=up((1, 0, .15), (1, .1, .9)), rest=REST), **kw})


def picture_15():
    """Close: his face right above the toy castle. Two fingers take the last bale away; where it was hangs JUST FINISHED."""
    Q.court(table=False, chair=False, back=False, pews=False, beam=(-1.6, -1.2)); toy(); plate = Q.finished_plate(PLATE); j = P.Judge(); last = Q.toy_bale(kind=1); TAKE, OFF = 22.06, 22.31
    camera((-.82, -2.9, 2.58), (-.33, .02, 2.59), 56)

    def frame(t):
        k = ease(t, TAKE, OFF); b = V(-.345, -.205, 2.255) + V(.21, -.025, .27) * k + V(0, -.03, 0) * math.sin(PI * k)
        takes(j, b, k, look_at=(-.45, -.9, 2.3)); j.face(look=(0, -.55), lid=.4, brow=(-.2, -.1), mouth="flat")
        on = t >= 22.20; plate.hide_viewport = not on; [setattr(o, "hide_render", not on) for o in plate.children_recursive]; plate.rotation_euler = (.10 * math.exp(-max(0, t - 22.20) * 22) * math.cos((t - 22.20) * 45), 0, 0)   # comes behind his sleeve and taps against the front
        last.location, last.rotation_euler = b, (.12 * k, .10 * k, .10 - .25 * k); print("15 reach", {q: round(j.reach(q), 2) for q in "lr"}, "shoulder", np.round(j.shoulder("l"), 2))
    return frame


def step(x, y0, y1, w=.78, h=.35):   # oak step in front of the bench: two boards with a nosing, a panelled front
    g = empty((x, 0, 0)); a, m = Q.wood_mat("#9a642f", "#d9a868", 1.0, 0), Q.wood_mat("#a8713a", "#e4b67c", 1.0, 2); d = y1 - y0; box((w, d, h - .04), m, (0, (y0 + y1) / 2, (h - .04) / 2), parent=g, bev=.004); Q.panelling(-w / 2, w / 2, h - .05, y0, g, n=2, d=.03)
    for i in range(2): box((w + .07, d / 2 + .02 - .004, .045), a, (0, y0 - .02 + (d / 2 + .02) * (i + .5), h - .0225), parent=g, bev=.010)


def picture_14():
    """Both faces: the farmer on a low step in front of the bench, the judge over him. The judge's own hand sets the helmet on his cap; he holds the bale with the label BUILDING WORK."""
    Q.court(table=False, chair=False, pews=False, beam=(-.6, -1.6)); toy(); step(X14, -.98, -.10); j = P.Judge(); f = Q.grips(P.Farmer(), l="hold", r="hold"); bale_ = Q.toy_bale(kind=2, size=1.4); lab = Q.building_label(); hat = Q.helmet(size=1.06); ON = 21.15
    [Q.toy_bale((x, y, .05 + (.16 if y > -.5 else 0)), (0, 0, a), i) for i, (x, y, a) in enumerate(FLOOR[:3])]
    camera((1.45, -4.1, 1.85), (.05, -.5, 1.89), 44.5)

    def frame(t):
        k = ease(t, 20.86, ON, "in"); bump = math.exp(-max(0, t - ON) * 12) * (t >= ON); c = V(X14, -.90, 1.70)
        f.pose(at=(X14, -.46), z=.35, yaw=12, lean=0, head=(4, 2 + 3 * bump, 0), hand_l=(tuple(c + [.165, .05, -.01]), (-1, 0, 0), (0, -1, .1)), hand_r=(tuple(c + [-.165, .05, -.01]), (1, 0, 0), (0, -1, .1)), elbow_l=(1, .2, -.8), elbow_r=(-1, .2, -.8)); f.face(look=(0, lerp(0, .8, ease(t, ON, ON + .08))), lid=.25, brow=(.3 + .7 * (t >= ON), .35), mouth="flat")
        bale_.location, bale_.rotation_euler = c, (0, 0, .2); lab.location, lab.rotation_euler = c + [.03, -.15, -.12], (-.08, .03, .2)
        H = f.head.matrix_world; q = V(H @ Vector((0, .01, .585))) + V(.17, -.02, .13) * (1 - k); hat.location, hat.rotation_euler = q, H.to_euler()
        g = q + V(.25, .05, .222)
        j.over_bench((.13, -.10, 3.12), lean=68, look_at=(X14, -1.4, 2.62), work="l", hand=(tuple(g), (-.62, .15, -1), (-.55, -1, -.30)), grip="open", elbow=(1, .4, .8), rest=((.02, -.005, TOP + .045), (0, 0, -1), (.1, -1, -.06)), rest_elbow=(.6, .5, .6)); j.face(look=(-.1, -.7), lid=.4, brow=(.2, .1), mouth="smug"); print("14 reach", {q: round(j.reach(q), 2) for q in "lr"}, {q: round(reach(f, q), 2) for q in "lr"}, "shoulder", np.round(j.shoulder("r"), 2), "cap", np.round(q, 2))
    return frame


def picture_16():
    """The same bench a moment later. The judge has the bale between two fingers; on the evidence table beside him the tower gives way."""
    Q.court(table=False, chair=False, back=False, pews=False, beam=(-.6, -1.6)); toy(); Q.finished_plate(PLATE); Q.evidence_table((.42, -.62), (1.0, .70)); box((.86, .30, .11), Q.wood_mat("#a56c34", "#e0b074", 1.0, 0), (.42, -.60, .905), bev=.012); tw = Q.YearTower((.42, -.62), z=1.014, mud=False, legs=False, short=True); tw.root.scale = (.75,) * 3; j = P.Judge(); last = Q.toy_bale(kind=1)
    [Q.toy_bale((x, y, .05), (0, 0, a), i) for i, (x, y, a) in enumerate(FLOOR)]; Q.straw_bits([(-.45, -.85, .35, .2, 120)]); camera((-.3, -5, 1.95), (.06, 0, 1.64), 40); FALL, LAND = 23.62, 24.12

    def frame(t):
        pos = 4 * (1 - ease(t, FALL, LAND, "in")); lit = [1.0 if pos >= i + .5 else 0.0 for i in range(4)]; jolt = math.exp(-max(0, t - LAND) * 14) * (t >= LAND)
        tw.set(pos, lit, float(t >= 24.69), float(t < 23.49), 0, 5 * jolt, 0, float(t >= 24.15), True); g = ease(t, 24.15, 24.45)
        b = V(-.135, -.23, 2.525); takes(j, b, 1, g, look_at=(lerp(-.45, .30, g), lerp(-.9, -1.0, g), lerp(2.3, 1.9, g))); j.face(look=(.5 * g, -.5), lid=.4, brow=(-.2, -.1), mouth="flat"); one_brow(j, 0, .03 * g)
        last.location, last.rotation_euler = b, (.12, .10, -.15); print("16 reach", {q: round(j.reach(q), 2) for q in "lr"})
    return frame


PICS = {"14": (picture_14, 21.5, 20.76, 21.88), "15": (picture_15, 22.9, 21.88, 23.40), "16": (picture_16, 24.9, 23.40, 25.35)}
if __name__ == "__main__": short_main(PICS, __doc__)
