"""How good is a program at choosing stock clips? Measured on data/clip_labels.json (searches whose clips were judged by eye).

  python tools/measure_clip_rule.py embed --models clip-b32,siglip-b16 --out out
      Downloads the labelled preview stills and saves what each model sees: out/<model>.npz with
      specs, full (whole still), tall (the middle 9:16 part a Short shows), queries, q (query), p ("a photo of <query>"), s (spoken sentence).
      Runs in Actions (clip-measure.yml); the stock site and the models are blocked in the chats.
"""
import argparse, io, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "tools"))


def tall(im):
    w = min(im.width, round(im.height * 9 / 16)); l = (im.width - w) // 2
    return im.crop((l, 0, l + w, im.height))


def embed(models, out):
    import clip_judge, clip_candidates as CC
    out.mkdir(parents=True, exist_ok=True)
    data = json.loads((ROOT / "data/clip_label_items.json").read_text(encoding="utf-8")); specs = sorted(data["items"])
    keep = ROOT / ".cache/stills"; keep.mkdir(parents=True, exist_ok=True)

    def pic(s):
        f = keep / (s.replace(":", "-") + ".png")
        if f.exists(): return Image.open(f).convert("RGB")
        im = CC.still(data["items"][s]["thumb"])
        if im is None: return None
        im.thumbnail((640, 640)); im.save(f); return im
    with ThreadPoolExecutor(4) as ex: pics = list(ex.map(pic, specs))
    gone = [s for s, p in zip(specs, pics) if p is None]; print(len(specs), "stills,", len(gone), "missing", gone[:20])
    if len(gone) > len(specs) * .05: sys.exit("too many stills missing: a measurement on the rest would mislead")
    specs, pics = zip(*[(s, p) for s, p in zip(specs, pics) if p is not None])
    keys = sorted(data["texts"]); qs = [k.split("|", 1)[1] for k in keys]
    for m in models:
        t0 = time.time(); j = clip_judge.Judge(clip_judge.get(m, ROOT / "models")); t1 = time.time()
        full = j.images(list(pics)); t2 = time.time(); tl = j.images([tall(p) for p in pics])
        a, b, c = j.texts(qs), j.texts(["a photo of " + q for q in qs]), j.texts([data["texts"][k] for k in keys])
        np.savez_compressed(out / f"{m}.npz", specs=np.array(specs), full=full.astype(np.float16), tall=tl.astype(np.float16), queries=np.array(keys),
                            q=a.astype(np.float16), p=b.astype(np.float16), s=c.astype(np.float16))
        print(f"{m}: load {t1 - t0:.0f} s, {len(pics)} stills in {t2 - t1:.0f} s, {(t2 - t1) / len(pics) * 1000:.0f} ms each", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["embed"]); ap.add_argument("--models", default="clip-b32"); ap.add_argument("--out", default="out")
    a = ap.parse_args(); embed(a.models.split(","), Path(a.out))
