"""The fast kit of the simulated what-if Shorts: a shot list instead of one long camera move, and characters that react.

The script names its shots ("shots" on a line, sim_core.shots_of); plan.json carries them with start and end. A scene here builds its objects once,
registers one function per view on a Stage and returns stage.apply:

    S = Stage(); hero = S.add(actor("orange"))
    @S.view("hello")
    def _(s, u, d): S.show(hero, (0, 0, 0)); face(hero, brow=1); return (0, -4, 1), (0, 0, .8), 35.

s = seconds since the cut, u = 0..1 of the shot, d = its length. A view shows what it needs, everything else is hidden. It returns camera place, target, lens
and maybe a roll. The Stage adds a small push at every cut and a little hand shake, so no shot stands still.
Everything is modelled from simple shapes; the scenes are in src/sim_fast_scenes.py."""
from sim_scenes import *  # noqa: F401,F403  the kit


def osc(t, hz=1.0, phase=0.0): return math.sin((t * hz + phase) * math.tau)
def pulse(t, at, width):
    """0..1..0 around the time at."""
    return max(0.0, 1 - abs(t - at) / width)
def blinks(t, every=1.5, phase=.4): return max(0.0, 1 - abs(((t + phase) % every) - .09) / .09)
def pop(x):
    """0 to 1 with an overshoot, for things that appear."""
    x = min(1.0, max(0.0, x)); return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2
def V3(*a): return Vector(a[0] if len(a) == 1 else a)


class Stage:
    def __init__(self, lamp=None):
        """lamp = the sun: a view may turn it (S.lamp.rotation_euler) to light the side the camera sees."""
        self.actors, self.on, self.copies, self.views, self.kids, self.lamp = [], {}, [], {}, {}, lamp; self.sunny = tuple(lamp.rotation_euler) if lamp else None

    def add(self, a):
        """a = an object, an empty with children, or the dict of a character."""
        r = a["root"] if isinstance(a, dict) else a; self.actors.append(r); return a

    def many(self, me, turned=False): c = Copies(me, turned); self.copies.append(c); return c

    def view(self, name):
        def reg(f): self.views[name] = f; return f
        return reg

    def _vis(self, r, on):
        if self.on.get(r) == on: return
        if r not in self.kids:
            todo, out = [r], []
            while todo: o = todo.pop(); out.append(o); todo += list(o.children)
            self.kids[r] = out
        for o in self.kids[r]: o.hide_render = not on
        self.on[r] = on

    def show(self, a, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
        r = a["root"] if isinstance(a, dict) else a; self._seen.add(r); r.location = loc; r.rotation_euler = rot; r.scale = scale if isinstance(scale, tuple) else (scale,) * 3; return a

    def apply(self, t):
        sh = P["shots"]; k = max(i for i, x in enumerate(sh) if x["start"] <= t + 1e-6); x = sh[k]; s = max(0.0, t - x["start"]); d = x["end"] - x["start"]; self._seen = set(); self.used = set()
        cam = bpy.context.scene.camera.data; cam.clip_start = .05
        if self.lamp: self.lamp.rotation_euler = self.sunny
        out = self.views[x["view"]](s, s / d, d)
        for r in self.actors: self._vis(r, r in self._seen)
        for c in self.copies:
            if c not in self.used and not c.ob.hide_render: c.set([])
        loc, target, lens, *roll = out; loc, target = V3(loc), V3(target); far = (target - loc).length; q = x.get("shake", .004) * far
        j = V3(noise.noise(V3(t * 1.7, 1, 0)), noise.noise(V3(t * 1.7, 5, 0)), noise.noise(V3(t * 1.7, 9, 0))) * q
        push = 1 if x.get("still") else 1 - .09 * math.exp(-11 * s)
        return tuple(loc + j), tuple(target - j), lens * push, (roll[0] if roll else 0.0)

    def put(self, c, items): self.used.add(c); c.set(items)

    def start(self):
        lost = {x["view"] for x in P["shots"]} - set(self.views)
        if lost: raise ValueError(f"no picture for the shots {sorted(lost)}")
        return self.apply


def shake(s, at, size, hz=17, fade=6):
    """Offset of a camera after a hit at second at."""
    x = s - at; return V3(0, 0, 0) if x < 0 else V3(osc(x, hz), osc(x, hz * .8, .3), osc(x, hz * 1.2, .1)) * size * math.exp(-fade * x)


# ---------------------------------------------------------------- faces
def cap_mesh(r, m, parent, scale=(1, 1, 1), seg=20):
    """The upper half of a ball: an eyelid."""
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-4], context="VERTS")
    sset(m, use_backface_culling=False); return mesh_ob(bm, m, parent)


