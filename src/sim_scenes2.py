"""Scenes 7 to 12 of the simulated what-if Shorts: mice, spoon, noodle, popcorn, cloud, ants. Same kit and rules as src/sim_scenes.py, which imports this
file inside Blender. Every scene shows the absurd thing itself on its first frame and ends on the same picture, so the replay has no seam."""
from sim_scenes import *  # noqa: F401,F403  the kit: person, cow, ball, box, Copies, Sky, track, beat ...


def rest(t): return t - P["total"]  # seconds until the end, negative: a motion written in this time joins the first frame without a jump
def meshes_of(root):
    out = []
    for c in root.children: out += [c] * (c.type == "MESH") + meshes_of(c)
    return out


def meadow(seed=3, n=700, spread=18, avoid=2.5, hills=True):
    cyl(160, 1, mat((.17, .42, .075), .95), None, (0, 0, -.5), seg=96); grass(n, spread, seed, avoid)
    if hills:
        for c, loc, s in (((.16, .40, .09), (-22, 62, -3), (34, 20, 12)), ((.12, .33, .08), (26, 78, -4), (40, 22, 17)), ((.20, .46, .11), (4, 90, -3), (50, 20, 11))): ball(1, mat(c, .95), None, loc, scale=s, seg=48)


def put(loc, turn=0.0, s=1.0, tip=(0, 0)):
    return Matrix.Translation(loc) @ Euler((tip[0], tip[1], turn)).to_matrix().to_4x4() @ Matrix.Diagonal((s, s, s, 1))


def eyes(parent, at, r, gap, look=(-1, 0, 0)):
    """Two round cartoon eyes on a head that looks along `look` (an axis of the parent)."""
    lx = Vector(look); side = Vector((-lx.y, lx.x, 0)); out = []
    for s in (-1, 1):
        p = Vector(at) + side * s * gap; out.append(ball(r, mat("white", .2), parent, p, seg=16)); ball(r * .58, mat("black", .1), parent, p + lx * r * .62, seg=12)
    return out


# ---------------------------------------------------------------- scene 7: an elephant and a heap of mice on a seesaw (heap and elephant true to scale)
def elephant():
    """3.2 m high at the shoulder, looks along -x, feet at z = 0."""
    root = empty(); g, dk = mat((.36, .38, .44), .8), mat((.27, .28, .34), .85); d = {"root": root}
    body = empty(root, (0, 0, 2.05)); ball(1, g, body, (.15, 0, .12), scale=(1.62, 1.06, 1.12), seg=40)
    for x, s in ((-.85, -1), (-.85, 1), (1.05, -1), (1.05, 1)):
        capsule(.36, 1.05, g, root, (x, s * .52, .88), 20); cyl(.40, .16, dk, root, (x, s * .52, .09), seg=24)
        for k in (-1, 0, 1): ball(.08, mat("white", .5), root, (x - .33, s * .52 + k * .17, .10), scale=(.6, 1, .8), seg=10)
    head = empty(body, (-1.55, 0, .62)); d["head"] = head; ball(.78, g, head, scale=(.95, .92, 1.02), seg=32); ball(.42, g, head, (-.46, 0, -.18), seg=24)
    d["ears"] = []
    for s in (-1, 1):
        e = empty(head, (.12, s * .62, .10)); d["ears"].append(e); ball(.78, g, e, (.14, s * .40, -.10), scale=(.16, .85, 1.0), seg=28); ball(.60, mat((.62, .40, .42), .8), e, (.06, s * .42, -.10), scale=(.14, .85, 1.0), seg=24)
        t = capsule(.075, .52, mat((.95, .92, .82), .3), head, (-.62, s * .34, -.52), 14, taper=.55); t.rotation_euler = (0, 2.2, 0)
    eyes(head, (-.60, 0, .22), .17, .34); d["trunk"] = []; prev = head
    for k in range(9):
        j = empty(prev, (-.72, 0, -.26) if k == 0 else (0, 0, -.21)); r = .27 - .015 * k; ball(r, g, j, (0, 0, -.08), scale=(1, 1, .9), seg=18); d["trunk"].append(j); prev = j
    tail = capsule(.045, .8, g, body, (1.80, 0, -.25), 10); tail.rotation_euler = (0, -.25, 0); ball(.10, dk, body, (1.92, 0, -.78), seg=10); return d


def mouse_mesh(color):
    f = mat(color, .8); p = mat("pink", .6); o = [ball(.026, f, None, (0, 0, .026), scale=(1.55, 1, 1), seg=12), ball(.019, f, None, (-.044, 0, .034), scale=(1.25, 1, 1), seg=10), ball(.005, p, None, (-.069, 0, .034), seg=6)]
    for s in (-1, 1): o += [ball(.014, p, None, (-.034, s * .018, .052), scale=(.4, 1, 1), seg=8), ball(.0042, mat("black", .1), None, (-.056, s * .012, .042), seg=6)]
    for k in range(4): o.append(tube((.036 + .014 * k, .006 * math.sin(k), .016), (.050 + .014 * k, .006 * math.sin(k + 1), .014), .0025, p))
    return join(o, "mouse")


