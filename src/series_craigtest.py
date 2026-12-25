"""Craig's look, faces, hands and lips on one sheet: python src/series_craigtest.py --out DIR [--only faces,hands,arms,speak,tie] [--size .5] [--samples 8]
Big pictures, and the same ones at the size a phone shows them."""
import argparse
from series_film import *
from series_ep1 import tank_light
from PIL import Image

LOWC = dict(L=((-.165, -.02, .125), (-.35, -.05, .7)), R=((.160, -.02, .115), (.35, -.05, .7)))
def studio(): ambient("#2c5560", .32); tank_light(); box((4, .02, 4), mat("#1d3a3e", .8), (0, .8, 0))
def snap(c, d, name, D, cam, a):
    c.act([(0, d)], .05); c.apply(0); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type == "CAMERA"]; camera(*cam); setup(a.size, a.samples); s = bpy.context.scene; f = str(D / f"{name}.png"); s.render.filepath = f; s.render.resolution_y = int(s.render.resolution_x * 1.25 / 2) * 2; bpy.context.view_layer.update(); t = time.time(); bpy.ops.render.render(write_still=True); grade(f, .30, 1.14); print(f"SNAP {name} {time.time() - t:.0f}s", flush=True); return f
FACECAM = ((0, -1.12, .40), (0, 0, .415), 62); BODY = ((0, -1.5, .34), (0, 0, .29), 74); CHEST = ((.02, -.95, .30), (.01, 0, .215), 74)
FACES = ("calm", "hope", "joy", "proud", "doubt", "fear")   # --faces joy,fear for only some
def rows(fs, out, cols, phone=.36):   # the big ones, and below them the size they have on a phone
    I = [Image.open(f) for f in fs]; w, h = I[0].size; n = -(-len(I) // cols); q = int(w * phone), int(h * phone); S = Image.new("RGB", (cols * w, n * h + q[1] + 10), "#101018"); [S.paste(i, (k % cols * w, k // cols * h)) for k, i in enumerate(I)]; [S.paste(i.resize(q, Image.LANCZOS), (k * (q[0] + 6), n * h + 10)) for k, i in enumerate(I) if (k + 1) * (q[0] + 6) <= cols * w]; S.save(out, quality=92)
def main():
    p = argparse.ArgumentParser(); p.add_argument("--out", required=True); p.add_argument("--only", default="faces"); p.add_argument("--size", type=float, default=.5); p.add_argument("--samples", type=int, default=8); p.add_argument("--faces", default=""); a = p.parse_args(); D = Path(a.out); D.mkdir(parents=True, exist_ok=True); reset(); t = time.time(); studio(); c = CraigRig(seed=1, h=.0013, tie_="tie" in a.only); print(f"BUILD {time.time() - t:.0f}s", flush=True)
    if "faces" in a.only: rows([snap(c, dict(face=f, claws=LOWC), f"face-{f}", D, FACECAM, a) for f in (a.faces.split(",") if a.faces else FACES)], D / "faces.jpg", 3)
    if "disc" in a.only: rows([snap(c, dict(face="proud", turn=u, claws=k), f"disc-{i}", D, BODY, a) for i, (u, k) in enumerate(((62, dict(L=((-.02, -.150, .20), (.55, -.8, .25)), R=((.130, -.120, .19), (-.1, -.95, .2)))), (54, dict(L=((-.170, .030, .120), (-.55, .10, .6)), R=((.128, .070, .090), (.35, .55, .35)))), (-60, LOWC)))], D / "disc.jpg", 3)
    if "hands" in a.only:   # three things a hand can do: hold a pen and a stick, point, and count
        pen = empty(); tubes([(np.array([(0, 0, -.045), (0, 0, .040)]), .0042, "#E0218A"), (np.array([(0, 0, -.045), (0, 0, -.058)]), (.0036, .0012), "#14131f")], mat(None, .4, coat=.4), 12, pen); bar = empty(); tubes([(np.array([(0, 0, -.09), (0, 0, .12)]), .0050, "#c33a2a")], mat(None, .35, metal=.3, coat=.4), 14, bar); F = []
        c.hold("R", pen).hold("L", bar); F.append(snap(c, dict(face="proud", claws=LOWC, hands=dict(L=grip((-.075, -.140, .205), (.15, -.1, 1), (.35, 1, 0), "L"), R=grip((.065, -.145, .215), (.35, .35, 1), (-.5, 1, .1), "R"))), "hand-grip", D, CHEST, a)); c.drop("L").drop("R")
        for e in (pen, bar): [setattr(o, "hide_render", True) for o in e.children]
        F.append(snap(c, dict(face="joy", claws=LOWC, hands=dict(R=point_at((.150, -.165, .285), (.70, -.45, .55), (-.3, .2, -1), "R"), L=point_at((-.030, -.150, .235), (.35, -.65, .62), (.9, .2, -.2), "L"))), "hand-point", D, CHEST, a))
        F.append(snap(c, dict(face="hope", mouth=0, claws=LOWC, hands=dict(L=((-.070, -.140, .200), (.1, -.35, 1), "offer", (-.25, -1, -.05)), R=((.060, -.120, .225), (-.25, -1, .1), "count", (.15, -.1, 1)))), "hand-offer", D, CHEST, a)); rows(F, D / "hands.jpg", 3)
    if "tie" in a.only: rows([snap(c.tie(k), dict(face="proud", claws=LOWC, turn=u, hands=dict(L=((-.075, -.110, .170), (1, 0, 0), "relax", (.3, -.5, -.8)), R=((.075, -.110, .170), (-1, 0, 0), "relax", (-.3, -.5, -.8)))), f"tie-{k}-{u}", D, BODY, a) for k, u in ((False, 0), (True, 0), (True, 35))], D / "tie.jpg", 3)
    if "say" in a.only:   # the mouth on eight sounds of the line he says on television
        from series_voice import Voice
        W = Voice().said(42, "the"); t0 = W[0]["a"] - .3; c.act([(0, dict(face="proud", claws=LOWC))], W[-1]["b"] - t0 + .3); c.say(W, t0); F = []; [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type == "CAMERA"]; camera((0, -1.12, .40), (0, 0, .385), 105); setup(a.size, a.samples); s = bpy.context.scene; s.render.resolution_y = int(s.render.resolution_x * .75 / 2) * 2
        for i, x in enumerate(sorted([w['a'] + (w['b'] - w['a']) * k for w in W for k in ((.22, .62) if len(w['ph']) > 4 else (.5,))] + [W[-1]['b'] + .25])): c.apply(x - t0); f = str(D / f"say-{i:02d}.png"); s.render.filepath = f; bpy.ops.render.render(write_still=True); grade(f, .30, 1.14); F.append(f); print("SAY", i, round(x, 2), next((w["w"] for w in W if w["a"] <= x < w["b"]), "-"), flush=True)
        rows(F, D / "say.jpg", 4, .4)
if __name__ == "__main__": main()