def pupil(r, m, parent, wide=.60):
    """A round black patch that lies on the eyeball, so its edge stays clean from every side. Its origin is its own middle."""
    bm = bmesh.new(); R = r * 1.025; top = bm.verts.new((0, 0, 0)); prev = None
    for i in range(1, 7):
        a = wide * i / 6; ring = [bm.verts.new((R * math.sin(a) * math.cos(k * math.pi / 16), R * (1 - math.cos(a)), R * math.sin(a) * math.sin(k * math.pi / 16))) for k in range(32)]
        for k in range(32): bm.faces.new((top, ring[k], ring[(k + 1) % 32]) if prev is None else (prev[k], ring[k], ring[(k + 1) % 32], prev[(k + 1) % 32]))
        prev = ring
    return mesh_ob(bm, m, parent, (0, -R, 0))


def eye(parent, loc, r, lid, yaw=0.0):
    """A big cartoon eye that looks along -y of its own empty (yaw turns it). Move it with set_eye."""
    e = empty(parent, loc); e.rotation_euler = (0, 0, yaw); w = empty(e); ball(r, mat((.96, .96, .95), .15), w, seg=36); p = empty(w)
    dot = pupil(r, mat("black", .1), p); shine = ball(r * .16, mat((1, 1, 1), .2, emit=1.2), p, (r * .20, -r * 1.00, r * .24), seg=10)
    return {"e": e, "w": w, "p": p, "dot": dot, "shine": shine, "lid": cap_mesh(r * 1.09, lid, e), "r": r}


def set_eye(e, look=(0, 0), blink=0.0, wide=1.0, small=1.0):
    e["p"].rotation_euler = (-look[1] * .62, 0, look[0] * .62); e["dot"].scale = (small, small * small, small); e["w"].scale = (wide, wide, wide)
    e["lid"].rotation_euler = (lerp(-1.05 if wide < 1.1 else -1.5, 1.50, min(1, max(0, blink))), 0, 0); e["lid"].scale = ((wide if blink > .01 or wide < 1.1 else .8),) * 3; e["shine"].scale = (max(.01, min(1, 1.6 - 2 * blink)),) * 3   # wide open: the lid hides inside the ball


def actor(shirt="orange", trousers="navy", hair=(.10, .05, .03), skin="skin", straw=False, beard=None, seg=28, helmet=False):
    """person() with a face: eyes with lids, brows, nose, mouth. straw = a farmer's hat, beard = its colour."""
    d = person(shirt, trousers, hair, seg=seg, skin=skin); h = d["head"]; sk = mat(skin, .6); d["eyes"] = [eye(h, (s * .072, -.150, .035), .056, sk) for s in (-1, 1)]
    c = COL[skin] if isinstance(skin, str) else skin; ball(.030, mat(tuple(x * .86 for x in c), .6), h, (0, -.215, -.028), scale=(1, .9, .85), seg=12); br = mat(tuple(x * .6 for x in hair), .8); d["brows"] = []
    for s in (-1, 1): b = capsule(.013, .055, br, h, (s * .074, -.190, .115), 10); d["brows"].append(b)
    m = empty(h, (0, -.172, -.088)); d["mouth"] = m; ball(.05, mat((.16, .02, .03), .5), m, scale=(1, .42, 1), seg=18); ball(.034, mat((.85, .25, .28), .5), m, (0, -.008, -.028), scale=(1, .42, .55), seg=12)
    if straw:
        y = mat((.90, .70, .30), .9); hat = empty(h, (0, .01, .125)); d["hat"] = hat; cyl(.335, .022, y, hat, seg=32, bevel=.008); cyl(.185, .15, y, hat, (0, 0, .08), seg=28, r2=.15, bevel=.02); cyl(.190, .035, mat("red", .7), hat, (0, 0, .030), seg=28)
    if beard:
        g = mat(beard, .9); d["beard"] = [ball(.125, g, h, (0, -.095, -.145), scale=(1.0, .66, .95), seg=20)]
    if helmet:
        w = mat("white", .4); ball(.27, mat((.55, .75, .95), .08, alpha=.25), h, (0, -.01, 0), seg=28); r = mesh_ob(torus(.215, .035), w, h, (0, 0, -.17)); r.scale = (1, 1, 1)
        box((.26, .15, .30), w, d["body"], (0, .15, .16), .03)
    face(d); return d


