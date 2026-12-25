"""Craig, part one: everybody and every place that is not in the first four shots, in a simple version for the rough cut (src/series_rough.py).
Same scale and same spot in the room as the real ones will have: a counter is at height 0, the floor at -0.9, everybody looks towards -Y."""
from series_ep1 import *

FLOOR = -.9
CAST, ALL, UNDO = {}, {}, []
def lib(name, make):   # built once, hidden until a picture asks for it
    if name not in CAST:
        t = time.time(); have = set(bpy.data.objects); CAST[name] = make(); ALL[name] = [o for o in bpy.data.objects if o not in have]; print(f"CAST {name} {time.time() - t:.0f}s", flush=True)
    for o in ALL[name]: o.hide_render = False
    return CAST[name]
def hide():
    for f in UNDO[::-1]: f()
    UNDO.clear()
    for L in ALL.values():
        for o in L: o.hide_render = True
def clone(name, at, turn=0, size=1.0, e=(0, 0)):   # a linked copy of something in the library whose root is an empty
    r = lib(name, lambda: None); r2 = empty(at, (math.radians(e[0]), math.radians(e[1]), math.radians(turn)), size=size); m = {r: r2}
    for o in ALL[name]:
        if o == r: continue
        c = o.copy(); bpy.context.scene.collection.objects.link(c); m[o] = c
    for o in ALL[name]:
        if o != r: m[o].parent = m.get(o.parent, r2); m[o].matrix_parent_inverse = o.matrix_parent_inverse.copy(); m[o].hide_render = False
    for o in ALL[name]: o.hide_render = True
    return r2


# ---------------------------------------------------------------- everybody
def pose(a, at, size=None, **d):
    a.at = V(at)
    if size: a.size = size
    if isinstance(a, HumanRig):   # arms that nothing is asked of hang down
        sw, sz, _ = a.bs["sh"]; l = sum(a.bs["arm"]) * .93; hang = dict(L=((-sw - .07, -.05, sz - l), (-1, .5, 0), (0, -.1, -1), (.8, -.4, 0)), R=((sw + .07, -.05, sz - l), (1, .5, 0), (0, -.1, -1), (-.8, -.4, 0))); d["hands"] = {**hang, **d.get("hands", {})}
    a.alive = .6; a.act([(0, d)], .05); a.apply(0); return a
NAKED = dict(naked=True, badge="none")
def craig_(at=(0, 0, 0), size=1.0, tie=False, badge=True, **d):
    r = lib("craig", lambda: CraigRig(seed=1, h=.0020, tie_=True))
    for o in ALL["craig"]:
        if o.name.startswith("tie"): o.hide_render = not tie
    return pose(r, at, size, **{**dict(face="calm"), **d})
def dennis_(at=(0, 0, 0), size=.9, **d): return pose(lib("dennis", lambda: CraigRig(seed=14, h=.0022, short="R", pal=dict(SHELL="#5F6E40", SPOT="#1c2114", CREAM="#C2B98C"), **NAKED)), at, size, **{**dict(face="calm"), **d})
def other_(i, at=(0, 0, 0), size=.85, **d):
    r = lib("brown0", lambda: CraigRig(seed=11, h=.0024, pal=dict(SHELL="#5A4A3E", SPOT="#201812", CREAM="#B8A688"), **NAKED))
    if i: r = lib(f"brown{i}", lambda: CAST["brown0"].copy((0, 0, 0), 21 + i))
    return pose(r, at, size, **{**dict(face="calm"), **d})
def man(at, **d): return pose(at=at, a=d.pop("rig"), **d)
def yv_(at, **d): return man(at, rig=lib("yvonne", lambda: yv((0, 0, 0), .006, seed=3, hands=dict(L="hold", R="hold"))), **{**dict(lids=(20, -30)), **d})
def cust_(at, dust=0, **d):
    r = lib("customer", lambda: HumanRig(lambda p, f: customer(p, f, .0045), (0, 0, 0), seed=5, hands=dict(L="hold", R="open")))
    if dust: grey(ALL["customer"], dust)
    return man(at, rig=r, **{**dict(smile=.45, lids=(34, -30)), **d})


def grey(objs, k, c="#b9b3a6"):   # dust lies on whatever looks up
    for o in objs:
        a = o.type == "MESH" and o.data.color_attributes.get("Col")
        if not a: continue
        n = len(o.data.vertices); C = np.empty(n * 4, np.float32); a.data.foreach_get("color", C); N = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("normal", N); old = C.copy(); C = C.reshape(-1, 4)
        w = np.clip(k * (.35 + .9 * N.reshape(-1, 3)[:, 2:3] + .25 * (k > .8)), 0, .92); C[:, :3] += (V(col(c)) - C[:, :3]).astype(np.float32) * w; a.data.foreach_set("color", C.ravel()); o.data.update(); UNDO.append(lambda a=a, old=old: a.data.foreach_set("color", old))


def person(sp, hair, seed, hands=None, h=.0065, extra=None):
    def make(p, f): return human(sp, p, f, (0, 0, 0), 0, h, extra=lambda r: (hair(r) if hair else None, extra(r) if extra else None))
    return HumanRig(make, (0, 0, 0), seed=seed, hands=hands)
