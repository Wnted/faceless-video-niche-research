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
    """The haystack spits out its last bale: from the first frame it flies out of the wall into his belly, straw everywhere, and behind it a lit castle window. He staggers, looks at us, caught, and rams it home (0.74, on the word castle). It wants out again (1.02); he puts his weight on it and grins."""
    yard("buried", gap=(*GAP, 2, 3), bay_z=1.325); b = bale((0, 0, 0), kind=1, size=(1.17, 1.60, 1.10)); bale((-.60, WALL_Y + .02, BH * 3.80), (0, .02, .03), 3, size=(1.13, 1.05, .46)); f = Farmer()
    small_bale(.06, -3.24, .5, .62); pitchfork((1.42, -1.42, .86), (0, -1.30, 1.9)); loose_straw([(-.2, -1.6, .8, .25, 420), (.6, -2.3, .7, .4, 320), (.5, -3.4, .7, .5, 260)], z=.035)
    grass(CAM1[:2], aim=PI / 2 + .16, angle=30, holes=((-2.1, 2.1, -.6, 2.4),), flowers=26, clear=((.06, -3.24, .46),), far=30)
    home, start = np.array([-.605, WALL_Y - .03, 1.335]), np.array([.04, -1.60, .69]); HOME, OUT = .74, 1.02   # home on the word castle
    fall = Falling([(-.09, (-.60, -1.05, 1.35), (.45, .15, .30), (.2, -3.2, 1.9), (1.9, 1.3, 1.4), 330), (-.03, (-.25, -1.7, 1.0), (.4, .25, .25), (.5, -1.4, 1.2), (1.3, .8, 1.0), 90), (HOME, (-.75, -1.02, 1.36), (.35, .03, .30), (-1.6, -4.0, 1.8), (1.1, 1.8, 1.6), 110), (HOME + .03, (-.1, -.90, 2.50), (1.0, .06, .02), (0, -.7, 1.2), (.6, .25, .8), 130), (OUT, (-.80, -1.02, 1.40), (.35, .03, .30), (-.8, -1.4, .9), (.6, .8, .7), 60)], last=.06, thick=1.7)
    K.camera(CAM1, AIM1, LENS1, focus=(.45, -1.75, 1.7), fstop=5.0); gun = bpy.data.objects["cannon"]; e0 = tuple(gun.rotation_euler)

    def frame(t):
        wave_flags(t); q = max(0, t - HOME - .02); gun.rotation_euler = (e0[0] + .10 * math.exp(-q * 7) * math.sin(q * 38) * (q > 0), e0[1], e0[2])   # the knock goes through the whole stack: the cannon nods
        # the bale: flies out of the wall, sinks into his belly, goes back in, pushes out once more
        u = keys(t, (.0, .10), (.10, -.12, "lin"), (.22, -.20, "out"), (.36, -.16), (HOME, 1.045, "in"), (.82, .985), (.95, 1.0), (OUT, .90, "out"), (1.12, 1.01), (1.2, 1.0)); u1 = min(max(u, 0), 1); a = math.radians(40 * (1 - u1)); s = math.radians(15 * (1 - min(u1 * 1.15, 1)) + keys(t, (0, 24), (.20, 2, "out"), (HOME, 0))); c = start + (home - start) * np.array([u, u, ease(u, 0, .72)])
        b.location, b.rotation_euler = c, (PI / 2, s, -a); go = np.array([-math.cos(a) * math.cos(s), math.sin(a) * math.cos(s), math.sin(s)]); q = np.array([math.sin(a), math.cos(a), 0]); up = np.cross(q, go); up *= np.sign(up[2]); P = lambda l, d, h: c - go * l - q * d + up * h   # a point on the bale: towards him, towards us, up
        # his left hand lies flat on the front of the bale all the time; the right one holds the top edge and comes down to the front when the bale goes in
        k = ease(t, .42, .62); lift = math.sin(PI * k) * .07; grab = 1 - ease(t, -.03, .09, "out")
        hl = P(.30, .250, -.02) - q * .16 * grab + up * .12 * grab, q, up * .75 + go * .65; hr = [(P(.20, .06, .405), -up, go - q * .5), (P(-.06, .250, .10), q, up * .85 + go * .5)]; hr = tuple(np.asarray(x) * (1 - k) + np.asarray(y) * k - (q * lift if i == 0 else 0) for i, (x, y) in enumerate(zip(*hr)))
        w = keys(t, (.0, .10), (.10, .0, "lin"), (.24, -.30, "out"), (.36, -.24), (HOME, 1.0, "in"), (.86, .93), (.96, .95), (OUT + .02, .84, "out"), (1.14, 1.0), (1.24, .97)); body = np.array([.70, -2.12]) + np.array([-.46, .37]) * w; yaw = keys(t, (0, 262), (.30, 250), (.62, 226))
        hit = keys(t, (0, .3), (.09, 1, "out"), (.30, .55), (.46, 0))   # the bale in his belly: doubled up over it, thrown back
        look = keys(t, (.0, (-.75, -.75)), (.13, (-.75, -.75)), (.21, (.10, .05)), (.36, (.10, .05)), (.44, (-.80, -.05)), (.60, (-.80, -.05)), (.72, (.05, .05)), (1.00, (.05, .05)), (1.05, (-.9, -.3)), (1.16, (-.9, -.3)), (1.23, (.05, .05)))
        f.pose(at=tuple(body), yaw=yaw, lean=keys(t, (.0, -5), (.12, -17, "out"), (.26, -9), (.42, 8), (HOME, 33, "in"), (.86, 27), (1.0, 27), (OUT + .02, 20, "out"), (1.13, 33), (1.24, 30)), low=keys(t, (.0, .0), (.12, .06), (.26, .10), (HOME, .05), (.88, .03), (1.0, .03), (1.13, .09), (1.30, .07)), look_at=CAM1,
               head=keys(t, (.0, (-26, 14, 6)), (.10, (-28, 20, 8), "out"), (.22, (-6, -4, 4)), (.38, (-6, -2, 4)), (.48, (-36, 6, 8)), (.60, (-36, 8, 9)), (.80, (-8, -3, 4), "over"), (1.0, (-8, -2, 4)), (1.06, (-26, 4, 0)), (1.14, (-26, 6, 0)), (1.25, (2, -2, 5))), hand_l=hl, hand_r=hr,
               foot_l=(*keys(t, (.0, (.34, -2.16)), (.10, (.30, -2.20), "out"), (.28, (.64, -1.98)), (.38, (.66, -1.92)), (.60, (.30, -1.58))), yaw + 6, keys(t, (.0, .26), (.10, .34, "out"), (.28, 0, "in")) + .10 * math.sin(PI * ease(t, .38, .60, "lin")), -30 * (1 - ease(t, .10, .27))), foot_r=(*keys(t, (.0, (.84, -2.10)), (.20, (.98, -2.36), "out"), (.42, (.97, -2.33)), (.76, (.78, -2.21))), yaw - 10, .0, 30 + 14 * max(0, w)))
        f.face(look=look, wide=keys(t, (.0, 1.12), (.14, 1.10), (.30, 1.04), (.44, .92), (.62, .92), (.78, 1.06), (1.0, 1.0)), pupil=keys(t, (.0, .50), (.30, .62)), lid=keys(t, (.0, .0), (.30, .06), (.44, .30), (.60, .30), (.70, .05), (1.0, .12), (1.05, .30), (1.16, .30), (1.24, .22)), low=keys(t, (.0, .0), (.30, .10), (.42, .34), (.62, .34), (.76, .10), (1.05, .3), (1.24, .22)), brow=keys(t, (.0, (1.5, .9)), (.30, (1.2, 1.2)), (.44, (-.1, .5)), (.60, (-.1, .5)), (.76, (1.15, 1.2)), (1.0, (.9, 1.1)), (1.06, (.1, .5)), (1.16, (.1, .5)), (1.26, (1.1, 1.2))),
               mouth="grimace" if t < .17 else "wobble" if t < .37 else "clench" if t < .66 or 1.02 <= t < 1.18 else "grin", drops=3, slide=keys(t, (.0, .0), (1.36, .85, "lin")))
        fall.set(t)
    return frame


