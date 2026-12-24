"""The people of the bank story: grown-up figures from assets/bank_story/people.npz (made by tools/bank_cook.py), posed and given a face
frame by frame with numpy, then written into Blender meshes. Model space: metres, feet at 0, the figure looks along -Y, its left is +X."""
import json, math
from pathlib import Path
import numpy as np

A = Path(__file__).resolve().parent.parent / "assets/bank_story"
D = dict(np.load(A / "people.npz")); META = json.loads((A / "people.json").read_text())
BN = [str(b) for b in D["bones"]]; IX = {b: i for i, b in enumerate(BN)}; PAR = D["parent"]; EX = {str(n): i for i, n in enumerate(D["ex_names"])}
TEX = A / "tex"


def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) or 1)
def rot(axis, deg):
    x, y, z = unit(axis); c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])
def euler(p=0, y=0, r=0):
    """Nod (+ = down/forward), turn (+ = to its left), tilt (+ = to its left)."""
    return rot((0, 0, 1), y) @ rot((1, 0, 0), p) @ rot((0, 1, 0), r)
def frame(d, n):
    d = unit(d); n = unit(np.asarray(n) - d * np.dot(n, d)); return np.stack([d, n, np.cross(d, n)], 1)
def slerp(A_, B_, t):
    R = A_.T @ B_; ang = math.degrees(math.acos(np.clip((np.trace(R) - 1) / 2, -1, 1)))
    if ang < 1e-3: return A_
    ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    return A_ @ rot(ax, ang * t) if np.linalg.norm(ax) > 1e-6 else A_

FACES = {   # names used by the shots -> weights of the face shapes
 "none": {}, "sly": {"mouth-corner-puller": .55, "eye-left-slit": .6, "eye-right-slit": .6, "eyebrows-left-up": .7, "eyebrows-right-down": .5}, "smile": {"mouth-corner-puller": .9, "eye-left-slit": .35, "eye-right-slit": .35, "mouth-elevation": .1},
 "grin": {"mouth-corner-puller": 1.15, "mouth-elevation": .15, "eye-left-slit": .5, "eye-right-slit": .5, "eyebrows-left-up": .3, "eyebrows-right-up": .3}, "focus": {"eyebrows-left-down": .8, "eyebrows-right-down": .8, "eye-left-slit": .5, "eye-right-slit": .5, "mouth-compression": .5},
 "dead": {"eye-left-closure": .42, "eye-right-closure": .42, "eyebrows-left-inner-up": .3, "eyebrows-right-inner-up": .3, "mouth-depression": .5}, "shock": {"eye-left-opened-up": 1, "eye-right-opened-up": 1, "eyebrows-left-up": 1, "eyebrows-right-up": 1, "mouth-open": .45},
 "dread": {"eye-left-opened-up": .8, "eye-right-opened-up": .8, "eyebrows-left-inner-up": 1, "eyebrows-right-inner-up": 1, "mouth-depression": .7, "mouth-retraction": .4}, "angry": {"eyebrows-left-down": 1, "eyebrows-right-down": 1, "nose-compression": .7, "nose-left-elevation": .5, "nose-right-elevation": .5, "mouth-compression": .4, "eye-left-slit": .3, "eye-right-slit": .3},
 "smug": {"mouth-corner-puller": .45, "eye-left-closure": .3, "eye-right-closure": .3, "eyebrows-left-up": .6, "eyebrows-right-up": .6}, "stern": {"eyebrows-left-down": .6, "eyebrows-right-down": .6, "mouth-compression": .8, "mouth-depression": .5}, "worry": {"eyebrows-left-inner-up": 1, "eyebrows-right-inner-up": 1, "mouth-depression": .4, "mouth-compression": .3},
 "hm": {"eyebrows-left-up": 1, "eyebrows-right-down": .4, "mouth-pursing": .5}, "blink": {"eye-left-closure": 1, "eye-right-closure": 1}, "talk": {"mouth-open": .5, "mouth-parling": .3},
}