def guy_(at, **d):   # a young man in a shirt: the one with the whiteboard, and the other cook
    sp = dict(w=.27, h=.33, d=.28, skin="#b98058", jaw=.82, eye=(.42, .10, .036), hc=1.48, top="#dfe6ee", bottom="#2b3350", brow=("#1c1410", .009, 1.0), nose=(.026, .045, -.12))
    return man(at, rig=lib("guy", lambda: person(sp, cap_hair("#2a1a12", d=.03, wave=.006), 8, dict(L="hold", R="open"))), **d)
def bag(parent, loc=(0, 0, 0), k=1.0, words=True):   # brown takeaway bag, two torn holes
    e = empty(loc, parent=parent); C = Clay("#b98a52"); C.add(rbox((0, 0, 0), (.185, .150, .235), .018)); C.bump(lambda P: .010 * wob(P * (1, 1, 2.0), .10, 5) + .004 * wob(P, .035, 6) - (1 - k) * .09 * np.exp(-((P[:, 2] + .06) / .13) ** 2) * (P[:, 1] < 0))
    for q in (-1, 1): C.cut(ell((q * .068, -.15, .045), (.040, .06, .031), (0, q * .15, 0)), "#17100a", .004)
    C.mesh(mat(None, .75, feel="paper"), .005, e, "bag")
    for q in (-1, 1): ball(.026, eye_mat(iris="#5a3418"), (q * .068, -.098, .045), parent=e, n=24)
    if words: text("ENJOY\nYOUR MEAL", .056, mat("#8e1d1d", .7), (0, -.163 + (1 - k) * .075, -.10), (PI / 2, 0, 0), e, line=.9)
    return e
def bagman_(at, suit=False, k=1.0, **d):
    sp = dict(w=.30, h=.34, d=.28, skin="#c49070", hc=1.66, sh=(.245, 1.40, .085), chest=(.235, .155), belly=(.215, .160), hip=(.18, .92), arm=(.31, .30), armr=(.070, .058, .044), hand=.215, neck=(.075, .10), top="#23242b" if suit else "#3f4a3a", bottom="#23242b")
    def extra(r):
        if suit: b, Z = r["torso"], r["Z"]; S = Clay("#eeeae0"); z0, z1 = Z((0, 0, 1.12))[2], Z((0, 0, 1.44))[2]; S.add(free(lambda P: np.max([np.abs(b.field(P) - .004) - .004, P[:, 1] + .02, np.abs(P[:, 0]) - np.interp(P[:, 2], (z0, z1), (.002, .09)), z0 - P[:, 2], P[:, 2] - z1], 0), (-.12, -.3, z0), (.12, 0, z1))); S.mesh(mat(None, .7), .004, r["up"], "front"); collar(r["up"], z1 + .02, .078, "#eeeae0", h=.05); tie(r["up"], b, z1 - .015, z0 - .02, "#A01E3C")
    r = lib("suit" if suit else "robber", lambda: person(sp, None, 9, dict(L="fist", R="fist"), extra=extra)); a = man(at, rig=r, **d)
    for o in a.he.children_recursive: o.hide_render = True   # his own head never shows
    a.bag = bag(a.he, (0, -.012, .02), k); return a
def inspector_(at, **d):
    c = "#8b9097"; sp = dict(w=.255, h=.30, d=.27, skin="#d8a98a", jaw=.80, eye=(.42, .08, .032), hc=1.30, sh=(.135, 1.08, .055), chest=(.150, .115), belly=(.165, .125), hip=(.16, .72), arm=(.235, .22), armr=(.048, .040, .030), top=c, bottom=c, cuff="#6f747b", glove="#7fb7c9", hand=.155, brow=("#5a4a40", .006, 1.0), lip="#b5394a", lip_t=.0105, liner=.0030, shadow="#8a6a78", age=.6, mouth=(-.52, .062), nose=(.020, .036, -.12), cloth=.45)
    def extra(r):
        cap_hair("#4a3a30", d=.034, wave=.002)(r); B = Clay("#4a3a30"); B.add(ell((0, .075, -.045), (.125, .070, .120)))
        for q in (-1, 1): B.add(ell((q * .118, .012, -.040), (.030, .062, .118)), k=.03)
        B.cut(half((0, 0, -.135), (0, 0, -1)), k=.02).bump(lambda P: .002 * np.sin(np.arctan2(P[:, 0], P[:, 1]) * 26)); B.mesh(mat(None, .45, feel="hair"), .0045, r["head"], "bob"); s = Clay(c).add(rbox((0, 0, .56), (.195, .150, .26), .07, (0, 0, 0), .10)); s.mesh(mat(None, .45, coat=.3), .008, r["root"], "coat"); collar(r["up"], r["Z"]((0, 0, 1.13))[2], .066, "#7d828a", h=.06)
        for i in range(4): z = r["Z"]((0, 0, 1.02 - .10 * i))[2]; ball((.012, .006, .012), mat("#3f4348", .3), (0, float(r["torso"].front(0, z)) - .010, z), parent=r["up"], n=12)
    return man(at, rig=lib("inspector", lambda: person(sp, None, 12, dict(L="hold", R="hold"), h=.0055, extra=extra)), **{**dict(lids=(26, -30), brow=(.002, 0, .002, 0)), **d})


