"""'Find the wrong flag' puzzle video: grid of one flag, one tile is subtly different.
4 rounds (spec section 3), bigger grids + subtler changes each round; rendered by render.build (layer API)."""
import json, math, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import anim as A
import render as R

ROOT = Path(__file__).resolve().parent.parent
FL = ROOT / "assets" / "flags"
NAMES = json.loads((FL / "names.json").read_text())
RECENT = ROOT / "state" / "recent_flags.json"
LOOKALIKE = [("td", "ro"), ("id", "mc"), ("no", "is"), ("nl", "lu"), ("au", "nz"), ("ie", "ci"),
             ("sn", "ml"), ("co", "ec"), ("si", "sk"), ("it", "mx"), ("gn", "ml"), ("qa", "bh"),
             ("ru", "rs"), ("ve", "ec"), ("id", "pl"), ("ro", "md")]
GRIDS = [(4, 5), (4, 5), (5, 6), (5, 6)]  # (cols, rows): v2.1 fewer, bigger tiles (~208 / ~163 px wide, 16 px gaps)
SAY = {"lookalike": "That one is actually {other}!", "mirror": "It's mirrored!", "vflip": "It's upside down!",
       "swap": "The colors are swapped!", "shade": "One color is slightly off!", "missing": "A detail is missing!"}
TW, TH = 150, 100  # base tile
CD = 3.5  # seconds to search (was 6.0: the long search is where viewers swiped)
CDS = (2.5, 3.2, 3.8)  # per round, voice included: the easiest, the one before the last, the last (round_cd)
MAX_DIFF = 0.25  # a bigger change is seen at once: round 2 was a giveaway (blue Iceland among red Norway flags, 0.47) with 4 s to wait
VERSION = "v3"  # arms["flags_version"]: capped difference + short searches; the Shorts without it are the older, longer ones
ASK = "Which round got you?"


def load(code, size):
    return Image.open(FL / f"{code}.png").convert("RGB").resize(size, Image.LANCZOS)


def _diff(a, b):
    return float(np.abs(np.asarray(a, np.int16) - np.asarray(b, np.int16)).mean() / 255)


