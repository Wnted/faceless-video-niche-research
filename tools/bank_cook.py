"""Cooks the cast of the bank story from the CC0 assets of MakeHuman into small files that Blender can use without MakeHuman.
  python tools/bank_cook.py MAKEHUMAN MPFB2 MAKEHUMAN_DATA
MAKEHUMAN = clone of github.com/makehumancommunity/makehuman (mesh, bones, weights), MPFB2 = clone of makehumancommunity/mpfb2 (face shapes),
MAKEHUMAN_DATA = clone of makehuman-js/makehuman-data (the same official clothes, hair and skins as files). Licence: assets/bank_story/LICENSE.md
Nobody here is a real person: every face is a free mix of sliders."""
import gzip, json, shutil, sys
from pathlib import Path
import numpy as np

MH, MP, MD = (Path(p) for p in sys.argv[1:4]); OUT = Path(__file__).resolve().parent.parent / "assets/bank_story"; PX = MD / "public/data/proxies"
N = 19158

def target(name):
    for p in (MP / f"src/mpfb/data/targets/{name}.target.gz", MH / f"makehuman/data/targets/{name}.target"):
        if p.exists(): t = gzip.open(p, "rt").read() if p.suffix == ".gz" else p.read_text(); break
    else: raise FileNotFoundError(name)
    d = np.zeros((N, 3))
    for l in t.splitlines():
        q = l.split()
        if len(q) == 4 and l[0] != "#" and int(q[0]) < N: d[int(q[0])] = [float(x) for x in q[1:]]
    return d

def base():
    v, vt, f, ft, on = [], [], [], [], False
    for l in open(MH / "makehuman/data/3dobjs/base.obj"):
        q = l.split()
        if not q: continue
        if q[0] == "v": v.append([float(x) for x in q[1:4]])
        elif q[0] == "vt": vt.append([float(x) for x in q[1:3]])
        elif q[0] == "g": on = q[1] == "body"
        elif q[0] == "f" and on: a = [x.split("/") for x in q[1:]]; f.append([int(x[0]) - 1 for x in a]); ft.append([int(x[1]) - 1 for x in a])
    return np.array(v), np.array(vt), np.array(f), np.array(ft)

def both(n, w): return {f"{n.split('/')[0]}/l-{n.split('/')[1]}": w, f"{n.split('/')[0]}/r-{n.split('/')[1]}": w}