def potato(at=(0, 0, 0), turn=0, size=1.0, gaze=(0, 0), worry=1.0, mouth="frown", sprouts=False, towel=False, tilt=0, arms="down", h=.0042):
    e = empty(at, (0, math.radians(tilt), math.radians(turn)), size=size); C = Clay("#CDAE7C"); C.add(ell((0, 0, .150), (.108, .096, .150))).add(ell((.030, 0, .215), (.080, .080, .085)), k=.06); C.bump(lambda P: .007 * wob(P, .07, 3) + .002 * wob(P, .02, 4)); C.tint(free(lambda P: dots(P, .045, 5, .02, .16) - .001, *anything), "#7d5a30", .004, .8); C.tint(half((0, 0, .06), (0, 0, -1)), "#a47c48", .06, .6)
    C.mesh(mat(None, .6, sss=.08, radius=.01), h, e, "potato"); y = lambda x, z: float(C.front(x, z)); s = mat("#C39A5E", .6); er = .0225
    for q in (-1, 1):
        x, z = q * .040, .205; o = V(x, y(x, z) + er * .35, z); E = ball(er, eye_mat(iris="#4a3a20", pupil=.42, ring=.72), o, (math.radians(-gaze[1]), 0, math.radians(gaze[0])), e, 32); ball(er * .16, glowing("#ffffff", 2.4), o + unit((-.4, -.85, .4)) * er * .99, parent=e, n=12); a, b = lid_turn(lerp(60, 30, max(-worry, 0)), -44, math.radians(22 * worry) * q); u, w = lid(er, s, e, 1.12), lid(er, s, e, 1.10); place(u, a, o); place(w, b, o)
        zb = z + .040; X = np.linspace(-.024, .024, 7); tubes([(np.array([(x + k, y(x + k, zb - q * k * .55 * worry) - .003, zb - q * k * .55 * worry) for k in X]), .0042, "#5d3f1e")], mat(None, .7), 8, e)
    z = .128
    if mouth == "teeth":
        X = np.linspace(-1, 1, 8); mid = lambda u: z + .016 * u * u; L = Clay("#5a1f1c"); L.add(path([(k * .062, y(k * .062, mid(k)) + .004, mid(k)) for k in X], [.010, .020, .024, .026, .026, .024, .020, .010], .004)); L.mesh(mat(None, .5), .003, e); T = Clay("#fffaf0")
        for r_ in (-1, 1):
            for i in range(8): u = (i - 3.5) / 4.1; x = u * .060; T.add(rbox((x, y(x, mid(u)) - .017, mid(u) + r_ * .0105 * (1 - .35 * u * u)), (.0066, .006, .0098 * (1 - .35 * u * u)), .003, (0, 0, u * .5)), k=.0003)
        T.mesh(mat(None, .15, coat=.8), .0016, e, "teeth")
    else:
        if mouth == "open": Clay("#5a1f1c").add(ell((0, y(0, z) + .002, z), (.026, .010, .018))).mesh(mat(None, .6), .002, e); 
        else: s_ = -1 if mouth == "frown" else 0; tubes([(np.array([(k * .030, y(k * .030, z + s_ * .012 * k * k) - .001, z + s_ * .012 * k * k) for k in np.linspace(-1, 1, 9)]), .0036, "#5d3f1e")], mat(None, .6), 8, e)
    A = dict(down=((-.135, -.05, .055), (.135, -.05, .055)), up=((-.150, -.10, .20), (.150, -.10, .20)), lap=((-.045, -.125, .075), (.045, -.125, .075)), towel=((-.050, -.120, .115), (.050, -.120, .115)))[arms]
    for q, p in zip((-1, 1), A): tubes([(bez([(q * .095, -.02, .135), (q * .145, -.045, (p[2] + .115) / 2), p], 12), .0068, "#B48A50"), *[(np.array([p, V(p) + (k * .010 - q * .008, -.014, -.002)]), .0045, "#B48A50") for k in (-1, 0, 1)]], mat(None, .6), 8, e)
    for q in (-1, 1): tubes([(bez([(q * .045, -.02, .03), (q * .05, -.05, .005), (q * .05, -.11, .0)], 10), .0085, "#B48A50")], mat(None, .6), 8, e)
    if sprouts:
        for x, z, dx, dz, l in ((-.055, .270, -.7, .8, .13), (.010, .296, -.15, 1, .17), (.062, .278, .55, .9, .14), (-.100, .190, -1, .35, .10), (.104, .235, 1, .45, .12), (.040, .292, .25, 1, .09)):   # thin pale shoots out of his eyes, curling, not a crown of leaves
            b = V(x, .012, z); d = unit((dx, -.1, dz)); sd = V(d[2], 0, -d[0]); w = np.array([b + d * l * k + sd * .020 * math.sin(k * 5 + x * 40) for k in np.linspace(0, 1, 14)]); tubes([(w, np.linspace(.0062, .0030, 14), ["#e9dfc0", "#dcd9a6", "#c6a6b4"])], mat(None, .4, sss=.15), 8, e)
            [ball((.0085, .004, .0055), mat("#8fae62", .5), w[k] + sd * q * .008, (0, q * .6, 0), e, 12) for k, q in ((-1, 1), (-1, -1), (-4, 1))]
    if towel: T = Clay("#eef0f2"); T.add(both(free(lambda P: np.abs(C.field(P) - .012) - .009, (-.2, -.2, 0), (.2, .2, .4)), half((0, 0, .105), (0, .12, -1)))).bump(lambda P: .003 * wob(P, .03, 2)); T.mesh(mat(None, .9, feel="cloth"), .004, e, "towel")
    return e


