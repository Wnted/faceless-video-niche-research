"""The fast shots of an absurd 3D story (abs-001, energy version): one idea per second. Loaded by src/absurd_scenes.py, which fills OLD and HELP with its
own shots, so a fast shot can take a finished set from there (base) and give it new cameras, other speed and bigger reactions. A shot works like there:
it builds its set and returns look(u, s) -> (camera, target, lens). Its length is fixed by the beats of the script, never by the voice."""
import math, random, sys
from types import SimpleNamespace
import sim_scenes as S
import absurd_kit as K
from absurd_kit import *

DAY = dict(top=(.10, .40, .92), bottom=(.70, .90, 1.0), amb=None, strength=.78, horizon=.42, stars=0.0, sun=3.8)
ROOM = dict(top=(.80, .74, .64), bottom=(.80, .74, .64), amb=(.86, .80, .78), strength=.66, horizon=.5, stars=0.0, sun=2.6)
SPACE = dict(top=(.010, .010, .05), bottom=(.03, .03, .12), amb=(.35, .38, .62), strength=.62, horizon=.5, stars=1.0, sun=3.2)
DARK = dict(top=(.004, .004, .010), bottom=(.004, .004, .010), amb=(.004, .004, .010), strength=.3, horizon=.5, stars=0.0, sun=0.0)
OLD, SHOTS, HELP = {}, {}, {}


def shot(name, env, rot=(.62, .22, .3)):
    def deco(f): SHOTS[name] = (f, env, rot); return f
    return deco


def base(name):
    """(old(s, length) moves the finished set of absurd_scenes.py, its parts by name)."""
    f, got = OLD[name][0], {}
    def keep(frame, event, _x): got.update(frame.f_locals) if event == "return" and frame.f_code is f.__code__ else None
    sys.setprofile(keep)
    try: look = f()
    finally: sys.setprofile(None)
    return (lambda s, d=2.4: look(s / d, s)), SimpleNamespace(**got)


# ---------------------------------------------------------------- big reactions
def out(x, n=3): x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** n          # fast start, soft end
def jolt(s, at, k=8, f=46): return math.exp(-k * (s - at)) * math.sin(f * (s - at)) if s > at else 0.0
def squash(o, z, size=1.0): o.scale = (size / math.sqrt(max(.05, z)), size / math.sqrt(max(.05, z)), size * z)
def spring(s, at, k=.45, low=.30):
    """1 -> flat -> long -> 1 around a hit at the time at."""
    return 1.0 if s < at else 1 - low * math.exp(-9 * (s - at)) * math.cos(24 * (s - at)) * (k / .45)
def cam(s, a, b, d, tgt, tgt2=None, lens=36, lens2=None, hits=(), whip=0.0, n=3):
    """A push from a to b in d seconds, with a kick at every hit and a swing in from the side (whip)."""
    x = out(s / d, n); q = sum(k * jolt(s, t) for t, k in hits); w = whip * (1 - out(s / .20, 4)); c, t = vlerp(a, b, x), vlerp(tgt, tgt2 or tgt, x)
    return (c[0] + .6 * q, c[1], c[2] + .5 * q), (t[0] + w + .3 * q, t[1], t[2] + q), lerp(lens, lens2 or lens, x)
def face(d):
    """Big white eyes and a mouth that can really open: f(eyes 0..1.3, mouth width, height, pupils)."""
    h = d["head"]; w = [ball(.060, mat("white", .25), h, (s * .066, -.160, .022), scale=(1, .62, 1.12), seg=20) for s in (-1, 1)]; m = d["mouth"].__closure__[0].cell_contents; tongue = ball(1, mat("rose" if "rose" in S.COL else (.80, .25, .25), .6), h, (0, -.198, -.095), scale=(0, 0, 0), seg=12)
    def f(k, mw=.03, mh=.01, pupil=.75, dx=0.0, dz=0.0):
        for o, e, s in zip(w, d["eyes"], (-1, 1)): o.scale = (k, .62 * max(.001, k), 1.12 * k); e.location = (s * .062 + dx, lerp(-.188, -.158 - .040 * k, min(1, k)), .015 + dz); q = lerp(1, pupil, min(1, k)); e.scale = (q, 1, q * max(.12, e.scale[2]) if k < .2 else q)
        m.scale = (mw, .030 + .2 * mh, mh); m.location.z = -.070 - .35 * mh; tongue.location.z = -.072 - .95 * mh; t = 1 if mh > .035 else 0; tongue.scale = (mw * .55 * t, .012 * t, mh * .30 * t)
    return f
def talk(s, a=.03, b=.05, f=6.5): return a + b * abs(math.sin(s * f * PI) * math.cos(s * 3.1))
def spin(o, s, at, v, r=(1, .7, .4), t0=0.0): x = max(0, s - t0); o.location = tuple(p + q * x for p, q in zip(at, v)); o.rotation_euler = tuple(k * x * 2.4 for k in r)
def moocow():
    c = S.cow(); m = ball(1, mat((.20, .03, .05), .7), c["head"], (-.452, 0, -.215), scale=(.05, .06, .012), seg=16); c["say"] = lambda h, w=.075: setattr(m, "scale", (.06, w, h)); w = [ball(.085, mat("white", .2), c["head"], (-.165, s * .150, .105), seg=16) for s in (-1, 1)]; p = [ball(.040, mat("black", .1), c["head"], (-.240, s * .172, .110), seg=12) for s in (-1, 1)]; c["pop"] = w + p; return c
def poof(n=12, c="white"): return [ball(.10, mat(c, .95), None, seg=10) for _ in range(n)]
def blow(dust, s, at, where, r=1.0, size=1.0):
    q = (s - at) / .45
    for i, o in enumerate(dust): a = i * math.tau / len(dust) + .3; k = r * out(q) * (.8 + .3 * (i % 3)); o.location = (where[0] + k * math.cos(a), where[1] + k * .6 * math.sin(a), where[2] + .10 + .25 * q * (i % 2)) if 0 < q < 1 else (0, 0, -90); o.scale = (size * 1.3 * (1 - q),) * 3 if 0 < q < 1 else (0, 0, 0)


# ================================================================ story 1: grandma returns gravity
@shot("en_receipt", ROOM)
def _():
    o, p = base("receipt_gravity"); f = face(p.g)
    def look(u, s):
        o(s * 2.2 + .35, 2.6); f(1.1, .055, .035 + .02 * abs(math.sin(s * 18))); x = pop(s / .22 + .25); p.r.location = (0, lerp(-.30, -.56, x), .34); p.r.rotation_euler = (-.10, .10 * math.sin(s * 22) * math.exp(-4 * s), 0); p.r.scale = (lerp(.6, .92, x),) * 3
        return cam(s, (.05, -1.55, .98), (.18, -1.95, 1.08), .7, (0, 0, .64), (.02, 0, .66), 31, 30, [(.02, .10)])
    return look