# The true colours of every flag, as the names a viewer would use. Checked against the flat colours of assets/flags/*.png
# (tests/test_claims_lint.py). Reveal lines may only name these: nearest-colour guessing called France's navy "black" and
# the blurred edge between Saudi Arabia's green and white "light blue". Small emblem colours that are left out never get named.
FLAG_COLORS = {c: {n.replace("_", " "): tuple(bytes.fromhex(h)) for n, h in (x.split(":") for x in v.split())} for c, v in {
    "ae": "white:ffffff red:c8102e green:00843d black:000000", "ar": "light_blue:74acdf white:ffffff", "at": "red:ed2939 white:ffffff",
    "au": "blue:012169 white:ffffff red:e4002b", "bd": "green:006a4e red:f42a41", "be": "yellow:fae042 red:ed2939 black:000000",
    "bg": "white:ffffff red:d62612 green:00966e", "bh": "red:ce1126 white:ffffff", "br": "green:009b3a yellow:fedf00 blue:002776",
    "ca": "red:d52b1e white:ffffff", "ch": "red:da291c white:ffffff", "ci": "white:ffffff orange:f77f00 green:009e60",
    "cl": "red:d52b1e white:ffffff blue:0039a6", "cn": "red:ee1c25 yellow:ffff00", "co": "yellow:fcd116 red:ce1126 blue:003893",
    "cu": "blue:002a8f white:ffffff red:cf142b", "cz": "white:ffffff red:d7141a blue:11457e", "de": "yellow:ffce00 red:dd0000 black:000000",
    "dk": "red:c60c30 white:ffffff", "ec": "yellow:ffdd00 red:ed1c24 blue:034ea2", "eg": "red:ce1126 black:000000 white:ffffff",
    "es": "red:c60b1e yellow:ffc400", "et": "red:da121a green:078930 yellow:fcdd09 blue:0f47af", "fi": "white:ffffff blue:003580",
    "fr": "white:ffffff red:ec1920 blue:051440", "gb": "red:c8102e white:ffffff blue:012169",
    "gh": "red:ce1126 green:006b3f yellow:fcd116 black:000000", "gn": "yellow:fcd116 red:ce1126 green:009460", "gr": "blue:0d5eaf white:ffffff",
    "hr": "red:c8102e blue:001489 white:ffffff", "hu": "white:ffffff red:ce2939 green:477050", "id": "white:ffffff red:ff0000",
    "ie": "white:ffffff orange:ff8200 green:009a44", "il": "white:ffffff blue:0038b8", "in": "orange:ff9933 green:128807 white:ffffff blue:000088",
    "iq": "red:ce1126 black:000000 white:ffffff green:007a3d", "ir": "white:ffffff red:da0000 green:239f40", "is": "blue:003087 red:d50032 white:ffffff",
    "it": "white:ffffff red:cd212a green:008c45", "jm": "yellow:ffb81c black:2d2926 green:007749", "jo": "green:007a3d black:000000 red:ce1126 white:ffffff",
    "jp": "white:ffffff red:bc002d", "ke": "black:000000 red:bb0000 green:006600 white:ffffff", "kr": "white:ffffff black:000000 blue:0047a0 red:cd2e3a",
    "lb": "red:ed1c24 white:ffffff green:00a651", "lu": "white:ffffff red:ef3340 light_blue:00a3e0", "ma": "red:b7312c green:006341",
    "mc": "white:ffffff red:ce1126", "md": "red:c8102e blue:003da5 yellow:ffd100", "ml": "yellow:fcd116 red:ce1126 green:14b53a",
    "mx": "red:ce1126 green:006847 white:ffffff", "my": "white:ffffff red:cc0000 blue:000066 yellow:ffcc00", "ng": "green:008751 white:ffffff",
    "nl": "white:ffffff red:ae1c28 blue:21468b", "no": "red:ba0c2f blue:00205b white:ffffff", "nz": "blue:012169 red:c8102e white:ffffff",
    "pe": "red:d91023 white:ffffff", "ph": "red:ce1126 blue:0038a8 white:ffffff yellow:fcd116", "pk": "green:01411c white:ffffff",
    "pl": "white:ffffff red:dc143c", "pt": "red:ff0000 green:006600 yellow:ffff00 white:ffffff", "qa": "maroon:8d1b3d white:ffffff",
    "ro": "yellow:fcd116 red:ce1126 blue:002b7f", "rs": "white:ffffff red:e40046 blue:012169", "ru": "white:ffffff red:da291c blue:0032a0",
    "sa": "green:006c35 white:ffffff", "se": "blue:006aa7 yellow:fecc00", "sg": "white:ffffff red:ed2939", "si": "red:ff0000 blue:005ce5 white:ffffff",
    "sk": "red:ee1c25 white:ffffff blue:0b4ea2", "sn": "green:00853f red:e31b23 yellow:fdef42", "td": "yellow:ffcd00 red:c8102e blue:00205b",
    "th": "red:a51931 blue:2d2a4a white:f4f5f8", "tr": "red:e30a17 white:ffffff", "ua": "yellow:ffd700 blue:0057b7",
    "us": "red:b22234 white:ffffff blue:3c3b6e", "ve": "yellow:ffcc00 red:cf142b blue:00247d white:ffffff", "vn": "red:da251d yellow:ffff00",
    "za": "green:007749 red:e03c31 blue:001489 white:ffffff black:000000 yellow:ffb81c"}.items()}
COLOR_TOL = 60  # RGB distance from a true colour; anything further off is the blurred edge between two colours, not a colour


def color_name(rgb, code):
    """The flag's own colour nearest to rgb, or None for an edge blend."""
    dist = {n: math.dist([int(x) for x in rgb], c) for n, c in FLAG_COLORS[code].items()}
    n = min(dist, key=dist.get)
    return n if dist[n] <= COLOR_TOL else None