def face(d, look=(0, 0), blink=0.0, wide=1.0, brow=0.0, mouth=(1.0, .16), small=1.0, tilt=0.0):
    """look -1..1 (their left/right from the camera, up), brow 1 = up in surprise, -1 = angry, tilt 1 = sad outer ends, mouth = (width, height)."""
    for e in d["eyes"]: set_eye(e, look, blink, wide, small)
    for s, b in zip((-1, 1), d["brows"]): b.location = (s * .074, -.190 + .004 * abs(brow), .112 + .030 * brow); b.rotation_euler = (0, math.pi / 2 + s * (.30 * tilt - .35 * min(0, brow)), 0)
    d["mouth"].scale = (mouth[0], 1, mouth[1])


def pose(d, L=(0, 0, 0), R=(0, 0, 0), legs=(0, 0), head=(0, 0, 0), body=(0, 0, 0)):
    """Arms: (forward swing, out to the side, 0): out 2.8 = straight up."""
    d["armL"].rotation_euler = (L[0], .22 + L[1], L[2]); d["armR"].rotation_euler = (R[0], -.22 - R[1], R[2]); d["legL"].rotation_euler = (legs[0], 0, 0); d["legR"].rotation_euler = (legs[1], 0, 0); d["head"].rotation_euler = head; d["body"].rotation_euler = body


def star_cow():
    """cow() with big eyes that look and blink, ears that turn and a jaw."""
    def build(d, head):
        lid = mat((.62, .52, .45), .8); d["eyes"] = [eye(head, (-.185, s * .115, .155), .100, lid, -math.pi / 2 + s * .34) for s in (-1, 1)]; d["ears"] = []; dark, pink = mat((.03, .03, .03), .8), mat("pink", .7)
        for s in (-1, 1):
            e = empty(head, (.05, s * .19, .10)); ball(.15, dark, e, (0, s * .13, 0), scale=(.42, 1.1, .68), seg=16); ball(.11, pink, e, (-.028, s * .13, 0), scale=(.42, 1.05, .62), seg=14); d["ears"].append(e)
        j = empty(head, (-.16, 0, -.17)); d["jaw"] = j; ball(.145, mat("pink", .6), j, (-.16, 0, -.035), scale=(.92, 1.0, .50), seg=20)
        ball(.118, mat((.16, .02, .03), .6), head, (-.30, 0, -.225), scale=(1.0, 1.0, .55), seg=18); t = ball(.075, mat((.90, .30, .34), .5), j, (-.215, 0, .020), scale=(1.25, .85, .35), seg=14); d["tongue"] = t
        tuft = empty(head, (-.02, 0, .23)); d["tuft"] = tuft
        for k in range(5): ball(.055, mat((.93, .91, .87), .9), tuft, ((k % 2) * -.05, (k - 2) * .045, .01 * (k % 3)), scale=(1, .9, 1.3), seg=10)
    d = cow(build); n = d["neck"]; d["collar"] = mesh_ob(torus(.235, .035), mat("blue", .6), n, (-.16, 0, .09)); d["collar"].rotation_euler = (0, -.95, 0); cow_face(d); return d