@shot("en_shock", ROOM)
def _():
    o, p = base("receipt_gravity"); f = face(p.g); y = fig("you", (-.75, .75, .3)); fy = face(y); h = hen((.7, .4, 1.0), .4, .9)
    def look(u, s):
        o(s * 2.6 + .9, 3.4); k = pop(s / .25); z = 1 + .16 * k + .05 * math.sin(s * 30) * math.exp(-3 * s); p.g["root"].location.z = .30 * out(s / 1.1, 2); squash(p.g["body"], z); f(1.3 * k, .060, .055 + .02 * math.sin(s * 25), .55); p.g["brows"](-.7, 2.6); reach(p.g, 2.6 + .3 * math.sin(s * 26), 2.6 + .3 * math.cos(s * 24), .6, .6)
        p.r.location = (.05, -.15, -.35 + .2 * s); y["root"].location = (-.62 - .2 * s, .8, .35 + .65 * s); y["root"].rotation_euler = (s * 1.4, -.5 - s, 0); flail(y, s * 3, 1.2); fy(1.1, .05, .05); h["root"].location = (.62, .55, .55 + .55 * s); h["root"].rotation_euler = (0, 1.2 + 3 * s, .5); [setattr(h["wing" + c], "rotation_euler", (0, q * (.9 + .8 * math.sin(s * 40)), 0)) for c, q in (("L", 1), ("R", -1))]
        return cam(s, (.55, -2.9, .85), (-.10, -1.55, .92), 1.0, (0, 0, .80), (0, 0, .98), 34, 30, [(.03, .06)], whip=1.6)
    return look


@shot("en_slam", ROOM)
def _():
    o, p = base("return_counter"); f, fc = face(p.g), face(p.c); d = poof(14)
    def look(u, s):
        T = min(.73, .30 + s * 1.55) if s < .30 else .73 + (s - .30) * 1.5; o(T, 3.0); hit = s > .28; squash(p.g["root"], spring(s, .28, .6)); squash(p.c["root"], spring(s, .30, 1.1) + (.22 if hit else 0) * math.exp(-2 * max(0, s - .3))); f(.9, .05, talk(s)); p.g["brows"](1.2, 0); fc(1.25 if hit else .2, .045, .05 if hit else .008, .5)
        p.b.scale = (1.25,) * 3; blow(d, s, .28, (.05, -.3, .62), .9)
        return cam(s, (.95, -3.3, .75), (.30, -2.15, .98), 1.0, (-.10, 0, .75), (.02, 0, .88), 30, None, [(.28, .22)])
    return look


@shot("en_what", ROOM)
def _():
    o, p = base("return_counter"); f = face(p.c); p.g["root"].scale = (0, 0, 0)
    def look(u, s):
        o(1.5 + s * 2.0, 4); p.g["root"].location = (0, 0, -90); k = pop(s / .20); c = p.c; c["root"].location = (.10, .20, .42 + .30 * s); c["root"].rotation_euler = (0, .10 * math.sin(s * 20), 0); squash(c["root"], 1 + .30 * k * math.exp(-1.2 * s)); f(1.45 * k, .062, .030 + .050 * k, .42); c["brows"](-.9, 3); reach(c, 2.7 + .3 * math.sin(s * 34), 2.7 + .3 * math.cos(s * 31), .5, .5); p.b.location = (-.42 + .1 * s, -.12, .95 + .25 * s)
        return cam(s, (-.35, -2.1, 1.05), (.10, -1.22, 1.22), .8, (.10, 0, 1.02), (.10, .1, 1.30), 28, None, [(.03, .07)], whip=-1.4)
    return look


@shot("en_cash", ROOM)
def _():
    o, p = base("four_fifty"); f, fc = face(p.g), face(p.c)
    def look(u, s):
        o(s * 1.6 + .2, 2.4); k = pop(s / .22); p.reg.scale = (1.15 / (.6 + .4 * k), 1.1, .6 + .55 * k); f(1.2 * smooth(s, .2, .35), .045, .03); fc(.9, .05, talk(s)); reach(p.g, 1.7 + .5 * math.sin(s * 12), 1.7)
        for i, c in enumerate(p.coins): q = max(0, s - .10 * i); c.scale = (1.7,) * 3; a = i * 1.25 + q * 4; c.location = (.05 + .42 * out(q) * math.cos(a), -.45, 1.0 + .55 * out(q * 1.2) + .16 * math.sin(a)); c.rotation_euler = (1.3 + q * 9, q * 5 + i, 0)
        return cam(s, (-.9, -2.5, 1.2), (.35, -2.3, 1.10), 1.1, (.02, 0, 1.0), (.04, 0, 1.12), 32, None, [(.02, .08)])
    return look


@shot("en_hey", ROOM)
def _():
    o, p = base("four_fifty"); f, fc = face(p.g), face(p.c); g = p.g
    def look(u, s):
        o(s * 1.4 + 1.2, 3); p.reg.scale = (0, 0, 0); g["root"].location = (-.10 + .15 * s, .30 - .95 * out(s / 1.2, 2), 1.05 + .06 * math.sin(s * 8)); g["root"].rotation_euler = (1.25, .16 * math.sin(s * 11), .12); g["head"].rotation_euler = (-1.05, 0, .05); reach(g, 2.75 + .45 * math.sin(s * 15), 2.75 - .45 * math.sin(s * 15), .25, .25); run(g, s, 5, .8); f(1.15, .065, talk(s, .035, .05), .6); g["brows"](1.4, 0)
        p.c["root"].location = (.62, 1.0, .95 + .35 * s); p.c["root"].rotation_euler = (0, 1.0 + 3.6 * s, 0); flail(p.c, s * 3); fc(1.2, .05, .05)
        for i, c in enumerate(p.coins): c.scale = (1.5,) * 3; c.location = (-.42 + .23 * i + .05 * math.sin(s * 9 + i), -1.25 - .35 * s, 1.42 + .07 * math.sin(i * 2.2) + .28 * s); c.rotation_euler = (1.4 + s * 8, s * 6 + i, 0)
        return cam(s, (.45, -2.75, 1.15), (-.05, -2.55, 1.35), 1.1, (0, 0, 1.12), (0, 0, 1.25), 27, 29, whip=1.5)
    return look


@shot("en_dog", DAY)
def _():
    o, p = base("dog_kite"); f = face(p.y); d = p.d; so = sofa((0, 0, 0), "rose", 1.3); cat = quad("cat", (0, 0, 0), .8, 1.0); h = hen((0, 0, 0), 1, 1.1)
    def look(u, s):
        o(s * 2.0 + .3, 3.4); q = d["root"].location; f(1.2, .05, .06, .6); squash(p.y["root"], 1.18 + .10 * math.sin(s * 14)); gallop(d, s, 4.5, 1.1); d["root"].scale = (1.45,) * 3; p.y["legL"].rotation_euler = (osc(s, 3, .9), .15, 0); p.y["legR"].rotation_euler = (osc(s, 3, .9, 2), -.2, 0)
        so.location = (-1.6 + 1.0 * s, 2.0, 1.7 + .7 * s); so.rotation_euler = (.3, -.5 + 1.1 * s, .3); cat["root"].location = (-1.6 + 1.0 * s, 1.9, 2.35 + .8 * s); cat["root"].rotation_euler = (0, .4 + 1.5 * s, -.3); h["root"].location = (1.25 - .3 * s, 1.0, .3 + 1.5 * s); h["root"].rotation_euler = (0, 5 * s, 1)
        [setattr(h["wing" + c], "rotation_euler", (0, k * (.9 + .8 * math.sin(s * 40)), 0)) for c, k in (("L", 1), ("R", -1))]
        return cam(s, (.9, -2.4, .25), (.25, -3.5, .55), .9, (-.05, 0, 1.0), (.12, 0, 1.72), 26, 29, whip=0)
    return look


