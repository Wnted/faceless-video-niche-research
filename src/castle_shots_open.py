"""Pictures 1 to 4 of the castle film: he shoves the last bale into the last hole; the whole thing at once; the front of the stack comes down as the council woman walks past; what he is afraid of.
    taskset -c 0,1 python3 src/castle_film.py render castle_shots_open --shots 1,2,3,4 --threads 2
"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from castle_base import *
import castle_film as CF   # CF.FILM: in the short version COUNCIL also stands on her front (3) and on her sign (4)
from castle_film import shot, cues, sound, SR, _t, _band, _grains
import castle_people as P
import castle_props as Q


def small_bale(x, y, turn_=.3, size=.62): bale((x, y, .21 * size + float(ground_z(x, y)) + .02), (.03, -.02, turn_), 2, size=size)


@shot(1, 0.0, 1.36, 1.36)
def last_bale():
    """He faces us with the last bale in his arms, a lit castle window beside him: one look says what he is hiding. He swings it round and rams it into the hole (0.60). The knock goes through the stack, and on the word "castle" (0.79) another bale shoots out on his other side: a second lit window. He slaps his free hand on it (1.07) and stands there, spread out between two holes, grinning at us."""
    H2 = (.62, 1.16, 3, 3); yard("buried", gap=(*GAP, 2, 3), bay_z=1.325, stack=dict(holes=(H2,))); f = Farmer(); lit_window(.46, .40, (.885, -.66, 1.705), power=6, diamonds=.085)
    b = bale((0, 0, 0), kind=1, size=(1.17, 1.60, 1.10), fresh=1); b2 = bale((0, 0, 0), kind=2, size=(.50, 1.1, 1.08), fresh=.6)
    small_bale(-.02, -3.30, .5, .62); loose_straw([(-.2, -1.6, .8, .25, 420), (.6, -2.3, .7, .4, 320), (.5, -3.4, .7, .5, 260)], z=.035)
    grass(CAM1[:2], aim=PI / 2 + .16, angle=30, holes=((-2.1, 2.1, -.6, 2.4),), flowers=26, clear=((-.02, -3.30, .46),), far=30)
    HOME, POP, SLAP = .60, .79, 1.07; home = V(-.605, WALL_Y - .03, 1.335); p2 = V(.885, WALL_Y - .02, 1.70)
    fall = Falling([(-.10, (-.15, -2.25, .95), (.5, .15, .25), (-.2, -.6, 1.6), (.9, .8, .8), 150), (.10, (-.15, -2.2, .7), (.5, .15, .15), (-.3, -.2, .5), (.5, .5, .5), 60), (HOME, (-.60, -1.02, 1.36), (.45, .03, .32), (-.4, -2.4, 1.5), (1.4, 1.2, 1.3), 200), (HOME + .03, (-.1, -.90, 2.50), (1.0, .06, .02), (0, -.7, 1.2), (.6, .25, .8), 110), (POP, (.88, -1.0, 1.70), (.22, .05, .18), (.7, -2.6, 1.4), (1.1, 1.0, 1.1), 200), (SLAP, (.85, -1.0, 1.70), (.2, .03, .2), (0, -1.0, .6), (.8, .5, .6), 60)], last=.06, thick=1.7)
    K.camera(CAM1, AIM1, LENS1, focus=(.30, -1.75, 1.7), fstop=5.0); gun = bpy.data.objects["cannon"]; e0 = tuple(gun.rotation_euler)

    def frame(t):
        wave_flags(t); q = max(0, t - HOME - .02); gun.rotation_euler = (e0[0] + .10 * math.exp(-q * 7) * math.sin(q * 38) * (q > 0), e0[1], e0[2])   # the knock goes through the whole stack: the cannon nods
        # the bale: heavy in his arms, a heave, round his side and into the hole, one last nudge
        c = V(keys(t, (.0, (.18, -2.40, .74)), (.14, (.16, -2.42, .64), "out"), (.32, (-.04, -2.34, .88)), (.46, (-.58, -1.80, 1.22), "in"), (HOME, tuple(home + [0, .05, 0]), "lin"), (.66, tuple(home - [0, .02, 0])), (.76, tuple(home)))); a = math.radians(keys(t, (.0, -14), (.14, -10), (.32, -20), (.46, -24), (HOME, 0))); r_ = math.radians(keys(t, (.0, 7), (.14, 10), (.32, -7), (HOME, 0)))
        up_ = PI / 2 * ease(t, .20, .50); b.location, b.rotation_euler = c, (up_, r_, a); ex, no = V(math.cos(a) * math.cos(r_), math.sin(a) * math.cos(r_), -math.sin(r_)), V(math.sin(a), -math.cos(a), 0)
        # the other one
        x = max(0, t - POP); push = .05 * ease(t, HOME, HOME + .05, "out"); b2.location = tuple(p2 - [0, push, 0] + V(3.4, -4.2, -.3) * x - [0, 0, 4.9 * x * x]); b2.rotation_euler = (.0 - 5.5 * x, 3.0 * x, .06 + 4.0 * x)
        # hands: on both ends of the bale, then flat on its front; the left one flies over to the new hole
        k = ease(t, .40, .55); grab = lambda sg, u, h, fin: tuple(blend(tuple(p), tuple(q_), k) for p, q_ in zip((c + ex * sg * .600 - no * .02 + V(0, 0, h), -ex * sg, no + V(0, 0, .25) - ex * sg * .15), (c + no * .255 + ex * u + V(0, 0, .02), -no, fin)))
        hr = grab(-1, .05, -.06, (-.30, -.10, 1)); far_ = keys(t, (.0, 1.15), (.33, 1.2), (.42, 1), (.57, 1), (.65, 0)); near_ = keys(t, (.0, 1), (.33, .8), (.45, 0)); hr = (tuple(V(hr[0]) + (ex * .34 - no * .16) * far_), *hr[1:]); hl = grab(1, .36, -.02, (-.25, -.1, 1)); hl = (tuple(V(hl[0]) + (-no * .10 - ex * .06 + V(0, 0, .09)) * near_), *hl[1:]); m = ease(t, POP + .05, SLAP, "in"); arc = math.sin(PI * m); hl = tuple(blend(tuple(p), q_, m) for p, q_ in zip(hl, ((.80, -.985, 1.63), (0, 1, 0), (.30, 0, 1)))); hl = (tuple(V(hl[0]) + [0, -.30 * arc, .10 * arc]), hl[1], tuple(V(hl[2]) + [.4 * arc, -.5 * arc, 0]))
        yaw = keys(t, (.0, -20), (.32, -24), (.50, -46, "in"), (HOME, -42), (.76, -40), (.92, -28), (SLAP, -4), (1.36, -6)); body = keys(t, (.0, (.42, -1.80)), (.14, (.45, -1.78)), (.32, (.34, -1.80)), (HOME, (.02, -1.46), "in"), (.78, (.08, -1.46)), (SLAP, (.27, -1.32), "in"), (1.16, (.26, -1.30)), (1.36, (.26, -1.30)))
        jolt = keys(t, (HOME - .01, 0), (HOME + .04, 1, "out"), (HOME + .16, 0)) + keys(t, (SLAP - .01, 0), (SLAP + .04, 1, "out"), (SLAP + .16, 0)); step = math.sin(PI * ease(t, .30, .50, "lin")); step2 = math.sin(PI * ease(t, .86, 1.06, "lin"))
        f.pose(at=body, yaw=yaw, lean=keys(t, (.0, -9), (.14, -5), (.32, -13), (.48, 2), (HOME, 20, "in"), (.76, 14), (.90, -2), (SLAP, 2), (1.36, 1)), side=keys(t, (.0, 3), (.32, 5), (HOME, 0), (.85, 0), (SLAP, 5, "in"), (1.20, 0), (1.36, -2)), low=keys(t, (.0, .06), (.14, .12), (.32, .02), (HOME, .08), (.80, .05), (SLAP, .06), (1.36, .09)) + .03 * jolt,
               head=keys(t, (.0, (-4, 6, -5)), (.14, (-10, 12, -6)), (.32, (-14, -6, -8)), (.44, (12, 0, -4)), (HOME, (22, 12, 0), "in"), (.70, (40, -3, 4), "out"), (POP, (42, -3, 4)), (.88, (58, -8, 0), "out"), (1.00, (38, -6, 0)), (SLAP, (22, 8, 6)), (1.18, (4, -3, 4)), (1.36, (2, -3, 6))), hand_l=hl, hand_r=hr, elbow_r=blend((-.9, .3, -.5), (-.5, -.6, -.8), k), elbow_l=blend(blend((.9, .3, -.5), (.3, -.7, -.8), k), (.8, -.4, -.7), m),
               foot_l=(*keys(t, (.0, (.64, -1.90)), (.28, (.64, -1.90)), (.48, (.40, -1.66)), (.86, (.40, -1.66)), (1.06, (.50, -1.60))), keys(t, (.3, 14), (.5, -40), (.86, -40), (1.06, 26)), .10 * step + .08 * step2, 12 * step), foot_r=(*keys(t, (.0, (.22, -1.98)), (.34, (.22, -1.98)), (.55, (-.26, -1.62))), keys(t, (.0, -26), (.55, -60), (1.0, -34)), .07 * math.sin(PI * ease(t, .0, .13, "lin")) + .10 * math.sin(PI * ease(t, .36, .55, "lin")), 0))
        f.face(look=keys(t, (.0, (-.25, -.15)), (.12, (-.75, .25)), (.42, (-.8, .1)), (HOME, (-.6, -.2)), (.68, (.0, .0)), (POP + .02, (.0, .0)), (.86, (.95, .1)), (1.08, (.95, .1)), (1.16, (.0, .02))), wide=keys(t, (.0, 1.0), (POP, 1.0), (.86, 1.16), (1.2, 1.08)), pupil=keys(t, (.0, .62), (POP, .66), (.86, .48), (1.2, .54)), lid=keys(t, (.0, .10), (.30, .20), (HOME - .02, .55), (HOME + .06, .30), (POP, .30), (.84, .0), (1.36, .0)), low=keys(t, (.0, .22), (HOME, .5), (.70, .20), (POP, .2), (.84, 0), (1.12, 0), (1.22, .16)),
               brow=keys(t, (.0, (.3, .9)), (.32, (.0, .6)), (HOME, (-.7, .1)), (.70, (.7, .8)), (POP, (.7, .8)), (.86, (1.7, 1.0)), (1.10, (.6, .7)), (1.22, (1.4, 1.25))), mouth="grimace" if t < .40 else "clench" if t < .66 else "smirk" if t < .83 else "oh" if t < SLAP else "clench" if t < 1.15 else "grin", drops=3, slide=keys(t, (.0, .05), (1.36, .8, "lin")))
        fall.set(t)
    return frame


cues(1, (.0, "straw_push", -8), (.30, "boot_scuff", -12), (.60, "bale_thud", 0), (.79, "straw_burst", -5), (1.07, "bale_thud", -7), (1.12, "straw_rustle", -12))


@sound
def straw_burst(): return _grains(.30, 420, lambda x: (1 - x) ** 1.4, 700, 9000, 31) + .35 * _band(np.random.default_rng(32).normal(size=int(SR * .35)), 300, 3000) * np.exp(-_t(.35) * 16)


@shot(2, 1.36, 2.89, 2.89)
def nobody_will_notice():
    """Low and close, from the other side. He drops his elbow on two bales, very casual (1.56), and whistles. The knock is too much for the stack: the bale on the cannon creeps, tips over against the blue sky and lands flat on his head (2.18): the cap over his eyes. He does not move an inch, the hand still on the bales, still casual. Then one finger lifts the cap (2.50): eyes up to the cannon that now stands there bare, and back to us."""
    X, Y = -.62, -2.35; yard("buried", cover=False); f = Farmer(); g = float(ground_z(X, Y)); c0, c1, a0, a1 = V(-1.66, -5.85, .82), V(-1.46, -5.25, .92), V(-.43, -1.0, 1.50), V(-.21, -1.0, 1.56)
    pair = [bale((X - .74, Y - .02, g + z), (0, 0, PI / 2 + e), int(z * 5), size=(.86, 1.12, 1.12), fresh=.7) for z, e in ((.235, .06), (.705, -.10))]
    loose_straw([(-.6, -2.6, 1.4, .4, 700), (.4, -3.3, 1.0, .6, 300)], z=.035);  cam = K.camera(tuple(c0), tuple(a0), 32, focus=(X, Y, 1.6), fstop=5.0); gun = bpy.data.objects["cannon"]; e0 = tuple(gun.rotation_euler)
    small_bale(-.60, -3.92, .5, .60); grass(tuple(c0[:2]), aim=PI / 2 - .2, angle=34, holes=((-2.1, 2.1, -.6, 2.4),), flowers=26, clear=((-1.42, -3.55, .7), (-.60, -3.92, .45), (X - .74, Y, .6)), far=30)
    ELBOW, OFF, HIT, LAND = 1.56, 1.84, 2.18, 2.52; s0 = V(SLIDER["at"]); b = bale(tuple(s0), SLIDER["e"], SLIDER["kind"], size=SLIDER["size"], fresh=1); off_ = s0 + V(.16, -.98, -.42); hit_ = V(X + .10, Y - .06, g + 2.24); end = V(-1.42, -3.55, 0); end[2] = float(ground_z(*end[:2])) + .22; top = g + .95; E = V(SLIDER["e"])
    fall = Falling([(ELBOW, (X - .72, Y - .1, 1.0), (.25, .2, .03), (0, -.4, .9), (.7, .5, .5), 46), (1.58, (-1.5, -.55, 3.2), (.35, .12, .05), (.2, -1.2, .4), (.4, .5, .5), 120), (HIT, (X + .1, Y + .22, 2.14), (.34, .10, .03), (0, .5, .9), (2.2, .5, .8), 190), (LAND, tuple(end), (.35, .2, .05), (0, -.6, 1.3), (1.7, 1.0, .6), 130)], seed=8, last=.05, thick=1.6, sink=(2.6, 4.2))

    def frame(t):
        wave_flags(t); u = ease(t, 1.36, 2.89, "lin"); u = u * (.6 + .4 * u); cam.location = tuple(c0 + (c1 - c0) * u); K.look(cam, tuple(a0 + (a1 - a0) * u))
        # the bale: creeps, tips over the edge of the stack, falls flat on his head, rolls off forwards and lies crooked
        if t < OFF: w = ease(t, 1.38, OFF, "in"); b.location = tuple(s0 + (off_ - s0) * [w, w, w ** 2.2]); b.rotation_euler = tuple(E + V(1.25 * w ** 1.4, 0, .10 * w))
        elif t < HIT: x = (t - OFF) / (HIT - OFF); b.location = tuple(off_ * (1 - x) + hit_ * x + [0, 0, .42 * x * (1 - x)]); b.rotation_euler = tuple(E + V(1.25 + (PI - .10 - 1.25) * x, -.05 * x, .10 + .10 * x))
        elif t < LAND: x = max(0, (t - HIT - .034) / (LAND - HIT - .034)); w = V(1 - (1 - x) ** 2.1, x ** 1.5, x ** 1.25); b.location = tuple(hit_ * (1 - w) + end * w + V(-.30, 0, .62) * math.sin(PI * x) - [0, 0, .06 * (1 - x)]); b.rotation_euler = tuple(E + V(PI - .10 + (PI + .10) * x, -.05 + .1 * x - PI * x ** .8, .20 + .3 * x))   # it bounces off the cap to his right, up and over on its end like a cartwheel, so that it never passes in front of his face
        else: h = ease(t, LAND, LAND + .20, "lin"); r_ = 1 - ease(t, LAND, LAND + .24, "out"); b.location = (end[0] - .05 * (1 - r_), end[1] - .06 * (1 - r_), end[2] + .10 * math.sin(PI * h)); b.rotation_euler = (E[0] * r_ + .10 * math.sin(PI * h), .05 * r_ - PI, .66 + .10 * (1 - r_))
        q = max(0, t - 1.74); gun.rotation_euler = (e0[0] + .16 * math.exp(-q * 4.5) * math.sin(q * 24), e0[1], e0[2])   # without the weight the cannon rocks on its wheels
        # he: nothing happened here
        d = ease(t, 1.38, ELBOW, "in"); s = keys(t, (ELBOW, 0), (1.64, 1), (1.80, 0)); c = ease(t, 1.46, 1.78); bonk = keys(t, (HIT - .001, 0), (HIT + .034, 1, "out"), (HIT + .20, .35), (2.62, .30), (2.74, .15)); shiver = .035 * math.exp(-max(0, t - HIT) * 14) * math.sin(max(0, t - HIT) * 90); jolt = keys(t, (HIT, 0), (HIT + .05, 1, "out"), (HIT + .22, 0)); pair[1].location = (X - .74, Y - .02, g + .705 - .02 * jolt)
        up = keys(t, (2.30, 0), (2.46, 1), (2.60, 1), (2.76, 0)); f.cap_down(keys(t, (HIT - .001, 0), (HIT + .034, 1, "out"), (2.47, 1), (2.56, .12, "out"), (2.70, .12)), tilt=.10)
        kw = dict(at=(X + .10 * (1 - d), Y), yaw=-8, side=keys(t, (1.36, 3), (ELBOW, 15, "in"), (1.66, 18), (1.84, 15)) + 3 * shiver * 20, lean=2 + 4 * bonk, low=.03 + .03 * s + .13 * bonk, head=keys(t, (1.36, (-10, -2, 0)), (1.54, (-6, 0, -4)), (1.80, (14, -8, 7)), (HIT - .01, (14, -8, 7)), (HIT + .034, (4, 16, 0), "out"), (2.36, (-6, 4, 5)), (2.50, (-6, 2, 5)), (2.58, (-24, -14, 3), "out"), (2.70, (-24, -14, 3)), (2.80, (-8, -2, 5))),
               hand_r=blend(((X - .50, Y - .30, top + .20), (.1, -.2, -1), (-.5, -.8, .1)), ((X - .57, Y - .36, top + .035 - .02 * jolt), (0, .1, -1), (.25, -.9, -.12)), d), elbow_r=(-1.2, .5, -.8), foot_r=(X - .06, Y + .02, -8, 0, 0), foot_l=(*keys(t, (1.46, (X + .30, Y - .05)), (1.78, (X - .15, Y - .24))), 14 - 34 * c, .10 * math.sin(PI * c), 14 * c))
        hip = ((X + .36 - .04 * d, Y - .20, .84 + .06 * d + .02 * s), (-.9, .45, .1), (-.25, -.45, -.85)); f.pose(hand_l=hip, elbow_l=(1, .35, .25), **kw)
        if up > 0: M = np.array(f.head.matrix_world); R_ = M[:3, :3] / np.linalg.norm(M[:3, 0]); rim = M[:3, :3] @ V(.385, -.08, .235 - .10 * keys(t, (2.47, 1), (2.56, .0, "out"))) + M[:3, 3]; f.pose(hand_l=tuple(blend(tuple(p), tuple(q_), up) for p, q_ in zip(hip, (rim, tuple(R_ @ V(-1, .10, .05)), tuple(R_ @ V(-.10, -.25, 1))))), elbow_l=blend((1, .35, .25), (1, -.1, -.25), up), **kw)
        whistling = 1.76 <= t < HIT
        f.face(look=keys(t, (1.36, (-.1, .0)), (1.62, (-.1, 0)), (1.74, (.75, .45)), (2.50, (.75, .45)), (2.54, (-.80, .95)), (2.70, (-.80, .95)), (2.77, (-.05, .02))), wide=keys(t, (1.36, .95), (2.50, .95), (2.56, 1.12), (2.89, 1.06)), pupil=keys(t, (HIT, .70), (2.52, .54)), lid=keys(t, (1.36, .14), (1.62, .14), (1.76, .40), (HIT, .36), (HIT + .03, 1.0), (2.44, 1.0), (2.52, .0), (2.70, .02), (2.80, .24)), low=keys(t, (1.36, .1), (1.76, .22), (HIT, .22), (HIT + .03, .6), (2.52, 0), (2.70, 0), (2.80, .20)),
               brow=keys(t, (1.36, (.6, .8)), (1.76, (1.1, .5)), (HIT, (1.1, .5)), (HIT + .03, (-.8, .3)), (2.50, (-.6, .3)), (2.57, (1.45, 1.1)), (2.70, (1.35, 1.2)), (2.82, (1.0, 1.25))), mouth="smirk" if t < 1.76 else "oh" if whistling else "clench" if t < HIT + .16 else "wobble" if t < 2.76 else "grin", drops=3 if t > 2.05 else 2, slide=keys(t, (1.36, .05), (2.05, .35, "lin"), (2.89, 1.1, "lin"))); fall.set(t)
    return frame


cues(2, (1.56, "bale_thud", -14), (1.66, "straw_rustle", -15), (1.78, "whistle", -18), (2.18, "bale_thud", -3), (2.52, "bale_thud", -5), (2.50, "straw_rustle", -11))   # soft under the words "hide it in a": louder, and speech recognition loses "it"


def feet(s, L=.52):
    """Walking: how far in front of the body the two feet are and how high, after s metres. -> ((forward, up, heel), (forward, up, heel))"""
    out = []
    for ph in (0, .5):
        u = (s / (2 * L) + ph) % 1; v = max(0, u - .5) * 2; out.append((L / 2 - 2 * L * u if u < .5 else -L / 2 + L * v, .09 * math.sin(PI * v), 26 * math.sin(PI * v) * (1 - v) + 14 * ease(u, .3, .5) * (u < .5)))
    return out


def no_sign(council=False):
    """The opposite of the green tick: a round red sign with a white cross (always slanting) on a stick. council: a white band with COUNCIL under it. Origin: where the hand holds the stick. -> (sign, lamp)"""
    g = empty(); lamp = Q.Lamp("#c8140f", "#ff1408", 1.1, rough=.35, coat=.3, name="no sign"); white = vinyl("#fffaf0", .35, .4); z = 1.12; cyl = K.cyl; cyl(.60, .07, white, (0, .035, z), (PI / 2, 0, 0), g, n=72); cyl(.535, .05, lamp.m, (0, -.012, z), (PI / 2, 0, 0), g, n=72)
    for s_ in (-1, 1): box((.74, .045, .17), white, (0, -.062 - .004 * s_, z), (0, s_ * PI / 4, 0), g, .02)
    if council: ink = K.mat("#14120f", .5); box((1.02, .040, .27), white, (0, -.075, z - .60), parent=g, bev=.018); o = K.text("COUNCIL", .1, ink, (0, -.0975, z - .60), parent=g, ext=.002); bpy.context.view_layer.update(); o.data.size = .1 * .90 / o.dimensions.x
    box((.085, .085, 2.1), timber_mat("#8a6a42", "#c9a066"), (0, .10, .05), parent=g, bev=.015); return g, lamp


def lane(y0=.45, y1=2.7, x0=-9, x1=9):   # gravel lane, two wheel tracks and a green strip of dust in the middle
    N = Nodes("gravel"); v = attr(N, "rest"); a, b, c = noise(N, v, 2, 4), noise(N, v, 60, 4), noise(N, v, 170, 2); k = mix(N, a, rgb("#8f8168"), rgb("#b8a888")); k = tint(N, k, b, .55, 1.35); k = tint(N, k, c, .7, 1.3); m = N.done(N.n("BsdfPrincipled", {"Base Color": k, "Roughness": .95, "Normal": bump(N, b, .8, .02)}))
    x, y = np.meshgrid(np.linspace(x0, x1, 120), np.linspace(y0, y1, 24), indexing="ij"); i, j = np.meshgrid(np.arange(119), np.arange(23), indexing="ij"); k = (i * 24 + j).ravel(); mesh("lane", np.stack([x, y, ground_z(x, y) + .02], -1).reshape(-1, 3), np.stack([k, k + 24, k + 25, k + 1], 1).astype(np.int32), m)


class Avalanche:
    """The loose bales of haystack() come down: each one tips forwards, falls and lies where there is room. Same picture for the same t. free: ((x, y, radius), ...) where people stand."""
    def __init__(s, bales, t0, about, free=(), area=(-.60, 2.7, -3.1, -1.50), seed=4):
        r = np.random.RandomState(seed); s.q = []; s.about = about; done = [(-9, -9)]
        for o in sorted(bales, key=lambda o: o.location.z):
            p, e = V(o.location), V(o.rotation_euler); best = None
            for _ in range(300):   # the freest of many places, near ones first
                x, y = r.uniform(area[0], area[1]), r.uniform(area[2], area[3])
                if any(math.hypot(x - a, y - c) < d for a, c, d in free): continue
                n = sum(abs(x - a) < .80 and abs(y - c) < .50 for a, c in done); k = n * 2 + (9 if n and x < .75 else 0) + abs(x - p[0]) * .4 + abs(y + 1.7) * .3
                if best is None or k < best[0]: best = (k, x, y, n)
            _, x, y, n = best; done.append((x, y)); start = t0 + .16 * r.rand() + .07 * abs(p[0] - about); end = V(x, y, float(ground_z(x, y)) + .21 + .40 * n); s.q.append((o, p, e, start, .17 + .18 * math.sqrt(p[2]) + .04 * r.rand(), end, V(PI * r.choice([1, 1, 2]), r.normal() * .08, r.normal() * .5)))
        s.land = sorted((a + d, tuple(q)) for _, _, _, a, d, q, _ in s.q)
    def set(s, t):
        for o, p, e, a, d, q, spin in s.q:
            u = min(1, max(0, (t - a) / d)); h = max(0, t - a - d) / .16; near = abs(p[0] - s.about) < 1.1; ux, uy = (u ** .5, u ** 1.7) if near else (u, u ** .8); o.location = tuple(p * [1 - ux, 1 - uy, 0] + q * [ux, uy, 0] + [0, 0, p[2] + (q[2] - p[2]) * u ** 2.1 + .16 * math.sin(PI * u) + (.05 * math.sin(PI * h) if h < 1 else 0)]); o.rotation_euler = tuple(e * (1 - u) + spin * u ** 1.3)


@shot(3, 2.89, 4.45, 4.45)
def the_council():
    """The corner of the haystack. He throws himself against it with his arms spread, as if a man could hide a castle (3.02). That was one knock too many: the whole front comes down round him (3.11 to 3.65), just as a tall woman in a council jacket strolls past, eating. What is left is the castle, bare, and him in front of the last three bales. She stops dead, her jaw drops, the sandwich too (3.62); she points at it (4.00). He looks up, looks at her, grins, and slides slowly down."""
    X, Y = -1.46, -1.40; c0, c1, c2, a0, a1 = V(-2.42, -5.35, 1.02), V(-2.30, -5.70, 1.02), V(-2.24, -5.40, 1.04), V(-1.80, -.6, 1.62), V(-1.64, -.6, 1.60)
    yard("buried", cover=False, bay_window=True, bay_z=1.24, stack=dict(loose=lambda p: p[1] < .35 and -1.98 < p[0] < 1.2 and not (abs(p[0] - X) < .48 and p[2] < 1.5))); lane(1.1, 3.0, -16, 6); P.gate(2.7, 3.6, 1.22, -4.7); f = Farmer(); w = P.Council(front=CF.FILM == "short"); sw, _ = P.sandwich(); KNOCK, FALL, DROP, POINT = 3.02, 3.11, 3.62, 4.02; gun = bpy.data.objects["cannon"]; e0 = tuple(gun.rotation_euler)
    down = Avalanche(LOOSE, FALL, X, free=((X, Y - .15, 1.22), (-2.74, -1.05, .9)))
    cam = K.camera(tuple(c0), tuple(a0), 32, focus=(X, Y, 1.6), fstop=5.0); loose_straw([(-1.6, -1.6, .8, .25, 420), (-1.9, -3.0, .8, .5, 260)], z=.035); small_bale(-2.55, -3.62, .35, .70)
    grass(tuple(c1[:2]), aim=PI / 2 + .05, angle=34, holes=((-2.1, 2.1, -.6, 2.4), (-16, 6, 1.45, 2.65)), flowers=40, clear=((-2.62, -3.52, .5),), far=40)
    fall = Falling([(3.03, (X, Y + .25, 2.15), (.55, .06, .25), (0, -.7, .4), (.6, .4, .5), 60), (FALL, (-.9, -.95, 2.2), (.85, .10, .35), (0, -1.6, .8), (1.0, .7, .8), 330), (FALL + .15, (-.4, -.95, 1.5), (.7, .10, .5), (.2, -1.6, .5), (1.0, .7, .8), 260), (3.62, (-.1, -1.9, .5), (.6, .5, .15), (0, -.5, 1.2), (1.0, .7, .6), 160)], seed=5, last=.16, thick=1.6, sink=(1.8, 3.2))
    dust = Dust([(FALL + .20, (.0, -1.1, .8), (.6, .12, .4), (.3, -.4, .3), (.5, .2, .4), 10, .24), (FALL + .40, (.2, -1.9, .25), (.6, .3, .10), (.2, -.4, .6), (.6, .3, .3), 12, .28)], life=.9, c="#ecd9a6", thick=.7)

    def she(t):
        s = keys(t, (2.80, 0), (FALL + .10, .34, "lin"), (3.38, .42, "out")); x = -3.14 + s; y = -1.05; go = ease(t, 3.22, 3.44); look = ease(t, 3.30, 3.48, "out"); jump = keys(t, (3.28, 0), (3.34, 1, "out"), (3.48, 0)); yaw = 78 - 30 * go; L_, R_ = feet(s); stop = 1 - go; yr = math.radians(yaw); fw = np.array([math.sin(yr), -math.cos(yr)]); side = np.array([-fw[1], fw[0]]); pt = ease(t, POINT - .20, POINT, "out"); down_ = ease(t, 3.40, 3.60); rest = ease(t, DROP + .08, DROP + .34)
        foot = lambda q, sg: (x + fw[0] * q[0] * stop + side[0] * sg * .09, y + fw[1] * q[0] * stop + side[1] * sg * .09, yaw + sg * 8, q[1] * stop, q[2] * stop)
        chew = .006 * math.sin(t * 21); h = np.array([x, y]) + fw * (.42 + .02 * down_) - side * (.10 + .14 * down_); shake = keys(t, (4.06, 0), (4.12, 1), (4.36, 1)) * math.sin(t * 2 * PI * 5) * .025; tip = V(x + .725, y - .33, 1.795 + shake); d = unit(V(.90, -.12, .42)); hl = w.poke("l", tuple(tip), tuple(unit(V(.4, .1, -.9))), tuple(d)); hang = (x + .30, y - .10, .98)
        w.pose(at=(x, y), yaw=yaw, z=.016 * abs(math.cos(PI * s / .52)) * stop + .03 * jump, lean=3 * stop - 7 * jump - 3 * go + 4 * pt, side=2.2 * math.sin(PI * s / .52) * stop, head=(lerp(4, -10, look) - 18 * keys(t, (4.14, 0), (4.26, 1)), lerp(3, -14, look) + 16 * keys(t, (4.14, 0), (4.26, 1)), -4 * look), foot_l=foot(L_, 1), foot_r=foot(R_, -1),
               hand_l=None if pt <= 0 else tuple(blend(tuple(p), tuple(q), min(1, pt)) for p, q in zip((hang, (-1, .2, 0), (.1, -.2, -1)), hl)), grip_l="poke" if pt > .3 else "hang", elbow_l=(.2, -.5, -1), elbow_r=None)
        at = V(*h, 1.58 - .30 * down_ + chew * (1 - down_))
        if t < DROP: P.hand_with_sandwich(w, sw, tuple(at), "r", big=1.45)
        else: w.pose(hand_r=blend((tuple(at), (.35, -.35, .85), (.8, -.45, -.10)), ((x - .22, y - .30, .92), (.4, .3, -.6), (.1, -.5, -.85)), rest), grip_r="open")
        return at
    she(DROP - .001); bpy.context.view_layer.update(); sw0 = sw.matrix_world.copy()

    def frame(t):
        wave_flags(t); u = ease(t, FALL, 3.62); v = ease(t, 3.62, 4.45, "lin"); q = max(0, t - 3.60); cam.location = tuple(c0 + (c1 - c0) * u + (c2 - c1) * v); K.look(cam, tuple(a0 + (a1 - a0) * u + [0, 0, .03 * math.exp(-max(0, t - 3.24) * 7) * math.sin(max(0, t - 3.24) * 60) * (t > 3.24)]))
        j = max(0, t - KNOCK); gun.rotation_euler = (e0[0] + (.10 * math.exp(-j * 9) * math.sin(j * 40) if t < FALL + .1 else .13 * math.exp(-(t - FALL - .1) * 4) * math.sin((t - FALL - .1) * 26)), e0[1], e0[2]); down.set(t); dust.set(t); fall.set(t)
        # she strolls from left to right; the crash stops her in the middle of a step
        she(t)
        if t >= DROP: x = t - DROP; sw.parent = None; sw.matrix_parent_inverse = Matrix.Identity(4); z = max(.13, sw0.translation.z + .2 * x - 4.9 * x * x); sw.matrix_world = Matrix.Translation(Vector((sw0.translation.x + .10 * min(x, .5), sw0.translation.y - .25 * min(x, .5), z))) @ Matrix.Rotation(-min(x, .52) * 6.0, 4, "Y") @ Matrix.Translation(-sw0.translation) @ sw0
        w.face(low=keys(t, (3.22, .22), (3.28, 0), (4.10, .0), (4.22, .34)), lid=keys(t, (3.22, .45), (3.27, .0), (4.08, .0), (4.13, 1.0), (4.19, .30)), wide=keys(t, (3.26, 1), (3.34, 1.18, "out"), (4.10, 1.14), (4.2, 1.0)), pupil=keys(t, (3.26, 1), (3.34, .75), (4.1, .75), (4.2, 1)), look=keys(t, (3.22, (.1, -.1)), (3.30, (.8, .2)), (3.60, (.75, .75)), (4.08, (.7, .7)), (4.18, (.55, -.35))), brow=keys(t, (3.22, (-.1, 0)), (3.29, (1.9, .2)), (4.06, (1.8, .1)), (4.18, (-.7, -.6))), mouth="smug" if t < 3.24 else "oh" if t < 3.50 else "open" if t < 4.12 else "flat")
        # he: flat against the straw, eyes shut while it all comes down, one look up, one at her, the grin, and down he goes
        d = keys(t, (4.08, 0), (4.45, .9, "io")); duck = keys(t, (FALL + .02, 0), (FALL + .12, 1, "out"), (3.56, .9), (3.68, 0)); br = .006 * math.sin(t * 15); z = 1.42 - .10 * d; o = 1 - ease(t, 2.84, 3.04, "in"); bump_ = keys(t, (3.02, 0), (3.07, 1, "out"), (3.20, 0)); rat = duck * .02 * math.sin(t * 70)
        f.pose(at=(X + rat, Y - .10 * d - .20 * o), yaw=-6, lean=-5 - 3 * d + 13 * o - 3 * bump_, low=.02 + .15 * duck + .26 * d + br + .05 * o + .025 * bump_, head=keys(t, (2.89, (-24, 4, 3)), (3.06, (-8, -4, 0), "out"), (FALL + .01, (-10, -2, 3)), (FALL + .09, (4, 20, -6), "out"), (3.56, (4, 18, -6)), (3.68, (34, -24, -4), "out"), (3.84, (34, -24, -4)), (3.94, (-34, -2, 0), "out"), (4.08, (-34, -2, 0)), (4.20, (-4, 0, 5)), (4.45, (-4, 2, 6))),
               hand_l=((X + .67 - .06 * o, Y + .36 - .62 * o, z + .06 - .12 * d - .22 * o), (0, 1, 0), (.75, .1, .75)), hand_r=((X - .68 + .12 * o, Y + .36 - .62 * o, z - .12 * d - .22 * o), (0, 1, 0), (-.80, .1, .62)), elbow_l=(.6, -.5, -1), elbow_r=(-.6, -.5, -1), foot_l=(X + .26, Y - .26, 22, 0, 0), foot_r=(X - .26, Y - .22, -26, 0, 0))
        f.face(look=keys(t, (2.89, (-.90, .15)), (2.98, (-.90, .15)), (3.08, (.1, .0)), (3.54, (.1, .0)), (3.62, (.85, .95)), (3.84, (.85, .95)), (3.92, (-.92, .15)), (4.10, (-.92, .15)), (4.18, (.05, .06))), wide=keys(t, (3.54, 1.0), (3.60, 1.16)), pupil=keys(t, (3.54, .64), (3.60, .48)), lid=keys(t, (2.89, .16), (FALL + .02, .16), (FALL + .07, 1.0), (3.54, 1.0), (3.60, .0), (4.12, .0), (4.24, .16)), low=keys(t, (2.89, .22), (FALL + .02, .22), (FALL + .07, .7), (3.54, .7), (3.60, 0), (4.12, .0), (4.24, .24)),
               brow=keys(t, (2.89, (.7, 1.0)), (FALL, (1.0, 1.0)), (FALL + .07, (-.7, .2)), (3.54, (-.7, .2)), (3.62, (1.7, 1.25))), mouth="clench" if t < 3.05 else "smirk" if t < FALL + .02 else "grimace" if t < 3.58 else "oh" if t < 3.86 else "wobble" if t < 4.14 else "grin", drops=3, slide=keys(t, (2.89, .2), (4.45, 1.1, "lin")))
    return frame


@sound
def gravel(): t = _t(.24); return _grains(.20, 160, lambda x: math.sin(PI * x) ** .8, 700, 7000, 11, (.003, .014)) + .25 * _band(np.random.default_rng(12).normal(size=int(SR * .25)), 200, 900) * np.interp(_t(.25), [0, .03, .22, .25], [0, .5, 0, 0])


cues(3, (2.98, "gravel", -9), (3.04, "bale_thud", -10), (3.13, "straw_burst", -6), (3.34, "bale_thud", -5), (3.48, "bale_thud", -9), (3.62, "bale_thud", -9), (3.70, "straw_rustle", -12), (4.20, "straw_rustle", -9))   # the crash lies on "if the", quieter from "council" on


@shot(4, 4.45, 5.91, 5.91)   # to the last frame: stones are still rolling
def the_giant():
    """What he is afraid of, cut from the same pose: he still stands spread in front of his last two bales, but now the woman who pointed is as big as a house, a sign with a cross in her other hand. The finger goes far back (4.80), hits the left tower (4.98): it jumps, chips fly, the sign lights up; two frames still, a shiver, and she pushes it over (5.08 to 5.19). It breaks up on "tear" and comes down in blocks. He ducks under his cap. Her face stays cold and pleased."""
    k = 3.6; ELBOW = (-.35, .1, 1.0); c0, c1, aim = V(-3.20, -5.20, .50), V(-3.05, -4.93, .53), V(-1.33, 0, 2.38); c = yard("open", gun=False, straw=False); top = break_tower(c, 1.95); w = P.Council(size=k); w.J.update(hand=1.25, arm=.86); xl = CASTLE["x"][0]; f = Farmer(); FX, FY = -2.42, -.86; [bale((FX + .03 * i, FY + .50, .24 + .47 * i), (0, 0, .05 - .12 * i), i, size=(1.09, 1.0, 1.10), old=.4) for i in range(2)]; sign, lamp = no_sign(CF.FILM == "short")
    deck = gun_deck(xl, .16, CASTLE["h"][0] + .61); rig = empty((xl, .16, CASTLE["h"][0] + .61)); cannon((-.06, -.06, .115 + .292 * 1.12), (-.12, 0, 1.70), 1.12, parent=rig); loose_straw([(-.6, -2.2, 1.4, .5, 220)], z=.035); small_bale(-1.45, -3.05, .25, .62)
    grass(tuple(c0[:2]), aim=PI / 2 - .42, angle=38, holes=((-2.2, 2.2, -.1, 4),), flowers=24, clear=((-1.45, -3.05, .5),), far=26); cam = K.camera(tuple(c0), tuple(aim), 26, focus=(-.8, 0, 2.6), fstop=8); HIT, SHAKE, PUSH, BREAK = 4.98, 5.06, 5.08, 5.19; touch = V(xl - .665, .06, 2.90); TIP = 17.0; hinge = V(xl + CASTLE["r"], .30, 1.95); base = Matrix(top.matrix_basis); foot0 = V(xl, .30, 0)
    def tip(a): return Matrix.Translation(Vector(hinge)) @ Matrix.Rotation(math.radians(a), 4, "Y") @ Matrix.Translation(-Vector(hinge))   # over its right edge, as a thing that is pushed from the left
    def stand(a): top.matrix_basis = Matrix.Translation(-Vector(foot0)) @ tip(a) @ Matrix.Translation(Vector(foot0)) @ base
    parts = [rig, *deck.children]; bpy.context.view_layer.update(); whole = [o.matrix_world.copy() for o in parts]; stand(TIP)
    for o, m in zip(parts, whole): o.matrix_world = tip(TIP) @ m
    bpy.context.view_layer.update()
    rub = Rubble(top, BREAK, 1.0, push=(1.5, -1.55, -.10), burst=.12, fill=26, things=parts, solid=((-1.45, .15, -.62, .05, .55, 1.80), (-.76, 1.0, -.12, 2.0, 0, 2.2), (-3.2, -1.62, .08, .6, 0, 1.98)), roof=(-.50, .60, -.25, 2.0, 2.2, 2.98), speed=1.3)
    chips = [(stone_piece((k_ * 1.5, k_, k_), (0, 0, -9), c=STONE[i % 6], bev=k_ * .15), V(q_), i) for i, (k_, q_) in enumerate(zip((.07, .05, .09, .06, .08, .05, .06, .07, .05), ((-1.6, -2.2, 1.9), (-2.4, -1.6, 1.0), (-.9, -2.6, 1.2), (-2.0, -2.8, .4), (-1.2, -1.7, 2.6), (-2.8, -1.0, 1.9), (-.4, -2.4, 2.2), (-1.7, -1.4, 3.0), (-.8, -3.0, .5))))]
    dust = Dust([(HIT, tuple(touch), (.05, .10, .10), (-1.0, -.6, .3), (.8, .6, .6), 12, .20), (SHAKE, (xl, -.35, 2.0), (.40, .10, .06), (0, -.5, -.6), (.3, .2, .3), 10, .16), (BREAK, (xl, -.1, 2.05), (.35, .30, .15), (.6, -.9, -.2), (.7, .5, .3), 9, .24), (BREAK + .50, (xl - .1, -1.5, .15), (.6, .4, .10), (0, -.4, .5), (1.4, .6, .3), 18, .36)], life=.95)

    def frame(t):
        wave_flags(t); u = ease(t, 4.45, 5.91, "lin"); j = max(0, t - HIT); q = max(0, t - BREAK - .38); shake = .045 * math.exp(-j * 16) * math.sin(j * 95) * (j > 0) + .022 * math.exp(-q * 9) * math.sin(q * 80) * (q > 0); cam.location = tuple(c0 + (c1 - c0) * u); K.look(cam, tuple(aim + [0, 0, shake]))
        # the top: gives a little when the finger comes, stands still, shivers, is pushed over
        a = keys(t, (HIT - .02, 0), (HIT + .014, 3.4, "lin"), (SHAKE, 3.4)) if t < SHAKE else keys(t, (SHAKE, 3.4), (PUSH, 3.6), (BREAK, TIP, "in")) + (1 - ease(t, PUSH, BREAK)) * 1.3 * math.sin((t - SHAKE) * 2 * PI * 15); stand(a if t < BREAK else TIP); rub.set(t)
        if t < BREAK:
            for o, m in zip(parts, whole): o.matrix_world = tip(a) @ m
        dust.set(t); lamp.set(keys(t, (HIT - .01, .10), (HIT + .02, 1, "out"), (5.4, .75)))
        for o, v_, i in chips: x = max(0, t - HIT); o.hide_render = t < HIT; o.location = tuple(np.maximum(touch + [-.05, -.45, 0] + v_ * x - [0, 0, 6.5 * x * x], [-99, -99, .03])); o.rotation_euler = (x * 9 + i, x * 13 * (-1) ** i, i)
        # he: the pose of the picture before; then down, both hands on his cap
        k_ = keys(t, (BREAK + .03, 0), (BREAK + .16, 1, "out")); tr = .012 * math.sin(t * 58) * (1 - .4 * k_); fl = keys(t, (HIT, 0), (HIT + .05, 1, "out"), (HIT + .2, .3)); hz = 1.40 - .05 * fl
        f.pose(at=(FX + tr, FY - .06 * k_), yaw=keys(t, (4.45, -6), (4.7, 4)), lean=-6 + 16 * k_, low=.04 + .05 * fl + .24 * k_, head=keys(t, (4.45, (-4, 2, 6)), (4.60, (14, -24, 0), "out"), (BREAK, (10, -26, 2)), (BREAK + .14, (2, 22, 0), "out"), (5.62, (2, 20, 0)), (5.78, (16, -6, 4))))
        M = np.array(f.head.matrix_world); cap_ = [M[:3, :3] @ V(sg * .21, -.12, .615) + M[:3, 3] for sg in (1, -1)]
        f.pose(hand_l=blend(((FX + .78, FY + .30, hz + .06), (0, 1, 0), (.75, .1, .75)), (tuple(cap_[0]), (-.35, .1, -1), (-.8, .2, .15)), k_), hand_r=blend(((FX - .68, FY + .30, hz), (0, 1, 0), (-.80, .1, .62)), (tuple(cap_[1]), (.35, .1, -1), (.8, .2, .15)), k_), elbow_l=(.9, -.4, -.4 + .5 * k_), elbow_r=(-.9, -.4, -.4 + .5 * k_), foot_l=(FX + .26, FY - .24, 22, 0, 0), foot_r=(FX - .26, FY - .20, -26, 0, 0))
        f.face(look=keys(t, (4.45, (.05, .06)), (4.56, (.45, .95)), (5.70, (.45, .95))), wide=1.12, pupil=.5, lid=keys(t, (BREAK + .02, 0), (BREAK + .08, 1), (5.60, 1), (5.68, 0)), low=keys(t, (4.45, .24), (4.55, 0), (BREAK + .02, 0), (BREAK + .08, .7), (5.60, .7), (5.68, 0)), brow=keys(t, (4.45, (1.4, 1.25)), (BREAK, (1.7, 1.25)), (BREAK + .08, (-.6, .4)), (5.60, (-.6, .4)), (5.70, (1.6, 1.25))), mouth="grin" if t < 4.55 else "wobble" if t < HIT else "oh" if t < BREAK + .04 else "grimace" if t < 5.64 else "wobble", drops=3, slide=keys(t, (4.45, .1), (5.91, .9, "lin")))
        # her finger: back, down onto the stone, rest, push, and on through
        d = unit(V(.78, -.50, -.40)); palm = unit(V(.35, -.10, -.9)); back = keys(t, (4.45, .60), (4.80, 1.15, "io"), (4.85, 1.17), (HIT, 0, "in")); up_ = keys(t, (4.45, .70), (4.80, 1.05), (4.85, 1.05), (HIT, 0, "in")); go = keys(t, (BREAK, 0), (5.36, 1, "out")); at_ = V(tuple(tip(min(a, TIP)) @ Vector(touch))) if t < BREAK else V(tuple(tip(TIP) @ Vector(touch))) + V(.80, -.10, -.26) * go + V(-.10, 0, .22) * ease(t, 5.44, 5.85)
        tip_ = at_ - d * back + V(0, 0, .55) * up_; push = keys(t, (PUSH, 0), (5.36, 1, "io"))
        tilt = keys(t, (4.45, .5), (4.82, .35), (HIT, 1.1, "in"))
        w.pose(at=(-.05, 2.85), yaw=-4 + 5 * push, lean=26 + 8 * tilt + 4 * push, low=.04, head=(-10 - 6 * tilt + 4 * push, 18 + 6 * tilt + 5 * keys(t, (5.18, 0), (5.36, 1)), keys(t, (4.45, -2), (4.72, 7), (HIT, 2, "in"), (5.02, 2), (5.30, -6), (5.62, -3))), hand_r=w.poke("r", tuple(tip_), tuple(palm), tuple(d)), grip_r="poke", elbow_r=ELBOW)
        hold = V(.98, .55, 3.72 + .10 * keys(t, (HIT, 0), (HIT + .10, 1, "out"), (5.5, .4))); w.pose(hand_l=(tuple(hold), (-.75, -.55, .1), (-.55, .75, .10)), grip_l="grip"); sign.location = tuple(hold + [-.03, -.16, 0]); sign.rotation_euler = (.10, keys(t, (4.45, .10), (HIT, .04), (HIT + .10, .16, "out"), (5.5, .08)), -.16)
        w.face(lid=keys(t, (4.45, .30), (4.56, .30), (4.60, 1.0), (4.64, 1.0), (4.69, .36), (HIT, .50), (5.60, .42)), low=keys(t, (4.60, .1), (4.75, .45), (5.91, .40)), look=keys(t, (4.45, (-.55, -.55)), (4.70, (-.70, -.35)), (5.19, (-.55, -.50)), (5.42, (-.20, -.85)), (5.56, (-.20, -.85)), (5.66, (-.75, -.75))), wide=1.06,
               brow=keys(t, (4.45, (-.5, -.5)), (4.75, (-1.0, -.85)), (BREAK, (-1.1, -.9)), (5.45, (-.7, -.7)), (5.75, (-.5, -.6))), mouth="flat" if t < 4.74 else "grimace" if HIT - .10 <= t < BREAK else "smug")
    return frame


@sound
def stone_crack():
    r = np.random.default_rng(21); t = _t(.45); y = _band(r.normal(size=len(t)), 250, 5200) * np.exp(-t * 34) + .5 * np.sin(2 * PI * 92 * t) * np.exp(-t * 20)
    for q in (.05, .085, .12, .17, .235, .30): i = int(q * SR); z = _band(r.normal(size=len(t)), 400, 3800) * np.exp(-t * 60) * r.uniform(.2, .5); y[i:] += z[:len(y) - i]
    return y
@sound
def stone_knock(): t = _t(.16); return np.sin(2 * PI * 210 * t) * np.exp(-t * 60) + .6 * np.sin(2 * PI * 118 * t) * np.exp(-t * 38) + .5 * _band(np.random.default_rng(23).normal(size=len(t)), 500, 4000) * np.exp(-t * 90)
@sound
def rumble():   # the blocks hit the lawn
    r = np.random.default_rng(22); t = _t(.9); f = 38 + 40 * np.exp(-t * 14); return np.sin(2 * PI * np.cumsum(f) / SR) * np.exp(-t * 5.5) * np.minimum(t / .006, 1) + .45 * _band(r.normal(size=len(t)), 80, 900) * np.exp(-t * 9) + .12 * _band(r.normal(size=len(t)), 900, 5000) * np.exp(-t * 5)


cues(4, (4.80, "whoosh", -9), (4.98, "stone_knock", -1), (5.17, "stone_crack", -2), (5.50, "rumble", -4))
