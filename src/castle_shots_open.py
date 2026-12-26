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


@shot(1, 0.0, 1.36, 1.36)
def last_bale():
    """A haystack with battlements, a cannon and a chimney. He is caught with the last bale in his arms, in front of the last lit window, grins at us and shoves it home (0.74, on the word castle)."""
    yard("buried", gap=(*GAP, 2, 2)); b = bale((0, 0, 0), kind=1, size=(1.17, .99, 1.08)); f = Farmer()
    small_bale(.06, -3.24, .5, .62); pitchfork((1.42, -1.42, .86), (0, -1.30, 1.9)); loose_straw([(-.2, -1.6, .8, .25, 420), (.6, -2.3, .7, .4, 320), (.5, -3.4, .7, .5, 260)], z=.035)
    grass(CAM1[:2], aim=PI / 2 + .16, angle=30, holes=((-2.1, 2.1, -.6, 2.4),), flowers=26, clear=((.06, -3.24, .46),), far=30)
    home, start = np.array([-.605, WALL_Y - .03, BH * 2.5]), np.array([-.05, -1.31, 1.07]); HOME = .74   # on the word castle
    fall = Falling([(-.10, (-.50, -1.50, 1.42), (.42, .16, .34), (-.4, -.3, 2.4), (1.6, .5, 1.4), 70), (.34, (-.35, -1.05, 1.25), (.25, .06, .2), (-.1, -.9, .5), (.6, .4, .6), 50), (HOME, (-.6, -1.02, 1.26), (.5, .03, .22), (0, -4.0, 2.0), (2.4, 1.8, 1.6), 100), (HOME + .03, (-.1, -.95, 2.50), (1.0, .1, .02), (0, -1.2, 1.2), (.6, .7, .8), 130)], last=.06, thick=1.7)
    K.camera(CAM1, AIM1, LENS1, focus=(.45, -1.75, 1.7), fstop=5.0); gun = bpy.data.objects["cannon"]; e0 = tuple(gun.rotation_euler)

    def frame(t):
        wave_flags(t); q = max(0, t - HOME - .02); gun.rotation_euler = (e0[0] + .10 * math.exp(-q * 7) * math.sin(q * 38) * (q > 0), e0[1], e0[2])   # the knock goes through the whole stack: the cannon nods
        # the bale: pulled back a little, pushed in, hits, gives a little
        u = keys(t, (.0, 0), (.24, -.17), (HOME, 1.045, "in"), (.84, .985), (.95, 1.0)); a = math.radians(46 * (1 - max(u, -.17)) if u < 1 else 0); s = math.radians(17 * (1 - min(max(u, 0) * 1.15, 1))); c = start + (home - start) * np.array([u, u, ease(u, 0, .75)])
        b.location, b.rotation_euler = c, (PI / 2, s, -a); go = np.array([-math.cos(a) * math.cos(s), math.sin(a) * math.cos(s), math.sin(s)]); q = np.array([math.sin(a), math.cos(a), 0]); up = np.cross(q, go); up *= np.sign(up[2]); P = lambda l, d, h: c - go * l - q * d + up * h   # a point on the bale: towards him, towards us, up
        # hands: first behind the bale, at the end flat on its front
        k = ease(t, .42, .64); lift = math.sin(PI * k) * .07
        hl = [(P(.49, .15, -.07), go, up * .45 - q * .9), (P(.30, .235, -.06), q, up * .8 - go * -.6)]; hr = [(P(.26, -.02, .245), -up * .9 + go * .4, go - q * .35), (P(.02, .235, .06), q, up * .85 + go * .5)]
        mixh = lambda h: tuple(tuple(np.asarray(x) * (1 - k) + np.asarray(y) * k - (q * lift if i == 0 else 0)) for i, (x, y) in enumerate(zip(*h)))
        w = keys(t, (.0, 0), (.24, -.16), (HOME, 1.0, "in"), (.86, .93), (1.0, .95)); body = np.array([.76, -2.12]) + np.array([-.50, .37]) * w
        yaw = 224
        look = keys(t, (.0, (.05, .04)), (.10, (.05, .04)), (.18, (-.80, -.10)), (.50, (-.80, -.05)), (.62, (.05, .05)), (1.13, (.05, .05)), (1.19, (.85, .05)))   # caught, shoves, looks at us; after the blink: did anybody see that?
        head = keys(t, (.0, (-12, 0, 5)), (.10, (-12, 0, 5)), (.27, (-40, 6, 8)), (.52, (-40, 8, 9)), (.80, (-8, -3, 4), "over"), (1.10, (-8, -2, 4)), (1.24, (6, -2, 2)))
        f.pose(at=tuple(body), yaw=yaw, lean=keys(t, (.0, 20), (.24, 9), (HOME, 33, "in"), (.88, 27), (1.0, 28)), low=keys(t, (.0, .04), (.24, .13), (HOME, .05), (.88, .03), (1.06, .03), (1.30, .07)), look_at=CAM1, head=head, hand_l=mixh(hl), hand_r=mixh(hr),
               foot_l=(*keys(t, (.32, (.60, -1.86)), (.60, (.30, -1.58))), yaw + 6, .10 * math.sin(PI * ease(t, .32, .60, 'lin')), 0), foot_r=(0.97 - .19 * ease(t, .42, .76), -2.33 + .12 * ease(t, .42, .76), yaw - 10, 0, 30 + 14 * max(0, w)))
        f.face(look=look, wide=keys(t, (.0, 1.0), (.22, .94), (.64, .94), (.80, 1.06), (1.10, 1.0)), pupil=.62, lid=keys(t, (.0, .10), (.22, .24), (.60, .24), (.70, .05), (1.08, .12), (1.15, 1.0), (1.24, .16)), low=keys(t, (.0, .12), (.22, .30), (.62, .30), (.76, .10)), brow=keys(t, (.0, (.9, 1.15)), (.22, (.1, .7)), (.60, (.1, .7)), (.76, (1.15, 1.2)), (1.10, (.9, 1.1))),
               mouth="grin" if t < .13 or t >= .64 else "clench", drops=3, slide=keys(t, (.0, .0), (1.36, .75, "lin")))
        fall.set(t)
    return frame


