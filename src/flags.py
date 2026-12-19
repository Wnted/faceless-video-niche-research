"""'Find the wrong flag' puzzle video: grid of one flag, one tile is subtly different.
4 rounds (spec section 3), bigger grids + subtler changes each round; rendered by render.build (layer API)."""
import json, math, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

import anim as A
import render as R

ROOT = Path(__file__).resolve().parent.parent
FL = ROOT / "assets" / "flags"
NAMES = json.loads((FL / "names.json").read_text())
RECENT = ROOT / "state" / "recent_flags.json"
LOOKALIKE = [("td", "ro"), ("id", "mc"), ("no", "is"), ("nl", "lu"), ("au", "nz"), ("ie", "ci"),
             ("sn", "ml"), ("co", "ec"), ("si", "sk"), ("it", "mx"), ("gn", "ml"), ("qa", "bh"),
             ("ru", "rs"), ("ve", "ec"), ("id", "pl"), ("ro", "md")]
GRIDS = [(4, 6), (4, 6), (5, 7), (5, 7)]  # (cols, rows), capped so tiles stay ~160-190 px wide
SAY = {"lookalike": "That one is actually {other}!", "mirror": "It's mirrored!", "vflip": "It's upside down!",
       "swap": "The colors are swapped!", "shade": "One color is slightly off!", "missing": "A detail is missing!"}
TW, TH = 150, 100  # base tile
CD = 3.5  # seconds to search (was 6.0: the long search is where viewers swiped)


def load(code, size):
    return Image.open(FL / f"{code}.png").convert("RGB").resize(size, Image.LANCZOS)


def _diff(a, b):
    return float(np.abs(np.asarray(a, np.int16) - np.asarray(b, np.int16)).mean() / 255)