def scene_mice():
    V = P["values"]; T = P["beats"]; Sky((.16, .46, .90), (.74, .90, 1.0), strength=.75, horizon=.42); sun((.75, -.35, .5), 4.0, reach=60); meadow(avoid=7); rng = random.Random(4)
    for i in range(5): cloud((-16 + 9 * i, 46 + 5 * (i % 2), 17 + 5 * (i % 3)), 3.2, i)
    HUB, ARM, TIP = 1.75, 5.2, .27; beam = empty(None, (0, 0, HUB)); box((2 * ARM + 3.2, 1.7, .22), mat("yellow", .5), beam, (0, 0, .11), .06)
    foot = cyl(1.5, HUB, mat("red", .5), None, (0, 0, HUB / 2), seg=4, r2=.12); foot.rotation_euler = (0, 0, math.pi / 4); cyl(.16, 2.0, mat((.85, .85, .88), .3), beam, seg=20).rotation_euler = (math.pi / 2, 0, 0)
    plate = cyl(1.95, .16, mat("teal", .5), beam, (-ARM, 0, .30), seg=48, bevel=.03); e = elephant(); e["root"].parent = beam; e["root"].location = (ARM, 0, .22)
    furs = [Copies(mouse_mesh(c), turned=True) for c in ((.42, .40, .40), (.62, .60, .58), (.40, .27, .17), (.85, .83, .80))]; N = 5200; pile = []; core = ball(1, mat((.36, .32, .30), .95), beam, (-ARM, 0, .38), seg=32)
    for v in core.data.vertices: v.co.z = max(0.0, v.co.z)  # half a ball, or it shows under the tray
    for k in range(N): z = (k + .5) / N; a = k * 2.399963; q = math.sqrt(1 - z * z); pile.append((q * math.cos(a), q * math.sin(a), z, rng.uniform(0, 6.3), rng.uniform(.95, 1.06)))
    disc = [(1.5 * math.sqrt(rng.random()), rng.uniform(0, 6.3), rng.uniform(0, 6.3), rng.random()) for _ in range(60)]
    R_ = lambda n: (3 * n * V["mouse"] / 1000 / .60 / math.tau) ** (1 / 3)  # half a ball of n mice as dense as water, 60% packed
    cheese = empty(); wedge = mat((1.0, .72, .10), .5); box((1.5, 1.2, .9), wedge, cheese, (0, 0, .45), .08); hole = mat((.62, .36, .02), .7)
    for x, y, z, r in ((-.45, -.6, .55, .16), (.1, -.6, .30, .12), (.45, -.6, .62, .19), (-.2, -.1, .9, .17), (.35, .25, .9, .13), (-.75, .1, .5, .15)): ball(r, hole, cheese, (x, y, z), scale=(1, .12, 1) if y < -.5 else (1, 1, .12), seg=18)
    hay = cyl(.42, .62, mat((.78, .60, .16), .95), None, seg=28, bevel=.03)

    def heap(n, t, wave=0.0):
        M0 = beam.matrix_world @ Matrix.Translation((-ARM, 0, .38)); G = [[] for _ in furs]
        if n < 100:
            for k, (q, a, r, u) in enumerate(disc[:int(n)]): j = .10 * abs(math.sin(t * 6 + u * 9)) * (u > .5); G[k % 4].append(M0 @ put((q * math.cos(a), q * math.sin(a), j), r, 1.9))
            core.scale = (.001,) * 3
        else:
            R0 = R_(n); m = min(N, int(n)); core.scale = (R0 * .97,) * 3
            for k in range(0, N, max(1, N // m)):
                x, y, z, r, u = pile[k]; v = Vector((x, y, z)); w = v.to_track_quat("Z", "Y").to_matrix().to_4x4(); h = R0 * u + wave * .06 * abs(math.sin(t * 7 + r * 3)); G[k % 4].append(M0 @ Matrix.Translation(v * h) @ w @ Matrix.Rotation(r, 4, "Z") @ Matrix.Diagonal((1.35, 1.35, 1.35, 1)))
        for c, g_ in zip(furs, G): c.set(g_)

    def apply(t):
        i = line_at(t); up = 1.0; full = V["mice"]
        if i in (1, 2): up = 0.0
        if i == 3: b = beat(3, t); up = smooth(b, .62, .86) + .10 * math.sin(min(1, max(0, (b - .86) / .14)) * math.tau) * (b > .86)
        if i == 5: b = beat(5, t); up = 1 - smooth(b, .12, .36) + smooth(b, .60, .84)
        a = lerp(TIP, -TIP, up) + (.02 * math.sin(t * 2.2) if i in (0,) else .02 * math.sin(rest(t) * 2.2) if i == 5 else 0); beam.rotation_euler = (0, a, 0); bpy.context.view_layer.update()
        heap(count(t) if i in (1, 2, 3) else full, t, 1.0 if i in (4, 5, 0) else 0)
        s = t if i == 0 else rest(t); hi = up * (1 if i in (0, 5) else .6)
        for k, j in enumerate(e["trunk"]): j.rotation_euler = (0, (.10 + .13 * hi) * (1 if k < 7 else -1) + .05 * math.sin(s * 3 + k * .5), 0)
        for k, x in enumerate(e["ears"]): x.rotation_euler = (0, 0, (-1, 1)[k] * (.25 + .35 * abs(math.sin(s * (5 if hi > .5 else 1.6)))))
        e["head"].rotation_euler = (0, -.10 * hi, .12 * math.sin(s * 1.4))
        b4 = beat(4, t); drop = smooth(b4, .22, .34)
        cheese.location = (-ARM - .2, -3.1, 6 * (1 - drop) - (0 if i == 4 else 90)); cheese.scale = (1.16,) * 3; cheese.rotation_euler = (0, 0, .5); hay.location = (ARM - 1.6, -3.1, .31 + 6 * (1 - drop) - (0 if i == 4 else 90)); hay.scale = (.86,) * 3
        base = ((-9.0, -18.5, 3.6), (-.35, 0, 4.2), 32.); tray = beam.matrix_world @ Vector((-ARM, 0, .4))
        if i == 0: return ((-9.0 + .25 * t, -18.5 + .25 * t, 3.6), base[1], 32.)
        close = (tuple(tray + Vector((-3.0, -4.6, 1.8))), tuple(tray + Vector((.7, 0, .15))), 38.); wide = ((-7.0, -21.5, 4.2), (0, 0, 3.2), 32.)
        if i == 1: return track([(T[1][0], close), (T[1][1], (tuple(tray + Vector((-3.4, -4.0, 1.7))), tuple(tray + Vector((1.2, 0, .1))), 36.))], t)
        if i == 2: return track([(T[2][0], (tuple(tray + Vector((-3.4, -4.0, 1.7))), tuple(tray + Vector((1.2, 0, .1))), 36.)), (T[2][1], wide)], t)
        if i == 3: return wide
        if i == 4: return track([(T[4][0], wide), (T[4][1], ((-3.5, -21.5, 3.6), (0, 0, 3.0), 32.))], t)
        return track([(T[5][0], ((-3.5, -21.5, 3.6), (0, 0, 3.0), 32.)), (T[5][0] + .92 * (T[5][1] - T[5][0]), base)], t)
    return apply


# ---------------------------------------------------------------- scene 8: a hole through Earth, dug with a spoon
def scene_spoon():
    V = P["values"]; T = P["beats"]; Sky((.004, .006, .03), (.05, .04, .16), 1.0, .85); sun((.80, -.45, .35), 3.8, reach=60); R0 = 5.0; A = math.pi / 4
    E = earth(R0, seg=96); bm = bmesh.new(); bm.from_mesh(E.data)  # a quarter of the ball is cut out towards the camera, the hole runs down its corner
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(math.atan2(*reversed(f.calc_center_median().xy)) + math.pi / 2) < A], context="FACES"); bm.to_mesh(E.data); bm.free()
    layers = [(1.0, mat((.40, .24, .12), .95)), (.975, mat((.62, .16, .05), .8, emit=.10)), (.76, mat((.90, .28, .04), .7, emit=.25)), (.545, mat((1.0, .52, .05), .6, emit=.55)), (.19, mat((1.0, .86, .35), .5, emit=1.0))]
    for a in (-math.pi / 2 - A, -math.pi / 2 + A):
        n = Vector((math.sin(a), -math.cos(a), 0)); n = n if n.dot(Vector((0, -1, 0))) > 0 else -n
        for k, (q, m) in enumerate(layers):
            bm = bmesh.new(); r = R0 * q * .998; vs = [bm.verts.new((r * math.sin(x) * math.cos(a), r * math.sin(x) * math.sin(a), r * math.cos(x))) for x in (j / 64 * math.pi for j in range(65))]; bm.faces.new(vs); bmesh.ops.triangulate(bm, faces=bm.faces[:]); o = mesh_ob(bm, m, smooth_=False); o.location = n * (.006 * k)
    core = ball(R0 * .19, layers[-1][1], seg=40)
    shaft = cyl(.27, 1, mat((.015, .02, .05), .9), None, seg=28); rim = [mesh_ob(torus(.31, .05), mat((.30, .18, .09), .9), None, (0, 0, s * (R0 + .02))) for s in (1, -1)]
    kid = person("orange"); kid["root"].rotation_euler = (0, 0, .3); W_ = 2.2
    def spoon():
        e = empty(); s = mat((.80, .82, .88), .18, spec=.9); capsule(.030, .56, s, e, (0, 0, .02), 12, scale=(1, .6, 1)); ball(.13, s, e, (0, 0, -.38), scale=(.8, .30, 1.2), seg=18); return e
    sp = spoon(); heap = [ball(1, mat((.42, .25, .12), .95), None, seg=24), ball(1, mat((.36, .21, .10), .95), None, seg=20)]; bits = Copies(join([ball(.055, mat((.45, .27, .13), .95), seg=8)])); penguin = person("black", "black", hair=(.02, .02, .025))

    def stand(d, z, up=1, x=-.62, turn=.35, s=W_):
        d["root"].location = (x, -.25, z); d["root"].rotation_euler = (0 if up > 0 else math.pi, 0, turn if up > 0 else turn); d["root"].scale = (s,) * 3

    def dig(t, z=R0):  # one scoop a second: down, up, over the shoulder
        x = t % 1.0; low = smooth(x, 0, .3) * (1 - smooth(x, .35, .6)); thr = smooth(x, .5, .72) * (1 - smooth(x, .85, 1)); stand(kid, z - .04, 1, -.85, 1.25); kid["body"].rotation_euler = (.55 * low, 0, 0); a = -1.1 + .55 * low - 1.2 * thr
        kid["armL"].rotation_euler = (a, .1, 0); kid["armR"].rotation_euler = (a, -.1, 0); bpy.context.view_layer.update(); h = kid["armL"].matrix_world @ Vector((.05, 0, -.20)); sp.location = h + Vector((.10, -.05, 0)); sp.rotation_euler = (0, -.75 - .5 * low + 1.7 * thr, 0); sp.scale = (1.5,) * 3; out = []
        if x > .55:
            f = (x - .55) * 1.0
            for k in range(9): r = random.Random(k + int(t) * 31); out.append((sp.location.x + .2 + (1.0 + r.uniform(0, 1.2)) * f * 1.3, sp.location.y + r.uniform(-.5, .5) * f, sp.location.z + .4 + (1.8 + r.uniform(-.3, .5)) * f - 4.4 * f * f))
        bits.set(out)

    def hole(q):  # q = how far through, 0 to 1
        L = max(.02, 2.02 * R0 * q); shaft.scale = (1, 1, L); shaft.location = (0, -.02, R0 * 1.01 - L / 2 + .02); rim[1].hide_render = q < .995

    def dirt(z=1.0):
        heap[0].location = (1.35, .15, R0 - .22); heap[0].scale = (.75 * z, .62 * z, .85 * z); heap[1].location = (2.0, .35, R0 - .50); heap[1].scale = (.5 * z, .45 * z, .5 * z)

    def apply(t):
        i = line_at(t); b = beat(i, t); base = ((-2.6, -21.5, 6.2), (0, 0, 2.15), 32.); near = ((-1.6, -9.4, 6.9), (.10, 0, 5.75), 36.); hide(penguin["root"]); kid["head"].rotation_euler = (.25, 0, 0); kid["legL"].rotation_euler = kid["legR"].rotation_euler = (0, 0, 0)
        if i == 0: hole(1); dirt(); dig(t + .62); return ((-2.6 + .3 * t, -21.5 + .4 * t, 6.2), base[1], 32.)
        if i == 1: hole(.02 + .02 * b); dirt(.35 + .25 * b); dig(t - T[1][0]); return track([(T[1][0], near), (T[1][1], ((-1.2, -8.6, 6.8), (.10, 0, 5.7), 36.))], t)
        if i == 2:
            hole(.06); dirt(.6 + .4 * b); dig(t * 2.4); stand(kid, R0 - .95 * smooth(b, .1, .8), 1, -.02, 0); kid["root"].location.y = -.35; return track([(T[2][0], ((-1.2, -8.6, 6.8), (.10, 0, 5.7), 36.)), (T[2][1], ((.6, -13.5, 6.4), (0, 0, 3.9), 34.))], t)
        if i == 3:
            q = smooth(b, .02, .80); bits.set([]); hole(max(.06, q)); dirt(); z = R0 - 2 * R0 * q; out = smooth(b, .80, .95)
            stand(kid, z - (1.0 if q < 1 else 0) * 0, 1 if q < 1 else -1, -.02 if q < 1 else -.02 - .7 * out, 0, W_ * lerp(.55, 1, out) if q > .05 else W_); kid["root"].location.y = -.45; kid["body"].rotation_euler = (0, 0, 0)
            if q >= 1: kid["root"].location.z = -R0 - .9 * math.sin(out * math.pi)
            for k, s in (("armL", 1), ("armR", -1)): kid[k].rotation_euler = (-1.2 + .8 * math.sin(t * 22), s * .2, 0) if q < 1 else (0, s * (.22 - 2.4 * out), 0)
            sp.location = kid["root"].location + Vector((.25, -.2, .45 if q < 1 else -.9)); sp.rotation_euler = (0, .6 * math.sin(t * 20) * (q < 1), 0); sp.scale = (1.2,) * 3; return track([(T[3][0], ((.6, -13.5, 6.4), (0, 0, 3.9), 34.)), (T[3][0] + .25 * (T[3][1] - T[3][0]), ((2.0, -22.5, 1.5), (0, 0, .2), 32.)), (T[3][1], ((2.4, -29.5, -2.4), (0, 0, -2.1), 32.))], t)
        if i == 4 or b < .42:
            bits.set([]); hole(1); dirt(); stand(kid, -R0, -1, -.95, .5); kid["body"].rotation_euler = (0, 0, 0); q = min(1, count(t) / V["fall"]) if i == 4 else 1; z = -R0 * 1.0 * math.cos(math.pi * q)  # half a swing: slow at both ends, fast in the middle
            hold = i == 4 and b < .45; kid["armL"].rotation_euler = (-1.6 if hold else -.3, .3, 0); kid["armR"].rotation_euler = (0, -.22, 0); sp.location = (0, -.42, (-R0 - .75) if hold else z + (.55 * smooth(q, .94, 1))); sp.rotation_euler = (0, 0 if hold else q * 25, 0); sp.scale = (2.0,) * 3
            kid["head"].rotation_euler = (.5 * smooth(b, .45, .6) if i == 4 else .5, 0, 0); return ((2.4, -29.5, -2.4), (0, 0, -2.1), 32.)
        x = smooth(b, .42, .98); hole(1); dirt(); dig(rest(t) + 5 + .62); return (vlerp((.8, -15.0, 6.6), base[0], x), vlerp((0, 0, 4.2), base[1], x), 32.)
    return apply