cues(1, (.02, "straw_rustle", -9), (.10, "straw_push", -4), (.74, "bale_thud", 0), (.82, "straw_rustle", -12))


@shot(2, 1.36, 2.89, 2.89)
def nobody_will_notice():
    """Low and close, from the other side. He drops his elbow on two bales, very casual (1.56). The knock is too much for the stack: over his head the bale on the cannon slides off, falls down in front of us (2.36). He does not move, only his eyes: to the bale, up to the cannon, to us."""
    X, Y = -.36, -2.35; yard("buried", cover=False); f = Farmer(); g = float(ground_z(X, Y)); c0, c1, a0, a1 = V(-1.50, -5.95, .85), V(-1.30, -5.30, .95), V(-.46, -1.0, 1.50), V(-.24, -1.0, 1.58)
    for z, e in ((.235, .06), (.705, -.10)): bale((X - .74, Y - .02, g + z), (0, 0, PI / 2 + e), int(z * 5), size=(.86, 1.12, 1.12))
    loose_straw([(-.6, -2.6, 1.4, .4, 700), (.4, -3.3, 1.0, .6, 300)], z=.035);  cam = K.camera(tuple(c0), tuple(a0), 32, focus=(X, Y, 1.6), fstop=5.0); gun = bpy.data.objects["cannon"]; e0 = tuple(gun.rotation_euler)
    small_bale(-.38, -4.10, .4, .60); grass(tuple(c0[:2]), aim=PI / 2 - .2, angle=34, holes=((-2.1, 2.1, -.6, 2.4),), flowers=26, clear=((-1.02, -3.42, .7), (-.38, -4.10, .5), (X - .74, Y, .6)), far=30)
    ELBOW, OFF, LAND = 1.56, 1.98, 2.36; s0 = V(SLIDER["at"]); b = bale(tuple(s0), SLIDER["e"], SLIDER["kind"], size=SLIDER["size"]); end = V(-1.02, -3.42, .0); end[2] = float(ground_z(*end[:2])) + .22; top = g + .95
    fall = Falling([(ELBOW, (X - .72, Y - .1, 1.0), (.25, .2, .03), (0, -.4, .9), (.7, .5, .5), 46), (1.70, (-1.5, -.45, 3.2), (.35, .12, .05), (0, -1.0, .3), (.4, .5, .5), 110), (1.92, (-1.5, -1.05, 2.6), (.35, .1, .1), (0, -1.0, .8), (.5, .5, .7), 90), (LAND, tuple(end), (.35, .2, .05), (0, -.6, 2.2), (1.6, 1.0, .9), 150)], seed=8, last=.12, thick=1.6, sink=(1.6, 2.8))

    def frame(t):
        wave_flags(t); u = ease(t, 1.36, 2.89, "lin"); u = u * (.6 + .4 * u); cam.location = tuple(c0 + (c1 - c0) * u); K.look(cam, tuple(a0 + (a1 - a0) * u))
        # the bale: creeps, tips over the edge of the stack, falls, bounces once and lies crooked
        if t < OFF: p = V(keys(t, (1.60, (0, 0, 0)), (1.80, (.0, -.46, -.16), "in"), (OFF, (.02, -1.06, -.72), "lin"))); e = V(keys(t, (1.60, (0, 0, 0)), (1.80, (.55, 0, .02)), (OFF, (1.35, .10, .10), "lin"))); b.location = tuple(s0 + p); b.rotation_euler = tuple(V(SLIDER["e"]) + e)
        else:
            p0 = s0 + V(.02, -1.06, -.72); x = (t - OFF) / (LAND - OFF)
            if x < 1: b.location = tuple(p0 * (1 - x) + end * x + [0, 0, .30 * x * (1 - x) + (.12 * x)]); b.rotation_euler = tuple(V(SLIDER["e"]) + V(1.35 + 1.75 * x, .10 + .10 * x, .10 + .25 * x))
            else: h = ease(t, LAND, LAND + .20, "lin"); r_ = 1 - ease(t, LAND, LAND + .24, "out"); b.location = (end[0], end[1] - .06 * (1 - r_), end[2] + .12 * r_ + .13 * math.sin(PI * h)); b.rotation_euler = tuple(V(SLIDER["e"]) + V(3.10 + (PI - 3.05) * (1 - r_), .20 * r_, .35 + .06 * (1 - r_)))
        q = max(0, t - 1.80); gun.rotation_euler = (e0[0] + .16 * math.exp(-q * 4.5) * math.sin(q * 24), e0[1], e0[2])   # without the weight the cannon rocks on its wheels
        # he
        d = ease(t, 1.38, ELBOW, "in"); s = keys(t, (ELBOW, 0), (1.64, 1), (1.80, 0)); c = ease(t, 1.46, 1.78); hop = keys(t, (LAND, 0), (LAND + .05, 1, "out"), (LAND + .20, 0)); lean = keys(t, (1.36, 3), (ELBOW, 17, "in"), (1.66, 21), (1.84, 18))
        f.pose(at=(X + .10 * (1 - d), Y), yaw=-8, side=lean, lean=2 - 3 * hop, low=.03 + .03 * s - .03 * hop, head=keys(t, (1.36, (-10, -2, 0)), (1.54, (-6, 0, -4)), (1.84, (22, -5, 7)), (2.04, (22, -5, 7)), (2.20, (-16, 2, 4), "out"), (2.40, (-16, 4, 3)), (2.54, (-14, -9, 6)), (2.66, (-14, -9, 6)), (2.78, (-9, -2, 5))),
               hand_r=blend(((X - .50, Y - .30, top + .20), (.1, -.2, -1), (-.5, -.8, .1)), ((X - .62, Y - .36, top + .035), (0, .1, -1), (.25, -.9, -.12)), d), elbow_r=(-1.2, .5, -.8), hand_l=((X + .36 - .04 * d, Y - .20, .84 + .06 * d + .02 * s), (-.9, .45, .1), (-.25, -.45, -.85)), elbow_l=(1, .35, .25),
               foot_r=(X - .06, Y + .02, -8, 0, 0), foot_l=(*keys(t, (1.46, (X + .30, Y - .05)), (1.78, (X - .15, Y - .24))), 14 - 34 * c, .10 * math.sin(PI * c), 14 * c))
        whistling = 1.76 <= t < 2.04
        f.face(look=keys(t, (1.36, (-.1, .0)), (1.62, (-.1, 0)), (1.76, (.85, .45)), (2.02, (.85, .45)), (2.10, (-.95, -.15)), (2.40, (-.95, -.55)), (2.50, (-.80, .95)), (2.68, (-.80, .95)), (2.75, (-.12, .02))), wide=keys(t, (1.36, .95), (2.05, .95), (2.12, 1.10), (2.89, 1.06)), pupil=keys(t, (2.02, .70), (2.12, .56)), lid=keys(t, (1.36, .14), (1.62, .14), (1.76, .40), (2.03, .36), (2.10, .02), (2.68, .02), (2.80, .16)), low=keys(t, (1.36, .1), (1.76, .22), (2.03, .22), (2.10, 0), (2.70, 0), (2.80, .16)),
               brow=keys(t, (1.36, (.6, .8)), (1.76, (1.1, .5)), (2.02, (1.1, .5)), (2.12, (1.35, 1.1)), (2.70, (1.35, 1.2)), (2.82, (1.0, 1.25))), mouth="grin" if t < 1.68 or t >= 2.72 else "oh" if whistling else "smirk" if t < 2.10 else "wobble", drops=3 if t > 2.05 else 2, slide=keys(t, (2.05, .1), (2.89, 1.0, "lin"))); fall.set(t)
    return frame


