"""What the potato needs to fall apart: four more faces, tears that stand in his eyes, jets of tears, hands that hold on to somebody who moves. For PotatoRig (series_potato.py, team C) and, but for the tears, for any other figure.
    p.act([(0, dict(face="dread")), (.5, dict(face="shout")), (1, dict(face="sob"))], T)
    wobble(p, "lean", lambda t: V(5 * math.sin(30 * t), 0, 0))      adds to a movement that act() has worked out; call p.simulate() after the last one
    grab(p, "L", lambda t: (place, palm, fingers), lambda t: how much 0 to 1)      in the room; after act() and wobble()
    wet(p, lambda t: 0 to 1)      Fountain(p, from, to) into act=, after p"""
from series_potato import *
import series_potato

series_potato.PFACE.update(
    dread=dict(grin=0, lids=((74, -66), (74, -66)), brow=(.006, 26, .006, 26), pupil=.66, smile=-.75, wide=1.0, skew=0, mouth=0, press=.4),      # he knows
    burst=dict(grin=0, lids=((88, -88), (46, -38)), brow=(.016, 22, -.003, 2), pupil=.34, smile=-.72, wide=1.2, skew=.26, mouth=0, press=.5),      # four years of it, about to come out
    shout=dict(grin=0, lids=((88, -84), (88, -84)), brow=(.012, 30, .012, 30), pupil=.55, smile=-.55, wide=1.35, skew=0, mouth=1.35, press=0),
    sob=dict(grin=0, lids=((-1, 1), (-1, 1)), brow=(.008, 38, .008, 38), pupil=1.0, smile=-.95, wide=1.75, skew=0, mouth=1.0, press=0))


def wobble(A, key, f): B = A.B[key] = A.B[key].copy(); n = len(B); B += np.array([np.atleast_1d(f(i / HZ - .6)) for i in range(n)], float).reshape(n, -1)
def grab(p, side, f, w):
    B = p.B["hand" + side] = p.B["hand" + side].copy(); q = -1 if side == "L" else 1
    for i in range(len(B)):
        t = i / HZ - .6; g = float(w(t))
        if g < .001: continue
        r = p.body_at(t); M = np.array(r[0] @ r[1]); I = np.linalg.inv(M); a, c, e = f(t); B[i, :3] = lerp(B[i, :3], I[:3, :3] @ V(a) + I[:3, 3], g); B[i, 3:6] = unit(lerp(B[i, 3:6], unit(I[:3, :3] @ V(c)), g)); B[i, 6:9] = unit(lerp(B[i, 6:9], unit(I[:3, :3] @ V(e)), g))
def tear_mat(): return mat("#cfeeff", .04, coat=1, emit=.45)
def drop(r, parent=None):   # a tear: round below, pointed above, 1 = its radius
    o = lathe([(1e-4, -1), (.5, -.87), (.87, -.5), (1, 0), (.86, .5), (.52, 1.1), (.2, 1.75), (1e-4, 2.1)], tear_mat(), parent=parent, n=14); o.modifiers.clear(); o.scale = (r,) * 3; return o
def wet(p, f):   # water that stands on the lower lid and trembles
    O = {n: ball(1.0, tear_mat(), parent=p.up, n=20) for n in "LR"}
    def g(s, t):
        k = float(np.clip(f(t), 0, 1.3))
        for i, (n, o) in enumerate(O.items()): o.hide_render = k < .05; ll = math.radians(s.g("lid" + n, t)[1]); o.location = s.eo[n] + V((-.10, .10)[i] * s.er, -s.er * .76, math.sin(max(ll, -1.0)) * s.er * .82 + .003); o.scale = (s.er * .62 * max(k, .01) ** .5, s.er * .30, s.er * .26 * max(k, .01) * (1 + .25 * math.sin(2 * PI * 4.1 * t + i)))
    p.after.append(g); return p


class Fountain:
    """Crying like a garden hose: drops in an arc from the outer corner of both eyes."""
    def __init__(s, p, t0, t1, n=34, seed=3, v=.95, spread=1.0):
        s.p = p; r = np.random.RandomState(seed); s.d = [(drop(1.0), "LR"[i % 2], lerp(t0, t1, (i + r.rand()) / n), r.uniform(.8, 1.15) * v, r.normal(0, .10) * spread, r.normal(0, .16) * spread, r.uniform(.0050, .0090)) for i in range(n)]; s.memo = {}
    def born(s, k, n, t0):   # where the eye was when the drop left it
        if k not in s.memo: p = s.p; r = p.body_at(t0); M = np.array(r[0] @ r[1]); q = -1 if n == "L" else 1; s.memo[k] = (M[:3, :3] @ (p.eo[n] + V(q * p.er * .75, -p.er * .55, -p.er * .10)) + M[:3, 3], unit(M[:3, :3] @ V(q * .85, -.38, 0)))
        return s.memo[k]
    def apply(s, t):
        for k, (o, n, t0, v, a, b, r) in enumerate(s.d):
            x = t - t0; o.hide_render = not 0 < x < .85
            if o.hide_render: continue
            p, d = s.born(k, n, t0); vel = d * v * .62 * s.p.size ** .5 + V(a, a * .5, 1.02 * v + b); q = p + vel * x + V(0, 0, -4.4) * x * x / 2 * 1.6; w = vel + V(0, 0, -4.4 * 1.6 * x); o.matrix_basis = Matrix.LocRotScale(Vector(q), Matrix(frame(x=unit(np.cross((0, 1, .01), -w)), z=-unit(w))).to_quaternion(), Vector((r, r, r * 1.15)) * min(1, x / .05))