cues(1, (.0, "straw_burst", -5), (.08, "bale_thud", -10), (.30, "straw_push", -6), (.74, "bale_thud", 0), (.82, "straw_rustle", -12), (1.02, "straw_rustle", -9))


@sound
def straw_burst(): return _grains(.30, 420, lambda x: (1 - x) ** 1.4, 700, 9000, 31) + .35 * _band(np.random.default_rng(32).normal(size=int(SR * .35)), 300, 3000) * np.exp(-_t(.35) * 16)


@shot(2, 1.36, 2.89, 2.89)
def nobody_will_notice():
    """Low and close, from the other side. He drops his elbow on two bales, very casual (1.56). The knock is too much for the stack: over his head the bale on the cannon slides off, drops on the edge of the two bales beside his hand (2.20) and tumbles to our feet (2.42). He jumps, puts the hand back as if nothing had happened, and only his eyes move: to the bale, up to the cannon, to us."""
    X, Y = -.36, -2.35; yard("buried", cover=False); f = Farmer(); g = float(ground_z(X, Y)); c0, c1, a0, a1 = V(-1.50, -5.95, .85), V(-1.30, -5.30, .95), V(-.46, -1.0, 1.50), V(-.24, -1.0, 1.58)
    pair = [bale((X - .74, Y - .02, g + z), (0, 0, PI / 2 + e), int(z * 5), size=(.86, 1.12, 1.12)) for z, e in ((.235, .06), (.705, -.10))]
    loose_straw([(-.6, -2.6, 1.4, .4, 700), (.4, -3.3, 1.0, .6, 300)], z=.035);  cam = K.camera(tuple(c0), tuple(a0), 32, focus=(X, Y, 1.6), fstop=5.0); gun = bpy.data.objects["cannon"]; e0 = tuple(gun.rotation_euler)
    small_bale(-.38, -4.10, .4, .60); grass(tuple(c0[:2]), aim=PI / 2 - .2, angle=34, holes=((-2.1, 2.1, -.6, 2.4),), flowers=26, clear=((-1.02, -3.42, .7), (-.38, -4.10, .5), (X - .74, Y, .6)), far=30)
    ELBOW, OFF, HIT, LAND = 1.56, 1.98, 2.20, 2.42; s0 = V(SLIDER["at"]); b = bale(tuple(s0), SLIDER["e"], SLIDER["kind"], size=SLIDER["size"]); hit_ = V(X - 1.22, Y - .30, g + 1.17); end = V(-1.22, -3.42, .0); end[2] = float(ground_z(*end[:2])) + .22; top = g + .95
    fall = Falling([(ELBOW, (X - .72, Y - .1, 1.0), (.25, .2, .03), (0, -.4, .9), (.7, .5, .5), 46), (1.70, (-1.5, -.45, 3.2), (.35, .12, .05), (0, -1.0, .3), (.4, .5, .5), 110), (1.92, (-1.5, -1.05, 2.6), (.35, .1, .1), (0, -1.0, .8), (.5, .5, .7), 90), (HIT, tuple(hit_), (.35, .10, .08), (0, -1.2, 1.4), (1.3, .7, .8), 110), (LAND, tuple(end), (.35, .2, .05), (0, -.6, 2.2), (1.6, 1.0, .9), 150)], seed=8, last=.12, thick=1.6, sink=(1.6, 2.8))

    def frame(t):
        wave_flags(t); u = ease(t, 1.36, 2.89, "lin"); u = u * (.6 + .4 * u); cam.location = tuple(c0 + (c1 - c0) * u); K.look(cam, tuple(a0 + (a1 - a0) * u))
        # the bale: creeps, tips over the edge of the stack, falls, bounces once and lies crooked
        if t < OFF: p = V(keys(t, (1.60, (0, 0, 0)), (1.80, (.0, -.46, -.16), "in"), (OFF, (.02, -1.06, -.72), "lin"))); e = V(keys(t, (1.60, (0, 0, 0)), (1.80, (.55, 0, .02)), (OFF, (1.35, .10, .10), "lin"))); b.location = tuple(s0 + p); b.rotation_euler = tuple(V(SLIDER["e"]) + e)
        else:
            p0 = s0 + V(.02, -1.06, -.72); x = (t - OFF) / (HIT - OFF); E = V(SLIDER["e"])   # falls onto the edge of the two bales, right beside his hand, and tumbles on towards us
            if x < 1: b.location = tuple(p0 * (1 - x) + hit_ * x + [0, 0, .16 * x * (1 - x)]); b.rotation_euler = tuple(E + V(1.35 + .75 * x, .10 + .14 * x, .10 + .10 * x))
            elif t < LAND: x = (t - HIT) / (LAND - HIT); b.location = tuple(hit_ * (1 - x) + end * x + [0, 0, .62 * x * (1 - x)]); b.rotation_euler = tuple(E + V(2.10 + 1.0 * x, .24 - .04 * x, .20 + .15 * x))
            else: h = ease(t, LAND, LAND + .20, "lin"); r_ = 1 - ease(t, LAND, LAND + .24, "out"); b.location = (end[0], end[1] - .06 * (1 - r_), end[2] + .11 * math.sin(PI * h)); b.rotation_euler = tuple(E + V(3.10 + (PI - 3.10) * (1 - r_), .20 * r_, .35 + .06 * (1 - r_)))
        jolt = keys(t, (HIT - .001, 0), (HIT + .035, 1, "out"), (HIT + .16, -.25), (HIT + .30, 0)); pair[1].location = (X - .74 + .03 * jolt, Y - .02 + .05 * jolt, g + .705 - .035 * jolt); pair[1].rotation_euler = (-.09 * jolt, .05 * jolt, PI / 2 - .10 + .10 * max(jolt, 0))
        q = max(0, t - 1.80); gun.rotation_euler = (e0[0] + .16 * math.exp(-q * 4.5) * math.sin(q * 24), e0[1], e0[2])   # without the weight the cannon rocks on its wheels
        # he
        d = ease(t, 1.38, ELBOW, "in"); s = keys(t, (ELBOW, 0), (1.64, 1), (1.80, 0)); c = ease(t, 1.46, 1.78); hop = keys(t, (HIT, 0), (HIT + .05, 1, "out"), (HIT + .20, 0)) + .4 * keys(t, (LAND, 0), (LAND + .04, 1, "out"), (LAND + .16, 0)); off = keys(t, (HIT - .01, 0), (HIT + .06, 1, "out"), (HIT + .17, 1), (HIT + .36, 0)); lean = keys(t, (1.36, 3), (ELBOW, 17, "in"), (1.66, 21), (1.84, 18))
        f.pose(at=(X + .10 * (1 - d), Y), yaw=-8, side=lean - 13 * off, lean=2 - 7 * hop, low=.03 + .03 * s - .05 * hop + .04 * off, head=keys(t, (1.36, (-10, -2, 0)), (1.54, (-6, 0, -4)), (1.84, (22, -5, 7)), (2.10, (22, -5, 7)), (2.19, (6, -4, 6)), (2.25, (12, 9, 8), "out"), (2.34, (-18, 6, 3), "out"), (2.46, (-18, 6, 3)), (2.58, (-14, -9, 6)), (2.68, (-14, -9, 6)), (2.79, (-9, -2, 5))),
               hand_r=(lambda h: (tuple(V(h[0]) + V(.18, -.06, .26) * off), h[1], tuple(V(h[2]) + V(.2, 0, .9) * off)))(blend(((X - .50, Y - .30, top + .20), (.1, -.2, -1), (-.5, -.8, .1)), ((X - .62, Y - .36, top + .035), (0, .1, -1), (.25, -.9, -.12)), d)), elbow_r=(-1.2, .5, -.8), hand_l=((X + .36 - .04 * d, Y - .20, .84 + .06 * d + .02 * s), (-.9, .45, .1), (-.25, -.45, -.85)), elbow_l=(1, .35, .25),
               foot_r=(X - .06, Y + .02, -8, 0, 0), foot_l=(*keys(t, (1.46, (X + .30, Y - .05)), (1.78, (X - .15, Y - .24))), 14 - 34 * c, .10 * math.sin(PI * c), 14 * c))
        whistling = 1.76 <= t < 2.14
        f.face(look=keys(t, (1.36, (-.1, .0)), (1.62, (-.1, 0)), (1.76, (.85, .45)), (2.14, (.85, .45)), (2.26, (-.95, -.30)), (2.46, (-.95, -.65)), (2.54, (-.80, .95)), (2.70, (-.80, .95)), (2.77, (-.12, .02))), wide=keys(t, (1.36, .95), (2.19, .95), (2.30, 1.12), (2.89, 1.06)), pupil=keys(t, (2.19, .70), (2.30, .54)), lid=keys(t, (1.36, .14), (1.62, .14), (1.76, .40), (2.19, .36), (2.22, 1.0), (2.27, 1.0), (2.31, .02), (2.70, .02), (2.80, .24)), low=keys(t, (1.36, .1), (1.76, .22), (2.19, .22), (2.23, .6), (2.30, 0), (2.70, 0), (2.80, .20)),
               brow=keys(t, (1.36, (.6, .8)), (1.76, (1.1, .5)), (2.19, (1.1, .5)), (2.23, (-.5, .3)), (2.31, (1.45, 1.1)), (2.70, (1.35, 1.2)), (2.82, (1.0, 1.25))), mouth="oh" if whistling else "smirk" if t < HIT else "clench" if t < 2.34 else "wobble" if t < 2.74 else "smirk", drops=3 if t > 2.05 else 2, slide=keys(t, (1.36, .05), (2.05, .35, "lin"), (2.89, 1.1, "lin"))); fall.set(t)
    return frame