cues(2, (1.56, "bale_thud", -14), (1.66, "straw_rustle", -15), (1.78, "whistle", -18), (2.36, "bale_thud", -1), (2.42, "straw_rustle", -11))   # soft under the words "hide it in a": louder, and speech recognition loses "it"


def feet(s, L=.52):
    """Walking: how far in front of the body the two feet are and how high, after s metres. -> ((forward, up, heel), (forward, up, heel))"""
    out = []
    for ph in (0, .5):
        u = (s / (2 * L) + ph) % 1; v = max(0, u - .5) * 2; out.append((L / 2 - 2 * L * u if u < .5 else -L / 2 + L * v, .09 * math.sin(PI * v), 26 * math.sin(PI * v) * (1 - v) + 14 * ease(u, .3, .5) * (u < .5)))
    return out


def lane(y0=.45, y1=2.7, x0=-9, x1=9):   # gravel lane, two wheel tracks and a green strip of dust in the middle
    N = Nodes("gravel"); v = attr(N, "rest"); a, b, c = noise(N, v, 2, 4), noise(N, v, 60, 4), noise(N, v, 170, 2); k = mix(N, a, rgb("#8f8168"), rgb("#b8a888")); k = tint(N, k, b, .55, 1.35); k = tint(N, k, c, .7, 1.3); m = N.done(N.n("BsdfPrincipled", {"Base Color": k, "Roughness": .95, "Normal": bump(N, b, .8, .02)}))
    x, y = np.meshgrid(np.linspace(x0, x1, 120), np.linspace(y0, y1, 24), indexing="ij"); i, j = np.meshgrid(np.arange(119), np.arange(23), indexing="ij"); k = (i * 24 + j).ravel(); mesh("lane", np.stack([x, y, ground_z(x, y) + .02], -1).reshape(-1, 3), np.stack([k, k + 24, k + 25, k + 1], 1).astype(np.int32), m)