def chicken_parts(dress):
    e = empty(); C = Clay("#E9BC9C"); C.add(ell((0, 0, .150), (.105, .095, .130))).add(ell((0, -.045, .185), (.085, .070, .080)), k=.05).add(cap((0, 0, .26), (0, -.004, .305), .034, .028), k=.03); C.add(ell((0, -.004, .322), (.027, .027, .010)), "#a8483c", k=.004)
    for q in (-1, 1):
        C.add(ell((q * .070, -.060, .075), (.048, .075, .050), (.3, 0, q * .25)), k=.02).add(cap((q * .080, -.120, .055), (q * .086, -.175, .045), .020, .013), k=.015).add(ell((q * .087, -.185, .043), (.020, .014, .018)), "#f0e4cf", k=.004)
        if not dress == "shirt": C.add(path([(q * .095, 0, .215), (q * .150, -.020, .165), (q * .120, -.070, .130)], [.022, .019, .013], .01), k=.012)
    C.bump(lambda P: .0014 * np.clip(-dots(P, .013, 7, .05, .2) * 300, 0, 1)); C.tint(free(lambda P: .02 - np.abs(wob(P, .06, 2)) * .03, *anything), "#e39f86", .02, .4)
    if dress == "scarf": C.tint(free(lambda P: -.3 - wob(P, .05, 8) * .5, *anything), "#e6f3ff", .5, .8)
    C.mesh(mat(None, .42, sss=.2, coat=.3, radius=.01), .0045, e, "chicken")
    if dress == "scarf": S = Clay(PINK); S.add(ring((0, -.002, .272), .046, .021, (.1, 0, 0))).add(path([(.030, -.050, .262), (.045, -.108, .200), (.050, -.118, .130)], [.018, .021, .024], .01), k=.01); S.mesh(mat(None, .9, feel="knit"), .003, e, "scarf")
    if dress == "shirt":
        S = Clay("#eef1f4"); S.add(rbox((0, -.012, .165), (.118, .115, .100), .070)).add(cap((0, -.010, .23), (0, -.008, .262), .050, .040), k=.03)
        for q in (-1, 1): S.add(path([(q * .100, -.010, .225), (q * .165, -.050, .150), (q * .100, -.150, .115)], [.034, .031, .028], .01), k=.02); C2 = Clay("#E9BC9C"); C2.add(ell((q * .085, -.172, .113), (.024, .026, .016))); C2.mesh(mat(None, .42, coat=.3), .004, e, "wing tip")
        folds(S, .003, .05, 4).mesh(mat(None, .65, feel="cloth"), .0045, e, "shirt"); collar(e, .272, .043, "#ffffff", y=-.006, h=.034); tie(e, S, .250, .110, "#3a4fa8", .022, .013)
    return e
def chicken(kind, at, turn=0, size=1.0, e=(0, 0)): lib("hen " + kind, lambda: chicken_parts(kind)); return clone("hen " + kind, at, turn, size, e)


def arm(wrist, d, n, shape="hold", side=1, skin_="#C48A66", sleeve="#23232a", L=.17, long=.45, nail="#9A3348", bare=.10):   # one big hand that comes into the picture
    e = empty(); d = unit(d); w = V(wrist); A = Clay(skin_); hand(A, w, d, n, shape, side, L, nail=nail); A.add(cap(w - d * (bare + .05), w + d * .01, .036, .030), k=.02).mesh(skin(), .003, e); S = Clay(sleeve); S.add(cap(w - d * long, w - d * bare, .062, .048)); folds(S, .004, .06, 2).mesh(mat(None, .7, feel="cloth"), .004, e); return e


def sack(at, turn=0, size=1.0, e=(0, 0), full=1.0, words="BANK"):   # a money sack with its name on the belly and a tied neck; the opening is at the top
    r = empty(at, (math.radians(e[0]), math.radians(e[1]), math.radians(turn)), size=size); C = Clay("#c9b088"); C.add(ell((0, 0, .115), (.125, .095 * full, .115))).add(ell((0, 0, .055), (.130, .100 * full, .060)), k=.05).add(cap((0, 0, .20), (0, 0, .262), .040, .032), k=.05).add(ring((0, 0, .285), .038, .012), k=.02)
    C.bump(lambda P: .005 * wob(P, .05, 3) + .003 * np.sin(np.arctan2(P[:, 0], P[:, 1]) * 11) * np.clip((P[:, 2] - .16) / .08, 0, 1)); C.mesh(mat(None, .85, feel="cloth"), .0045, r, "sack"); Clay("#6b4a2a").add(ring((0, 0, .245), .037, .008)).mesh(mat(None, .7), .003, r, "string"); text(words, .062, mat("#1c1524", .7), (0, float(C.front(0, .105)) - .004, .105), parent=r); return r
def notes(P, seed=0, parent=None, size=(.105, .050)):   # banknotes, one box each, every one turned its own way unless a turn is given
    rn = np.random.RandomState(seed); g = [mat(c, .7, feel="paper") for c in ("#6f9a62", "#86ab74", "#5d8a58")]; w = mat("#e8edd6", .7)
    for i, p in enumerate(P):
        e = empty(p[:3], p[3] if len(p) > 3 else (rn.uniform(-.5, .5), rn.uniform(-.5, .5), rn.uniform(0, 6.3)), parent); box((*size, .0016), g[i % 3], parent=e, bev=0); box((size[0] * .30, size[1] * .62, .0026), w, parent=e, bev=0)
