"""Pictures 1 to 4 of the castle film: he shoves the last bale into the last hole; the whole thing at once; the council woman walks past; what he is afraid of.
    taskset -c 0,1 python3 src/castle_film.py render castle_shots_open --shots 1,2,3,4 --threads 2
"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from castle_base import *
from castle_film import shot, cues, sound, SR, _t, _band, _grains
import castle_people as P


def small_bale(x, y, turn_=.3, size=.62): bale((x, y, .21 * size + float(ground_z(x, y)) + .02), (.03, -.02, turn_), 2, size=size)


@shot(1, 0.0, 1.36, 1.36, boxes=((0, .18, 1, .73), (.52, .03, .74, .155)))
def last_bale():
    """He is caught with the last bale in his arms, never looks away for long, and shoves it home (0.74, on the word castle). The window goes dark."""
    yard("hidden", gap=(*GAP, 2, 2)); b = bale((0, 0, 0), kind=1, size=(1.17, .99, 1.08)); f = Farmer()
    small_bale(-.50, -4.02, .45, .56); loose_straw([(-.3, -1.5, .7, .25, 420), (.5, -2.1, .8, .5, 420), (.1, -3.4, .7, .5, 260)], z=.035)
    grass(CAM1[:2], aim=PI / 2, angle=24, holes=((-6, 6, -.95, 4),), flowers=26, clear=((-.50, -4.02, .46),))
    home, start = np.array([-.605, WALL_Y - .03, BH * 2.5]), np.array([-.05, -1.31, 1.07]); HOME = .74   # on the word castle
    fall = Falling([(-.10, (-.50, -1.50, 1.42), (.42, .16, .34), (-.4, -.3, 2.4), (1.6, .5, 1.4), 90), (.34, (-.35, -1.05, 1.25), (.25, .06, .2), (-.1, -.9, .5), (.6, .4, .6), 50), (HOME, (-.6, -1.02, 1.26), (.5, .03, .22), (0, -5.0, 2.2), (3.0, 2.2, 2.0), 120), (HOME, (-.1, -.92, 1.96), (.75, .1, .02), (0, -1.6, 2.2), (1.0, 1.2, 1.4), 90)], last=.05, thick=1.7)
    K.camera(CAM1, AIM1, LENS1, focus=(.45, -1.75, 1.7), fstop=3.2)

    def frame(t):
        wave_flags(t)
        # the bale: pulled back a little, pushed in, hits, gives a little
        u = keys(t, (.0, 0), (.24, -.17), (HOME, 1.045, "in"), (.84, .985), (.95, 1.0)); a = math.radians(46 * (1 - max(u, -.17)) if u < 1 else 0); s = math.radians(17 * (1 - min(max(u, 0) * 1.15, 1))); c = start + (home - start) * np.array([u, u, ease(u, 0, .75)])
        b.location, b.rotation_euler = c, (PI / 2, s, -a); go = np.array([-math.cos(a) * math.cos(s), math.sin(a) * math.cos(s), math.sin(s)]); q = np.array([math.sin(a), math.cos(a), 0]); up = np.cross(q, go); up *= np.sign(up[2]); P = lambda l, d, h: c - go * l - q * d + up * h   # a point on the bale: towards him, towards us, up
        # hands: first behind the bale, at the end flat on its front
        k = ease(t, .42, .64); lift = math.sin(PI * k) * .07
        hl = [(P(.49, .15, -.07), go, up * .45 - q * .9), (P(.30, .235, -.06), q, up * .8 - go * -.6)]; hr = [(P(.26, -.02, .245), -up * .9 + go * .4, go - q * .35), (P(.02, .235, .06), q, up * .85 + go * .5)]
        mixh = lambda h: tuple(tuple(np.asarray(x) * (1 - k) + np.asarray(y) * k - (q * lift if i == 0 else 0)) for i, (x, y) in enumerate(zip(*h)))
        w = keys(t, (.0, 0), (.24, -.22), (HOME, 1.0, "in"), (.86, .93), (1.0, .95)); body = np.array([.76, -2.12]) + np.array([-.56, .37]) * w
        yaw = 224 + 0 * w
        look = keys(t, (.0, (.02, .04)), (.05, (.02, .04)), (.12, (-.80, -.25)), (.54, (-.80, -.10)), (.66, (.05, .05)), (1.13, (.05, .05)), (1.19, (.80, .05)))   # caught, shoves, looks at us; after the blink: did anybody see that?
        head = keys(t, (.0, (-12, 0, 4)), (.08, (-12, 0, 4)), (.27, (-44, 8, 8)), (.56, (-44, 10, 9)), (.84, (-10, -3, 3), "over"), (1.10, (-10, -2, 3)))
        f.pose(at=tuple(body), yaw=yaw, lean=keys(t, (.0, 20), (.24, 9), (HOME, 33, "in"), (.88, 27), (1.0, 28)), low=keys(t, (.0, .04), (.24, .13), (HOME, .05), (.88, .03), (1.06, .03), (1.30, .07)), look_at=CAM1, head=head, hand_l=mixh(hl), hand_r=mixh(hr),
               foot_l=(*keys(t, (.32, (.60, -1.86)), (.60, (.30, -1.58))), yaw + 6, .10 * math.sin(PI * ease(t, .32, .60, 'lin')), 0), foot_r=(0.97 - .19 * ease(t, .42, .76), -2.33 + .12 * ease(t, .42, .76), yaw - 10, 0, 30 + 14 * max(0, w)))
        f.face(look=look, wide=keys(t, (.0, .98), (.22, .94), (.64, .94), (.80, 1.04), (1.10, 1.0)), pupil=.62, lid=keys(t, (.0, .06), (.22, .22), (.60, .24), (.70, .05), (1.08, .10), (1.15, 1.0), (1.24, .12)), brow=keys(t, (.0, (.8, .75)), (.22, (-.3, -.3)), (.60, (-.4, -.4)), (.76, (1.0, .9)), (1.10, (.8, .8))), mouth="clench", drops=2)
        fall.set(t)
    return frame


cues(1, (.02, "straw_rustle", -9), (.10, "straw_push", -4), (.74, "bale_thud", 0), (.82, "straw_rustle", -12))


@shot(2, 1.36, 2.89, 2.05, push=.02, boxes=((0, .28, 1, .705), (.56, .0, .82, .15)), alive=((.56, .0, .82, .15), (.32, .33, .57, .50)))
def nobody_will_notice():
    """The whole thing at once: a castle in a straw box. He drops his elbow on two bales, crosses his boots and looks the other way."""
    cam, aim = (.09, -9.2, 1.50), (.09, -1.5, .92); yard("hidden", "wide", bay_window=False); f = Farmer(); X, Y = -.36, -2.95; g = float(ground_z(X, Y))
    for z, e in ((.235, .06), (.705, -.10)): bale((X - .74, Y - .02, g + z), (0, 0, PI / 2 + e), int(z * 5), size=(.86, 1.12, 1.12))
    loose_straw([(-.6, -3.2, 1.6, .5, 900), (.8, -3.6, 1.3, .8, 300)], z=.035); small_bale(.98, -6.35, -.5, .56); pitchfork((.86, -1.76, .60), (0, -1.36, 1.75)); K.camera(cam, aim, 34, focus=(X, Y, 1.6), fstop=3.2)
    grass(cam[:2], aim=PI / 2, angle=24, holes=((-8, 8, -1.4, 6),), flowers=26, clear=((.98, -6.35, .45), (X - .74, Y, .6)))
    fall = Falling([(1.62, (X - .72, Y - .1, 1.0), (.25, .2, .03), (0, -.4, .9), (.7, .5, .5), 46), (1.05, (.2, -1.5, 2.2), (1.4, .1, .2), (0, -.3, 0), (.2, .2, .2), 40)], seed=8, last=.1, thick=1.6, sink=(2.0, 3.0))
    top = g + .95

    def frame(t):
        wave_flags(t); d = ease(t, 1.38, 1.62, "in"); s = keys(t, (1.62, 0), (1.70, 1), (1.88, 0)); c = ease(t, 1.50, 1.86)   # elbow lands at 1.62, body gives a little, boots cross
        lean = keys(t, (1.36, 3), (1.62, 17, "in"), (1.72, 21), (1.92, 18)); f.pose(at=(X + .10 * (1 - d), Y), yaw=4, side=lean, lean=2, low=.03 + .03 * s, head=keys(t, (1.36, (-22, -2, 0)), (1.60, (-12, 0, -4)), (2.05, (24, -3, 7))),
               hand_r=blend(((X - .50, Y - .30, top + .20), (.1, -.2, -1), (-.5, -.8, .1)), ((X - .62, Y - .36, top + .035), (0, .1, -1), (.25, -.9, -.12)), d), elbow_r=(-1.2, .5, -.8), hand_l=((X + .36 - .04 * d, Y - .20, .84 + .06 * d + .02 * s), (-.9, .45, .1), (-.25, -.45, -.85)), elbow_l=(1, .35, .25),
               foot_r=(X - .06, Y + .02, -8, 0, 0), foot_l=(*keys(t, (1.50, (X + .30, Y - .05)), (1.86, (X - .15, Y - .24))), 14 - 34 * c, .10 * math.sin(PI * c), 14 * c))
        whistling = 2.20 <= t < 2.42 or 2.46 <= t < 2.80   # two notes, nobody here but me
        f.face(look=keys(t, (1.36, (0, .05)), (1.72, (0, .05)), (1.86, (.85, .25)), (2.05, (.85, .30)), (2.20, (.85, .30)), (2.30, (.85, .75)), (2.62, (.85, .75)), (2.72, (-.75, .0))), wide=.95, pupil=.72, lid=keys(t, (1.36, .06), (1.66, .06), (1.80, .55), (1.92, .30)), brow=keys(t, (1.36, (.6, .6)), (1.80, (.7, .1)), (2.18, (.7, .1)), (2.28, (1.3, .2))), mouth="clench" if t < 1.68 else "oh" if whistling else "smirk", drops=1); fall.set(t)
    return frame


cues(2, (1.62, "bale_thud", -7), (1.72, "boot_scuff", -8), (2.22, "whistle", -11))


def feet(s, L=.52):
    """Walking: how far in front of the body the two feet are and how high, after s metres. -> ((forward, up, heel), (forward, up, heel))"""
    out = []
    for ph in (0, .5):
        u = (s / (2 * L) + ph) % 1; v = max(0, u - .5) * 2; out.append((L / 2 - 2 * L * u if u < .5 else -L / 2 + L * v, .09 * math.sin(PI * v), 26 * math.sin(PI * v) * (1 - v) + 14 * ease(u, .3, .5) * (u < .5)))
    return out


def lane(y0=.45, y1=2.7):   # gravel lane behind the gate
    N = Nodes("gravel"); v = attr(N, "rest"); a, b, c = noise(N, v, 2, 4), noise(N, v, 60, 4), noise(N, v, 170, 2); k = mix(N, a, rgb("#a39a88"), rgb("#c2b8a2")); k = tint(N, k, b, .55, 1.35); k = tint(N, k, c, .7, 1.3); m = N.done(N.n("BsdfPrincipled", {"Base Color": k, "Roughness": .95, "Normal": bump(N, b, .8, .02)}))
    x, y = np.meshgrid(np.linspace(-9, 9, 120), np.linspace(y0, y1, 24), indexing="ij"); i, j = np.meshgrid(np.arange(119), np.arange(23), indexing="ij"); k = (i * 24 + j).ravel(); mesh("lane", np.stack([x, y, ground_z(x, y) + .02], -1).reshape(-1, 3), np.stack([k, k + 24, k + 25, k + 1], 1).astype(np.int32), m)


@shot(3, 2.89, 4.45, 4.10, push=.025, at=(.55, .36))
def the_council():
    """Behind his back: he peeps over three rows of bales. A tall woman in a council vest strolls along the lane, eating. She turns her head (3.70); his cap is gone (3.87)."""
    cam, aim = (.05, -7.3, 2.62), (.05, .6, 1.40); sky(**{**SUN, "zoom": 3.2, "turn": .4}); ground(); countryside(hedge=((-7, 3.6), (7, 3.5)), hedge_h=1.3, trees=((-5.4, 21, 5.5, 4.4), (-3.6, 38, 5.0, 5.0), (6.4, 25, 6, 5.0)))
    countryside(hedge=((-12, 25), (-2, 29), (14, 27)), hedge_h=1.5, trees=((4.4, 44, 4.5, 4.5),), seed=7)
    bale_wall(-3.2, 3.2, rows=3, y=-2.55, L=BL, W=.55, H=BH, old=(.2, .7), ends=.12, seed=6); P.gate(2.7, 0.0, 1.22, .10); lane(); f = Farmer(); w = P.Council(); sw, _ = P.sandwich()
    loose_straw([(-.4, -3.1, 1.2, .3, 500), (.5, -3.9, .8, .5, 260)], z=.035); small_bale(.78, -4.35, .5, .62); grass(cam[:2], aim=PI / 2, angle=22, holes=((-8, 8, -2.85, -2.2), (-9, 9, .4, 2.75)), flowers=14, clear=((.78, -4.35, .5),))
    fall = Falling([(3.86, (-.42, -2.72, 1.50), (.30, .12, .04), (0, -.5, 1.6), (1.0, .5, .7), 90)], seed=5, last=.06, thick=1.6); K.camera(cam, aim, 58, focus=(.2, .9, 1.8), fstop=5.6)

    def frame(t):
        # she strolls from right to left, stops, looks round
        s = keys(t, (2.80, 0), (3.52, .80, "lin"), (3.74, .96, "out")); x = 1.22 - s; go = ease(t, 3.50, 3.76); look = ease(t, 3.62, 3.80, "out"); yaw = -74 + 40 * go; L_, R_ = feet(s); stop = 1 - go
        foot = lambda q, sg: (x - q[0] * stop - sg * .10 * go * .6, .95 - sg * .09 * stop + .05 * sg * go, yaw + sg * 10, q[1] * stop, q[2] * stop)
        chew = .006 * math.sin(t * 21) * (1 - look); at = (x, .95 + 0 * t); yr = math.radians(yaw); fw = np.array([math.sin(yr), -math.cos(yr)]); side = np.array([-fw[1], fw[0]])   # side = towards her left
        h = np.array(at) + fw * (.40 - .02 * look) - side * .10; w.pose(at=at, yaw=yaw, z=.016 * abs(math.cos(PI * s / .52)) * stop, lean=3 * stop - 2 * look, side=2.2 * math.sin(PI * s / .52) * stop, head=(lerp(-6, 30, look) + 0, lerp(4, -4, look), 5 * look), foot_l=foot(L_, 1), foot_r=foot(R_, -1), hand_l=None)
        P.hand_with_sandwich(w, sw, (*h, 1.60 - .10 * look + chew), "r", big=1.35)
        w.face(low=.22, lid=keys(t, (3.60, .45), (3.80, .26), (4.02, .34)), look=(lerp(-.2, .15, look), lerp(-.3, -.1, look)), brow=keys(t, (3.62, (-.1, 0)), (3.84, (1.5, .1))), mouth="smug" if look < .4 else "flat")
        # he: a slow peep, then gone
        up = keys(t, (2.80, .0), (3.45, 1.0), (3.84, 1.0), (3.98, -1.0, "in"), (4.10, -.90)); d = max(0, -up); f.pose(at=(-.36, -3.52 - .10 * d), yaw=180, lean=38 - 6 * max(up, 0) + 30 * d, low=.24 - .10 * max(up, 0) + .16 * d, head=(keys(t, (2.89, 4), (3.6, -16)), 26 * (1 - d) - 34 + 30 * d, 0),
               hand_l=((-.74, -2.80, 1.475 - .10 * d), (0, .1, -1), (.1, 1, -.05)), hand_r=((.0, -2.80, 1.475 - .10 * d), (0, .1, -1), (-.1, 1, -.05)), foot_l=(-.64, -3.66, 170, 0, 0), foot_r=(-.08, -3.66, 190, 0, 0)); f.face(mouth="flat"); fall.set(t)
    return frame


@sound
def gravel(): t = _t(.24); return _grains(.20, 160, lambda x: math.sin(PI * x) ** .8, 700, 7000, 11, (.003, .014)) + .25 * _band(np.random.default_rng(12).normal(size=int(SR * .25)), 200, 900) * np.interp(_t(.25), [0, .03, .22, .25], [0, .5, 0, 0])


cues(3, (2.98, "gravel", -8), (3.42, "gravel", -9), (3.70, "gravel", -10), (3.86, "straw_rustle", -4))


@shot(4, 4.45, 5.91, 5.91)   # to the last frame: stones are still in the air
def the_giant():
    """What he is afraid of: the same woman as big as a house, still with her sandwich. One bored finger flicks the top off the left tower (5.12, on "tear")."""
    k = 3.6; cam, aim = (.10, -6.9, .95), (.10, 0, 1.90); c = yard("open", gun=False, straw=False); top = break_tower(c, 2.0); w = P.Council(size=k); sw, _ = P.sandwich(); xl = CASTLE["x"][0]; home = V(top["home"])
    rig = empty((0, 0, 0)); gun_deck(0, 0, 0, parent=rig); cannon((-.06, -.06, .115 + .292 * 1.12), (-.12, 0, 1.70), 1.12, parent=rig); gun0 = V(xl, .16, CASTLE["h"][0] + .61)
    r = np.random.RandomState(3); n = 54; start = np.c_[xl + r.uniform(-.45, .5, n), r.uniform(-.30, .7, n), 2.0 + r.uniform(-.12, .30, n)]; v = np.c_[r.normal(-1.9, 1.5, n), r.normal(-1.0, 1.0, n), r.uniform(.2, 4.2, n)]; size = np.where(r.rand(n) < .3, r.uniform(.10, .19, n), r.uniform(.03, .08, n)); spin = r.normal(size=(n, 3)) * 9
    chips = [stone_piece((q * 1.4, q, q * .8), (0, 0, -5), c=STONE[i % 6], bev=float(q) * .12) for i, q in enumerate(size)]; loose_straw([(-.6, -2.2, 1.4, .5, 220)], z=.035); small_bale(.85, -3.9, -.4, .62); grass(cam[:2], aim=PI / 2, angle=27, holes=((-2.2, 2.2, -.1, 4),), flowers=24, clear=((.85, -3.9, .5),))
    K.camera(cam, aim, 30, focus=(0, 0, 2.6), fstop=8); HIT = 5.12; dust = Dust([(HIT, (xl + .1, 0, 2.05), (.28, .25, .10), (-2.4, -.6, .8), (1.6, .8, 1.0), 15, .46)], life=.95)

    def frame(t):
        wave_flags(t); q = max(0, t - HIT); a = math.radians(0)
        top.location = home + V(-4.3 * q, -.3 * q, 1.9 * q - 4.9 * q * q); top.rotation_euler = (0, -(2.0 * q + 2.2 * q * q), .3 * q); rig.location = gun0 + V(-3.0 * q, -.5 * q, 3.4 * q - 4.9 * q * q); rig.rotation_euler = (.5 * q, -3.4 * q, .8 * q)
        for i, o in enumerate(chips):
            p = start[i] + v[i] * q + [0, 0, -4.9 * q * q]; g = float(ground_z(p[0], p[1])) + size[i] * .4; land = p[2] < g
            if land: z0 = start[i][2] - g; tl = (v[i][2] + math.sqrt(v[i][2] ** 2 + 19.6 * z0)) / 9.8; p = start[i] + v[i] * tl; p[2] = g; o.rotation_euler = tuple(spin[i] * tl)
            else: o.rotation_euler = tuple(spin[i] * q)
            o.location = tuple(p); o.hide_render = q <= 0
        dust.set(t)
        # her hand comes in over the roof, the finger waits behind the thumb, then snaps out to the left
        near = keys(t, (4.45, .20), (4.90, 1.0, "out")); wind = ease(t, 4.92, 5.05); hit = ease(t, 5.08, 5.12, "lin"); H = w.J["hand"] * k; d = unit(V(-1, -.12, -.34 + .16 * hit)); palm = unit(V(-.12, 1, .0)); wrist = V(.58 + .16 * wind - .47 * hit + .9 * (1 - near), .20, 3.16 + .05 * wind + 1.0 * (1 - near))
        tilt = keys(t, (4.45, 0), (4.92, 1, "out")); w.pose(at=(.42, 3.75), yaw=0, lean=13 + 16 * tilt, low=.10, head=(-14 - 8 * tilt, 12 + 6 * tilt, 5 * tilt), hand_l=(tuple(wrist + d * .088 * H + palm * .038 * H), tuple(palm), tuple(d)), grip_l="grip" if hit < .5 else "point", elbow_l=(1, .1, .25))
        P.hand_with_sandwich(w, sw, (-1.25, 1.75, 5.15), "r", big=1.35); w.face(lid=keys(t, (4.45, .42), (5.30, .42), (5.42, .60)), look=(-.55, -.55), brow=(-.3, 0), mouth="flat")
    return frame


@sound
def stone_crack():
    r = np.random.default_rng(21); t = _t(.45); y = _band(r.normal(size=len(t)), 250, 5200) * np.exp(-t * 34) + .5 * np.sin(2 * PI * 92 * t) * np.exp(-t * 20)
    for q in (.05, .085, .12, .17, .235, .30): i = int(q * SR); z = _band(r.normal(size=len(t)), 400, 3800) * np.exp(-t * 60) * r.uniform(.2, .5); y[i:] += z[:len(y) - i]
    return y
@sound
def far_boom():   # a tower lands somewhere behind the camera
    r = np.random.default_rng(22); t = _t(.9); f = 38 + 40 * np.exp(-t * 14); return np.sin(2 * PI * np.cumsum(f) / SR) * np.exp(-t * 5.5) * np.minimum(t / .006, 1) + .45 * _band(r.normal(size=len(t)), 80, 900) * np.exp(-t * 9) + .12 * _band(r.normal(size=len(t)), 900, 5000) * np.exp(-t * 5)


cues(4, (4.50, "whoosh", -9), (5.12, "stone_crack", 1), (5.58, "far_boom", -1))