@shot(3, 2.89, 4.45, 4.45)
def the_council():
    """The corner of the haystack. He stands flat against it with his arms spread, as if a man could hide a cannon (bare since picture 2). A tall woman in a council jacket strolls up the lane behind the corner, eating. She stops and turns her head (3.72): he grins, swallows and slides slowly down the straw."""
    c0, c1, a0, a1 = V(-2.30, -5.75, 1.05), V(-2.26, -5.35, 1.08), V(-2.08, -.6, 1.64), V(-2.06, -.6, 1.60); yard("buried", cover=False); lane(1.1, 3.0, -16, 6); P.gate(2.7, 3.6, 1.22, -4.7); f = Farmer(); w = P.Council(); sw, _ = P.sandwich(); X, Y = -1.60, -1.40
    cam = K.camera(tuple(c0), tuple(a0), 37, focus=(X, Y, 1.6), fstop=5.0); loose_straw([(-1.6, -1.6, .8, .25, 420), (-1.9, -3.0, .8, .5, 260)], z=.035); small_bale(-2.42, -3.42, .35, .72)
    grass(tuple(c0[:2]), aim=PI / 2 + .05, angle=32, holes=((-2.1, 2.1, -.6, 2.4), (-16, 6, 1.45, 2.65)), flowers=40, clear=((-2.52, -3.30, .5),), far=40)
    fall = Falling([(3.03, (X, Y + .25, 2.15), (.55, .06, .25), (0, -.7, .4), (.6, .4, .5), 60), (3.95, (X, Y + .25, 1.75), (.40, .06, .10), (0, -.4, .5), (.5, .3, .5), 70), (4.10, (X, Y + .25, 1.45), (.40, .06, .10), (0, -.4, .5), (.5, .3, .5), 70)], seed=5, last=.12, thick=1.6)

    def frame(t):
        wave_flags(t); u = ease(t, 2.89, 4.45, "lin"); cam.location = tuple(c0 + (c1 - c0) * u); K.look(cam, tuple(a0 + (a1 - a0) * u))
        # she strolls from left to right, stops, looks round
        s = keys(t, (2.80, 0), (3.50, .50, "lin"), (3.74, .62, "out")); x = -3.48 + s; y = -.62; go = ease(t, 3.48, 3.76); look = ease(t, 3.58, 3.80, "out"); yaw = 78 - 34 * go; L_, R_ = feet(s); stop = 1 - go; yr = math.radians(yaw); fw = np.array([math.sin(yr), -math.cos(yr)]); side = np.array([-fw[1], fw[0]])
        foot = lambda q, sg: (x + fw[0] * q[0] * stop + side[0] * sg * .09, y + fw[1] * q[0] * stop + side[1] * sg * .09, yaw + sg * 8, q[1] * stop, q[2] * stop)
        chew = .006 * math.sin(t * 21); h = np.array([x, y]) + fw * (.42 + .02 * look) - side * (.10 + .14 * look); w.pose(at=(x, y), yaw=yaw, z=.016 * abs(math.cos(PI * s / .52)) * stop, lean=3 * stop, side=2.2 * math.sin(PI * s / .52) * stop, head=(lerp(4, -26, look), lerp(3, 5, look), -5 * look), foot_l=foot(L_, 1), foot_r=foot(R_, -1), hand_l=None)
        P.hand_with_sandwich(w, sw, (*h, 1.58 - .36 * look + chew * (1 - look)), "r", big=1.35)
        w.face(low=.22, lid=keys(t, (3.58, .45), (3.80, .20), (4.10, .36)), look=(lerp(-.1, .35, look), lerp(-.2, -.25, look)), brow=keys(t, (3.60, (-.1, 0)), (3.82, (1.5, .1))), mouth="smug" if look < .4 else "flat")
        # he: flat against the straw, listens, freezes, slides down
        d = keys(t, (3.90, 0), (4.34, 1, "io")); stiff = keys(t, (3.68, 0), (3.76, 1, "out")); br = .006 * math.sin(t * 15) * (1 - stiff); z = 1.42 - .10 * d; o = 1 - ease(t, 2.84, 3.04, "in"); bump_ = keys(t, (3.02, 0), (3.07, 1, "out"), (3.20, 0))   # he throws himself back against the straw
        f.pose(at=(X, Y - .10 * d - .20 * o), yaw=-6, lean=-5 - 3 * d + 13 * o - 3 * bump_, low=.02 + .30 * d - .02 * stiff * (1 - d) + br + .05 * o + .025 * bump_, head=keys(t, (2.89, (-24, 4, 3)), (3.62, (-30, 2, 4)), (3.74, (-34, -3, 0), "out"), (3.92, (-34, -3, 0)), (4.06, (-6, 0, 5)), (4.45, (-6, 2, 6))),
               hand_l=((X + .78 - .12 * o, Y + .36 - .62 * o, z + .06 - .12 * d - .22 * o), (0, 1, 0), (.75, .1, .75)), hand_r=((X - .74 + .12 * o, Y + .36 - .62 * o, z - .12 * d - .22 * o), (0, 1, 0), (-.80, .1, .62)), elbow_l=(.6, -.5, -1), elbow_r=(-.6, -.5, -1), foot_l=(X + .26, Y - .26, 22, 0, 0), foot_r=(X - .26, Y - .22, -26, 0, 0))
        f.face(look=keys(t, (2.89, (-.90, .15)), (3.08, (-.90, .15)), (3.14, (.1, .0)), (3.34, (.1, .0)), (3.40, (-.92, .2)), (3.92, (-.92, .25)), (4.02, (.05, .10))), wide=keys(t, (3.66, 1.0), (3.76, 1.14)), pupil=keys(t, (3.66, .64), (3.76, .50)), lid=keys(t, (2.89, .22), (3.66, .22), (3.74, .0), (4.02, .0), (4.2, .14)), low=keys(t, (2.89, .22), (3.66, .22), (3.74, 0), (4.05, .0), (4.2, .2)),
               brow=keys(t, (2.89, (.7, 1.0)), (3.66, (.7, 1.0)), (3.76, (1.5, 1.25))), mouth="wobble" if t < 3.74 else "grin", drops=3, slide=keys(t, (2.89, .2), (4.45, 1.0, "lin"))); fall.set(t)
    return frame