BIG = {**both("eyes/eye-scale-incr", .2)}
CAST = {
  "man": dict(sex="male", race="caucasian", age=.46, weight=.12, muscle=-.1, skin="middleage_caucasian_male/textures/middleage_lightskinned_male_diffuse.png", hair="hair/short04", brow="eyebrows/eyebrow009", eye="brown_eye", head=1.07,
              clothes=["clothes/male_casualsuit06"], alt={"court": ["clothes/male_casualsuit05", "clothes/shoes01"]}, face={**both("eyes/eye-scale-incr", .15), **both("eyes/eye-bag-incr", .8), **both("eyes/eye-bag-out", .35), "eyes/l-eye-trans-down": .12, "eyebrows/eyebrows-angle-down": .15, "nose/nose-scale-vert-incr": .3, "nose/nose-hump-incr": .55, "nose/nose-point-width-incr": .5, "nose/nose-trans-out": .25, "nose/nose-width2-incr": .4,
              "head/head-square": .35, "head/head-age-incr": .25, "neck/neck-double-incr": .35, "chin/chin-width-incr": .4, "mouth/mouth-laugh-lines-in": .8, "mouth/mouth-trans-in": .12, "mouth/mouth-upperlip-volume-decr": .4, **both("ears/ear-wing-incr", .45), "cheek/l-cheek-volume-decr": .3, "cheek/r-cheek-volume-decr": .15}),
  "clerk": dict(sex="female", race="caucasian", age=.55, weight=.25, muscle=0, skin="middleage_caucasian_female/textures/middleage_lightskinned_female_diffuse.png", hair="hair/ponytail01", brow="eyebrows/eyebrow005", eye="grey_eye", head=1.07,
              clothes=["clothes/female_elegantsuit01", "clothes/shoes04"], face={**BIG, **both("eyes/eye-bag-incr", .9), **both("eyes/eye-bag-out", .5), "mouth/mouth-angles-down": .7, "head/head-oval": .5, "neck/neck-double-incr": .5, "nose/nose-point-width-incr": .4, **both("cheek/cheek-trans-down", .4), "mouth/mouth-laugh-lines-in": .6, "head/head-age-incr": .2}),
  "lawyer": dict(sex="male", race="caucasian", age=.6, weight=.75, muscle=0, skin="middleage_caucasian_male/textures/middleage_lightskinned_male_diffuse.png", hair="hair/short02", brow="eyebrows/eyebrow008", eye="lightblue_eye", head=1.07,
              clothes=["clothes/male_elegantsuit01", "clothes/shoes03"], face={**BIG, "head/head-fat-incr": .6, "head/head-square": .6, "neck/neck-double-incr": .9, "chin/chin-width-incr": .7, "nose/nose-volume-incr": .6, "nose/nose-width2-incr": .5, "mouth/mouth-angles-down": .3, "mouth/mouth-laugh-lines-in": .7, **both("eyes/eye-bag-incr", .7), "eyes/r-eye-trans-down": .1, "forehead/forehead-trans-forward": .3, "head/head-age-incr": .2}),
  "junior": dict(sex="male", race="caucasian", age=.15, weight=-.7, muscle=-.5, skin="young_asian_male/textures/young_lightskinned_male_diffuse3.png", hair="hair/short01", brow="eyebrows/eyebrow004", eye="green_eye", head=1.07,
              clothes=["clothes/male_elegantsuit01", "clothes/shoes03"], face={**BIG, "head/head-scale-vert-incr": .5, "head/head-invertedtriangular": .6, "nose/nose-scale-depth-incr": .7, "nose/nose-point-up": .4, "neck/neck-scale-vert-incr": .6, **both("ears/ear-wing-incr", .8), "chin/chin-height-incr": .5}),
  "judge": dict(sex="female", race="caucasian", age=.95, weight=.1, muscle=0, skin="old_caucasian_female/textures/old_lightskinned_female_diffuse.png", hair="hair/ponytail01", brow="eyebrows/eyebrow010", eye="deepblue_eye", head=1.07,
              clothes=["clothes/male_elegantsuit01"], face={**both("eyes/eye-scale-incr", .1), **both("eyes/eye-bag-incr", .6), "nose/nose-hump-incr": .7, "nose/nose-scale-vert-incr": .4, "mouth/mouth-angles-down": .5, "head/head-diamond": .5, "chin/chin-prominent-incr": .6, "mouth/mouth-laugh-lines-in": .5}),
}
EXPR = {n: f"expression/units/caucasian/{n}" for n in """eye-left-closure eye-right-closure eye-left-opened-up eye-right-opened-up eye-left-slit eye-right-slit eyebrows-left-down eyebrows-right-down eyebrows-left-up eyebrows-right-up
 eyebrows-left-inner-up eyebrows-right-inner-up eyebrows-left-extern-up eyebrows-right-extern-up mouth-open mouth-corner-puller mouth-depression mouth-compression mouth-retraction mouth-elevation mouth-protusion mouth-pursing mouth-parling
 mouth-upward-retraction nose-compression nose-left-elevation nose-right-elevation neck-platysma""".split()}

def age_mix(a): return {"young": 1 - a, "old": a}   # 0 = about 25, 1 = old

def shape(c, v):
    v = v.copy(); s = c["sex"]
    for ag, w in age_mix(c["age"]).items():
        if w <= 0: continue
        v += w * target(f"macrodetails/{c['race']}-{s}-{ag}")
        for wn, ww in ((("maxweight" if c["weight"] > 0 else "minweight"), abs(c["weight"])), ("averageweight", 1 - abs(c["weight"]))):
            for mn, mw in ((("maxmuscle" if c["muscle"] > 0 else "minmuscle"), abs(c["muscle"])), ("averagemuscle", 1 - abs(c["muscle"]))):
                if ww * mw > 0: v += w * ww * mw * target(f"macrodetails/universal-{s}-{ag}-{mn}-{wn}")
    for k, w in c["face"].items(): v += w * target(k)
    return v