@shot("en_soup", ROOM)
def _():
    o, p = base("soup_leaves"); f = face(p.g); cat = quad("cat", (0, 0, 0), .6, 1.2); y = fig("sister", (0, 0, 0)); fy = face(y)
    def look(u, s):
        o(s * 1.7, 2.6); z = .60 + .85 * out(s / 1.1, 2) ** 1.4; p.e.location = (.03 * math.sin(s * 9), -.34, z); q = 1 + .28 * math.sin(s * 16) * math.exp(-1.5 * s); p.e.scale = (1.35 / q, 1.35, 1.35 * q); f(1.35 * pop((s - .12) / .2), .04, .012 + .05 * smooth(s, .15, .3), .6, 0, .018 * smooth(s, .2, .8)); p.g["brows"](-.7, 2.4); p.g["head"].rotation_euler = (-.10 - .35 * smooth(s, .3, 1), 0, 0); squash(p.g["root"], 1 + .22 * smooth(s, .1, .3))
        cat["root"].location = (.98 - .2 * s, 1.0, .9 + .55 * s); cat["root"].rotation_euler = (2.6 + s, .4, .6 + 1.5 * s); gallop(cat, s, 3, 1); y["root"].location = (-.85, 1.0, .35 + .6 * s); y["root"].rotation_euler = (.3, -.4 - 1.6 * s, 0); flail(y, s * 3); fy(1.1, .05, .05)
        return cam(s, (-.5, -2.5, .75), (.20, -1.75, 1.05), 1.1, (0, 0, .72), (0, 0, .98), 31, None, whip=-1.5)
    return look


@shot("en_swim", ROOM)
def _():
    room("sky", window=1.35, h=6, pictures=((-1.25, 1.7, "yellow"),)); t = table((0, -.15, 0), 1.3, .7, .46, "white"); bw = bowl(t, (0, -.1, .485), .17, "teal"); g = fig("grandpa", (0, .1, 0)); f = face(g); e, wob = soup_blob(.16); d = poof(12); ch = box((.5, .5, .06), mat("wood"), None, (0, .55, .28)); ck = box((.5, .06, .7), mat("wood"), None, (0, .80, .62))
    def look(u, s):
        x = max(0, s - .16); z = .10 + 3.3 * x ** 1.25 if x else .10 - .10 * smooth(s, 0, .13); g["root"].location = (0, .10, z); squash(g["root"], .66 if s < .14 else 1.42 - .35 * min(1, x)); reach(g, 3.0, 3.0, .12, .12); run(g, s, 6, .7); g["head"].rotation_euler = (-.35, 0, 0); f(1.2, .062, .055, .7, 0, .02); g["brows"](.9, 1); e.location = (.06 * math.sin(s * 12), -.02, 1.45 + 2.5 * s); wob(s * 2); blow(d, s, .16, (0, 0, .05), 1.1); ch.rotation_euler = (2 * x, x, 0); ch.location.z = .28 + x; ck.location.z = .62 + 1.4 * x; ck.rotation_euler = (3 * x, x, 0); bw.location.z = .485 + 1.0 * x; bw.rotation_euler = (x, 3 * x, 0)
        return cam(s, (.5, -2.5, .35), (.2, -2.3, .30), .75, (0, 0, .9), (0, .1, 2.25), 25, None, [(.16, .10)])
    return look


@shot("en_slurp", ROOM)
def _():
    o, p = base("ceiling_lunch"); f, fy = face(p.g), face(p.y)
    def look(u, s):
        o(s * 1.5 + .8, 3); g = p.g; x = out(s / .55, 2); p.e.location = (-.30, -.30, 1.74 + .02 * math.sin(s * 30)); p.e.scale = (lerp(1.5, .15, x), 1.0, lerp(1.1, .30, x)); m = .055 if s < .55 else .012; f(1.1 if s < .55 else .35, .060 if s < .55 else .075, m, .7); g["head"].scale = (1 + .20 * pulse(s, .60, .25), 1 + .1 * pulse(s, .60, .25), 1 - .12 * pulse(s, .60, .25)); fy(1.35, .05, .075, .5); p.y["root"].location = (-.62, -.10, .10); squash(p.y["root"], 1 + .15 * pop(s / .3)); p.y["head"].rotation_euler = (-.75, 0, .15)
        return cam(s, (.45, -2.6, 1.7), (-.02, -1.75, 1.42), .7, (-.25, 0, 1.75), (-.30, 0, 1.38), 27, None, [(.55, .05)], whip=0)
    return look


@shot("en_scale", DAY)
def _():
    o, p = base("cow_scale"); c = p.c; ey = [ball(.085, mat("white", .2), c["head"], (-.165, s * .150, .105), seg=16) for s in (-1, 1)] + [ball(.040, mat("black", .1), c["head"], (-.240, s * .172, .110), seg=12) for s in (-1, 1)]; hs = [hen((0, 0, 0), 1, 1.3, col) for col in ("white", (.5, .25, .1), "white")]
    def look(u, s):
        o(.3 + s * 1.9, 3); up = max(0, s - .60); c["root"].location.z = .20 + .55 * out(s / .6, 2) + 5.0 * up ** 1.25; squash(c["root"], 1 + .10 * math.sin(s * 22) - .30 * pulse(s, .60, .12) + .5 * min(1, up * 3)); k = min(len(p.num) - 1, int(out(s / .52, 2) * (len(p.num) - 1) + .01))
        for i, n in enumerate(p.num): n.scale = ((1.3 + .35 * pulse(s, .56, .2) if i == len(p.num) - 1 else 1.15),) * 3 if i == k else (0, 0, 0)
        p.sc.rotation_euler = (0, .05 * jolt(s, .02) + .10 * jolt(s, .62), 0)
        for i, h in enumerate(hs): h["root"].location = (-1.6 + 1.5 * i, 1.8 + .4 * i, .1 + max(0, s - .2 * i) * 1.3); h["root"].rotation_euler = (0, 4 * s * (-1) ** i, i); [setattr(h["wing" + q], "rotation_euler", (0, z * (.9 + .8 * math.sin(s * 40 + i)), 0)) for q, z in (("L", 1), ("R", -1))]
        return cam(s, (-1.3, -3.6, .55), (-.55, -4.7, .95), .8, (-.05, 0, .95), (-.05, 0, 1.50), 24, 26, [(.60, .12)], whip=2.0)
    return look