cues(2, (1.56, "bale_thud", -14), (1.66, "straw_rustle", -15), (1.78, "whistle", -18), (2.20, "bale_thud", -3), (2.42, "bale_thud", -4), (2.50, "straw_rustle", -11))   # soft under the words "hide it in a": louder, and speech recognition loses "it"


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
    """The corner of the haystack. He throws himself against it with his arms spread, as if a man could hide a cannon (3.02). That was one knock too many: right over his head the cannon goes off (3.30), just as a tall woman in a council jacket strolls past, eating. She stops dead and turns her head (3.48). He grins, smoke drifting over him, and slides slowly down the straw."""
    c0, c1, a0, a1 = V(-2.42, -5.35, 1.02), V(-2.36, -5.02, 1.05), V(-1.86, -.6, 1.72), V(-1.86, -.6, 1.66); yard("buried", cover=False); lane(1.1, 3.0, -16, 6); P.gate(2.7, 3.6, 1.22, -4.7); f = Farmer(); w = P.Council(); sw, _ = P.sandwich(); X, Y = -1.46, -1.40; KNOCK, FIRE = 3.02, 3.30; gun = bpy.data.objects["cannon"]; e0, g0 = tuple(gun.rotation_euler), V(gun.location); far = V(math.sin(e0[2]), -math.cos(e0[2]), .12); muzzle = V(gun.matrix_world.translation) + far * .60
    cam = K.camera(tuple(c0), tuple(a0), 32, focus=(X, Y, 1.6), fstop=5.0); loose_straw([(-1.6, -1.6, .8, .25, 420), (-1.9, -3.0, .8, .5, 260)], z=.035); small_bale(-2.42, -3.42, .35, .72)
    grass(tuple(c0[:2]), aim=PI / 2 + .05, angle=32, holes=((-2.1, 2.1, -.6, 2.4), (-16, 6, 1.45, 2.65)), flowers=40, clear=((-2.52, -3.30, .5),), far=40)
    fire = [Dust([(FIRE - .03, tuple(muzzle + far * .02), (.02, .02, .02), tuple(far * v), (.5, .5, .5), n, size * 1.5)], seed=sd, life=.17, c=col_, thick=4.0, glow=g_) for v, n, size, sd, col_, g_ in ((4.4, 12, .17, 21, "#ff7a1a", 3.0), (3.4, 9, .13, 22, "#ffd98a", 7.0))]
    shot_ = K.ball(.075, iron_mat("#0d0e10", .10, .30), n=28)
    smoke = Dust([(FIRE, tuple(muzzle), (.05, .05, .05), tuple(far * 5.0), (.9, .7, .8), 22, .26), (FIRE + .02, tuple(muzzle - far * .1), (.10, .10, .10), (.6, -.6, .5), (.8, .5, .6), 12, .24), (FIRE + .05, tuple(muzzle - far * .5 - [0, .2, .25]), (.30, .10, .06), (-.7, -1.0, -.5), (.6, .4, .3), 9, .20)], life=1.7, c="#e9e6e2", thick=1.7)
    fall = Falling([(3.03, (X, Y + .25, 2.15), (.55, .06, .25), (0, -.7, .4), (.6, .4, .5), 60), (FIRE, (X, Y + .55, 2.45), (.70, .10, .15), (0, -1.0, 1.2), (.9, .6, .8), 170), (3.95, (X, Y + .25, 1.75), (.40, .06, .10), (0, -.4, .5), (.5, .3, .5), 70), (4.10, (X, Y + .25, 1.45), (.40, .06, .10), (0, -.4, .5), (.5, .3, .5), 70)], seed=5, last=.12, thick=1.6)

    def frame(t):
        wave_flags(t); u = ease(t, 2.89, 4.45, "lin"); cam.location = tuple(c0 + (c1 - c0) * u); K.look(cam, tuple(a0 + (a1 - a0) * u))
        # the cannon: jumps when he hits the stack, goes off, rolls back over the edge of the planks and rocks
        q = max(0, t - KNOCK); j = max(0, t - FIRE); kick = 1 - math.exp(-j * 22); gun.location = tuple(g0 - far * [1, 1, 0] * .36 * kick + [0, 0, .05 * math.sin(PI * min(1, j / .14))]); gun.rotation_euler = (e0[0] + .10 * math.exp(-q * 9) * math.sin(q * 40) * (j == 0) - .42 * math.exp(-j * 6) * math.sin(j * 17) * (j > 0), e0[1], e0[2])
        [q_.set(t) for q_ in fire]
        shot_.hide_render = not 0 <= t - FIRE < .4; shot_.location = tuple(muzzle + far * [1, 1, 0] * 4.5 * j + [0, 0, 3.0 * j - 4.9 * j * j]); smoke.set(t)
        # she strolls from left to right, the bang stops her in the middle of a step, she looks round
        s = keys(t, (2.80, 0), (FIRE + .03, .36, "lin"), (3.46, .42, "out")); x = -3.12 + s; y = -1.05; go = ease(t, 3.32, 3.50); look = ease(t, 3.40, 3.58, "out"); jump = keys(t, (FIRE + .02, 0), (FIRE + .08, 1, "out"), (FIRE + .24, 0)); yaw = 78 - 34 * go; L_, R_ = feet(s); stop = 1 - go; yr = math.radians(yaw); fw = np.array([math.sin(yr), -math.cos(yr)]); side = np.array([-fw[1], fw[0]])
        foot = lambda q, sg: (x + fw[0] * q[0] * stop + side[0] * sg * .09, y + fw[1] * q[0] * stop + side[1] * sg * .09, yaw + sg * 8, q[1] * stop, q[2] * stop)
        chew = .006 * math.sin(t * 21); h = np.array([x, y]) + fw * (.42 + .02 * look) - side * (.10 + .14 * look); w.pose(at=(x, y), yaw=yaw, z=.016 * abs(math.cos(PI * s / .52)) * stop + .035 * jump, lean=3 * stop - 6 * jump, side=2.2 * math.sin(PI * s / .52) * stop, head=(lerp(4, -26, look), lerp(3, 5, look), -5 * look), foot_l=foot(L_, 1), foot_r=foot(R_, -1), hand_l=None)
        P.hand_with_sandwich(w, sw, (*h, 1.58 - .36 * look + chew * (1 - look)), "r", big=1.35)
        w.face(low=keys(t, (3.30, .22), (3.36, 0), (3.90, .10), (4.05, .34)), lid=keys(t, (3.30, .45), (3.35, .0), (3.62, .0), (3.88, .30), (3.94, 1.0), (4.02, .44)), look=keys(t, (3.30, (-.1, -.2)), (3.38, (.75, .75)), (3.62, (.75, .75)), (3.76, (.55, -.25))), brow=keys(t, (3.30, (-.1, 0)), (3.37, (1.6, .2)), (3.72, (1.6, .1)), (3.98, (-.5, -.35))), mouth="smug" if t < FIRE + .02 else "oh" if t < 3.72 else "flat")
        # he: flat against the straw, listens, freezes, slides down
        d = keys(t, (3.86, 0), (4.34, 1, "io")); duck = keys(t, (FIRE + .01, 0), (FIRE + .07, 1, "out"), (3.48, .9), (3.66, 0)); stiff = keys(t, (3.60, 0), (3.70, 1, "out")); br = .006 * math.sin(t * 15) * (1 - stiff); z = 1.42 - .10 * d; o = 1 - ease(t, 2.84, 3.04, "in"); bump_ = keys(t, (3.02, 0), (3.07, 1, "out"), (3.20, 0))   # he throws himself back against the straw
        f.pose(at=(X, Y - .10 * d - .20 * o), yaw=-6, lean=-5 - 3 * d + 13 * o - 3 * bump_, low=.02 + .13 * duck + .30 * d - .02 * stiff * (1 - d) + br + .05 * o + .025 * bump_, head=keys(t, (2.89, (-24, 4, 3)), (3.06, (-8, -4, 0), "out"), (3.22, (-10, -2, 3)), (FIRE + .01, (-10, -2, 3)), (FIRE + .07, (4, 20, -6), "out"), (3.46, (4, 18, -6)), (3.60, (-34, -2, 0), "out"), (3.84, (-34, -3, 0)), (3.98, (-6, 0, 5)), (4.45, (-6, 2, 6))),
               hand_l=((X + .78 - .12 * o, Y + .36 - .62 * o, z + .06 - .12 * d - .22 * o), (0, 1, 0), (.75, .1, .75)), hand_r=((X - .68 + .12 * o, Y + .36 - .62 * o, z - .12 * d - .22 * o), (0, 1, 0), (-.80, .1, .62)), elbow_l=(.6, -.5, -1), elbow_r=(-.6, -.5, -1), foot_l=(X + .26, Y - .26, 22, 0, 0), foot_r=(X - .26, Y - .22, -26, 0, 0))
        f.face(look=keys(t, (2.89, (-.90, .15)), (2.98, (-.90, .15)), (3.08, (.1, .0)), (3.40, (.1, .0)), (3.48, (.1, .95)), (3.55, (.1, .95)), (3.62, (-.92, .2)), (3.86, (-.92, .25)), (3.95, (.05, .10))), wide=keys(t, (3.44, 1.0), (3.50, 1.14)), pupil=keys(t, (3.44, .64), (3.50, .50)), lid=keys(t, (2.89, .16), (FIRE, .16), (FIRE + .04, 1.0), (3.43, 1.0), (3.49, .0), (3.98, .0), (4.2, .26)), low=keys(t, (2.89, .22), (FIRE, .22), (FIRE + .04, .7), (3.43, .7), (3.49, 0), (3.98, .0), (4.2, .24)),
               brow=keys(t, (2.89, (.7, 1.0)), (FIRE, (1.0, 1.0)), (FIRE + .05, (-.7, .2)), (3.43, (-.7, .2)), (3.51, (1.6, 1.25))), mouth="clench" if t < 3.05 else "smirk" if t < FIRE else "grimace" if t < 3.48 else "wobble" if t < 3.94 else "grin", drops=3, slide=keys(t, (2.89, .2), (4.45, 1.1, "lin"))); fall.set(t)
    return frame