# ---------------------------------------------------------------- scene 9: one noodle around Earth
def scene_noodle():
    V = P["values"]; T = P["beats"]; Sky((.08, .10, .42), (.98, .56, .42), .25, .9); sun((.75, -.45, .4), 3.9, reach=70); R0 = 4.0; globe = earth(R0, seg=128); PHI = .52; F = Vector((math.sin(PHI), -math.cos(PHI), 0)); Z = Vector((0, 0, 1)); globe.rotation_mode = "QUATERNION"; EQ = Z.rotation_difference(-Z.cross(F)); SPIN = 0.0
    pasta = mat((1.0, .74, .26), .35, spec=.6); nood = link(bpy.data.objects.new("noodle", bpy.data.meshes.new("noodle"))); kid = person("orange"); S = 2.1; ball_ = ball(1.0, mat((.34, .13, .06), .8), None, (-7.4, 26, 6.0), scale=(1.7, 1.7, 1.6), seg=32); ball(1.0, mat((.75, .06, .02), .35), None, (-7.4, 25.5, 7.0), scale=(1.55, 1.5, .9), seg=28)
    puffs = [cloud((x, y, z), .55, k) for k, (x, y, z) in enumerate(((-4.6, 1.5, 3.4), (4.9, 1.0, 1.6), (-4.8, 0, -2.4), (4.4, .5, -3.6)))]
    # the sharing shot, far away: a crowd, everybody with a fork and one tiny piece
    G0 = Vector((600, 0, 0)); cyl(80, 1, mat((.95, .62, .30), .9), None, G0 + Vector((0, 0, -.5)), seg=64); crowd = [Copies(crowd_mesh(c), turned=True) for c in SHIRTS]; spots = []; rng = random.Random(3)
    for r in range(16):
        for c in range(-9, 10): spots.append((c * .95 + (r % 2) * .47 + rng.uniform(-.1, .1), 1.3 + r * .95, rng.uniform(-.2, .2)))
    def fork(s=1.0):
        e = empty(); m = mat((.82, .84, .90), .2, spec=.9); capsule(.020 * s, .42 * s, m, e, (0, 0, .21 * s), 10); box((.13 * s, .025 * s, .03 * s), m, e, (0, 0, .45 * s), .005)
        for k in range(4): capsule(.011 * s, .13 * s, m, e, ((k - 1.5) * .036 * s, 0, .53 * s), 8)
        return e
    fk = fork(); bit = capsule(.022, .05, pasta, fk, (0, -.03, .60), 12); bit.rotation_euler = (0, 1.4, 0); ps = person("orange"); ps["root"].location = G0

    def rope(frac, t, wig=1.0):  # from the mouth to the ground and on around the ball, frac of the way round
        mouth = Vector((0, 0, R0)) + F * .36 * S * 1.0 + Z * .70 * S; pts = []; A0, A1 = .30, math.tau - .06; end = A0 + (A1 - A0) * frac
        g0 = (Z * math.cos(A0) + F * math.sin(A0)) * (R0 + .10); n0 = 10
        for k in range(n0): x = k / n0; pts.append(mouth * (1 - x) ** 2 + 2 * x * (1 - x) * (mouth + F * .75 - Z * .35) + g0 * x * x)
        N = max(2, int(150 * frac)); side = Z.cross(F)
        for k in range(N + 1): a = A0 + (end - A0) * k / N; w = wig * min(1, k / 6) * .11 * math.sin(a * 26 - t * 16); pts.append((Z * math.cos(a) + F * math.sin(a)) * (R0 + .11) + side * w)
        vs, fs = [], []
        for k, p in enumerate(pts):
            d = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized(); u = d.cross(side).normalized(); r = .115 * (1 if 0 < k < len(pts) - 1 else .55)
            for j in range(10): q = j * math.tau / 10; vs.append(p + (u * math.cos(q) + side * math.sin(q)) * r)
            if k:
                for j in range(10): fs.append(((k - 1) * 10 + j, (k - 1) * 10 + (j + 1) % 10, k * 10 + (j + 1) % 10, k * 10 + j))
        L = len(vs); fs += [tuple(range(9, -1, -1)), tuple(range(L - 10, L))]; me = nood.data; me.clear_geometry(); me.from_pydata([tuple(v) for v in vs], [], fs); me.polygons.foreach_set("use_smooth", [True] * len(fs))
        if not me.materials: me.materials.append(pasta)
        me.update()

    def apply(t):
        i = line_at(t); b = beat(i, t); share = i == 4 or (i == 5 and b < .40); s = t if i == 0 else rest(t); base = ((.6, -17.2, 6.6), (0, 0, 2.6), 32.); fat = 0.0; frac = 1.0
        kid["root"].location = (0, 0, R0 - .02); kid["root"].rotation_euler = (0, 0, PHI); chew = 1 + .05 * math.sin(s * 15); kid["root"].scale = (S,) * 3; kid["head"].scale = (chew, chew, 2 - chew); kid["head"].rotation_euler = (.08 + .03 * math.sin(s * 15), 0, 0)
        for k, z in (("armL", .5), ("armR", -.5)): kid[k].rotation_euler = (-1.35 + .10 * math.sin(s * 15), z, 0)
        globe.rotation_quaternion = EQ @ Quaternion((0, 0, 1), SPIN - .10 * s)  # the noodle lies on the equator, north is on the left
        if i == 2: frac = 1 - .05 * b; fat = .12 * b
        if i == 3: frac = max(.012, 1 - smooth(b, 0, .86) * .988); fat = lerp(.12, 1, smooth(b, .05, .86))
        kid["body"].scale = (1 + .75 * fat, 1 + .85 * fat, 1); kid["head"].scale = tuple(x / y for x, y in zip(kid["head"].scale, kid["body"].scale)); rope(frac, s, 1.0)
        hide(ps["root"]) if not share else None
        if share:
            G = [[] for _ in crowd]
            for k, (x, y, r) in enumerate(spots): G[k % 8].append(put(G0 + Vector((x, y, .05 * abs(math.sin(t * 5 + k)))), r))
            for c, g_ in zip(crowd, G): c.set(g_)
            ps["root"].location = G0 + Vector((0, 0, 0)); ps["armR"].rotation_euler = (-1.9, -.1, 0); ps["armL"].rotation_euler = (0, .22, 0); b5 = beat(5, t); ps["head"].rotation_euler = (.05 + .1 * smooth(b, .5, .7), 0, -.18 * smooth(b, .5, .7)); bpy.context.view_layer.update(); fk.location = ps["armR"].matrix_world @ Vector((-.012, 0, -.20)); fk.rotation_euler = (.15, -.05, 0); fk.scale = (.8,) * 3
            far = (tuple(G0 + Vector((-3.6, -9.5, 4.4))), tuple(G0 + Vector((0, 3.0, .7))), 34.); close = (tuple(G0 + Vector((-.35, -2.7, 1.05))), tuple(G0 + Vector((-.06, 0, .82))), 36.)
            return track([(0, far), (T[4][0] + .30 * (T[4][1] - T[4][0]), far), (T[4][0] + .72 * (T[4][1] - T[4][0]), close), (T[4][1] + 9, close)], t)
        for c in crowd: c.set([])
        if i == 0: return ((.6 - .10 * t, -17.2 + .20 * t, 6.6), base[1], 32.)
        if i == 1: return track([(T[1][0], ((-3.0, -21, 3.0), (0, 0, 1.0), 32.)), (T[1][1], ((3.0, -20, 4.0), (0, 0, 1.2), 32.))], t)
        if i == 2: return track([(T[2][0], ((2.6, -6.6, 6.4), (.25, 0, 5.15), 34.)), (T[2][1], ((1.4, -6.4, 6.1), (.25, 0, 5.1), 34.))], t)
        if i == 3: return track([(T[3][0], ((1.4, -15.5, 5.6), (0, 0, 2.2), 32.)), (T[3][0] + .60 * (T[3][1] - T[3][0]), ((2.6, -14.0, 6.4), (0, 0, 3.0), 32.)), (T[3][1], ((3.4, -8.2, 6.0), (.35, 0, 4.9), 34.))], t)
        x = smooth(b, .40, .98); return (vlerp((1.6, -11.0, 6.5), base[0], x), vlerp((.1, 0, 4.0), base[1], x), 32.)
    return apply