def cowsky(n=5):
    cl = [cloud((x, y, z), k, i) for i, (x, y, z, k) in enumerate(((-2.2, 3.5, -.9, 1.0), (2.3, 4, .4, 1.0), (0, 7, -1.8, 2.0), (-3.4, 9, 2.4, 1.4), (3.4, 10, 3.0, 1.5), (0, 16, -4, 4)))]; return cl


@shot("en_cowface", DAY)
def _():
    cowsky(); c = moocow(); r = fig("ref", (1.4, 2.4, 1.9)); b = football(None, r=.18); h = hen((0, 0, 0), 1, 1.3)
    def look(u, s):
        c["root"].location = (0, .55, -.35 + .05 * math.sin(s * 9)); c["root"].rotation_euler = (.12 * math.sin(s * 8), 0, PI / 2 - .25 + .10 * math.sin(s * 5)); c["head"].rotation_euler = (.10 * math.sin(s * 13), .18 + .10 * math.sin(s * 11), 0); c["say"](talk(s, .03, .085, 4), .09); c["body"].scale = (1, 1, 1 + .06 * math.sin(s * 14)); [setattr(g, "rotation_euler", (.5 * math.sin(s * 14 + i), .8 * math.sin(s * 14 + i * 1.6), 0)) for i, g in enumerate(c["legs"])]; e = pop(s / .2); [setattr(o, "scale", (1.25 * e if i < 2 else e,) * 3) for i, o in enumerate(c["pop"])]
        spin(r["root"], s, (1.15, 2.4, 1.0), (-.5, 0, .9)); flail(r, s * 3); spin(b, s, (-1.0, 1.6, .5), (.3, 0, 1.0)); spin(h["root"], s, (-1.2, 2.0, 1.8), (.5, 0, -.3), (0, 1.6, .2))
        return cam(s, (-.30, -3.0, .9), (.05, -2.35, .98), .9, (0, 0, .90), (0, 0, 1.02), 25, None, [(.02, .06)], whip=-1.6)
    return look


@shot("en_cowface2", DAY)
def _():
    look1 = SHOTS["en_cowface"][0]()
    def look(u, s): look1(u, s + .42); return cam(s, (-.75, -1.75, .95), (-.28, -1.45, .98), .6, (.02, 0, 1.0), (0, 0, 1.02), 24, 25, [(.02, .05)])
    return look


@shot("en_cowfly", DAY)
def _():
    cowsky(); c = moocow(); g = fig("grandma", (0, 0, 0)); y = fig("you", (0, 0, 0)); fg, fy = face(g), face(y); hs = [hen((0, 0, 0), 1, 1.2) for _ in range(3)]
    def look(u, s):
        c["root"].location = (.10, 1.0, .10 + .25 * math.sin(s * 4)); c["root"].rotation_euler = (s * 5.2, .25 * math.sin(s * 6), .5 + 1.2 * s); c["say"](talk(s, .04, .08, 4)); [setattr(q, "rotation_euler", (0, 1.1 * math.sin(s * 15 + i * 1.6), 0)) for i, q in enumerate(c["legs"])]; c["tail"].rotation_euler = (s * 20, 0, 0)
        g["root"].location = (-.85 + .1 * s, -.3, -.35 + .4 * s); g["root"].rotation_euler = (.2, .5 - 1.0 * s, .3); flail(g, s * 3); fg(1.1, .05, .05); y["root"].location = (.85, -.1, 1.55 - .2 * s); y["root"].rotation_euler = (0, 2.4 + 1.2 * s, 0); flail(y, s * 3); fy(1.2, .05, .06)
        for i, h in enumerate(hs): a = s * 3.5 + i * 2.1; h["root"].location = (1.35 * math.cos(a), 1.0 + math.sin(a), .85 + .8 * math.sin(a * .7 + i)); h["root"].rotation_euler = (0, 0, a + PI); [setattr(h["wing" + q], "rotation_euler", (0, z * (.9 + .8 * math.sin(s * 40 + i)), 0)) for q, z in (("L", 1), ("R", -1))]
        return cam(s, (0, -3.6, .7), (.25, -4.4, .85), .9, (0, .6, .85), (0, .6, .90), 27)
    return look


@shot("en_match", DAY)
def _():
    o, p = base("match_up"); fs = [face(f) for f, _ in p.fs]; b2 = football(None, r=.15)
    def look(u, s):
        o(.25 + s * 1.9, 2.6); [q(1.2, .05, .055, .6) for q in fs]; x = out(s / .75, 2); p.b.scale = (0, 0, 0); b2.location = (.02 + .30 * math.sin(s * 5), lerp(-.6, -3.05, x ** 1.5), lerp(.15, .92, x)); b2.rotation_euler = (s * 9, s * 5, 0)
        for i, (f, q) in enumerate(p.fs): f["root"].location.z = q[2] * .3 + 2.0 * max(0, s - .08 * (i % 4)) ** 1.3; squash(f["root"], 1.2 + .1 * math.sin(s * 16 + i))
        return cam(s, (.5, -3.4, .30), (.05, -3.9, .55), .75, (0, 2, .7), (.02, 2, 1.65), 28, None, whip=1.8)
    return look


@shot("en_space", SPACE)
def _():
    e = S.earth(2.1, None, (.3, 3.6, -1.75), 64, (.2, .3, 0)); sp = [(fig(w), a, r) for w, a, r in (("kevin", .3, 1.0), ("a", 1.5, .95), ("ref", 2.5, .85), ("sister", 3.9, 1.1), ("a", 5.1, 1.05))]; fc = [face(d) for d, _, _ in sp]; b = football(None, r=.17); c = moocow(); goal = empty(); w = mat("white", .4, emit=.2); [cyl(.05, 1.0, w, goal, (x, 0, .5), seg=12) for x in (-.8, .8)]; q = cyl(.05, 1.65, w, goal, (0, 0, 1.0), seg=12); q.rotation_euler = (0, PI / 2, 0); [S.tube((-.8 + .2 * i, .1, 0), (-.8 + .2 * i, .1, 1.0), .008, w, goal) for i in range(9)]; [S.tube((-.8, .1, .2 * i), (.8, .1, .2 * i), .008, w, goal) for i in range(5)]
    def look(u, s):
        for i, ((d, a, r), f) in enumerate(zip(sp, fc)): a = a + s * 1.1; d["root"].location = (r * .92 * math.cos(a), .1 + .35 * math.sin(a * 2), 1.15 + r * .85 * math.sin(a) - .35); d["root"].rotation_euler = (.5 * math.sin(s * 3 + i), s * (2.2 if i % 2 else -2.0) + i, 0); flail(d, s * 3); f(1.25, .05, .06, .55); d["root"].scale = (1.05,) * 3
        b.location = (.10, -.55, .62 + .1 * math.sin(s * 6)); b.rotation_euler = (s * 4, s * 3, 0); goal.location = (-.55, 1.4, 1.35 + .1 * s); goal.rotation_euler = (.3 + s * .5, .35 + .5 * s, .3); c["root"].location = (1.5 - 1.1 * s, 2.6, 1.9); c["root"].rotation_euler = (0, .4 + 1.5 * s, .2); c["root"].scale = (.6,) * 3
        return cam(s, (0, -2.4, 1.0), (.1, -4.3, .95), .85, (0, 0, .85), (0, 0, .75), 29, None, [(.02, .06)])
    return look