def cow_face(d, look=(0, 0), blink=0.0, wide=1.0, small=1.0, jaw=0.0, chew=0.0, ears=(0, 0), head=(0, 0, 0), neck=(0, 0, 0)):
    """ears: (up, back) in radians; jaw 0..1 open; chew = phase of chewing."""
    for e in d["eyes"]: set_eye(e, look, blink, wide, small)
    for s, e in zip((-1, 1), d["ears"]): e.rotation_euler = (s * ears[0], 0, -s * ears[1])
    d["jaw"].rotation_euler = (0, -.62 * jaw, .16 * math.sin(chew)); d["jaw"].location = (-.16, .035 * math.sin(chew), -.17 - .02 * abs(math.cos(chew)) * (chew != 0)); d["head"].rotation_euler = head; d["neck"].rotation_euler = neck


def cow_legs(d, t, amp, hz=1.6, spread=0.0):
    """Legs that kick (amp) or stand stiff and spread."""
    for k, l in enumerate(d["legs"]): f = 1 if k > 1 else -1; l.rotation_euler = ((1 if k % 2 else -1) * spread * .5, amp * math.sin(t * hz * math.tau + (0, 2.6, 1.3, 4.1)[k]) + spread * f * -.9, 0)
    d["tail"].rotation_euler = (.5 * osc(t, .6), -.2 - .9 * spread, 0)


# ---------------------------------------------------------------- things
def dog(coat=(.62, .36, .14)):
    root = empty(); c, w, k = mat(coat, .85), mat((.93, .88, .78), .85), mat("black", .3); d = {"root": root}; b = empty(root, (0, 0, .42)); d["body"] = b
    capsule(.17, .38, c, b, seg=20).rotation_euler = (0, math.pi / 2, 0); ball(.155, w, b, (-.10, 0, -.05), seg=16); h = empty(b, (-.36, 0, .20)); d["head"] = h
    ball(.185, c, h, seg=22); ball(.105, w, h, (-.15, 0, -.055), scale=(1.15, .95, .8), seg=16); ball(.040, k, h, (-.27, 0, -.02), seg=12); d["eyes"] = [eye(h, (-.115, s * .075, .065), .050, c, -math.pi / 2 + s * .25) for s in (-1, 1)]; d["ears"] = []
    for s in (-1, 1): e = empty(h, (.03, s * .13, .13)); ball(.10, mat(tuple(x * .55 for x in coat), .85), e, (0, s * .05, -.08), scale=(.7, .5, 1.25), seg=14); d["ears"].append(e)
    m = empty(h, (-.16, 0, -.125)); d["mouth"] = m; ball(.055, mat((.16, .02, .03), .5), m, scale=(1, .9, 1), seg=12); ball(.045, mat((.90, .30, .34), .5), m, (-.02, 0, -.035), scale=(.8, .8, 1.0), seg=12); d["legs"] = []
    for x in (-.20, .22):
        for s in (-1, 1): l = empty(b, (x, s * .10, -.08)); capsule(.050, .20, c, l, (0, 0, -.14), 12); ball(.058, w, l, (-.015, 0, -.28), scale=(1.2, 1, .7), seg=12); d["legs"].append(l)
    t = empty(b, (.33, 0, .08)); capsule(.030, .24, c, t, (.05, 0, .14), 10).rotation_euler = (0, .35, 0); d["tail"] = t; return d


def dog_do(d, t, look=(0, 0), wide=1.0, mouth=.5, legs=0.0, ears=0.0, head=(0, 0, 0)):
    for e in d["eyes"]: set_eye(e, look, blinks(t, 1.3), wide)
    for k, l in enumerate(d["legs"]): l.rotation_euler = (0, legs * osc(t, 2.4, k * .27), 0)
    for s, e in zip((-1, 1), d["ears"]): e.rotation_euler = (s * -ears, 0, 0)
    d["mouth"].scale = (1, 1, mouth); d["tail"].rotation_euler = (.6 * osc(t, 3), 0, 0); d["head"].rotation_euler = head