@sound
def gravel(): t = _t(.24); return _grains(.20, 160, lambda x: math.sin(PI * x) ** .8, 700, 7000, 11, (.003, .014)) + .25 * _band(np.random.default_rng(12).normal(size=int(SR * .25)), 200, 900) * np.interp(_t(.25), [0, .03, .22, .25], [0, .5, 0, 0])


@sound
def cannon_shot():   # a short thump and a crack, then air: over before "council" starts
    r = np.random.default_rng(33); t = _t(.55); f = 44 + 90 * np.exp(-t * 30); return np.sin(2 * PI * np.cumsum(f) / SR) * np.exp(-t * 11) * np.minimum(t / .002, 1) + .7 * _band(r.normal(size=len(t)), 200, 5000) * np.exp(-t * 40) + .16 * _band(r.normal(size=len(t)), 300, 2500) * np.exp(-t * 8)


cues(3, (2.98, "gravel", -9), (3.04, "bale_thud", -10), (3.30, "cannon_shot", 0), (3.46, "gravel", -12), (3.96, "straw_rustle", -7))


@shot(4, 4.45, 5.91, 5.91)   # to the last frame: stones are still rolling
def the_giant():
    """What he is afraid of: no straw left, and the same woman as big as a house, still with her sandwich, bends over the castle. One finger draws back (4.70), lands on the left tower (4.87), rests three frames, the tower shivers, and then she simply pushes: the top tips over in front of the finger (5.01 to 5.15), breaks up on "tear" and comes down in blocks while the finger goes on through the place where it stood. She blinks, squints, looks at the mess, and takes it as done."""
    k = 3.6; ELBOW = (-.35, .1, 1.0); c0, c1, aim = V(-3.20, -5.20, .50), V(-3.05, -4.93, .53), V(-1.24, 0, 2.40); c = yard("open", gun=False, straw=False); top = break_tower(c, 1.95); w = P.Council(size=k); w.J.update(hand=1.25, arm=.86); sw, _ = P.sandwich(); xl = CASTLE["x"][0]; home = V(top["home"])
    deck = gun_deck(xl, .16, CASTLE["h"][0] + .61); rig = empty((xl, .16, CASTLE["h"][0] + .61)); cannon((-.06, -.06, .115 + .292 * 1.12), (-.12, 0, 1.70), 1.12, parent=rig); loose_straw([(-.6, -2.2, 1.4, .5, 220)], z=.035); small_bale(-2.62, -3.20, -.1, .60)
    grass(tuple(c0[:2]), aim=PI / 2 - .42, angle=38, holes=((-2.2, 2.2, -.1, 4),), flowers=24, clear=((-2.62, -3.20, .5),), far=26); cam = K.camera(tuple(c0), tuple(aim), 26, focus=(-.8, 0, 2.6), fstop=8); HIT, SHAKE, PUSH, BREAK = 4.87, 4.97, 5.02, 5.15; touch = V(xl - .665, .06, 2.90); TIP = 17.0; hinge = V(xl + CASTLE["r"], .30, 1.95); base = Matrix(top.matrix_basis); foot0 = V(xl, .30, 0)
    def tip(a): return Matrix.Translation(Vector(hinge)) @ Matrix.Rotation(math.radians(a), 4, "Y") @ Matrix.Translation(-Vector(hinge))   # over its right edge, as a thing that is pushed from the left
    def stand(a): top.matrix_basis = Matrix.Translation(-Vector(foot0)) @ tip(a) @ Matrix.Translation(Vector(foot0)) @ base
    parts = [rig, *deck.children]; bpy.context.view_layer.update(); whole = [o.matrix_world.copy() for o in parts]; stand(TIP)
    for o, m in zip(parts, whole): o.matrix_world = tip(TIP) @ m
    bpy.context.view_layer.update()
    rub = Rubble(top, BREAK, 1.0, push=(1.5, -1.55, -.10), burst=.12, fill=26, things=parts, solid=((-1.45, .15, -.62, .05, .55, 1.80), (-.76, 1.0, -.12, 2.0, 0, 2.2), (-3.2, -1.62, .08, .6, 0, 1.98)), roof=(-.50, .60, -.25, 2.0, 2.2, 2.98), speed=1.3)
    dust = Dust([(HIT, tuple(touch), (.05, .10, .10), (-.6, -.3, .3), (.5, .4, .4), 6, .12), (SHAKE, (xl, -.35, 2.0), (.40, .10, .06), (0, -.5, -.6), (.3, .2, .3), 10, .16), (BREAK, (xl, -.1, 2.05), (.35, .30, .15), (.6, -.9, -.2), (.7, .5, .3), 9, .24), (BREAK + .50, (xl - .1, -1.5, .15), (.6, .4, .10), (0, -.4, .5), (1.4, .6, .3), 18, .36)], life=.95)

    def frame(t):
        wave_flags(t); u = ease(t, 4.45, 5.91, "lin"); j = max(0, t - HIT); q = max(0, t - BREAK - .38); shake = .016 * math.exp(-j * 14) * math.sin(j * 95) * (j > 0) + .022 * math.exp(-q * 9) * math.sin(q * 80) * (q > 0); cam.location = tuple(c0 + (c1 - c0) * u); K.look(cam, tuple(aim + [0, 0, shake]))
        # the top: gives a little when the finger comes, stands still, shivers, is pushed over
        a = keys(t, (HIT - .001, 0), (HIT + .033, 1.0, "out"), (SHAKE, 1.0)) if t < SHAKE else keys(t, (SHAKE, 1.0), (PUSH, 1.6), (BREAK, TIP, "in")) + (1 - ease(t, PUSH, BREAK)) * .9 * math.sin((t - SHAKE) * 2 * PI * 15); stand(a if t < BREAK else TIP); rub.set(t)
        if t < BREAK:
            for o, m in zip(parts, whole): o.matrix_world = tip(a) @ m
        dust.set(t)
        # her finger: back, down onto the stone, rest, push, and on through
        d = unit(V(.78, -.50, -.40)); palm = unit(V(.35, -.10, -.9)); back = keys(t, (4.45, .55), (4.52, .50), (4.72, .72, "io"), (HIT, 0, "in")); up_ = keys(t, (4.45, .75), (4.72, .62), (HIT, 0, "in")); go = keys(t, (BREAK, 0), (5.36, 1, "out")); at_ = V(tuple(tip(min(a, TIP)) @ Vector(touch))) if t < BREAK else V(tuple(tip(TIP) @ Vector(touch))) + V(.80, -.10, -.26) * go + V(-.10, 0, .22) * ease(t, 5.44, 5.85)
        tip_ = at_ - d * back + V(0, 0, .55) * up_; push = keys(t, (PUSH, 0), (5.36, 1, "io"))
        tilt = keys(t, (4.45, .5), (4.72, .75), (HIT, 1, "in")); chew = keys(t, (5.36, 0), (5.44, 1)) * math.sin((t - 5.36) * 2 * PI * 3.6)
        w.pose(at=(-.05, 2.85), yaw=-4 + 5 * push, lean=26 + 8 * tilt + 4 * push, low=.04, head=(-10 - 6 * tilt + 4 * push, 18 + 6 * tilt + 5 * keys(t, (5.18, 0), (5.36, 1)) + 1.2 * chew, keys(t, (4.45, -2), (4.72, 7), (HIT, 2, "in"), (5.02, 2), (5.30, -6), (5.62, -3))), hand_r=w.poke("r", tuple(tip_), tuple(palm), tuple(d)), grip_r="poke", elbow_r=ELBOW)
        P.hand_with_sandwich(w, sw, (.92, .55, 4.30), "l", e=(.75, -.25, -.45), big=1.55)
        w.face(lid=keys(t, (4.45, .42), (4.50, .42), (4.54, 1.0), (4.58, 1.0), (4.63, .34), (4.80, .46), (5.12, .46), (5.19, .0), (5.38, .10), (5.52, .46)), low=keys(t, (4.63, 0), (4.80, .42), (5.12, .42), (5.18, 0), (5.45, .0), (5.58, .30)), look=keys(t, (4.45, (-.35, -.2)), (4.60, (-.75, -.35)), (5.16, (-.55, -.50)), (5.36, (.05, -.85)), (5.62, (.05, -.85)), (5.72, (-.1, -.25))),
               brow=keys(t, (4.45, (-.2, 0)), (4.63, (-.2, 0)), (4.80, (-.8, -.35)), (5.12, (-.8, -.35)), (5.20, (1.7, .15)), (5.42, (1.4, .1)), (5.62, (.2, -.1))), mouth="flat" if t < 4.63 else "smug" if t < 5.16 else "oh" if t < 5.38 else "smug" if chew > .1 else "flat")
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


cues(4, (4.50, "whoosh", -9), (4.87, "stone_knock", -3), (5.13, "stone_crack", -2), (5.50, "rumble", -4))