def front(st, y=-.215, xs=(-1.2, -.6, 0, .6, 1.2), towel_=.6):   # drawers under the counter: something to look at below the captions
    d = mat("#454b54", .32, metal=.7, feel="brushed")
    for x in xs:
        for z, h in ((-.17, .17), (-.42, .27), (-.72, .27)): box((.56, .03, h), d, (x, y - .012, z), bev=.008); tubes([(np.array([(x - .13, y - .03, z + h * .22), (x - .13, y - .065, z + h * .22), (x + .13, y - .065, z + h * .22), (x + .13, y - .03, z + h * .22)]), .008, "#d3d7dc")], mat(None, .2, metal=1), 10)
    if towel_ is not None: box((.17, .02, .30), mat("#e9e4d6", .9, feel="cloth"), (towel_, y - .072, -.255), (.03, 0, 0), bev=.008); [box((.172, .022, .014), mat("#8a2c4e", .9), (towel_, y - .073, z), (.03, 0, 0), bev=.002) for z in (-.37, -.345)]
def oven(x, y, on=False, towel_=True):   # the oven door under the stove
    f_ = y - .40; box((.74, .05, .50), mat("#2a2d33", .3, metal=.6), (x, f_, -.45), bev=.015); box((.50, .02, .24), mat("#ff9a3c" if on else "#11151b", .08, coat=1, emit=.55 if on else 0), (x, f_ - .022, -.49), bev=.01); [box((.48, .012, .006), mat("#8f9399", .3, metal=1), (x, f_ - .030, z), bev=0) for z in (-.45, -.53)]
    tubes([(np.array([(x - .30, f_ - .02, -.27), (x - .30, f_ - .07, -.27), (x + .30, f_ - .07, -.27), (x + .30, f_ - .02, -.27)]), .011, "#d3d7dc")], mat(None, .2, metal=1), 10)
    if towel_: box((.17, .022, .27), mat("#e9e4d6", .9, feel="cloth"), (x + .16, f_ - .082, -.385), (.02, 0, 0), bev=.008); [box((.172, .024, .014), mat("#8a2c4e", .9), (x + .16, f_ - .083, z), (.02, 0, 0), bev=.002) for z in (-.49, -.465)]
def potlid(at, e=(0, 0, 0), r=.20): q = empty(at, e); lathe([(1e-3, .040), (r * .5, .034), (r * .92, .012), (r, .006), (r, -.004), (r * .93, -.002), (r * .5, .020), (1e-3, .026)], mat("#8f9399", .25, metal=1, feel="brushed"), parent=q); lathe([(1e-3, .040), (.012, .042), (.012, .060), (.030, .066), (.032, .080), (.020, .088), (1e-3, .090)], mat("#17181c", .35, coat=.5), parent=q, n=28); return q
def clean(objs, at_, r, old_dust):   # wipes the dust off one spot again
    for o in objs:
        a = o.type == "MESH" and o.data.color_attributes.get("Col")
        if not a or o.name not in old_dust: continue
        n = len(o.data.vertices); v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", v); M = np.array(o.matrix_world); w = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; k = (1 - sm((np.linalg.norm((w - V(at_)) / V(r), axis=1) - .75) / .3))[:, None]; C = np.empty(n * 4, np.float32); a.data.foreach_get("color", C); C = C.reshape(-1, 4); C[:, :3] += (old_dust[o.name][:, :3] - C[:, :3]) * k.astype(np.float32); a.data.foreach_set("color", C.ravel()); o.data.update(); print("clean", o.name, int((k > .9).sum()), "of", n, flush=True)
def colours(objs): return {o.name: (lambda C, a: (a.data.foreach_get("color", C), C.reshape(-1, 4))[1])(np.empty(len(o.data.vertices) * 4, np.float32), o.data.color_attributes["Col"]) for o in objs if o.type == "MESH" and o.data.color_attributes.get("Col")}