def gull(body=(.94, .94, .95)):
    root = empty(); w, g, y, k = mat(body, .6), mat((.45, .48, .55), .6), mat((1, .55, .05), .4), mat("black", .2); d = {"root": root}
    ball(.15, w, root, scale=(1.55, .85, .85), seg=20); h = empty(root, (-.23, 0, .13)); d["head"] = h; ball(.095, w, h, seg=18); cyl(.034, .14, y, h, (-.14, 0, -.015), seg=12, r2=.006).rotation_euler = (0, -math.pi / 2, 0)
    d["eyes"] = [eye(h, (-.058, s * .060, .045), .046, w, -math.pi / 2 + s * .55) for s in (-1, 1)]; d["wings"] = []; ball(.09, g, root, (.24, 0, .02), scale=(1.5, .8, .25), seg=12)
    for s in (-1, 1):
        a = empty(root, (.0, s * .09, .07)); ball(.24, g, a, (0, s * .22, 0), scale=(.50, 1.05, .10), seg=16); b = empty(a, (0, s * .44, 0)); ball(.20, k, b, (.03, s * .15, 0), scale=(.42, 1.05, .10), seg=14); d["wings"].append((a, b))
        cyl(.010, .13, y, root, (.03, s * .05, -.17), seg=6)
    return d


def flap(d, t, hz=3.2, amp=.7, fold=0.0):
    for s, (a, b) in zip((-1, 1), d["wings"]): x = amp * osc(t, hz); a.scale = (.62,) * 3 if fold else (1, 1, 1); a.rotation_euler = (s * (x if not fold else -1.25), 0, 0); b.rotation_euler = (s * (x * .6 if not fold else -.25), 0, 0)
    for e in d["eyes"]: set_eye(e, (0, 0), blinks(t, 1.1))


def bell():
    e = empty(); g = mat((.95, .62, .08), .25, spec=.8); cyl(.15, .20, g, e, (0, 0, -.12), seg=24, r2=.085, bevel=.01); mesh_ob(torus(.15, .018), g, e, (0, 0, -.22)); ball(.045, mat("black", .4), e, (0, 0, -.25), seg=12); mesh_ob(torus(.04, .012), g, e, (0, 0, .0)).rotation_euler = (math.pi / 2, 0, 0); return e


def farmhouse(wall=(.90, .66, .28), roof=(.55, .12, .08)):
    """6 m wide, 5 deep, wall 3 high, front towards -y, the door in the middle."""
    e = empty(); w, r, k = mat(wall, .85), mat(roof, .8), mat("white", .7); box((6, 5, 3), w, e, (0, 0, 1.5), .03)
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in ((-3, -2.5, 3), (3, -2.5, 3), (3, 2.5, 3), (-3, 2.5, 3), (-3, 0, 5.1), (3, 0, 5.1))]
    for f in ((0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)): bm.faces.new([vs[i] for i in f])
    mesh_ob(bm, w, e, smooth_=False)
    for s in (-1, 1): o = box((6.7, 3.55, .16), r, e, (0, s * 1.42, 4.02), .02); o.rotation_euler = (-s * .70, 0, 0)
    box((.7, .7, 1.7), mat((.50, .20, .14), .9), e, (1.7, .3, 5.2), .02); box((.86, .86, .16), k, e, (1.7, .3, 6.05), .02)
    for x in (-1.9, 1.9): box((1.25, .10, 1.15), k, e, (x, -2.52, 1.75), .02); box((1.05, .10, .95), mat((.25, .45, .65), .12), e, (x, -2.55, 1.75), .01); box((.07, .12, .95), k, e, (x, -2.57, 1.75)); box((1.05, .12, .07), k, e, (x, -2.57, 1.75))
    box((1.3, .10, 2.3), k, e, (0, -2.52, 1.15), .02); box((1.05, .12, 2.12), mat("teal", .6), e, (0, -2.54, 1.06), .02); return e