# ---------------------------------------------------------------- scene 10: a bedroom full of popcorn (room 4 x 3 x 2.5 m, a kid of 1 m)
def scene_popcorn():
    V = P["values"]; T = P["beats"]; Sky((.20, .10, .42), (.95, .55, .45), 0, .95); sun((.70, -.40, .3), 3.4, reach=30); X, Y, H = 4.0, 3.0, 2.5; rng = random.Random(5); g = mat((.30, .60, .40), .9)
    cyl(60, 1, g, None, (0, 0, -.62), seg=64); box((X + .3, Y + .3, .12), mat((.62, .40, .22), .8), None, (0, 0, -.06)); wall = mat((.36, .62, .82), .9); trim = mat("white", .6)
    box((X + .3, .12, H), wall, None, (0, Y / 2 + .06, H / 2)); box((.12, Y, H), wall, None, (-X / 2 - .06, 0, H / 2)); DY = .75  # door opening in the right wall, near the front
    box((.12, Y / 2 - DY / 2 + .35, H), wall, None, (X / 2 + .06, Y / 2 - (Y / 2 - DY / 2 + .35) / 2, H / 2)); y0 = Y / 2 - (Y / 2 - DY / 2 + .35); box((.12, y0 - DY + Y / 2, H), wall, None, (X / 2 + .06, (y0 - DY - Y / 2) / 2, H / 2)) if y0 - DY > -Y / 2 else None
    box((.12, DY, H - 1.75), wall, None, (X / 2 + .06, y0 - DY / 2, 1.75 + (H - 1.75) / 2)); door = empty(None, (X / 2 + .10, y0, 0)); box((.06, DY, 1.72), mat("red", .5), door, (0, -DY / 2, .86), .02); ball(.05, mat("yellow", .2), door, (.07, -DY + .12, .85), seg=12)
    for z in (H,): box((X + .5, .2, .10), trim, None, (0, Y / 2 + .06, z + .05), .02); box((.2, Y + .2, .10), trim, None, (-X / 2 - .06, 0, z + .05), .02); box((.2, Y + .2, .10), trim, None, (X / 2 + .06, 0, z + .05), .02)
    glass = box((X, .02, H), mat((.80, .92, 1.0), .05, alpha=.06, spec=.8), None, (0, -Y / 2 - .02, H / 2)); box((1.1, .06, .95), mat((.45, .55, .95), .4, emit=.2), None, (.9, Y / 2 - .02, 1.55)); box((1.2, .08, .06), trim, None, (.9, Y / 2 - .04, 1.55)); box((.06, .08, 1.0), trim, None, (.9, Y / 2 - .04, 1.55)); ball(.30, mat("yellow", .5, emit=.6), None, (-.55, Y / 2 - .03, 1.85), scale=(1, .1, 1), seg=24)
    bed = empty(None, (-1.05, .55, 0)); box((1.1, 1.8, .28), mat("wood", .7), bed, (0, 0, .16), .03); box((1.04, 1.7, .16), mat("white", .9), bed, (0, 0, .36), .05); box((1.08, 1.15, .10), mat("purple", .9), bed, (0, -.30, .42), .04); box((.7, .34, .13), mat("white", .9), bed, (0, .66, .47), .05); box((1.1, .08, .75), mat("wood", .7), bed, (0, .92, .40), .03)
    box((.5, .5, .5), mat("teal", .7), None, (1.45, .95, .25), .03); cyl(.05, .3, mat("white"), None, (1.45, .95, .65), seg=12); cyl(.20, .22, mat("yellow", .6, emit=.4), None, (1.45, .95, .86), seg=20, r2=.12); cyl(.85, .02, mat("pink", .9), None, (.55, -.35, .012), seg=40)
    cream, butter = mat((.90, .80, .58), .9), mat((.92, .66, .22), .85)
    def pop(seed, r=.062):
        q = random.Random(seed); o = [ball(r * .62, butter if k % 3 == 0 else cream, None, (q.uniform(-1, 1) * r * .62, q.uniform(-1, 1) * r * .62, q.uniform(-1, 1) * r * .55), seg=8) for k in range(6)]; o.append(ball(r * .26, mat((.45, .22, .05), .6), None, (0, 0, -r * .5), seg=6)); return join(o, "pop")
    corn = [Copies(pop(k), turned=True) for k in range(4)]; D = .098; nx, ny, nz = int(X / D), int(Y / D), int(3.0 / D); cells = [[(-X / 2 + (a + .5) * X / nx + rng.uniform(-.03, .03), -Y / 2 + (c + .5) * Y / ny + rng.uniform(-.03, .03), rng.uniform(-.03, .03), Euler((rng.uniform(0, 6), rng.uniform(0, 6), rng.uniform(0, 6))).to_matrix().to_4x4()) for a in range(nx)] for c in range(ny)]
    base_corn = box((1, 1, 1), butter, None); kid = person("orange"); FULL = 2.42; SPILL = [(X / 2 + .12 + 1.9 * math.sqrt(rng.random()), rng.uniform(0, 1), rng.uniform(-1.25, 1.25), Euler((rng.uniform(0, 6), rng.uniform(0, 6), 0)).to_matrix().to_4x4()) for _ in range(1500)]; rain = [(rng.uniform(-X / 2 + .15, X / 2 - .15), rng.uniform(-Y / 2 + .15, Y / 2 - .15), rng.random(), rng.uniform(.8, 1.2)) for _ in range(260)]

    def top(x, y, lvl, mound): return lvl + mound * (.34 * math.exp(-((x + .1) ** 2 + (y * 1.1) ** 2) / 1.6)) + .03 * math.sin(x * 5 + y * 4)

    def fill(lvl, mound, spill, fall, t):
        G = [[] for _ in corn]; n = 0
        base_corn.scale = (X - .16, Y - .34, max(.001, lvl - .20)); base_corn.location = (0, .10, max(.001, lvl - .20) / 2 if lvl > .25 else -5)
        if lvl > .02:
            for c in range(ny):
                for a in range(nx):
                    x, y, z, M = cells[c][a]; h = top(x, y, lvl, mound)
                    for k in (range(int(h / D) + 1) if c < 2 else range(max(0, int(h / D) - 1), int(h / D) + 1)):
                        zz = min(h, (k + .5) * D + z); w = k * 2.4 + a * 1.7; G[(a + c * 3 + k * 7) % 4].append(Matrix.Translation((x + .045 * math.sin(w), y + .03 * math.cos(w * 1.3), max(.05, zz + .03 * math.sin(w * 2.1)))) @ M @ Matrix.Rotation(w, 4, "X"))
        if spill > 0:
            for k, (x, u, y, M) in enumerate(SPILL):
                if u > spill * 1.6: continue
                d = (x - X / 2) / (2.0 * spill); q = 1 - min(1, math.hypot(d, y / (1.3 * spill))); z = 1.55 * spill * q ** 1.15 * ((k % 7) / 7) ** .35
                if q > .02: G[k % 4].append(Matrix.Translation((X / 2 + .1 + (x - X / 2) * spill, y0 - DY / 2 + y * spill, z - .06 * (z < .1))) @ M)
        for k, (x, y, u, v) in enumerate(rain):
            if u > fall: continue
            z = 4.6 - ((t * v * 1.5 + u * 7) % 1.0) * 4.6
            if z > lvl + .05: G[k % 4].append(put((x, y, z), t * 5 + k, 1.0, (t * 7 + k, k)))
        for c_, g_ in zip(corn, G): c_.set(g_)

    def apply(t):
        i = line_at(t); b = beat(i, t); s = t if i == 0 else rest(t); base = ((3.6, -10.6, 4.3), (.42, 0, 1.70), 37.); lvl, mound, spill, fall, open_ = 0.0, 0.0, 0.0, 0.0, 0.0
        if i == 0: lvl, mound, spill, open_ = FULL, 1, 1, 1
        if i == 1: fall = .10 + .5 * b
        if i == 2: lvl = .5 * min(1, count(t) / V["million"]); fall = 1
        if i == 3: lvl = lerp(.5, FULL, min(1, (count(t) - V["million"]) / (V["pieces"] - V["million"]))); mound = smooth(b, .4, .8); fall = 1 - smooth(b, .72, .82)
        if i == 4: lvl, mound = FULL, 1
        if i == 5: open_ = smooth(b, .40, .52); spill = smooth(b, .44, .90); lvl, mound = FULL, 1
        fill(lvl, mound, spill, fall, t); door.rotation_euler = (0, 0, 1.75 * open_); x, y = (.55, -.45) if i in (1, 2) else (lerp(.55, -.1, smooth(beat(3, t), 0, .6)), lerp(-.45, 0, smooth(beat(3, t), 0, .6))) if i == 3 else (-.1, 0); z = max(0, top(x, y, lvl, mound) - .22) if lvl > .3 else 0
        kid["root"].location = (x, y, z + .03 * abs(math.sin(s * 6))); kid["root"].rotation_euler = (0, 0, .25); kid["head"].rotation_euler = (-.35 * (i in (1, 2)), 0, .15 * math.sin(s * 2)); up = -2.5 if i in (0, 3, 5) else -.4; w = .25 * math.sin(s * 9)
        kid["armL"].rotation_euler = (0, -up + w, 0) if i in (0, 3, 5) else (-.3, .22, 0); kid["armR"].rotation_euler = (0, up - w, 0) if i in (0, 3, 5) else (-1.2 - 1.1 * abs(math.sin(math.pi * (t - T[4][0]))), .25, 0) if i == 4 else (-.3, -.22, 0)
        if i == 0: return ((3.6 - .15 * t, -10.6 + .25 * t, 4.3), base[1], 37.)
        room = ((1.6, -8.2, 2.7), (0, 0, 1.45), 34.)
        if i == 1: return track([(T[1][0], ((.6, -6.8, 2.2), (0, 0, 1.10), 34.)), (T[1][1], ((1.0, -7.2, 2.4), (0, 0, 1.2), 34.))], t)
        if i == 2: return track([(T[2][0], ((1.0, -7.2, 2.4), (0, 0, 1.2), 34.)), (T[2][1], room)], t)
        if i == 3: return track([(T[3][0], room), (T[3][1], ((2.0, -9.6, 4.0), (0, 0, 1.75), 35.))], t)
        if i == 4: return track([(T[4][0], ((2.0, -9.6, 4.0), (0, 0, 1.75), 35.)), (T[4][0] + .35 * (T[4][1] - T[4][0]), ((.9, -5.6, 4.0), (-.05, 0, 2.75), 36.)), (T[4][1], ((.6, -5.4, 3.9), (-.05, 0, 2.75), 36.))], t)
        return track([(T[5][0], ((3.6, -8.8, 3.2), (.6, 0, 1.45), 35.)), (T[5][1], base)], t)
    return apply