# ---------------------------------------------------------------- places
STEEL = lambda: mat("#8f9399", .30, metal=1, feel="brushed")
def kit_(key=1.0, lamps=1.0, amb=.55, counter=True, y=0.0, shelf=True):   # the kitchen: tiles, steel counter at height 0, heat lamps
    ambient("#7a8c9c", amb * 1.25); st = STEEL(); box((9, .1, 4.2), tiles("#24414a", "#2c4c56", .18, "#101c20", .25, False), (0, 2.6, .8)); box((9, 7, .05), tiles("#3a3f45", "#2f3338", .34), (0, 0, FLOOR - .025))
    if counter: box((5, .80, .05), st, (0, y + .15, -.025)); box((4.9, .72, .82), mat("#30343b", .4, metal=.6), (0, y + .15, -.47))
    if shelf:
        box((5, .32, .04), st, (0, 2.38, .95))
        for i, x in enumerate((-1.3, -.92, -.5, -.1, .35, .8, 1.25)): lathe([(1e-3, 0), (.13, 0), (.15, .18 + .05 * (i % 3)), (.142, .18 + .05 * (i % 3)), (1e-3, .16)], mat(("#a56a35", "#8f9399", "#5c6066")[i % 3], .28, metal=1), (x, 2.36, .97))
        for i in range(9): l = (.17, .24, .20, .26, .15, .22, .18, .21, .25)[i]; box((.035, .006, l), mat("#c9ced6", .18, metal=1), (-.7 + .17 * i, 2.53, .72 - l / 2), bev=.0015); box((.025, .02, .11), mat("#1b1d22", .42), (-.7 + .17 * i, 2.52, .77), bev=.005)
    if lamps:
        for x in (-.75, 0, .75): cyl(.012, 1.4, mat("#22242a", .4), (x, 1.5, 1.28)); lathe([(.03, .20), (.06, .16), (.17, 0), (.163, 0), (.05, .15)], mat("#c8702a", .3, metal=.6), (x, 1.5, 1.10)); ball(.06, glowing("#FF9A3C", 9), (x, 1.5, 1.14), n=20); spot((x, 1.5, 1.10), (x, 1.1, -.3), 70, 130 * lamps, "#FF9A3C", .8, .08)
    if key: area((-1.3, -1.6, 1.5), (0, 0, .3), 60 * key, .9, "#fff1dc"); area((1.4, -1.0, .9), (0, .3, .3), 18 * key, .9, "#bcd8ff")
    return st
def stove(st, x=0, y=.12, on=True, knob=True):
    box((.78, .74, .06), mat("#17181c", .35, metal=.4), (x, y, .03), bev=.01); box((.80, .06, .20), st, (x, y - .38, -.06), bev=.01); r = []
    for i in range(20): a = i * PI / 10; o = ball((.010, .010, .030), glowing("#4aa8ff", 6), (x + math.cos(a) * .15, y + math.sin(a) * .15, .078), n=10); r.append(o); o.hide_render = not on
    for q in (-1, 1): box((.44, .018, .018), mat("#0c0d10", .5), (x, y, .098), (0, 0, q * PI / 4))
    k = []
    for i in range(4): e = empty((x - .27 + .18 * i, y - .415, -.05)); cyl(.034, .030, mat("#1b1d22", .4, coat=.4), e=(PI / 2, 0, 0), parent=e, n=24); box((.012, .012, .062), mat("#e8e8ea" if i != 1 else "#e23b2e", .4), (0, -.034, 0), parent=e, bev=.003); k.append(e)
    return r, k
def bigpot(at, st, r=.24, H=.30, water_="#e8b56a", on=False):
    at = V(at); lathe([(1e-3, 0), (r * .96, 0), (r, .02), (r, H), (r * 1.05, H + .008), (r * .97, H + .010), (r * .95, .03), (1e-3, .02)], st, at)
    for q in (-1, 1): Clay("#b9bcc0").add(path([at + (q * r * .98, 0, H * .72), at + (q * r * 1.25, 0, H * .74), at + (q * r * 1.25, 0, H * .56), at + (q * r * .98, 0, H * .58)], .014, .01)).mesh(st, .005)
    if water_: P = cyl(r * .94, .004, mat(water_, .08, coat=1, emit=.12), at + (0, 0, H * .80)); rnd = np.random.RandomState(2); g = mat("#f3d9a4", .1, coat=1); [ball((q, q, q * .6), g, at + (r * .85 * math.sqrt(rnd.rand()) * math.cos(a), r * .85 * math.sqrt(rnd.rand()) * math.sin(a), H * .815), n=12) for a, q in ((rnd.uniform(0, 6.3), rnd.uniform(.004, .012)) for _ in range(26))]
    return at


def rest_(night=0.0, wallz=2.4, door=False):   # the dining room: green walls, wood below, lamps
    ambient("#5a6a58" if not night else "#2a3440", .50 if not night else .30); box((14, .1, 5), mat("#1f4a3a", .7, feel="paper"), (0, wallz, 1.6)); box((14, .06, .9), mat("#4a2a18", .4, coat=.3, feel="wood"), (0, wallz - .05, FLOOR + .45)); box((14, .09, .05), mat("#b98a4a", .3, metal=.7), (0, wallz - .07, FLOOR + .92)); box((14, 9, .04), mat("#3a2216", .35, coat=.3, feel="wood"), (0, 0, FLOOR - .02))
    for x in (-1.6, 0, 1.6):
        lathe([(.02, .16), (.05, .14), (.20, 0), (.195, 0), (.045, .13)], mat("#b98a4a", .3, metal=.8), (x, wallz - .8, 1.35)); ball(.05, glowing("#ffc27a", 12 if not night else .4), (x, wallz - .8, 1.38), n=16)
        if not night: spot((x, wallz - .8, 1.34), (x, wallz - .8, FLOOR), 75, 150, "#ffbe7a", .8, .08)
    for x, w in ((-1.05, .55), (1.0, .50)): box((w, .03, w * 1.2), mat("#b98a4a", .35, metal=.6), (x, wallz - .06, .75)); box((w - .06, .035, w * 1.2 - .06), mat("#8fb0a0" if x > 0 else "#c9b27a", .7), (x, wallz - .065, .75), bev=0)