def plane(paint="yellow"):
    """An open little aeroplane, nose towards -x, about 5 m long, with a pilot's seat at x = .35."""
    d = {"root": empty()}; r = d["root"]; p, w, k = mat(paint, .35), mat("white", .4), mat("black", .4); capsule(.52, 2.6, p, r, (0, 0, 0), 28, taper=.95).rotation_euler = (0, -math.pi / 2, 0); capsule(.30, 1.5, p, r, (2.1, 0, .06), 20, taper=.7).rotation_euler = (0, math.pi / 2, 0)
    box((1.05, 7.0, .10), mat("red", .4), r, (-.35, 0, -.28), .04); box((1.0, 7.0, .10), mat("red", .4), r, (-.45, 0, 1.25), .04)
    for y in (-2.6, 2.6): box((.10, .06, 1.5), w, r, (-.4, y, .5))
    for y in (-.45, .45): box((.08, .05, .9), w, r, (-.4, y, .85))
    box((.7, 2.2, .08), mat("red", .4), r, (2.9, 0, .15), .03); box((.75, .08, 1.0), mat("red", .4), r, (2.95, 0, .60), .03); ball(.16, mat("red", .3), r, (-1.88, 0, 0), seg=16); ball(.40, k, r, (.62, 0, .34), scale=(1, .85, .5), seg=20)
    pr = empty(r, (-1.96, 0, 0)); d["prop"] = pr; box((.05, .16, 2.2), k, pr, bevel=.02); return d


def puff(n=9, seed=1, m=None):
    """A loose cloud of small balls for dust and splashes: S.put(puff, puffs(...))."""
    return join([ball(1, m or mat((.80, .72, .60), .95), None, seg=10)])


def burst(ctr, s, n=22, speed=3.0, size=.10, seed=1, up=1.0, g=6.0, life=.9):
    """Matrices of n bits that fly out of ctr, s seconds after the bang."""
    if s < 0 or s > life: return []
    r = random.Random(seed); out = []
    for k in range(n):
        a = r.uniform(0, math.tau); z = r.uniform(.1, 1.0) * up; v = V3(math.cos(a), math.sin(a), z) * speed * r.uniform(.5, 1.1); q = size * r.uniform(.5, 1.3) * (1 - (s / life) ** 2)
        out.append(Matrix.Translation(V3(ctr) + v * s - V3(0, 0, g * s * s / 2)) @ Euler((k + s * 5, k * 2, s * 7)).to_matrix().to_4x4() @ Matrix.Scale(max(q, 1e-3), 4))
    return out


def streaks(ctr, s, n=26, speed=30.0, length=1.6, spread=6.0, seed=1, axis=(0, 0, 1), tall=24.0, thick=.022):
    """White speed lines that rush through a box around ctr along axis; matrices of a unit cube."""
    r = random.Random(seed); q = V3(axis).to_track_quat("Z", "Y"); out = []
    for k in range(n):
        a = r.uniform(0, math.tau); w = spread * r.uniform(.45, 1.0); z = (r.uniform(0, tall) + speed * s) % tall - tall / 2
        out.append(Matrix.Translation(V3(ctr) + q @ V3(w * math.cos(a), w * math.sin(a), z)) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((thick, thick, length * r.uniform(.6, 1.3), 1)))
    return out


def meadow(S, spread=22, n=900, seed=3, trees=0):
    """Ground, tufts, flowers and hills, as one actor."""
    e = empty(); cyl(130, 1, mat((.17, .42, .075), .95), e, (0, 0, -.5), seg=96); rng = random.Random(seed)
    for c, loc, s in (((.16, .40, .09), (-22, 62, -3), (34, 20, 12)), ((.12, .33, .08), (30, 74, -4), (40, 22, 17)), ((.20, .46, .11), (4, 90, -3), (50, 20, 11)), ((.14, .37, .08), (-60, 5, -3), (18, 40, 12)), ((.18, .42, .10), (62, -5, -3), (18, 44, 13)), ((.15, .38, .09), (0, -75, -3), (60, 20, 11))): ball(1, mat(c, .95), e, loc, scale=s, seg=40)
    t = [capsule(.02, .11, mat((.12, .36, .05), .9), None, (i * .055 - .08, 0, .05), 6, taper=.2) for i in range(4)]
    for i, o in enumerate(t): o.rotation_euler = (rng.uniform(-.3, .3), (i - 1.5) * .28, 0)
    pts = [(rng.uniform(-spread, spread), rng.uniform(-spread, spread * 1.6), 0) for _ in range(n)]; tf = Copies(join(t)); tf.set(pts); tf.ob.parent = e
    fl = Copies(join([ball(.055, mat("white", .7), None, (0, 0, .14), scale=(1, 1, .45), seg=10), ball(.028, mat("yellow", .7), None, (0, 0, .165), seg=8), capsule(.010, .13, mat((.12, .36, .05), .9), None, (0, 0, .07), 6)])); fl.set([(p[0] + .4, p[1] + .3, 0) for p in pts[::6]]); fl.ob.parent = e
    for _ in range(trees):
        x, y = rng.uniform(-40, 40), rng.uniform(12, 50); h = rng.uniform(1.6, 2.6); q = empty(e, (x, y, 0)); cyl(.18 * h, 1.2 * h, mat("wood", .9), q, (0, 0, .6 * h), seg=10); ball(.95 * h, mat((.10, .34, .08), .9), q, (0, 0, 1.9 * h), seg=16); ball(.7 * h, mat((.13, .40, .09), .9), q, (.5 * h, 0, 1.5 * h), seg=14)
    return S.add(e)