@sound
def gravel(): t = _t(.24); return _grains(.20, 160, lambda x: math.sin(PI * x) ** .8, 700, 7000, 11, (.003, .014)) + .25 * _band(np.random.default_rng(12).normal(size=int(SR * .25)), 200, 900) * np.interp(_t(.25), [0, .03, .22, .25], [0, .5, 0, 0])


cues(3, (3.04, "bale_thud", -13), (2.98, "gravel", -8), (3.42, "gravel", -9), (3.68, "gravel", -10), (3.96, "straw_rustle", -5))


@shot(4, 4.45, 5.91, 5.91)   # to the last frame: stones are still rolling
def the_giant():
    """What he is afraid of: no straw left, and the same woman as big as a house, still with her sandwich, bends over the castle. One finger draws back (4.72), pokes the left tower (4.93), stays there while nothing happens, the tower shivers (5.02) and comes down in blocks towards us (5.13, on "tear")."""
    k = 3.6; c0, c1, aim = V(-3.15, -5.15, .50), V(-3.00, -4.88, .53), V(-1.12, 0, 2.40); c = yard("open", gun=False, straw=False); top = break_tower(c, 1.95); w = P.Council(size=k); w.J.update(hand=1.25, arm=.86); sw, _ = P.sandwich(); xl = CASTLE["x"][0]; home = V(top["home"])
    deck = gun_deck(xl, .16, CASTLE["h"][0] + .61); rig = empty((xl, .16, CASTLE["h"][0] + .61)); cannon((-.06, -.06, .115 + .292 * 1.12), (-.12, 0, 1.70), 1.12, parent=rig); loose_straw([(-.6, -2.2, 1.4, .5, 220)], z=.035); small_bale(-2.62, -3.20, -.1, .60)
    grass(tuple(c0[:2]), aim=PI / 2 - .42, angle=38, holes=((-2.2, 2.2, -.1, 4),), flowers=24, clear=((-2.62, -3.20, .5),), far=26); cam = K.camera(tuple(c0), tuple(aim), 27, focus=(-.8, 0, 2.6), fstop=8); HIT, SHAKE, BREAK = 4.93, 5.03, 5.13; touch = V(xl - .665, .06, 2.90)
    rub = Rubble(top, BREAK, 1.0, push=(.95, -1.9, .15), things=[rig, *deck.children], solid=((-1.45, .15, -.62, .05, .55, 2.0), (-.76, 1.0, -.12, 2.0, 0, 2.2), (-3.2, -1.62, .08, .6, 0, 1.98)), roof=(-.9, 1.0, -.25, 2.0, 2.2, 2.98), speed=1.3)
    dust = Dust([(HIT, tuple(touch), (.05, .10, .10), (-.6, -.3, .3), (.5, .4, .4), 6, .12), (SHAKE, (xl, -.35, 2.0), (.40, .10, .06), (0, -.5, -.6), (.3, .2, .3), 10, .16), (BREAK, (xl, -.1, 2.1), (.35, .30, .25), (.5, -1.6, .3), (1.0, .7, .6), 20, .34), (BREAK + .50, (xl - .1, -1.5, .15), (.6, .4, .10), (0, -.4, .5), (1.4, .6, .3), 18, .36)], life=.95)

    def frame(t):
        wave_flags(t); u = ease(t, 4.45, 5.91, "lin"); j = max(0, t - HIT); q = max(0, t - BREAK - .38); shake = .016 * math.exp(-j * 14) * math.sin(j * 95) * (j > 0) + .022 * math.exp(-q * 9) * math.sin(q * 80) * (q > 0); cam.location = tuple(c0 + (c1 - c0) * u); K.look(cam, tuple(aim + [0, 0, shake]))
        # the top: gives a little when the finger comes, stands still, shivers
        a = keys(t, (HIT - .001, 0), (HIT + .033, 1.0, "out")) if t < SHAKE else 1.0 + 1.5 * ease(t, SHAKE, BREAK) + 1.0 * math.sin((t - SHAKE) * 2 * PI * 15 + .8); a = math.radians(a) if t < BREAK else 0; top.rotation_euler = (0, a, 0); top.location = tuple(home); rub.set(t)
        if t < BREAK: hz = CASTLE["h"][0] + .61 - 1.95; deck.location = (xl + math.sin(a) * hz, .16, CASTLE["h"][0] + .61); deck.rotation_euler = (0, a, 0); rig.matrix_world = Matrix.Translation((xl + math.sin(a) * hz, .16, CASTLE["h"][0] + .61)) @ Matrix.Rotation(a, 4, "Y")
        dust.set(t)
        # her finger
        d = unit(V(1, -.12, -.34)); palm = unit(V(.25, .25, -.9)); back = keys(t, (4.45, .80), (4.64, .22, "out"), (4.83, .72), (HIT, 0, "in"), (5.10, 0), (5.45, .30)); tip = touch - d * back * 1.0 + V(0, 0, .55) * keys(t, (4.45, 1), (4.64, .1, "out"), (4.83, .60), (HIT, 0, "in")) + V(math.sin(a) * .9, 0, 0)
        tilt = keys(t, (4.45, .6), (4.80, 1, "out")); w.pose(at=(-.05, 2.85), yaw=-4, lean=26 + 8 * tilt, low=.04, head=(-10 - 6 * tilt, 20 + 6 * tilt, 4 * tilt), hand_r=w.poke("r", tuple(tip), tuple(palm), tuple(d)), grip_r="poke", elbow_r=(-1, .1, .6))
        P.hand_with_sandwich(w, sw, (.92, .55, 4.30), "l", e=(.75, -.25, -.45), big=1.55); w.face(lid=keys(t, (4.45, .42), (5.12, .42), (5.24, .20), (5.60, .34)), look=keys(t, (4.45, (-.40, -.45)), (5.20, (-.40, -.45)), (5.45, (-.15, -.75))), brow=keys(t, (4.45, (-.3, 0)), (5.14, (-.3, 0)), (5.28, (.9, .1))), mouth="flat")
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


cues(4, (4.50, "whoosh", -9), (4.93, "stone_knock", -4), (5.13, "stone_crack", -2), (5.50, "rumble", -4))