def proxy(path, scales):
    d = json.load(open(next((PX / path).glob("*.json")))); f, o, i, tri = [], [], 0, []; a = d["faces"]; uv = np.array(d["uvs"][0]).reshape(-1, 2)
    while i < len(a):
        n = 4 if a[i] & 1 else 3; vs, us = a[i + 1:i + 1 + n], a[i + 2 + n:i + 2 + 2 * n]
        f.append(vs + vs[-1:] * (4 - n)); o.append(us + us[-1:] * (4 - n)); i += 2 + 2 * n
        if a[i - 2 - 2 * n] not in (10, 11): raise ValueError(a[i - 2 - 2 * n])
    m = d["metadata"]; tex = d["materials"][0]
    return dict(ref=np.array(d["ref_vIdxs"], np.int32), w=np.array(d["weights"], np.float32), off=np.array(d["offsets"], np.float32), f=np.array(f, np.int32), uv=uv[np.array(o)].astype(np.float32), dele=np.array(m.get("deleteVerts") or [], bool), tex=tex, dir=PX / path, lic=m.get("license"))

def main():
    V, VT, F, FT = base(); sk = json.load(open(MH / "makehuman/data/rigs/default.mhskel")); wj = json.load(open(MH / "makehuman/data/rigs/default_weights.mhw"))["weights"]
    order = []
    def add(b):
        if b in order: return
        p = sk["bones"][b]["parent"]
        if p: add(p)
        order.append(b)
    for b in sk["bones"]: add(b)
    par = np.array([order.index(sk["bones"][b]["parent"]) if sk["bones"][b]["parent"] else -1 for b in order]); W = np.zeros((len(V), len(order)), np.float32)
    for b, l in wj.items():
        if b in order:
            for i, x in l: W[i, order.index(b)] = x
    none = W.sum(1) == 0; W[none, 0] = 1; W /= W.sum(1, keepdims=True)
    conv = lambda a: np.stack([a[..., 0], -a[..., 2], a[..., 1]], -1).astype(np.float32) * .1
    ex = {k: conv(target(p)) for k, p in EXPR.items()}; mask = sorted(set(np.concatenate([np.nonzero(np.abs(d).sum(1))[0] for d in ex.values()]).tolist()))
    data = {"bones": np.array(order), "parent": par, "ex_names": np.array(list(ex)), "ex_verts": np.array(mask, np.int32), "ex": np.stack([ex[k][mask] for k in ex]).astype(np.float16)}
    top = lambda M: (np.argsort(-M, 1)[:, :5].astype(np.uint8), None)
    def tw(M): i = np.argsort(-M, 1)[:, :5]; w = np.take_along_axis(M, i, 1); return i.astype(np.uint8), (w / w.sum(1, keepdims=True)).astype(np.float32)
    data["wi"], data["ww"] = tw(W); used, prox = {}, {}
    for name, c in CAST.items():
        v = shape(c, V); J = {k: v[i].mean(0) for k, i in sk["joints"].items()}; v[:, 1] -= v[:13380, 1].min() * 0 ; z0 = v[:13380, 1].min()
        head = np.array([J[sk["bones"][b]["head"]] for b in order]); tail = np.array([J[sk["bones"][b]["tail"]] for b in order])
        # a slightly bigger head, blended over the neck
        pivot = J[sk["bones"]["neck02"]["head"]]; hb = {b for b in order}; ih = order.index("head")
        def under(i):
            while i >= 0:
                if i == ih: return True
                i = par[i]
            return False
        hw = np.array([1.0 if under(i) else {"neck03": .8, "neck02": .4}.get(order[i], 0) for i in range(len(order))]); k = (W @ hw)[:, None]
        # helper points (eyes, lashes, hair) follow the head when they have no weights of their own
        v = pivot + (v - pivot) * (1 + (c["head"] - 1) * k) ; bk = hw[:, None]; head = pivot + (head - pivot) * (1 + (c["head"] - 1) * bk); tail = pivot + (tail - pivot) * (1 + (c["head"] - 1) * bk)
        for a in (v, head, tail): a[:, 1] -= z0
        data[f"{name}.v"] = conv(v); data[f"{name}.head"] = conv(head); data[f"{name}.tail"] = conv(tail); data[f"{name}.hs"] = np.float32(c["head"])
        sets = {"": c["clothes"], **c.get("alt", {})}
        for sname, clothes in sets.items():
            dele = np.zeros(N, bool); parts = [c["hair"], c["brow"], "eyes/HighPolyEyes", "eyelashes/eyelashes02", "teeth/Teeth_Base", "tongue/tongue01"] + clothes
            for p in parts:
                if p not in prox: prox[p] = proxy(p, None); q = prox[p]; PW = (W[q["ref"]] * np.clip(q["w"], 0, None)[..., None]).sum(1); PW /= PW.sum(1, keepdims=True); q["wi"], q["ww"] = tw(PW)
                if p in clothes and len(prox[p]["dele"]): dele[:len(prox[p]["dele"])] |= prox[p]["dele"][:N]
            keep = ~dele[F].any(1) if False else ~dele[F].all(1); data[f"{name}.{sname}.f"] = F[keep].astype(np.uint16); data[f"{name}.{sname}.uv"] = VT[FT[keep]].astype(np.float32); used[f"{name}.{sname}"] = parts
        shutil.copy(MD / "public/data/skins" / c["skin"], OUT / "tex" / f"skin_{name}.png"); shutil.copy(PX / f"eyes/HighPolyEyes/textures/{c['eye']}.png", OUT / "tex" / f"eye_{name}.png")
    tx = {}
    for p, q in prox.items():
        k = p.split("/")[-1]
        for a in ("ref", "w", "off", "wi", "ww", "uv"): data[f"p.{k}.{a}"] = q[a].astype(np.float32) if q[a].dtype.kind == "f" else q[a]
        data[f"p.{k}.f"] = q["f"]; tx[k] = {}
        if k == "HighPolyEyes": continue
        for kind, key in (("diffuse", "mapDiffuse"), ("normal", "mapNormal")):
            if q["tex"].get(key): s = q["dir"] / q["tex"][key]; shutil.copy(s, OUT / "tex" / f"{k}_{kind}.png"); tx[k][kind] = f"{k}_{kind}.png"
    from PIL import Image   # the shirt he wears at home: MakeHuman's own emblem is painted over
    a = np.array(Image.open(OUT / "tex/male_casualsuit06_diffuse.png").convert("RGB")); a[:216] = 209; Image.fromarray(a).save(OUT / "tex/male_casualsuit06_diffuse.png")
    a = np.array(Image.open(OUT / "tex/male_elegantsuit01_diffuse.png").convert("RGB").resize((2048, 2048), Image.LANCZOS)).astype(float) / 255; h, w = a.shape[:2]; yy, xx = np.mgrid[0:h, 0:w] / h   # three suits from one: every lawyer his own, and the robe of the judge
    front = (xx > .33) & (xx < .50) & (yy < .20); lum = a.mean(2, keepdims=True); tie = front & (xx - .36 + (yy - .08) * .45 > .0) & (xx - .415 + (yy - .08) * .30 < .0) & (yy > .080) & ((a[..., 2] - a[..., 0] > .03) | (lum[..., 0] < .62)); shirt = (a.min(2) > .45) & ~tie; cloth = ~tie & ~shirt
    def suit(name, c, tc, stripe=0, st=None):
        o = np.array(c)[None, None] * (lum / .17) ** .9; o = o * (1 + stripe * (np.abs((xx * 90) % 1 - .5) < .05)[..., None]) if stripe else o; t = np.array(tc)[None, None] * np.ones_like(a)
        if st is not None: t = np.where((((xx * .8 + yy * 1.3) * 150) % 1 < .22)[..., None], np.array(st), t)
        r = np.where(cloth[..., None], o, a); r = np.where(tie[..., None], t, r); Image.fromarray((np.clip(r, 0, 1) * 255).astype(np.uint8)).save(OUT / f"tex/suit_{name}.png")
    suit("lawyer", (.185, .185, .20), (.36, .27, .07), 1.0, (.16, .11, .03)); suit("junior", (.10, .14, .26), (.42, .05, .07))
    r = np.where(shirt[..., None], a, .028 + .02 * lum); r = np.where((front & (xx - .36 + (yy - .08) * .45 > -.01) & (xx - .415 + (yy - .08) * .30 < .01) & (yy > .07))[..., None], .86, r); Image.fromarray((np.clip(r, 0, 1) * 255).astype(np.uint8)).save(OUT / "tex/suit_judge.png")
    np.savez_compressed(OUT / "people.npz", **data); (OUT / "people.json").write_text(json.dumps({"parts": {k: [x.split("/")[-1] for x in v] for k, v in used.items()}, "tex": tx, "source_licence": {p: q["lic"] for p, q in prox.items()}}, indent=1)); print((OUT / "people.npz").stat().st_size / 1e6, "MB", len(order), "bones")

main()