def alter(code, kind, rng):
    img = load(code, (TW * 2, TH * 2))
    if kind == "lookalike":
        other = next(b if a == code else a for a, b in LOOKALIKE if code in (a, b))
        return load(other, img.size), NAMES.get(other, other.upper())
    if kind == "mirror":
        return img.transpose(Image.FLIP_LEFT_RIGHT), None
    if kind == "vflip":
        return img.transpose(Image.FLIP_TOP_BOTTOM), None
    q = img.quantize(colors=8, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[:24]; counts = sorted(q.getcolors(), reverse=True)  # (count, index)
    idx = [i for c, i in counts if c > 0.01 * img.width * img.height]
    p = np.array(pal, np.int16).reshape(-1, 3)
    if kind == "swap" and len(idx) >= 2:
        a, b = rng.sample(idx[:3], 2); p[[a, b]] = p[[b, a]]
    elif kind == "shade":
        i = rng.choice(idx[:3]); shift = rng.choice([-1, 1]) * rng.randint(45, 70)
        p[i] = np.clip(p[i] + np.array([shift, -shift // 2, shift // 3]), 0, 255)
    elif kind == "missing" and len(idx) >= 3:
        small = idx[-1]; arr = np.array(q)
        if (arr == small).mean() > 0.25: return None, None
        arr[arr == small] = idx[0]; q = Image.fromarray(arr, "P"); q.putpalette(pal)
    else:
        return None, None
    q.putpalette([int(x) for x in p.flatten()] + q.getpalette()[24:])
    return q.convert("RGB"), None


def make_rounds(rng, n=4):
    recent = json.loads(RECENT.read_text()) if RECENT.exists() else []
    pool = [c for c in NAMES if c not in recent[-40:]] or list(NAMES)
    rounds = []
    tries = 0
    while len(rounds) < n * 3 and tries < 300:
        tries += 1
        code = rng.choice(pool)
        kinds = ["mirror", "vflip", "swap", "shade", "missing"] + (["lookalike"] * 3 if any(code in p for p in LOOKALIKE) else [])
        kind = rng.choice(kinds)
        odd, other = alter(code, kind, rng)
        if odd is None or any(r["code"] == code for r in rounds): continue
        d = _diff(load(code, odd.size), odd)
        if d < 0.025: continue  # invisible change
        rounds.append({"code": code, "name": NAMES[code], "kind": kind, "odd": odd, "other": other, "diff": d})
    rng.shuffle(rounds)
    rounds = sorted(rounds[:n], key=lambda r: -r["diff"])  # obvious -> subtle
    RECENT.parent.mkdir(exist_ok=True)
    RECENT.write_text(json.dumps((recent + [r["code"] for r in rounds])[-60:]))
    return rounds


class FlagScene(R.Scene):
    """Card 'Find the odd {name} flag' + grid (zone y ~480-1290). Reveal: grid dims, the odd tile zooms out with an
    accent outline and the reason ('It's mirrored!') pops in as a fact card."""
    fmt, karaoke, opts_after_audio = "flags", False, False
    ZONE = (480, 1290)

    def make_layers(self, i, n, q):
        r = q["round"]; cols, rows = r["grid"]
        L = {"chip": R.pill(f"ROUND {i}/{n}", 44, self.acc), "card": self.card(q["q"], -1, size=76, min_size=44, max_lines=1)}
        top = R.CARD_Y[0] + L["card"].height - 40 + 28; L["zone"] = (top, self.ZONE[1])
        gap = 10; zh = self.ZONE[1] - top
        tw = min((880 - gap * (cols - 1)) // cols, int((zh - gap * (rows - 1)) / rows * 1.5)); th = int(tw / 1.5)
        gw, gh = cols * tw + (cols - 1) * gap, rows * th + (rows - 1) * gap
        base, odd = load(r["code"], (tw, th)), r["odd"].resize((tw, th), Image.LANCZOS)
        m = R.rr_mask(tw, th, 8)
        def grid(dim):
            im = Image.new("RGBA", (gw + 20, gh + 30), (0, 0, 0, 0))
            b = Image.blend(base, Image.new("RGB", base.size, (0, 0, 0)), 0.65) if dim else base
            sh = Image.new("RGBA", (tw, th), (0, 0, 0, 120))
            for k in range(cols * rows):
                x, y = 10 + (k % cols) * (tw + gap), 10 + (k // cols) * (th + gap)
                im.paste(sh, (x, y + 5), m)
                if k != r["pos"] or not dim: im.paste(odd if k == r["pos"] else b, (x, y), m)
            return im
        L["grid"], L["grid_dim"] = grid(False), grid(True)
        k = r["pos"]; L["odd_off"] = (10 + (k % cols) * (tw + gap) + tw / 2 - L["grid"].width / 2,
                                      10 + (k // cols) * (th + gap) + th / 2 - L["grid"].height / 2)
        pad = 12; zo = Image.new("RGBA", (tw + 2 * pad, th + 2 * pad), (0, 0, 0, 0))
        zo.paste(Image.new("RGB", zo.size, self.acc), (0, 0), R.rr_mask(zo.width, zo.height, 14))
        zo.paste(odd, (pad, pad), m); L["odd"] = zo; L["odd_glow"] = R.glow(zo, self.acc, 24)
        L["explain"] = R.explain_img(q["why"], self.acc)
        return L

    def body(self, p, L):
        card = self.card_sprite(p, L, R.CARD_Y[0] + L["card"].height / 2 - 20)
        gcy = (L["zone"][0] + L["zone"][1]) / 2
        if p.kind != "reveal" or p.lt < 0.15:
            gs = 1.0 if p.kind != "count" else 1.0 + 0.004 * (1 - math.cos(2 * math.pi * p.T / 1.6))
            return [card, A.Sprite(L["grid"], R.OPT_CX, gcy, gs)]
        lt = p.lt - 0.15; ox, oy = L["odd_off"]; k = A.ease_out_back(A.prog(lt, 0, 0.3), 1.6)
        s = A.lerp(1.0, 2.2, k)
        return [card, A.Sprite(L["grid_dim"], R.OPT_CX, gcy), A.Sprite(L["odd_glow"], R.OPT_CX + ox, gcy + oy, s, 0.8),
                A.Sprite(L["odd"], R.OPT_CX + ox, gcy + oy, s)]

    def reveal_extra(self, p, L):
        if p.kind != "reveal": return []
        k = A.ease_out_back(A.prog(p.lt, 0.4, 0.25))
        if k <= 0: return []
        img = L["explain"]
        return [A.Sprite(img, R.OPT_CX, 1320 + img.height / 2, A.lerp(0.8, 1, k), min(1, k * 2))]


def build(hook, voice, out_path, tts, seed, theme=0, n=4, music="bed", hook_style="challenge"):
    """Returns (duration, rounds). theme: ignored (fixed Ocean look for flags)."""
    rng = random.Random(seed)
    rounds = make_rounds(rng, n)
    qs = []
    for i, r in enumerate(rounds, 1):
        cols, rows = GRIDS[min(i - 1, len(GRIDS) - 1)]
        r["grid"], r["pos"] = (cols, rows), rng.randrange(cols * rows)
        line = SAY[r["kind"]].format(other=r["other"])
        qs.append({"q": f"Find the odd {r['name']} flag", "say": f"Find the odd {r['name']} flag.", "answer": r["name"],
                   "options": [], "say_answer": line, "why": line, "round": r, "difficulty": "medium"})
    total = R.build(qs, "Flags", hook, voice, out_path, tts, seed, scene_cls=FlagScene, cd=CD,
                    closing="How many did you find? Comment your score!", fmt="flags", music=music, hook_style=hook_style)
    return total, rounds