# ---------------------------------------------------------------- scene 11: a cloud on a scale
def scene_cloud():
    V = P["values"]; T = P["beats"]; Sky((.12, .44, .90), (.76, .91, 1.0), strength=.8, horizon=.42); sun((.75, -.40, .45), 3.9, reach=80); meadow(seed=6, avoid=3.2); fluff = mat((1, 1, 1), .95, emit=.10)
    for k in range(5): cloud((-18 + 9 * k, 60, 15 + 6 * (k % 3)), 3, k + 20)
    def big(seed):  # a round friendly cloud, about 5.4 m wide
        q = random.Random(seed); e = empty()
        for x, z, r in ((-1.9, .75, .85), (-1.0, 1.0, 1.15), (.1, 1.25, 1.45), (1.15, 1.0, 1.15), (2.0, .75, .85), (-.6, 2.0, 1.0), (.75, 2.1, 1.05), (0, .6, 1.2)): ball(r, fluff, e, (x + q.uniform(-.1, .1), q.uniform(-.15, .15), z), scale=(1, .85, .82), seg=32)
        eyes(e, (.05, -1.20, 1.50), .20, .44, look=(0, -1, 0)); m = ball(.13, mat("black", .4), e, (.05, -1.24, 1.05), scale=(1.5, .4, .8), seg=16); return e, m
    (c1, m1), (c2, m2) = big(1), big(2)
    sc = empty(); body = box((3.6, 2.6, .34), mat("red", .4), sc, (0, 0, .22), .12); plate = box((3.3, 2.3, .12), mat("white", .5), sc, (0, .05, .46), .05); dial = empty(sc, (0, -1.32, .62)); dial.rotation_euler = (-.62, 0, 0); cyl(.62, .12, mat("white", .3), dial, seg=48).rotation_euler = (math.pi / 2, 0, 0); mesh_ob(torus(.62, .06), mat("red", .4), dial, (0, -.06, 0)).rotation_euler = (math.pi / 2, 0, 0)
    for k in range(12): a = k * math.tau / 12; box((.03, .02, .12), mat("black"), dial, (.50 * math.sin(a), -.075, .50 * math.cos(a))).rotation_euler = (0, a, 0)
    hand = empty(dial, (0, -.09, 0)); box((.05, .02, .46), mat("orange", .4), hand, (0, 0, .20)); ball(.06, mat("black"), hand, seg=12); kid = person("orange"); two = cow(); two["root"].scale = (1,) * 3
    # the herd: 367 copies of one cow behind the scale
    src = cow(); bpy.context.view_layer.update(); herd = Copies(join(meshes_of(src["root"]), "cow"), turned=True); rng = random.Random(2); spots = []
    for r in range(40):
        for c in range(-9 - r // 3, 10 + r // 3): spots.append((c * 3.3 + (r % 2) * 1.6 + rng.uniform(-.5, .5), 6.5 + r * 2.1 + rng.uniform(-.4, .4), rng.uniform(-.5, .5) + (math.pi if rng.random() < .4 else 0)))
    spots = spots[:int(round(V["cows"]))]
    # the glass cube of one cubic metre
    Q = Vector((500, 0, 0)); cyl(60, 1, mat((.95, .72, .30), .9), None, Q + Vector((0, 0, -.5)), seg=64); fog = box((1, 1, 1), mat((.93, .96, 1.0), .9, alpha=.13), None, Q + Vector((0, 0, .75))); frame_box(1.0, .035).location = Q + Vector((0, 0, .25)); box((1.3, 1.3, .24), mat("teal", .6), None, Q + Vector((0, 0, .12)), .04); drop = ball(.06, mat((.03, .35, .95), .08, spec=.9), None, seg=20); dk = person("teal"); dk["root"].rotation_euler = (0, 0, .5)
    # the wide shot: the cloud one kilometer across above a village (1 unit = 100 m, houses drawn too big)
    U = Vector((1500, 0, 0)); cyl(400, 1, mat((.20, .46, .11), .95), None, U + Vector((0, 0, -.5)), seg=64); huge = empty(None, U + Vector((0, 0, 9)))
    for x, y, z, r in ((-3.2, 0, 1.6, 2.2), (-1.4, .5, 2.4, 2.9), (1.0, 0, 2.8, 3.2), (3.2, .4, 1.8, 2.3), (0, -1.2, 1.4, 2.6), (-2.0, -1.0, 1.0, 1.9), (2.2, -1.2, 1.2, 2.0), (.2, .8, 5.0, 2.3), (-1.6, .4, 4.3, 1.8)): ball(r, fluff, huge, (x, y, z), seg=32)
    for k in range(34):
        x, y = rng.uniform(-8, 8), rng.uniform(-7, 9); box((.7, .6, .5), mat(rng.choice(((.70, .62, .50), (.60, .34, .22), (.75, .52, .26))), .8), None, U + Vector((x, y, .25))); o = cyl(.62, .4, mat((.50, .16, .10), .85), None, U + Vector((x, y, .70)), seg=4, r2=0); o.rotation_euler = (0, 0, math.pi / 4)
    air = box((6.2, 3.6, 4.6), mat((.20, .55, 1.0), .2, alpha=.30), None)

    def apply(t):
        i = line_at(t); b = beat(i, t); s = t if i == 0 else rest(t); base = ((-2.6, -13.2, 2.9), (0, 0, 2.55), 40.); air.location = (0, 0, -60); herd.set([]); sc.scale = (1, 1, 1); hide(c2); two["root"].location = (0, 0, -900); squash = 1.0
        kid["root"].location = (-2.55, -1.5, 0); kid["root"].rotation_euler = (0, 0, .55); kid["head"].rotation_euler = (-.38, 0, -.35 + .12 * math.sin(s * 2)); kid["armL"].rotation_euler = (0, .22, 0); kid["armR"].rotation_euler = (0, -.22, 0); m1.scale = m2.scale = (1, 1, 1 + .5 * abs(math.sin(s * 2)))
        c1.location = (.10 * math.sin(s * 1.3), 0, .55 + .05 * math.sin(s * 2.6)); c1.scale = (1 + .02 * math.sin(s * 2.6), 1, 1 - .03 * math.sin(s * 2.6)); hand.rotation_euler = (0, 2.4 + .5 * math.sin(s * 7), 0); two["root"].location = (3.9, 1.6, 0); two["root"].rotation_euler = (0, 0, .35); two["head"].rotation_euler = (0, .25, .3 * math.sin(s))
        if i == 0: return ((-2.6 + .25 * t, -13.2 + .30 * t, 2.9), base[1], 40.)
        if i == 1:
            q = smooth(b, .28, .45); drop.location = Q + Vector((.0, -.05, 1.05 - .72 * q * q)); drop.scale = (min(1, max(.01, b * 5)),) * 3; dk["root"].location = Q + Vector((-1.05, -.25, 0)); dk["head"].rotation_euler = (0, 0, .75); dk["root"].rotation_euler = (0, 0, .2); return track([(T[1][0], (tuple(Q + Vector((1.2, -5.2, 1.8))), tuple(Q + Vector((-.15, 0, .85))), 38.)), (T[1][1], (tuple(Q + Vector((.7, -3.6, 1.35))), tuple(Q + Vector((-.10, 0, .72))), 38.))], t)
        if i == 2: huge.location = U + Vector((lerp(-.8, .8, b), 0, 9 + .2 * math.sin(t))); return track([(T[2][0], (tuple(U + Vector((-6, -26, 2.2))), tuple(U + Vector((0, 0, 8.4))), 36.)), (T[2][1], (tuple(U + Vector((4, -29, 3.4))), tuple(U + Vector((0, 0, 8.4))), 36.))], t)
        if i in (3, 4):
            n = count(t) if i == 3 else V["cows"]; out = []
            for k, (x, y, r) in enumerate(spots):
                q = min(1, max(0, (n - k) / 14 + .02)) if i == 3 else 1
                if q > .03 and n > 0: out.append(put((x, y, 3.0 * (1 - q) ** 2), r, max(.05, q)))
            herd.set(out); hand.rotation_euler = (0, 2.4 + .1 * math.sin(t * 20), 0); up = ((-4.0, -17.5, 9.0), (0, 4.0, 1.6), 38.)
            if i == 3: return track([(T[3][0], ((-3.2, -13.5, 3.2), (0, 0, 2.5), 38.)), (T[3][0] + .75 * (T[3][1] - T[3][0]), up)], t)
            fall = smooth(b, .10, .36); hit = smooth(b, .34, .40); air.location = (0, 0, 2.95 + 9 * (1 - fall) - .22 * hit); sc.scale = (1 + .10 * hit, 1 + .10 * hit, 1 - .45 * hit); c1.location.z -= .24 * hit; hand.rotation_euler = (0, 2.4 + 30 * smooth(b, .34, .9), 0); jig = .06 * math.sin(60 * b) * hit * (1 - smooth(b, .4, .6)); e = track([(T[4][0], up), (T[4][0] + .35 * (T[4][1] - T[4][0]), ((-3.0, -15.5, 3.4), (0, 0, 2.9), 38.)), (T[4][1], ((-2.2, -14.5, 3.0), (0, 0, 2.8), 38.))], t); return ((e[0][0] + jig, e[0][1], e[0][2] + jig), e[1], e[2])
        fly = smooth(b, .16, .55); land = smooth(b, .50, .86); fix = smooth(b, .40, .55); c2.location = (c1.location.x, 0, c1.location.z); c2.scale = c1.scale  # the first one leaves, the next one comes down and is the one of the first frame
        old = c2; new = c1; old.location = (6.5 * fly, 1.5 * fly, .55 - .24 * (1 - fix) + 9 * fly); new.location.z += 11 * (1 - land); sc.scale = (1 + .10 * (1 - fix), 1 + .10 * (1 - fix), 1 - .45 * (1 - fix)); hand.rotation_euler = (0, lerp(4.0, hand.rotation_euler[1], land), 0)
        return track([(T[5][0], ((-2.2, -14.5, 3.0), (0, 0, 2.8), 38.)), (T[5][1], base)], t)
    return apply


# ---------------------------------------------------------------- scene 12: ants carry a bed
def scene_ants():
    V = P["values"]; T = P["beats"]; W = Sky((.02, .04, .16), (.16, .22, .52), .9, 1.1); W.set((.02, .04, .16), (.16, .22, .52), .9, 1.1, .5, amb=(.24, .29, .52)); sun((.75, -.50, .4), 3.2, color=(.86, .90, 1.0), reach=40); rng = random.Random(7)
    blk, red = mat((.30, .07, .03), .30, spec=.7), mat((.45, .11, .04), .35, spec=.7)
    def ant(legs):
        o = [ball(.030, red, None, (-.050, 0, .034), scale=(1, .95, .9), seg=12), ball(.021, blk, None, (-.010, 0, .034), scale=(1.4, .8, .9), seg=10), ball(.036, blk, None, (.050, 0, .038), scale=(1.35, .95, .9), seg=12)]
        for s in (-1, 1):
            o += [ball(.007, mat("white", .2), None, (-.070, s * .016, .046), seg=6), tube((-.072, s * .008, .05), (-.112, s * .028, .070), .0035, blk)]
            for k in range(3): x = -.026 + .018 * k; f = (-.040 + .040 * k) + .016 * (1 if (k + (s > 0)) % 2 else -1) * legs; o += [tube((x, s * .012, .034), (f * .7, s * .050, .055), .0042, blk), tube((f * .7, s * .050, .055), (f, s * .078, 0), .0036, blk)]
        return join(o, "ant")
    ants = [Copies(ant(1), turned=True), Copies(ant(-1), turned=True)]
    # the bed: 1 x 2 m, seen from the foot end; the kid sleeps in it
    def make_bed():
        b = empty(); wood = mat((.50, .24, .10), .6); box((1.06, 2.06, .14), wood, b, (0, 0, .24), .03); box((1.0, 1.96, .18), mat("white", .9), b, (0, 0, .39), .06); box((1.10, .08, .80), wood, b, (0, 1.05, .50), .04); box((1.10, .08, .48), wood, b, (0, -1.05, .32), .04)
        for x in (-.48, .48):
            for y in (-1.0, 1.0): box((.09, .09, .20), wood, b, (x, y, .10), .01)
        q = ball(1, mat("blue", .9), b, (0, -.28, .46), scale=(.53, .74, .22), seg=36); box((1.08, 1.36, .10), mat("blue", .9), b, (0, -.30, .47), .05); box((1.09, .20, .04), mat("yellow", .9), b, (0, .32, .52), .015); return b
    bed = make_bed(); pillow = box((.72, .42, .15), mat("white", .95), None, bevel=.06); kid = person("orange", seg=20); kid["root"].parent = bed; kid["root"].rotation_euler = (-math.pi / 2, 0, 0); kid["root"].location = (0, -.36, .56); kid["root"].scale = (1.05,) * 3; kid["head"].rotation_euler = (.75, 0, 0)  # propped up by the pillow, so the face is seen from the foot of the bed
    for o in kid["objs"]:
        if o.parent == kid["head"] and tuple(o.data.materials)[0] == mat("black", .2): o.scale = (1.6, 1, .22)  # eyes shut
    zz = []
    # set A: the street at night (x = 0)
    cyl(90, 1, mat((.10, .26, .09), .95), None, (0, 0, -.52), seg=96); box((3.0, 60, .06), mat((.30, .30, .36), .95), None, (0, 10, -.01)); grass(900, 14, avoid=1.9)
    for k in range(18): box((.12, 1.2, .012), mat("white", .8), None, (0, -14 + 3 * k, .028))
    for k, (x, y, c) in enumerate(((-6.4, 7, "teal"), (6.6, 9, "red"), (-6.8, 17, "yellow"), (6.9, 19, "purple"), (-7, 28, "orange"))):
        h = empty(None, (x, y, 0)); box((5, 4, 3), mat(c, .8), h, (0, 0, 1.5), .03); ro = cyl(3.9, 2.0, mat((.16, .13, .20), .8), h, (0, 0, 4.0), seg=4, r2=.0); ro.rotation_euler = (0, 0, math.pi / 4); s = 1 if x < 0 else -1
        for y_ in (-1, 1): box((.08, .8, .9), mat((1.0, .82, .35), .4, emit=1.2), h, (s * 2.52, y_, 1.7))
        box((.08, .9, 1.7), mat("wood", .7), h, (s * 2.52, 0, .85))
    for k in range(8): x = (-1) ** k * 3.3; y = 2 + 5 * (k // 2); cyl(.05, 3.0, mat((.12, .12, .16), .5), None, (x, y, 1.5), seg=10); ball(.22, mat((1.0, .86, .50), .3, emit=2.0), None, (x, y, 3.1), seg=16)
    MO = moon(3.4, None, (4.2, 60, 25), craters=80, seg=80)
    # set B: the bedroom (x = 300)
    B = Vector((300, 0, 0)); box((9, 9, .1), mat((.50, .30, .16), .8), None, B + Vector((0, 0, -.05))); box((9, .1, 6), mat((.20, .28, .50), .9), None, B + Vector((0, 2.6, 3))); box((.1, 9, 6), mat((.17, .24, .44), .9), None, B + Vector((3.4, 0, 3))); box((1.5, .08, 1.5), mat((.05, .08, .28), .3, emit=.4), None, B + Vector((-1.25, 2.53, 2.35))); ball(.28, mat((1, .95, .75), .5, emit=1.4), None, B + Vector((-1.0, 2.50, 2.6)), scale=(1, .1, 1), seg=20)
    for k in (-1, 0, 1): box((.06, .1, 1.6), mat("white", .6), None, B + Vector((-1.25 + k * .75, 2.50, 2.35))); box((1.6, .1, .06), mat("white", .6), None, B + Vector((-1.25, 2.50, 2.35 + k * .75)))
    cyl(1.7, .02, mat("purple", .95), None, B + Vector((0, -.2, .011)), seg=48); st = box((.5, .5, .55), mat("teal", .7), None, B + Vector((1.25, 1.1, .28)), .03); cyl(.17, .22, mat("yellow", .6, emit=1.0), None, B + Vector((1.25, 1.1, .80)), seg=20, r2=.10)
    # set C: one ant and its crumb (x = 600)
    C0 = Vector((600, 0, 0)); cyl(40, 1, mat((.42, .26, .14), .8), None, C0 + Vector((0, 0, -.5)), seg=64); leaf = ball(1, mat((.22, .62, .10), .6), None, seg=24); leaf.scale = (.16, .02, .11); veins = box((.28, .012, .008), mat((.70, .85, .40), .6), None)
    under = [(-.44 + .088 * (k % 11) + rng.uniform(-.015, .015), -.96 + .101 * (k // 11), rng.random()) for k in range(11 * 20)]; out_ = []
    while len(out_) < 900:
        x, y = rng.uniform(-3.2, 3.2), rng.uniform(-3.2, 2.3)
        if abs(x) > .62 or abs(y) > 1.18: out_.append((x, y, rng.random()))

    def swarm(o, t, lift, extra=0.0, speed=1.0, only=1.0, turn=-math.pi / 2):  # turn: ants look along -y, the way they walk
        G = [[], []]; ph = int(t * 14)
        for k, (x, y, u) in enumerate(under):
            if u <= only: G[(k + ph) % 2].append(put(o + Vector((x, y, .008 * math.sin(t * 30 + k))), turn + math.pi, 1.15))
        for k, (x, y, u) in enumerate(out_):
            if u < extra: r = math.atan2(-y, -x) if speed == 0 else turn; G[(k + ph) % 2].append(put(o + Vector((x, y, .008 * math.sin(t * 30 + k))), r + math.pi, 1.15))
        return G

    def lay(G):
        for c, g_ in zip(ants, G): c.set(g_)

    def apply(t):
        i = line_at(t); b = beat(i, t); s = t if i == 0 else rest(t); street = i == 0 or (i == 5 and b > .62); base = ((-2.3, -7.2, 2.0), (.10, 0, 1.15), 34.); leaf.location = veins.location = (0, 0, -900); breath = 1 + .012 * math.sin(s * 3); kid["body"].scale = (1, breath, breath); kid["armL"].rotation_euler = (0, .15, 0); kid["armR"].rotation_euler = (0, -.15, 0)
        if street:
            o = Vector((0, -.45 * s, 0)); bed.location = o + Vector((0, 0, .10 + .02 * math.sin(s * 9))); bed.rotation_euler = (.015 * math.sin(s * 7), .03 * math.sin(s * 4.5), .04 * math.sin(s * 1.5)); lay(swarm(o, s, 1, .22)); bpy.context.view_layer.update(); pillow.location = bed.matrix_world @ Vector((0, .70, .52)); pillow.rotation_euler = bed.rotation_euler
            c = ((base[0][0] + .10 * s, base[0][1] + o.y + .25 * s, base[0][2]), (base[1][0], o.y, base[1][2]), 34.); return c
        bed.rotation_euler = (0, 0, 0); o = B
        if i == 1:
            bed.location = B; pillow.location = B + Vector((0, .70, .52)); q = 1 - smooth(b, 0, .30); a = C0 + Vector((.35 * q - .05, 0, 0)); ants[int(t * 14) % 2].set([put(a, 0, 3.0)]); ants[1 - int(t * 14) % 2].set([]); g = smooth(b, .15, .35); leaf.location = a + Vector((-.17, 0, .36 + .02 * math.sin(t * 9))); leaf.rotation_euler = (.12 * math.sin(t * 5), -.35, .25); leaf.scale = (.30, .022, .21); veins.location = leaf.location + Vector((0, -.022, 0)); veins.rotation_euler = leaf.rotation_euler; veins.scale = (1.9, 1, 1.2)
            return track([(T[1][0], (tuple(C0 + Vector((-.5, -2.1, .60))), tuple(C0 + Vector((-.02, 0, .22))), 40.)), (T[1][1], (tuple(C0 + Vector((-.25, -1.75, .46))), tuple(C0 + Vector((-.12, 0, .22))), 40.))], t)
        lift = 0.0
        if i == 2: G = [[], []]; come = smooth(b, .05, .95); n = int(len(out_) * come)
        if i == 2:
            for k, (x, y, u) in enumerate(out_[:n]): d = (1 - smooth(come * 1.4 - k / len(out_), 0, .4)) * 3.5; G[(k + int(t * 14)) % 2].append(put(o + Vector((x - d, y - d * .6, .008 * math.sin(t * 30 + k))), math.atan2(-y, -x) + math.pi, 1.15))
            bed.location = o; lay(G); cm = track([(T[2][0], (tuple(B + Vector((-2.2, -5.2, 2.6))), tuple(B + Vector((0, 0, .65))), 34.)), (T[2][1], (tuple(B + Vector((-2.6, -6.6, 3.0))), tuple(B + Vector((0, 0, .75))), 34.))], t)
        if i == 3: lift = smooth(b, .52, .72); bed.location = o + Vector((0, 0, .10 * lift + .02 * math.sin(t * 11) * lift)); bed.rotation_euler = (.02 * math.sin(t * 8) * lift, .03 * math.sin(t * 6) * lift, 0); lay(swarm(o, t, 1, 1.0, 0)); cm = track([(T[3][0], (tuple(B + Vector((-2.6, -6.6, 3.0))), tuple(B + Vector((0, 0, .75))), 34.)), (T[3][1], (tuple(B + Vector((-1.7, -5.2, 1.6))), tuple(B + Vector((0, 0, .60))), 34.))], t)
        if i == 4: lift = 1 - smooth(b, .06, .10); bed.location = o + Vector((0, 0, .10 * lift)); lay(swarm(o, t, 1, 0, 0)); cm = track([(T[4][0], (tuple(B + Vector((-1.7, -5.2, 1.6))), tuple(B + Vector((0, 0, .60))), 34.)), (T[4][0] + .3 * (T[4][1] - T[4][0]), (tuple(B + Vector((-1.9, -3.1, .42))), tuple(B + Vector((0, 0, .36))), 32.)), (T[4][1], (tuple(B + Vector((-1.6, -3.3, .46))), tuple(B + Vector((0, 0, .36))), 32.))], t)
        bpy.context.view_layer.update(); pillow.rotation_euler = bed.rotation_euler; pillow.location = bed.matrix_world @ Vector((0, .70, .52))
        if i == 5:
            q = smooth(b, 0, .60); p = B + Vector((-1.0 - 1.1 * q, -.8 - 1.3 * q, .16)); pillow.location = p + Vector((0, 0, .012 * math.sin(t * 24))); pillow.rotation_euler = (0, .03 * math.sin(t * 9), .75); G = [[], []]
            for k in range(60): x, y = (k % 10 - 4.5) * .075, (k // 10 - 2.5) * .075; r = Matrix.Rotation(.75, 3, "Z") @ Vector((x, y, 0)); G[(k + int(t * 14)) % 2].append(put(p + r - Vector((0, 0, .16)), .87, 1.15))
            lay(G); bed.location = o; cm = (tuple(B + Vector((-2.9, -5.6, 1.9))), tuple(B + Vector((-.65, -.4, .55))), 34.)
        return cm
    return apply