@shot("en_cat", ROOM)
def _():
    room("rose", window=None, pictures=()); cal = [HELP["calendar"](d, (0, 2.10 - .03 * i, 2.02)) for i, d in enumerate(("MONDAY", "TUESDAY", "WEDNESDAY"))]; mesh_ob(S.torus(.55, .10), mat("yellow", .9), None, (0, .0, .02)); cyl(.55, .03, mat("teal", .95), None, (0, 0, .02), seg=48); c = quad("cat", (0, 0, 0), .7, 1.7); lamp = sofa((-1.5, 1.4, 0), "lilac", 1.2); y = fig("you", (1.05, 1.0, 0), .3); f = face(y); h = hen((0, 0, 0), 0, 1.0); pg = [box((.42, .01, .34), mat("white", .8), None) for _ in range(3)]
    def look(u, s):
        for i, o in enumerate(pg): x = s - .5 * (i + 1) + .08; o.location = (.05 - .9 * x * (1 if i % 2 else -1), 1.7 - .8 * x, 2.0 + .9 * x) if x > 0 else (0, 0, -90); o.rotation_euler = (3 * x, 5 * x, x)
        h["root"].location = (-1.35 + 1.75 * s, .7, 1.75 - .35 * s + .08 * math.sin(s * 9)); h["root"].rotation_euler = (0, .25, 0); [setattr(h["wing" + q], "rotation_euler", (0, z * (.9 + .8 * math.sin(s * 40)), 0)) for q, z in (("L", 1), ("R", -1))]
        for i, k in enumerate(cal): k.scale = (1 + .25 * pulse(s, .06 + .5 * i, .12),) * 3 if (i == 0 or s > .5 * i) else (0, 0, 0)
        c["root"].location = (0, 0, 1.45 - .16 * s); c["root"].rotation_euler = (.12 * math.sin(s * 2), PI - .5 + .5 * s, .8 + .3 * s); gallop(c, s, .5, 1.0); c["head"].rotation_euler = (0, 0, .4 * math.sin(s * 2)); y["head"].rotation_euler = (-.30, 0, .45); f(.9, .03, .01, .7, -.012, .012); y["root"].location.z = .15 + .04 * math.sin(s * 3)
        return cam(s, (.55, -3.6, 1.15), (.0, -2.45, 1.35), 1.6, (0, .2, 1.05), (.16, .2, 1.18), 33, None, n=1)
    return look


@shot("en_thursday", ROOM)
def _():
    o, p = base("cat_thursday"); c = p.c; d = poof(16); jars = [ball(.09, mat(k, .4), None) for k in ("red", "blue", "green")]; y = fig("you", (1.05, 1.0, 0), .3); f = face(y)
    def look(u, s):
        T = .13; o(1.0, 2.0); [setattr(q, "location", (0, 0, -90)) for q in p.dust]; c["root"].location = (0, 0, max(0, 2.2 * (1 - s / T))); z = 1.3 if s < T else 1 - .62 * math.exp(-7 * (s - T)) * math.cos(20 * (s - T)); squash(c["root"], z, 1.75); c["body"].location.z = .27; c["head"].rotation_euler = (-.05, 0, -.7 * smooth(s, .55, .65)); [setattr(e, "scale", (1.35, 1.2, 1.35)) for e in c["eyes"]]; blow(d, s, T, (0, 0, .05), 1.25, 1.3)
        for i, j in enumerate(jars): j.location = (-1.0 + .22 * i, .9, .09 + .8 * abs(math.sin(max(0, s - T) * 7 + i * .3)) * math.exp(-2 * s))
        y["root"].location.z = .6 * max(0, math.sin(min(PI, max(0, s - T) * 8))); f(1.3, .05, .06, .5); flail(y, s * 3, .8)
        return cam(s, (0, -3.0, .62), (0, -2.35, .80), .9, (0, .2, .75), (0, .2, .72), 27, None, [(T, .26)])
    return look


@shot("en_house", DAY)
def _():
    o, p = base("house_tied"); fs = [face(d) for d in p.f]; h = hen((0, 0, 0), .5, 1.2)
    def look(u, s):
        o(s * 2.6, 4.5); j = .38 * abs(math.sin(s * 8.5)) + .35 * s; p.h.location.z = j; p.h.rotation_euler = (0, .10 * math.sin(s * 11), 0)
        for r, a, b in p.ropes: S.set_tube(r, (a[0], a[1], a[2] + j), b, .03)
        for i, (d, r) in enumerate(zip(p.f, p.hold)): d["root"].location.z = max(0, .42 * math.sin(s * 8.5 + i * .5)) + .25 * s; d["root"].rotation_euler.x = -.35; run(d, s, 5, .9); squash(d["root"], 1.12 + .14 * math.sin(s * 17)); reach(d, 2.6, 2.6, .02, .02); q = d["root"].location; S.set_tube(r, (q.x, q.y + .28, q.z + .86), (q.x * .9, .72, 1.75 + j), .022)
        h["root"].location = (.72, 1.2, 3.3 + j + .4 * s); h["root"].rotation_euler = (0, 5 * s, 0); [setattr(h["wing" + q], "rotation_euler", (0, z * (.9 + .8 * math.sin(s * 40)), 0)) for q, z in (("L", 1), ("R", -1))]
        return cam(s, (1.7, -4.3, .45), (.7, -5.1, .75), .9, (0, .4, 1.1), (0, .4, 1.45), 27, None, [(.05, .08), (.45, .08), (.82, .08)], whip=1.6)
    return look


@shot("en_garden", DAY)
def _():
    o, p = base("garden_leaves"); f, fy = face(p.gn), face(p.y); d = poof(14, (.35, .20, .08))
    def look(u, s):
        o(s * 2.3, 3.0); z = .10 + 1.9 * out(s / 1.15, 2); p.g.location.z = z; p.g.rotation_euler = (.03 * math.sin(s * 6), .10 * math.sin(s * 7), .25 * s); squash(p.g, 1 + .12 * jolt(s, .05)); f(1.2, .06, .06); reach(p.gn, 2.7 + .4 * math.sin(s * 22), 2.7 + .4 * math.cos(s * 20), .4, .4); fy(1.2, .05, .06); squash(p.y["root"], 1 + .18 * math.exp(-3 * s)); p.y["root"].location = (-.75, -1.55, .35 * abs(math.sin(s * 8))); reach(p.y, 2.7, 2.7, .3, .3); blow(d, s, .03, (0, -.3, .05), 2.0, 1.4)
        return cam(s, (1.0, -4.4, .5), (.35, -4.9, .7), .9, (0, 0, .75), (-.02, 0, 1.75), 27, None, [(.03, .12)])
    return look