def balloon_mesh(color, r, seg=14):
    m = mat(color, .22, spec=.6); return join([ball(r * .97, m, None, scale=(.94, .94, 1.06), seg=seg), cyl(.022, .03, m, None, (0, 0, -r * 1.06), seg=6, r2=.008)])


PARTY = ("red", "yellow", "blue", "orange", "purple", "teal", "pink")
class Balloons:
    """A round heap of balloons, true to scale: the first n always fill a ball (60% of the space, the rest is air)."""
    def __init__(self, S, total, r, pack=.60, seed=8):
        self.S, self.r, self.pack = S, r, pack; g = random.Random(seed); self.dirs = []
        for i in range(total): z = g.uniform(-1, 1); a = g.uniform(0, math.tau); q = math.sqrt(1 - z * z); self.dirs.append((q * math.cos(a), q * math.sin(a), z, r * ((i + 1) / pack) ** (1 / 3)))
        self.groups = [S.many(balloon_mesh(c, r)) for c in PARTY]
    def size(self, n): return self.r * (max(1.0, n) / self.pack) ** (1 / 3)
    def put(self, *heaps, loose=()):
        """heaps: (number, centre); loose: single places. One call per frame."""
        b = [[] for _ in PARTY]
        for n, c in heaps:
            n = int(min(n, len(self.dirs))); lo = 0 if n < 9000 else int(n * .50); R_ = self.size(n)
            for k in range(lo, n):
                x, y, z, q = self.dirs[k]
                if z < .85 or q > R_ - .8 or n < 9000: b[k % 7].append((c[0] + x * q, c[1] + y * q, c[2] + z * q))
        for k, p in enumerate(loose): b[k % 7].append(tuple(p))
        for g, x in zip(self.groups, b): self.S.put(g, x)


class Strings:
    def __init__(self, S, n=14, color=(.95, .95, .95)): self.S = S; self.t = [S.add(tube((0, 0, 0), (0, 0, 1), .01, mat(color, .8))) for _ in range(n)]; self.k = 0; self.at = None
    def draw(self, pairs, r=.010):
        for o, (a, b) in zip(self.t, pairs): self.S._seen.add(o); set_tube(o, a, b, r)
    def heap(self, foot, ctr, R_, w=.30, r=.012, n=None):
        """From a ring of width w around foot up to the lower side of a heap."""
        out = []; n = n or len(self.t)
        for k in range(n): a = k / n * math.tau; q = .72 * R_; out.append(((foot[0] + w * math.cos(a), foot[1] + w * math.sin(a), foot[2]), (ctr[0] + q * math.cos(a), ctr[1] + q * math.sin(a), ctr[2] - math.sqrt(max(0, R_ * R_ - q * q)) * .96)))
        self.draw(out, r)


DAY = ((.16, .46, .90), (.74, .90, 1.0), 0, .75, .42)
HIGH_SKY = ((.05, .22, .70), (.45, .72, .98), 0, .80, .40)