class Person:
    """Numbers only. pose = {"bone": 3x3 matrix or (nod, turn, tilt)}, arms by target points, face by weights."""
    def __init__(s, name, dress=""):
        s.name, s.dress = name, dress; s.V = D[f"{name}.v"].astype(float); s.H = D[f"{name}.head"].astype(float); s.T = D[f"{name}.tail"].astype(float); s.parts = META["parts"][f"{name}.{dress}"]
        s.f, s.uv = D[f"{name}.{dress}.f"].astype(int), D[f"{name}.{dress}.uv"]; s.wi, s.ww = D["wi"], D["ww"]; s.F = D["ex"].astype(float) * float(D[f"{name}.hs"])

    def solve(s, pose=None, arms=None, face=None, gaze=(0, 0), curl=None):
        """World matrices (3x3, offset) of every bone. arms = {"L": dict(to=point of the wrist, pole=point, dir=finger direction, palm=normal, curl=0..1)}."""
        pose, arms, n = pose or {}, arms or {}, len(BN); R = np.zeros((n, 3, 3)); P = np.zeros((n, 3))   # P = place of the joint
        loc = {IX[k]: (v if isinstance(v, np.ndarray) else euler(*v)) for k, v in pose.items()}; fixed = {}
        def at(i):   # joint of bone i after its parent moved
            p = PAR[i]; return s.H[i].copy() if p < 0 else P[p] + R[p] @ (s.H[i] - s.H[p])
        done = np.zeros(n, bool)
        def go(i):
            if done[i]: return
            p = PAR[i]
            if p >= 0: go(p)
            P[i] = at(i) + (pose_root if p < 0 else 0); R[i] = fixed.get(i, (np.eye(3) if p < 0 else R[p]) @ loc.get(i, np.eye(3))) if i in fixed else (np.eye(3) if p < 0 else R[p]) @ loc.get(i, np.eye(3)); done[i] = True
        pose_root = np.asarray(pose.get("_move", (0, 0, 0)), float) if "_move" in pose else np.zeros(3)
        s.reach = {}
        for sd, a in arms.items():
            u1, u2, l1, l2, wr = (IX[f"{b}.{sd}"] for b in ("upperarm01", "upperarm02", "lowerarm01", "lowerarm02", "wrist")); sgn = 1 if sd == "L" else -1
            go(PAR[u1]); S = at(u1); E0, W0 = s.H[l1], s.H[wr]; a1, a2 = np.linalg.norm(E0 - s.H[u1]), np.linalg.norm(W0 - E0); to = np.asarray(a["to"], float); d = to - S; L = np.linalg.norm(d); L2 = min(L, (a1 + a2) * .995); d = d / L; to = S + d * L2; s.reach[sd] = L / (a1 + a2)
            ca = (a1 * a1 + L2 * L2 - a2 * a2) / (2 * a1 * L2); pole = np.asarray(a.get("pole", S + np.array([sgn * .5, .4, -1.0])), float) - S; pole = unit(pole - d * np.dot(pole, d)); E = S + a1 * (ca * d + math.sqrt(max(0, 1 - ca * ca)) * pole)
            hinge = unit(np.cross(E - S, to - E)); rest_d = unit(E0 - s.H[u1]); rest_h = unit(np.cross(rest_d, (0, -1, 0)))   # elbow bends towards the front
            Q = frame(E - S, hinge) @ frame(rest_d, rest_h).T; fixed[u1] = Q; fixed[u2] = Q; q2 = frame(to - E, hinge) @ frame(W0 - E0, rest_h).T; fixed[l1] = q2
            fd0 = unit(s.H[IX[f"finger3-1.{sd}"]] - W0); across = s.H[IX[f"finger2-1.{sd}"]] - s.H[IX[f"finger5-1.{sd}"]]; palm0 = unit(np.cross(fd0, across)) * sgn
            if palm0[2] > 0 and abs(palm0[2]) > .3: palm0 = -palm0   # in rest the palms look down and in
            if "dir" in a: h = frame(a["dir"], a.get("palm", (0, 0, -1))) @ frame(fd0, palm0).T
            else: h = q2 @ loc.get(wr, np.eye(3))
            fixed[wr] = h; hf = q2 @ rot(unit(W0 - E0), 0); tw_ = slerp(hf, h, .5); dd = unit(to - E); twn = tw_ @ frame(W0 - E0, rest_h); fixed[l2] = frame(dd, twn[:, 1]) @ frame(W0 - E0, rest_h).T
            s.palm0 = getattr(s, "palm0", {}); c = a.get("curl", .25); c = c if isinstance(c, (list, tuple)) else [c * .5, c, c, c, c]; ax = np.cross(fd0, palm0)
            for k in range(1, 6):
                fk = unit(s.H[IX[f"finger{k}-2.{sd}"]] - s.H[IX[f"finger{k}-1.{sd}"]]); al = rot(np.cross(fk, fd0), math.degrees(math.acos(np.clip(fk @ fd0, -1, 1))) * min(1, c[k - 1] * 1.4)) if k > 1 else None   # the fingers close beside each other, the little one too
                for j in range(1, 4):
                    amt = c[k - 1] * (78 if k > 1 else (30 if j == 1 else 45)); axx = ax
                    if k == 1: axx = unit(palm0 * -.2 * sgn + ax * .9)
                    elif j > 1: axx = unit(np.cross(fk, palm0))
                    loc[IX[f"finger{k}-{j}.{sd}"]] = rot(axx, amt) @ al if k > 1 and j == 1 else rot(axx, amt)
            if a.get("thumb"):   # 0..1: the thumb closes over the palm, for a hand that holds something
                t0 = unit(s.H[IX[f"finger1-2.{sd}"]] - s.H[IX[f"finger1-1.{sd}"]]); tg = unit(fd0 * .60 + palm0 * .62 + unit(across) * .10); ang = math.degrees(math.acos(np.clip(t0 @ tg, -1, 1))); loc[IX[f"finger1-1.{sd}"]] = rot(np.cross(t0, tg), ang * a["thumb"])
        for i in range(n): go(i)
        return R, P

    def verts(s, pose=None, arms=None, face=None, gaze=(0, 0)):
        """{part: points} of the posed figure, the key "body" is the skin."""
        V = s.V.copy(); ev = D["ex_verts"]; w = np.zeros(len(EX))
        for k, x in (face or {}).items(): w[EX[k]] += x
        w = np.clip(w, 0, 1.2); V[ev] += np.tensordot(w, s.F, 1); jaw = 0
        R, P = s.solve(pose, arms); B = P - np.einsum("nij,nj->ni", R, s.H)
        def skin(X, wi, ww): M = np.einsum("nk,nkij->nij", ww, R[wi]); T_ = np.einsum("nk,nkj->nj", ww, B[wi]); return np.einsum("nij,nj->ni", M, X) + T_
        out = {"body": skin(V, s.wi, s.ww)[:13380]}
        for p in s.parts:
            q = lambda k: D[f"p.{p}.{k}"]; o = q("off") * .1; o = np.stack([o[:, 0], -o[:, 2], o[:, 1]], 1); X = (V[q("ref")] * q("w")[..., None]).sum(1) + o * (float(D[f"{s.name}.hs"]) if p.startswith(("short", "bob", "pony", "eye", "Eye", "High", "eyel", "Teeth")) else 1)
            if p == "HighPolyEyes":
                for sd, sg in (("L", 1), ("R", -1)):
                    m = X[:, 0] * sg > 0; c = (X[m].min(0) + X[m].max(0)) / 2; X[m] = (X[m] - c) @ euler(gaze[1], gaze[0]).T + c
            out[p] = skin(X, q("wi"), q("ww"))
        s.R, s.P = R, P; return out

    def bone(s, name): i = IX[name]; return s.P[i], s.R[i]
    def tip(s, name): i = IX[name]; return s.P[i] + s.R[i] @ (s.T[i] - s.H[i])