@shot("en_fine", ROOM)
def _():
    o, p = base("receipt_gravity"); g = p.g; f = face(g); st = [ball(.05, mat("white", .95, emit=.3), None, seg=10) for _ in range(12)]; cl = fig("dad", (-.8, .9, .8)); fd = face(cl)
    def look(u, s):
        o(3.0 + s * 1.5, 6); p.r.location = (0, 0, -90); k = pop(s / .2); g["root"].location = (0, .1, .10); g["brows"](1.9, 0); f(.75, .070, talk(s, .03, .055, 7), .8); g["head"].rotation_euler = (.12, 0, .10 * math.sin(s * 24)); squash(g["root"], 1 - .10 * math.sin(s * 26)); g["head"].scale = (1 + .12 * k,) * 3; reach(g, 2.2, 2.2, .9, .9); spin(cl["root"], s, (-.75, .9, .6), (.1, 0, .8)); flail(cl, s * 3); fd(1.2, .05, .06)
        for i, b in enumerate(st): q = (s * 2.6 + i / 6) % 1; w = 1 if i % 2 else -1; b.location = (w * (.20 + .42 * q), .05, .92 + .18 * q); b.scale = (.6 + 1.6 * q,) * 3 if q < .8 else (0, 0, 0)
        return cam(s, (0, -2.3, .80), (0, -1.12, .88), .75, (0, 0, .78), (0, 0, .86), 29, 27, [(.02, .06)], whip=1.6)
    return look


@shot("en_super", DAY)
def _():
    hs = street(4.0, 7, -10); g = fig("grandma", (0, 0, 0)); f = face(g); cow = moocow(); d = quad("dog"); cape = box((.42, .03, .75), mat("red", .7), g["body"], (0, .17, -.10), .01); bag = empty(None); box((.26, .12, .20), mat("yellow", .5), bag, bevel=.03); arc(.08, .013, 0, PI, mat("yellow", .5), bag, (0, 0, .10)); cl = [cloud((-2.4 + 1.7 * i, 11, 4 + (i % 2)), 1, i) for i in range(4)]
    def look(u, s):
        x = out(s / .75, 2); g["root"].location = (lerp(-.9, .05, x), lerp(2.8, -1.1, x), lerp(2.2, 1.15, x)); g["root"].rotation_euler = (1.30, .25 * math.sin(s * 10), .15 * (1 - x)); g["head"].rotation_euler = (-1.10, 0, 0); reach(g, 2.95, .5, .05, .2); run(g, s, 4, .25); f(.8, .06, .035, .8); g["brows"](1.8, 0); g["root"].scale = (1.15, 1.15, 1.35); cape.rotation_euler = (.25 + .22 * math.sin(s * 26), 0, 0); bag.location = (g["root"].location[0] + .30, g["root"].location[1] + .25, g["root"].location[2] - .25)
        spin(cow["root"], s, (1.5, 2.6, 2.3), (-.4, 0, .3), (.2, .5, .1)); spin(d["root"], s, (-1.3, 1.6, .8), (.2, 0, .9), (0, 1.2, .3)); gallop(d, s, 4)
        return cam(s, (.5, -3.4, .95), (0, -3.2, 1.05), .75, (0, 0, 1.55), (0, 0, 1.28), 24, 26, whip=0)
    return look


@shot("en_sold", ROOM)
def _():
    o, p = base("sold"); g, y = p.f[0], p.f[1]; f, fy = face(g), face(y); d = poof(14); c = p.f[2]; fc = face(c)
    def look(u, s):
        T = .16; o(3.0, 3.0); p.sg.location = (0, .30, 1.18 + 2.2 * (1 - min(1, s / T) ** 2)); p.sg.scale = (1.45,) * 3; p.sg.rotation_euler = (0, .28 * jolt(s, T, 5, 26), 0); hit = s > T
        for q, k, x in ((g, f, -.55), (y, fy, .55)): q["root"].location = (x, -.15, .06 + .22 * max(0, math.sin(min(PI, max(0, s - T) * 7)))); q["root"].rotation_euler = (0, 0, 0 if hit else PI); squash(q["root"], spring(s, T, 1.2)); k(1.35 if hit else 0, .055, .070 if hit else .01, .45); reach(q, 2.7 if hit else 1, 2.7 if hit else 1, .6, .6); q["brows"](-.9, 2.5); q["head"].rotation_euler = (0, 0, 0)
        c["root"].location = (.02, .55, .42); c["root"].rotation_euler = (0, 0, 0); fc(.8, .06, talk(s)); reach(c, 1.5, 1.5, .4, .4); blow(d, s, T, (0, .2, .95), 1.2, 1.1)
        return cam(s, (0, -2.7, .90), (.0, -2.25, .95), .8, (0, 0, .72), (0, 0, .78), 28, None, [(T, .20)])
    return look


@shot("en_kevin", DAY)
def _():
    o, p = base("kevin_has_it"); f = face(p.k)
    def look(u, s):
        o(s * 1.15 + .02, 1.6); f(1.0, .085, talk(s, .025, .045), .85); p.k["brows"](-.3, 2); k = p.k["root"]; squash(k, 1 + .20 * jolt(s, .35, 5, 30) + .16 * jolt(s, .60, 5, 30)); reach(p.k, 1.15, 1.8 + .9 * math.sin(s * 20), -.25, .5)
        return cam(s, (.0, -1.55, .78), (.25, -3.9, 1.15), .85, (0, 0, .74), (0, 0, .80), 27, 30, [(.35, .10), (.62, .10)], whip=-1.8, n=2)
    return look


@shot("en_party", ROOM)
def _():
    o, p = base("kevin_party"); f = face(p.k); fs = [face(d) for d, _, _ in p.g]
    def look(u, s):
        o(s * 1.8 + .2, 2.6); f(1.0, .09, talk(s), .85); squash(p.k["root"], 1 + .10 * math.sin(s * 33)); [q(1.15 + .15 * math.sin(s * 9 + i), .05, .045 + .02 * math.sin(s * 22 + i), .5) for i, q in enumerate(fs)]
        for i, b in enumerate(p.fl): b.location.z = 2.32 - .25 * abs(math.sin(b.location.x * 1.3)) + .10 * math.sin(s * 17 + i)
        return cam(s, (-.5, -3.0, .8), (.2, -3.4, .95), .8, (0, .3, .62), (0, .3, .66), 27, None, [(.02, .06)], whip=1.6)
    return look


@shot("en_stuck", ROOM)
def _():
    o, p = base("kevin_party"); f = face(p.k); fs = [face(d) for d, _, _ in p.g]; run_ = p.g[1][0]; d2 = poof(8)
    def look(u, s):
        o(1.2, 2.6); f(.9, .085, .03, .85); [q(1.35, .055, .060, .45, 0, 0) for q in fs]; x = s / .38; go = math.sin(min(1, x) * PI) ** .7 if x < 1 else 0; a = .32; r = .36 + 1.05 * go; run_["root"].location = (r * math.cos(a), .20, .50 + r * math.sin(a)); run_["root"].rotation_euler = (0, .9 if x < .5 else 1.3, -.8); run(run_, s, 9, 1.1); squash(run_["root"], 1.2 if x < 1 else spring(s, .38, 1.4)); squash(p.k["root"], spring(s, .38, .8)); blow(d2, s, .38, (.35, .1, .55), .6, .8)
        return cam(s, (.9, -2.0, .95), (.45, -1.75, .92), .7, (.35, 0, .70), (.20, 0, .72), 27, None, [(.38, .16)])
    return look