def table(at=(0, 0), six=True, candle=.24, flame=True, wax=0, r=.44, z=-.16):
    x, y = at; cl = mat("#f2ede2", .8, feel="cloth"); cyl(r, .03, cl, (x, y, z - .03)); lathe([(r * .99, z - .02), (r * 1.04, z - .40), (r * 1.02, FLOOR + .10)], cl, (x, y, 0))
    if candle: k = mat("#f6ecd6", .5, sss=.3); c = (x + .20, y - .16); cyl(.055, .012, mat("#b98a4a", .3, metal=.9), (*c, z)); cyl(.020, candle, k, (*c, z + .01)); 
    if candle and flame: ball((.011, .011, .030), glowing("#ffb347", 26), (*c, z + candle + .045), n=12); point((c[0], c[1] - .05, z + candle + .09), 5, "#ffb060", .04)
    if candle and wax:
        W = Clay("#f6ecd6"); W.add(ell((*c, z + .012), (.045 + .05 * wax, .045 + .05 * wax, .018)))
        if wax > .9: W.add(path([(c[0] + .02, c[1] - .03, z + .01), (c[0] + .05, c[1] - .16, z + .01), (c[0] + .07, c[1] - .30, z - .05), (c[0] + .07, c[1] - .32, FLOOR + .02)], [.05, .045, .035, .05], .02), k=.02).add(ell((c[0] + .08, c[1] - .36, FLOOR), (.16, .14, .03)), k=.04)
        W.mesh(k, .007)
    if six: g = mat("#f1c35a", .30, metal=.6, emit=.35); e = empty((x - .20, y - .20, z)); cyl(.055, .014, g, parent=e); cyl(.007, .07, g, parent=e); text("6", .17, g, (0, 0, .125), parent=e, ext=.008)
def chair(at, turn=0, up=False): e = empty(at, (PI if up else 0, 0, math.radians(turn))); w = mat("#5b3420", .4, coat=.3, feel="wood"); box((.40, .40, .04), w, (0, 0, .45), parent=e); box((.38, .04, .42), w, (0, .19, .70), parent=e); [box((.035, .035, .45), w, (a * .17, b * .17, .225), parent=e) for a in (-1, 1) for b in (-1, 1)]; return e
def cutlery(p, tilt, fork=False):
    e = empty(p, (0, math.radians(tilt), 0)); m = mat("#d9dce2", .18, metal=1); cyl(.007, .16, m, (0, 0, -.06), parent=e, n=12)
    if fork: box((.034, .006, .03), m, (0, 0, .110), parent=e); [box((.006, .005, .055), m, (k * .0092, 0, .148), parent=e, bev=.001) for k in (-1.5, -.5, .5, 1.5)]
    else: box((.024, .005, .13), m, (0, 0, .160), parent=e, bev=.002)
    return e


def tank_(front=1.0, dark=False, wide=.8, back=True):
    ambient("#2c5560", .26 if not dark else .10); aquarium(wide, 2600 if wide <= .8 else 4500, wide <= .8, -.50 if wide <= .8 else -.30, wide <= .8); haze(.47 if wide <= .8 else .70); water(1.0, 3.2, 1.2, .15); y = -.53 if wide <= .8 else -.33
    box((3.4, .030, .050), mat("#8f9399", .28, metal=1, feel="brushed"), (0, y, -.012), bev=.004); box((3.4, .05, .9), mat("#4a2a18", .5, coat=.2, feel="wood"), (0, y, -.488), bev=.004); area((0, y - 1, -.2), (0, y, -.25), 9 if not dark else 2, .8, "#ffcf9a")
    if not dark: tank_light(front, back)