def alter(code, kind, rng):
    """Returns (altered image, detail): detail is the lookalike country's name, or for swap / shade / missing a
    specific one-line reason ("The yellow detail is missing.") so the reveal says WHAT changed (panel)."""
    img = load(code, (TW * 2, TH * 2))
    if kind == "lookalike":
        other = next(b if a == code else a for a, b in LOOKALIKE if code in (a, b))
        return load(other, img.size), NAMES.get(other, other.upper())
    if kind == "mirror":
        return img.transpose(Image.FLIP_LEFT_RIGHT), None
    if kind == "vflip":
        return img.transpose(Image.FLIP_TOP_BOTTOM), None
    q = img.quantize(colors=24, method=Image.Quantize.MEDIANCUT)
    p = np.array(q.getpalette()[:72], np.int16).reshape(-1, 3); arr = np.array(q)
    of = {i: color_name(p[i], code) for _, i in q.getcolors()}  # palette index -> true colour name, None = edge blend
    area = {n: float(np.isin(arr, [i for i in of if of[i] == n]).mean()) for n in set(of.values()) if n}
    names = sorted((n for n in area if area[n] > 0.02), key=lambda n: (-area[n], n))  # biggest first
    ids = lambda n: [i for i in of if of[i] == n]
    main = lambda n: p[max(ids(n), key=lambda i: int((arr == i).sum()))].copy()
    if kind == "swap" and len(names) >= 2:
        a, b = rng.sample(names[:3], 2); pa, pb = main(a), main(b)
        detail = f"The {a} and {b} are swapped."; p[ids(a)] = pb; p[ids(b)] = pa
    elif kind == "shade":
        cand = [n for n in names[:3] if n != "white"]  # white never shifts: it only read as a dirty tile
        if not cand: return None, None
        n = rng.choice(cand); detail = f"The {n} is the wrong shade."; shift = rng.choice([-1, 1]) * rng.randint(45, 70)
        p[ids(n)] = np.clip(p[ids(n)] + np.array([shift, -shift // 2, shift // 3]), 0, 255)
    elif kind == "missing" and len(names) >= 3:
        n = names[-1]
        if area[n] > 0.25: return None, None
        detail = f"The {n} {'part' if area[n] > 0.05 else 'detail'} is missing."
        near = Image.fromarray((np.isin(arr, ids(n)) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9))
        near = np.asarray(near) > 0  # the part plus 4 px around it: the colour it sits on fills it, blurred edge included
        rim = {m: int((near & np.isin(arr, ids(m))).sum()) for m in names if m != n}
        fill = main(max(rim, key=rim.get))
        rgb = p[arr]; rgb[near & np.isin(arr, [i for i in of if of[i] in (n, None)])] = fill
        return Image.fromarray(rgb.astype(np.uint8), "RGB"), detail
    else:
        return None, None
    return Image.fromarray(p[arr].astype(np.uint8), "RGB"), detail


def round_cd(i, n):
    """Search seconds for round i (1-based): short where the odd flag is easy to see, longest on the last one."""
    if i == n: return CDS[2]
    return CDS[0] + (CDS[1] - CDS[0]) * max(0, i - 2) / max(1, n - 3)


def make_rounds(rng, n=4):
    recent = json.loads(RECENT.read_text()) if RECENT.exists() else []
    pool = [c for c in NAMES if c not in recent[-40:]] or list(NAMES)
    rounds, big = [], []  # big: over MAX_DIFF, only used when n rounds cannot be found under it
    tries = 0
    # each trick at most once per video, so keep looking until n different ones have a candidate
    kinds = lambda rs: len({r["kind"] for r in rs})
    while (len(rounds) < n * 2 or kinds(rounds) < n) and tries < (400 if len(rounds) >= n else 1500):
        tries += 1
        code = rng.choice(pool)
        tricks = ["mirror", "vflip", "swap", "shade", "missing"] + (["lookalike"] * 3 if any(code in p for p in LOOKALIKE) else [])
        kind = rng.choice(tricks)
        if any(r["code"] == code for r in rounds) or sum(r["kind"] == kind for r in rounds) > 2: continue  # leave flags for the rarer tricks
        odd, other = alter(code, kind, rng)
        if odd is None: continue
        d = _diff(load(code, odd.size), odd)
        if d < 0.025: continue  # invisible change
        (big if d > MAX_DIFF else rounds).append({"code": code, "name": NAMES[code], "kind": kind, "odd": odd, "other": other, "diff": d})
    rng.shuffle(rounds)
    one_each = {}
    for r in rounds: one_each.setdefault(r["kind"], r)
    got = list(one_each.values()); got += [r for r in rounds if all(r is not x for x in got)]  # 6 rounds, rarely: a trick twice
    got += sorted((r for r in big if r["code"] not in [x["code"] for x in rounds]), key=lambda r: r["diff"])
    rounds = sorted(got[:n], key=lambda r: -r["diff"])  # obvious -> subtle
    if len(rounds) > 2: rounds.insert(0, rounds.pop((n - 1) // 2))  # open on a medium one, then easy -> hard, end subtlest
    RECENT.parent.mkdir(exist_ok=True)
    RECENT.write_text(json.dumps((recent + [r["code"] for r in rounds])[-60:]))
    return rounds


class FlagScene(R.Scene):
    """Card 'Find the odd {name} flag' + grid (zone y ~480-1290). Reveal: grid dims, the odd tile zooms out with an
    accent outline and the reason ('It's mirrored!') pops in as a fact card."""
    fmt, karaoke, opts_after_audio, min_after = "flags", False, False, 0.6  # the grid is up from the first frame of a round
    ZONE = (480, 1360)

    def make_layers(self, i, n, q):
        r = q["round"]; cols, rows = r["grid"]
        L = {"chip": R.pill(f"ROUND {i}/{n}", 44, self.acc), "card": self.card(q["q"], -1, size=76, min_size=44, max_lines=1)}
        top = R.CARD_Y[0] + L["card"].height - 40 + 28; L["zone"] = (top, self.ZONE[1])
        gap = 16; zh = self.ZONE[1] - top  # 16 px gutters: with 10 the grid read as one "barcode" of stripes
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
        def ring():  # red circle drawn around the zoomed odd tile ("found it" moment)
            ss, rw, rh = 2, int(zo.width * 2.2 * 1.12) + 20, int(zo.height * 2.2 * 1.25) + 20
            im = Image.new("RGBA", (rw * ss, rh * ss), (0, 0, 0, 0))
            ImageDraw.Draw(im).ellipse((6 * ss, 6 * ss, (rw - 6) * ss, (rh - 6) * ss), outline=R.RED + (255,), width=12 * ss)
            return im.resize((rw, rh), Image.LANCZOS)
        L["ring"] = ring()
        L["explain"] = R.explain_img(q["why"], self.acc)
        return L

    def body(self, p, L):
        card = self.card_sprite(p, L, R.CARD_Y[0] + L["card"].height / 2 - 20)
        gcy = (L["zone"][0] + L["zone"][1]) / 2
        if p.kind != "reveal" or p.lt < 0.15:
            gs = 1.0 if p.kind != "count" else 1.0 + 0.004 * (1 - math.cos(2 * math.pi * p.T / 1.6))
            return [card, A.Sprite(L["grid"], R.OPT_CX, gcy, gs)]
        lt = p.lt - 0.15; ox, oy = L["odd_off"]; k = A.ease_out_back(A.prog(lt, 0, 0.3), 1.6)
        s = A.lerp(1.0, 2.2, k); zw, zh = L["odd"].width * 2.2, L["odd"].height * 2.2
        x0, y0 = R.OPT_CX + ox, gcy + oy  # zoom towards a spot that keeps the whole zoomed tile on screen
        x = A.lerp(x0, min(max(x0, 70 + zw / 2), 970 - zw / 2), min(1, k)); y = A.lerp(y0, min(max(y0, L["zone"][0] + L["ring"].height / 2 + 8), self.ZONE[1] - zh / 2), min(1, k))  # ring stays below the card
        rk = A.ease_out_back(A.prog(lt, 0.2, 0.2), 2.0)
        out = [card, A.Sprite(L["grid_dim"], R.OPT_CX, gcy), A.Sprite(L["odd_glow"], x, y, s, 0.8), A.Sprite(L["odd"], x, y, s)]
        if rk > 0: out.append(A.Sprite(L["ring"], x, y, A.lerp(1.5, 1.0, rk), min(1, rk * 2)))
        return out + R.confetti(lt - 0.2, x, y, seed=p.i * 13)

    def reveal_extra(self, p, L):
        if p.kind != "reveal": return []
        k = A.ease_out_back(A.prog(p.lt, 0.4, 0.25))
        if k <= 0: return []
        img = L["explain"]
        return [A.Sprite(img, R.OPT_CX, self.explain_y(img), A.lerp(0.8, 1, k), min(1, k * 2))]


def odd_pos(cols, rows, rng):
    """Tile index of the odd flag, never in the first or last column: the reveal zoom (2.2x) was cut off at the edge."""
    return rng.randrange(rows) * cols + rng.randrange(1, cols - 1)


def build(hook, voice, out_path, tts, seed, theme=0, n=4, music="bed", hook_style="challenge", end_cta="off"):
    """Returns (duration, rounds). theme: ignored (fixed Ocean look for flags)."""
    rng = random.Random(seed)
    rounds = make_rounds(rng, n)
    qs = []
    for i, r in enumerate(rounds, 1):
        cols, rows = GRIDS[min(i - 1, len(GRIDS) - 1)]
        r["grid"], r["pos"] = (cols, rows), odd_pos(cols, rows, rng)
        line = SAY[r["kind"]].format(other=r["other"]) if r["kind"] in ("lookalike", "mirror", "vflip") or not r["other"] \
            else r["other"]
        qs.append({"q": f"Find the odd {r['name']} flag", "say": f"Find the odd {r['name']} flag.", "answer": r["name"],
                   "options": [], "say_answer": line, "why": line, "round": r, "cd": round_cd(i, n), "difficulty": "hard" if i == len(rounds) else "medium"})
    total = R.build(qs, "Flags", hook, voice, out_path, tts, seed, scene_cls=FlagScene, cd=CD,
                    closing=ASK, ask=ASK, fmt="flags", music=music, hook_style=hook_style,
                    end_cta=end_cta)
    return total, rounds