@shot("en_snatch", DAY)
def _():
    o, p = base("buy_back"); box((60, 2.6, .04), M("pave", .9), None, (0, -.45, .005)); f, fk = face(p.g), face(p.k); p.note.scale = (0, 0, 0)
    def look(u, s):
        o(.4, 2.4); p.note.scale = (0, 0, 0); x = smooth(s, .30, .38); p.b.location = (lerp(.02, -.36, x), -.32, .44 + .10 * x); up = pop((s - .52) / .22) if s > .52 else 0; p.b.location = (lerp(p.b.location.x, -.10, up), lerp(-.32, -.10, up), p.b.location.z + .86 * up); p.b.scale = (1.1,) * 3; g, k = p.g["root"], p.k["root"]; pull = .10 * math.sin(s * 40) * (1 - x); g.location.x = lerp(-.45 + pull, -.10, up); g.location.z = .25 * math.sin(min(PI, max(0, s - .52) * 6)); k.location.x = .45 + pull + .5 * out((s - .34) / .4); k.location.z = .5 * math.sin(min(PI, max(0, s - .34) * 7)); k.rotation_euler = (0, 3.0 * out((s - .34) / .4), -.6); squash(g, 1.12 - .1 * math.sin(s * 30)); f(.8, .065, talk(s), .8); p.g["brows"](1.9, 0); fk(1.35, .05, .06, .45)
        reach(p.g, lerp(1.4, 2.9, up), lerp(1.4, 2.9, up), .3, .3); flail(p.k, s * 4) if x else reach(p.k, 1.4, 1.4)
        for q in p.coins: q.scale = (0, 0, 0)
        c, t, z = cam(s, (.4, -2.2, .75), (.10, -1.75, .95), .7, (.05, 0, .60), (-.10, 0, .66), 27, None, [(.34, .14)]); return (c[0] - .1 * up, c[1] - .15 * up, c[2] - .25 * up), (t[0], t[1], t[2] + .30 * up), z   # up it goes, like a cup that was won
    return look


@shot("en_uhoh", DAY)
def _():
    street(5.0, 7, -10); c = moocow(); cars = [car("yellow", size=.6), car("blue", size=.6)]; b = football(None, r=.16); so = sofa((0, 0, 0), "rose", 1.2); d = quad("dog", size=1.0); h = hen((0, 0, 0), 1, 1.2); P = [(fig(w), q) for w, q in (("ref", (-.62, -.4, 1.72)), ("kevin", (.62, -.5, 1.55)), ("grandpa", (.02, -.6, 1.95)), ("a", (-.95, .4, 2.55)), ("sister", (.95, .4, 2.50)))]; fs = [face(p) for p, _ in P]
    things = [(c["root"], (.05, .9, 2.55), (.0, .2, .6)), (cars[0], (-1.1, .8, 3.45), (.3, .3, .4)), (cars[1], (1.05, .9, 3.35), (-.2, -.4, 2)), (b, (.33, -.6, 2.72), (0, 0, 0)), (so, (0, 1.4, 3.75), (.2, .3, .1)), (d["root"], (-.30, -.2, 3.15), (.1, .3, -.7)), (h["root"], (.95, -.3, 3.0), (0, .3, .6))]
    def look(u, s):
        w = .015 * math.sin(s * 2.4)
        for i, (o, q, r) in enumerate(things): o.location = (q[0], q[1], q[2] + w); o.rotation_euler = r
        c["say"](.012); dn = smooth(s, .36, .44)   # all of them look down
        for i, ((p, q), f) in enumerate(zip(P, fs)): p["root"].location = (q[0], q[1], q[2] + w * (1 + i % 2)); p["root"].rotation_euler = (0, .12 * (-1) ** i, 0); p["armL"].rotation_euler = (0, 1.5, 0); p["armR"].rotation_euler = (0, -1.5, 0); f(1.2, .022 + .02 * dn, .008 + .016 * dn, .6, 0, -.026 * dn); p["head"].rotation_euler = (.30 * dn, 0, 0); p["brows"](-.8, 2 * dn)
        z = out((s - .02) / .12) * .5 + out((s - .40) / .12) * .5 + .12 * s
        return (0, lerp(-4.7, -2.65, z), lerp(2.0, 2.12, z)), (0, 0, lerp(2.50, 2.28, z)), 28   # two crash zooms while everything is silent
    return look


@shot("en_falling", DAY)
def _():
    street(3.5, 7, -10); c = moocow(); cars = [car("yellow", size=.7), car("blue", size=.7)]; P = [(fig(w), a) for w, a in (("ref", .5), ("kevin", 2.4), ("grandpa", 3.6), ("a", 5.2))]; fs = [face(p) for p, _ in P]; b = football(None, r=.17); ln = [box((.025, .025, 1.4), mat("white", .5, emit=1), None) for _ in range(18)]; rng = random.Random(4); L = [(rng.uniform(-2, 2), rng.uniform(.6, 2.4), rng.uniform(0, 5)) for _ in ln]
    def look(u, s):
        z = 7.2 - 7.5 * s ** 1.35; c["root"].location = (0, .8, z); c["root"].rotation_euler = (.35 * math.sin(s * 12), .25, .55 + .4 * s); c["say"](.10, .10); squash(c["root"], 1.18); [setattr(g, "rotation_euler", (0, 1.2 * math.sin(s * 34 + i), 0)) for i, g in enumerate(c["legs"])]
        for i, (o, x) in enumerate(zip(cars, (-1.15, 1.2))): o.location = (x, 1.3, z + .9 - .5 * i); o.rotation_euler = (s * 2, .6 + s, i)
        for (p, a), f in zip(P, fs): p["root"].location = (1.0 * math.cos(a), -.2, z + .9 + 1.0 * math.sin(a)); p["root"].rotation_euler = (.3, a + 2.5 * s, 0); flail(p, s * 5, 1.3); f(1.4, .06, .08, .4)
        b.location = (.35, -.7, z + .3); b.rotation_euler = (s * 9, 0, 0)
        for o, (x, y, q) in zip(ln, L): o.location = (x, y, z - 1.5 + (q + s * 9) % 5)
        return (.2, -4.6, z + 1.9), (0, 0, z + .75), 27
    return look


@shot("en_crash", DAY)
def _():
    o, p = base("all_down"); c = moocow(); fs = [face(q) for q, *_ in p.ps]; d = poof(18); old = p.ob[0][0]
    def look(u, s):
        T = .10; o(.30 + s * 1.75, 2.9); old.location = (0, 0, -90); z = 3 * max(0, 1 - s / T); c["root"].location = (-.10, .9, z); c["root"].rotation_euler = (0, 0, .42); squash(c["root"], 1.3 if s < T else 1 - .55 * math.exp(-6 * (s - T)) * math.cos(17 * (s - T))); c["say"](.09 if s < .8 else .02, .09); blow(d, s, T, (-.1, .4, .05), 2.2, 2.0); [q(1.3, .06, .07, .5) for q in fs]
        return cam(s, (.3, -4.1, .75), (.05, -4.9, 1.15), 1.1, (0, 0, .85), (0, 0, .80), 27, 30, [(T, .30), (.36, .13), (.55, .13), (.75, .13), (.95, .10)])
    return look