def plane(w, d, m, loc=(0, 0, 0), e=(0, 0, 0)): o = mesh("plane", [(-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (w / 2, d / 2, 0), (-w / 2, d / 2, 0)], [(0, 1, 2, 3)], m, smooth=False); o.location, o.rotation_euler = loc, e; return o
def car(at, turn, c, s=1.0):   # a family car, one unit is a metre
    e = empty(at, (0, 0, math.radians(turn)), size=s); m = mat(c, .3, coat=.8); box((1.7, 4.0, .60), m, (0, 0, .62), parent=e, bev=.18); box((1.45, 2.1, .60), mat("#1d2630", .1, coat=1), (0, .2, 1.12), parent=e, bev=.25); box((1.40, 1.7, .08), m, (0, .2, 1.42), parent=e, bev=.03)
    for x in (-.78, .78): [cyl(.33, .20, mat("#16161a", .7), (x + .10, y, .33), (0, -PI / 2, 0), e, n=24) for y in (-1.25, 1.25)]
    for x in (-.55, .55): box((.35, .04, .16), glowing("#fff2cf", 1.5), (x, -2.0, .70), parent=e, bev=.01)
    return e
def bank(at, c, shut=1.0, name="BANK", w=5.0, h=5.6):   # one front with steps, two columns and a shutter that comes down
    e = empty(at); m = mat(c, .7); box((w, 3, h), m, (0, 1.5, h / 2), parent=e, bev=.03); box((w + .3, .5, .35), mat("#e8e2d2", .6), (0, 0, h - .1), parent=e, bev=.04); text(name, .95, mat("#f1c35a", .3, metal=.8), (0, -.06, h - 1.05), parent=e, ext=.04); box((2.6, .06, 3.0), mat("#0d1014", .3), (0, -.02, 1.6), parent=e, bev=0)
    for q in (-1, 1): cyl(.22, 3.6, mat("#e8e2d2", .6), (q * 1.75, -.25, .15), parent=e, n=24)
    if shut: L = 3.0 * shut; n = max(int(L / .16), 1); [box((2.5, .05, .145), mat("#a9afb7", .35, metal=.8), (0, -.07, 3.1 - .16 * i - .08), parent=e, bev=.02) for i in range(n)]; box((2.5, .10, .16), mat("#5c6066", .4, metal=.8), (0, -.08, 3.1 - L), parent=e, bev=.02)
    if shut >= 1: s = sign("CLOSED", 1.5, .5, "#e23b2e", "#ffffff", (0, -.16, 1.7), (0, .10, 0), e)
    return e
def bistro(at):   # the little restaurant
    e = empty(at); box((3.6, 3, 3.6), mat("#1f4a3a", .6), (0, 1.5, 1.8), parent=e, bev=.03); box((1.3, .06, 1.5), glowing("#ffc27a", 1.6), (-.75, -.02, 1.45), parent=e, bev=0); box((.9, .08, 2.2), mat("#5b3420", .4, coat=.4), (.95, -.03, 1.1), parent=e, bev=.02); a = 9
    for i in range(a): box((3.8 / a, 1.0, .05), mat(PINK if i % 2 else "#f4efe4", .7), (-1.9 + 3.8 / a * (i + .5), -.42, 2.55), (.45, 0, 0), e, bev=.005)
    C = Clay("#D9583B"); C.add(ell((0, 0, 0), (.24, .12, .42))).add(path([(-.15, 0, .3), (-.5, 0, .45), (-.42, 0, .75)], [.06, .06, .16], .03), k=.05).add(path([(.15, 0, .3), (.5, 0, .45), (.42, 0, .75)], [.06, .06, .16], .03), k=.05).add(ell((0, 0, -.5), (.26, .08, .12)), k=.12); o = C.mesh(mat(None, .4, coat=.5), .025, e, "lobster sign"); o.location = (0, -.12, 3.25); return e
def tower(at, bend=0.0, h=26, w=3.0):   # the glass tower; bend = how far the top hangs over, 0 to 1
    n = 40; L = np.linspace(0, h, n); a = bend * 2.5 * np.clip((L / h - .15) / .85, 0, 1) ** 1.2; P = np.cumsum(np.stack([np.sin(a), 0 * a, np.cos(a)], 1) * (h / n), 0); sq = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)]) * w / 2; v = np.array([p + V(x * math.cos(b), y, -x * math.sin(b)) * (1 - .15 * bend * math.sin(3 * i / n * PI)) for i, (p, b) in enumerate(zip(P, a)) for x, y in sq])
    f = [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(n - 1) for j in range(4)] + [(n * 4 - 4, n * 4 - 3, n * 4 - 2, n * 4 - 1)]; N = Nodes("tower"); tc = N.n("Attribute", attribute_name="rest").outputs["Vector"]; o = mesh("tower", v, f, mat("#5fb4c9", .12, metal=.3, coat=1), smooth=False); o.location = at; m2 = mat("#dff3f6", .4); T = []
    for i in range(0, n, 2): q = v[i * 4:i * 4 + 4] * 1.0; T.append((np.vstack([q, q[:1]]), .045, "#e9f6f8"))
    for j in range(4): T.append((v[j::4], .06, "#e9f6f8"))
    for k in (-.17, .17): T.append((np.array([v[i * 4] * (.5 - k) + v[i * 4 + 1] * (.5 + k) for i in range(n)]) - (0, .02, 0), .035, "#e9f6f8"))
    t = tubes(T, mat(None, .4), 6); t.location = at; return V(at) + P[-1]
def sky(c0, c1, s=1.0):   # colour that changes with height
    w = bpy.context.scene.world.node_tree; b = next(n for n in w.nodes if n.type == "BACKGROUND"); g = w.nodes.new("ShaderNodeValToRGB"); tc = w.nodes.new("ShaderNodeTexCoord"); x = w.nodes.new("ShaderNodeSeparateXYZ"); w.links.new(tc.outputs["Generated"], x.inputs[0]); w.links.new(x.outputs[2], g.inputs[0]); g.color_ramp.elements[0].color, g.color_ramp.elements[1].color = (*col(c0), 1), (*col(c1), 1); g.color_ramp.elements[1].position = .5; w.links.new(g.outputs[0], b.inputs[0]); b.inputs[1].default_value = s
    def undo():
        for n in (g, tc, x): w.nodes.remove(n)
    UNDO.append(undo)
def sun(e, power, c="#fff1dc", soft_=.02): l = bpy.data.lights.new("sun", "SUN"); l.energy, l.color, l.angle = power, col(c), soft_; o = link(bpy.data.objects.new("sun", l)); o.rotation_euler = [math.radians(k) for k in e]; return o
def many(at, m, r=1.0, cols=None, seed=0, sq=(1, 1, 1.1)):   # thousands of little heads in one mesh
    t = (1 + 5 ** .5) / 2; u = np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]) / 1.9
    F = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]); at = np.asarray(at, float); n = len(at); rnd = np.random.RandomState(seed); cs = np.array([col(c) for c in (cols or ["#c49070"])])
    v = (at[:, None] + u[None] * r * V(sq)).reshape(-1, 3); f = (F[None] + 12 * np.arange(n)[:, None, None]).reshape(-1, 3); return mesh("crowd", v, f, m, np.repeat(cs[rnd.randint(len(cs), size=n)], 12, 0))
