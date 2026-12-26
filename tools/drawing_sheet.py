"""One picture per Facts script for the second viewer (src/visual_gate.py): every drawn map and card at 4 moments, with the line that is spoken over it.
The purple line is where the captions stand (0.72 of the height). No AI, no network.
Usage: python tools/drawing_sheet.py <script id> [more ids]   -> out/drawings-<id>.jpg"""
import json, sys, textwrap
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "src"))
import fact_cards, map_scenes
W, H, MOMENTS = 360, 640, (.1, .4, .7, 1.0)


def tile(job):
    kind, s, u = job; m = map_scenes if kind == "map" else fact_cards
    im = m.frame(s, u, u * 4, 1080, 1920).done()
    im = (im if isinstance(im, Image.Image) else Image.fromarray(im)).convert("RGB").resize((W, H), Image.LANCZOS)
    ImageDraw.Draw(im).line([0, int(.72 * H), W, int(.72 * H)], fill=(200, 80, 255)); return im


def spoken(sc, spec):
    """The words said while this drawing is on screen."""
    on = lambda v: any(str(c).split("@")[0] == spec for c in (v or []))
    return " / ".join((["HOOK: " + sc["hook"]] if on(sc.get("hook_clips")) else []) + [l["text"] for l in sc["lines"] if on(l.get("clips"))]) or "NOT USED BY ANY LINE"


def sheet(sid, pool):
    f = next(iter(sorted((ROOT / "scripts" / "facts").glob(f"*/{sid}.json"))), None); assert f, f"no script {sid}"
    sc = json.loads(f.read_text(encoding="utf-8")); rows = [("map", k, s) for k, s in (sc.get("maps") or {}).items()] + [("card", k, s) for k, s in (sc.get("cards") or {}).items()]
    assert rows, f"{sid} has no drawings"
    ims = list(pool.map(tile, [(kind, s, u) for kind, _, s in rows for u in MOMENTS])); n = len(MOMENTS)
    cell, txt = W * n + 20, 90; cols = 2 if len(rows) > 1 else 1; out = Image.new("RGB", (cell * cols, (H + txt) * -(-len(rows) // cols)), "white"); d = ImageDraw.Draw(out); font = ImageFont.load_default(20)
    for i, (kind, k, _) in enumerate(rows):
        x, y = i % cols * cell, i // cols * (H + txt)
        d.multiline_text((x + 6, y + 4), "\n".join(textwrap.wrap(f"[{kind}:{k}] {spoken(sc, f'{kind}:{k}')}", 135)[:3]), fill="black", font=font)
        for j in range(n): out.paste(ims[i * n + j], (x + j * W, y + txt - 10))
    o = ROOT / "out" / f"drawings-{sid}.jpg"; o.parent.mkdir(exist_ok=True); out.save(o, quality=88); return o


if __name__ == "__main__":
    with ProcessPoolExecutor() as p:
        for sid in sys.argv[1:]: print(sheet(sid, p))