@shot("en_soupback", ROOM)
def _():
    o, p = base("soup_back"); f = face(p.g); y = fig("sister", (-.85, .9, 0), .4); fy = face(y); dg = quad("dog", (.85, .9, 0), -.5, 1.1)
    def look(u, s):
        T = .28; o(s * 1.45, 2.4); hit = s * 1.45 > .407; f(1.2 if not hit else (.02 if s < .85 else 1.25), .05, .05 if not hit else .012, .5, 0, .02 * (not hit)); p.g["brows"](-.8 if not hit else 0, 2.4); squash(p.g["root"], spring(s, T, 1.6)); fy(1.3, .055, .065 if hit else .02, .5); y["root"].location.z = .30 * max(0, math.sin(min(PI, max(0, s - T) * 7))); reach(y, 2.7 * hit, 2.7 * hit, .5, .5); dg["head"].rotation_euler = (-.3 if hit else 0, .2 * math.sin(s * 14), 0); dg["tail"].rotation_euler = (0, 0, math.sin(s * 28))
        return cam(s, (.5, -2.4, .95), (.0, -1.62, .92), 1.2, (0, 0, .82), (0, 0, .80), 29, None, [(T, .16)], whip=-1.4)
    return look


@shot("en_sun", ROOM)
def _():
    o, p = base("receipt_sun"); f, fm = face(p.g), face(p.gm)
    def look(u, s):
        o(s * 1.6 + .3, 2.8); x = pop(s / .22); p.g["root"].location = (-.20, -.30, .05 * abs(math.sin(s * 14))); p.g["root"].rotation_euler = (0, 0, .10); p.r.location = (.0, lerp(-.30, -.55, x), .48); p.r.scale = (1.08,) * 3; p.r.rotation_euler = (-.08, .08 * math.sin(s * 16), 0); f(1.1, .085, talk(s, .025, .045), .9); p.g["brows"](-.4, 2.4); fm(.2 + 1.2 * smooth(s, .35, .45), .045, .012 + .05 * smooth(s, .4, .5), .45); p.gm["root"].location = (.66, .55, 0); squash(p.gm["root"], 1 + .2 * smooth(s, .35, .45)); p.rays.rotation_euler = (0, s * 2.4, 0); p.sn.scale = (1.15 + .10 * math.sin(s * 14),) * 3
        return cam(s, (-.35, -1.75, .85), (.15, -2.7, 1.12), .9, (-.15, 0, .74), (.12, 0, .84), 27, 28, [(.02, .07)], whip=1.6)
    return look


@shot("en_sunface", ROOM)
def _():
    look1 = SHOTS["en_sun"][0]()
    def look(u, s): look1(u, s + 1.05); return cam(s, (.95, -1.6, .95), (.80, -.62, .92), .8, (.55, .3, .78), (.66, .5, .80), 28, 27, [(.02, .06)])
    return look


@shot("en_no", ROOM)
def _():
    o, p = base("receipt_sun"); f, fm = face(p.g), face(p.gm); gm = p.gm
    def look(u, s):
        o(1.6, 2.8); x = out(s / 1.3, 2); gm["root"].location = (lerp(.75, .17, x), lerp(.6, -.78, x), .62 + .30 * math.sin(min(1, s / 1.0) * PI)); gm["root"].rotation_euler = (1.12, .10 * math.sin(s * 5), -.25); gm["head"].rotation_euler = (-.95, 0, .1); reach(gm, 2.9 + .1 * math.sin(s * 9), 2.6, .25, .25); run(gm, s, 1.4, .5); fm(1.4, .075, .080 + .008 * math.sin(s * 20), .45); gm["brows"](-1.0, 3); p.g["root"].location = (-.52, .45, 0); p.g["root"].rotation_euler = (0, 0, .35); f(.9, .085, .02, .9); p.rays.rotation_euler = (0, s * 2, 0); p.sn.scale = (1.2,) * 3
        return cam(s, (.2, -2.6, .95), (.05, -2.15, 1.05), 1.1, (0, 0, .85), (0, 0, .98), 26, None, n=1, whip=0)
    return look


def eyes_in(ps, w, k):
    out_ = []
    for x, z, r in ps: e = empty(None, (x, 0, z)); [ball(r, w, e, (s * r * 1.15, 0, 0), scale=(1, .4, 1.15), seg=20) for s in (-1, 1)]; pu = [ball(r * .45, k, e, (s * r * 1.15, -r * .42, 0), scale=(1, .5, 1.2), seg=14) for s in (-1, 1)]; out_.append((e, pu, r))
    return out_


@shot("en_dark", DARK)
def _():
    ps = eyes_in(((-.24, .86, .075), (.30, .74, .075), (.02, .36, .045), (-.42, .30, .040), (.46, .32, .050)), mat("white", .5, emit=1.2), mat("black", .9, name="pupil"))
    def look(u, s):
        for i, (e, pu, r) in enumerate(ps):
            t = s - (.10, .22, .50, .62, .74)[i]; b = 0 if t < 0 else pop(t / .14) * (1 - pulse(s, .95, .06) * (i in (0, 1))); e.scale = (1, 1, max(.001, b)); d = smooth(s, .85, .95) * (1 if i == 0 else -1 if i == 1 else (.5, -.7, 1)[i - 2])   # grandma and grandpa look at each other
            for o, q in zip(pu, (-1, 1)): o.location.x = q * r * 1.15 + r * .42 * d
        return cam(s, (0, -2.7, .68), (0, -2.3, .66), 1.2, (0, 0, .60), None, 36, None, n=1)
    return look


@shot("en_dark2", DARK)
def _():
    ps = eyes_in(((0, .62, .15), (.40, 1.22, .05)), mat("white", .5, emit=1.2), mat("black", .9, name="pupil")); till = empty(None, (-.06, 0, 1.0)); text("2.99", .30, mat((.02, .85, .10), .5, emit=.7, name="glow"), till, (0, 0, 0))
    def look(u, s):
        till.scale = (pop((s - 1.02) / .10) if s > 1.02 else 0,) * 3
        for i, (e, pu, r) in enumerate(ps):
            b = 1 - pulse(s, .50, .06) if i == 0 else pop((s - .75) / .12); e.scale = (1 + .12 * jolt(s, .02), 1, max(.001, b)) if i == 0 else (1, 1, max(.001, b)); d = (0 if s < .62 else 1) * (i == 0)
            for o, q in zip(pu, (-1, 1)): o.location.x = q * r * 1.15 + r * .42 * d; o.location.z = r * .1 * d
        return cam(s, (0, -2.3, .60), (0, -1.9, .60), 1.4, (0, 0, .56), None, 36, None, n=1)
    return look
