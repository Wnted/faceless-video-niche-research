"""The fast TikTok cut of the emoji and flag quizzes: python src/make_video.py --format emoji|flags|fakeflag --pace tiktok

Why: the first quiz posted on TikTok kept people for 3.8 of 22.9 s, they left before the first answer (24 Dec 2026, one post, 60 views).
Here the first answer comes at 2.0 s, seven levels run on one 150 bpm beat (14 bars, 22.4 s) and the last answer falls in the final second.
Every round is 8 beats: think, then the answer. A round ends in a circle that opens on the next one; the last circle opens on level 1, so the
loop has no seam. Nothing important stands behind TikTok's own buttons: x > 930 below y 880, and everything below y 1440 (SAFE).
YouTube Shorts do not use this file; state/ of the A/B tests is not touched (only state/recent_tiktok_quiz.json, the rounds shown lately).
"""
import datetime as dt, functools, json, math, random, subprocess, tempfile, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

import anim as A
import flags as F
import quiz_bank as B
import quiz_formats as QF
import render as R
import sfx as SFX

ROOT = Path(__file__).resolve().parent.parent
HIST = ROOT / "state" / "recent_tiktok_quiz.json"
FORMATS = ("emoji", "flags", "fakeflag")
W, H, FPS = R.W, R.H, 30
BEAT, BEATS, N = 0.4, 8, 7                 # 150 bpm, 8 beats a round, 7 rounds
ROUND = BEAT * BEATS
TOTAL = ROUND * N                          # 22.4 s
THINK = [5 * BEAT] + [6 * BEAT] * (N - 1)  # seconds to the answer: 2.0, then 2.4
SAFE = dict(right=930, right_from=880, bottom=1440)
CX = 495                                   # middle of the part left of TikTok's buttons
PIC = (290, 880)                           # the pictures fill this band, the full width
LEVELS = ["EASY", "WARM", "TRICKY", "HARD", "BRUTAL", "INSANE", "IMPOSSIBLE"]
COLS = [(16, 158, 84), (0, 143, 173), (37, 99, 235), (217, 119, 6), (225, 76, 20), (200, 24, 60), (92, 22, 150)]
HOOK, HOOK_SAY = "CAN YOU REACH LEVEL 7?", "Can you reach level seven?"
ASK = "What level did you reach?"
SPEED = 1.3
YEL, GREEN, RED = (255, 224, 40), (34, 197, 94), (239, 68, 68)


# ---------------- questions ----------------
def _history(fmt):
    try: return json.loads(HIST.read_text())[fmt]
    except (OSError, ValueError, KeyError): return []


def _remember(fmt, keys, keep=90):
    try: d = json.loads(HIST.read_text())
    except (OSError, ValueError): d = {}
    d[fmt] = ([k for k in d.get(fmt, []) if k not in keys] + keys)[-keep:]
    HIST.parent.mkdir(exist_ok=True); HIST.write_text(json.dumps(d, indent=0))


def _rested(items, key, fmt, rng):
    """Shuffled, the ones never shown first, then the longest rested."""
    h = _history(fmt); items = list(items); rng.shuffle(items)
    return sorted(items, key=lambda x: h.index(key(x)) + 1 if key(x) in h else 0)


def lines_of(ans):
    """The answer as at most 2 lines of at most 12 letters, or None when it is too long to read in time."""
    ws = ans.upper().split()
    if not all(w.isalpha() for w in ws) or len(ws) > 3 or max(map(len, ws)) > 12: return None
    opts = [[" ".join(ws)]] + [[" ".join(ws[:k]), " ".join(ws[k:])] for k in range(1, len(ws))]
    opts = [o for o in opts if max(map(len, o)) <= 12]
    return min(opts, key=lambda o: (len(o), max(map(len, o)))) if opts else None


def emoji_pool():
    lvl = lambda a: "hard" if a in B.EMOJI_HARD else "easy" if a in B.EMOJI_EASY else "medium"
    pool = [(c, e, a, lvl(a)) for c, e, a in B.EMOJI] + [x[:4] for x in QF.pack_puzzles()]
    # out: the tower emoji is Tokyo Tower (the bank uses it for France)
    pool = [x[:3] + ("medium",) if x[2] in LITERAL else x for x in pool]
    return [x for x in pool if lines_of(x[2]) and len(x[2]) >= 4 and "🗼" not in x[1] and 2 <= len(x[1]) <= 4 and QF.emoji_ok(x[1])]


# "Hard" in the bank, but the two emojis simply spell the answer (angel + fish): middle levels here
LITERAL = {"Honeymoon", "Cowboy", "Seahorse", "Eggplant", "Earring", "Buttermilk", "Rainforest", "Bell pepper", "Ghost pepper", "Rock candy", "Monkey bread",
           "Egg roll", "Cottage cheese", "Dark horse", "White elephant", "Spider monkey", "Wolf spider", "Honey badger", "Electric eel", "Horsefly",
           "Silverfish", "Parrotfish", "Zebrafish", "Angelfish", "Top dog", "Dog sledding", "Lion tamer", "Kickboxing"}
# the last level: people know it, but the emojis are a clue, not the words (no Dune or Holes: with the first letter shown they are quick)
TOP = {"Interstellar", "Sri Lanka", "Iceland", "Finland", "Indonesia", "Turkey", "Cast Away", "Wolf Hall", "Cloud Atlas", "The Shining",
       "Rain check", "Cry wolf", "Bed of roses", "Money talks", "Time is money", "Biathlon", "Parkour", "Curling", "Architect", "Narnia", "Tailor",
       "The Book Thief", "The Kite Runner", "Inside Out", "Forrest Gump"}


def hint_plan(ans, level, rng):
    """[(beat, letter index)]: which letters of the answer pop in while people think. They make the puzzle fair (one answer fits), fewer and
    later on every level, and at least half of the letters stay hidden for the answer."""
    letters = [k for k, c in enumerate(ans) if c != " "]
    first = [k for k in letters if k == 0 or ans[k - 1] == " "]
    share = [0.5, 0.5, 0.42, 0.36, 0.3, 0.26, 0.22][level]
    m = max(1, min(len(letters) // 2, round(share * len(letters))))
    rest = [k for k in letters if k not in first]; rng.shuffle(rest)
    order = (first + rest)[:m]; last = BEATS - 3 if level else 4
    at = [0 if level < 2 else 1] + [1 + round((last - 1) * (j + 1) / len(order)) for j in range(len(order) - 1)]
    return list(zip([min(x, last) for x in at], order))


def emoji_rounds(rng):
    pool = _rested(emoji_pool(), lambda x: x[2], "emoji", rng); out = []
    for lv, d in enumerate(["easy", "easy", "medium", "medium", "medium", "hard", "hard"]):
        used = {x[2] for x in out}; cats = [x[0] for x in out[-1:]]
        ok = [x for x in pool if x[3] == d and x[2] not in used and (d != "hard" or (x[2] in TOP) == (lv == N - 1))]
        if lv == 0: ok = [x for x in ok if x[0] in ("movie", "country", "word") and len(x[2]) <= 9]  # the quick win: everybody knows it
        fresh = [x for x in ok if x[0] not in cats] or ok
        h = set(_history("emoji")); best = [x for x in fresh if x[2] not in h] or [x for x in ok if x[2] not in h] or fresh
        out.append(best[0])
    _remember("emoji", [x[2] for x in out])
    rounds = []
    for lv, (cat, em, ans, d) in enumerate(out):
        c = cat.lower(); say = [HOOK_SAY, f"Now this {c}!", f"Which {c}?", f"Getting harder! {c.capitalize()}!", f"Quick! Which {c}?", f"Which {c}?", f"Level seven! Which {c}?"][lv]
        rounds.append(dict(kind="emoji", cat=cat, emoji=em, answer=ans, difficulty=d, say=say, say_answer=ans + "!", hints=hint_plan(ans, lv, rng),
                           q=f"Guess the {cat}: {em}", why=ans))
    return rounds


SHORT = {"mirror": "Mirrored!", "vflip": "Upside down!", "turn": "Turned around!", "swap": "Colors swapped!", "shade": "Wrong shade!", "missing": "Detail missing!"}
GRIDS = [2, 3, 3, 4, 4, 5, 5]  # tiles per side
# upside down the US flag is a distress or protest sign (odd_flags.py leaves it out turned around for the same reason)
# Lebanon without its tree reads as Austria, Ethiopia without its emblem is an old civil flag.
# Austria with its colours swapped is white, red, white: the old flag of Belarus, still flown by the opposition there
NOT_ME = {("us", "vflip"), ("us", "turn"), ("at", "swap"), ("lb", "missing"), ("et", "missing")}


# Levels 1 and 2: well-known flags with a change that jumps out (odd_flags.py leaves these out as too easy). Picked by eye from all 130, 24 Dec 2026.
EASY = [[("ca", "swap"), ("de", "vflip"), ("fr", "mirror"), ("it", "mirror"), ("br", "swap"), ("jp", "swap"), ("es", "swap"), ("mx", "mirror"), ("nl", "vflip"),
         ("pt", "mirror"), ("ar", "swap"), ("za", "mirror"), ("co", "vflip"), ("ro", "mirror"), ("be", "mirror")],
        [("us", "mirror"), ("au", "mirror"), ("se", "mirror"), ("cl", "mirror"), ("pk", "mirror"), ("cu", "mirror"), ("my", "mirror"), ("fi", "mirror"),
         ("gr", "mirror"), ("nz", "mirror"), ("dk", "mirror"), ("cz", "mirror"), ("sk", "mirror"), ("no", "mirror")]]


def easy_flag(code, kind):
    odd, _ = F.alter(code, kind, random.Random(0))
    return {"code": code, "name": F.NAMES[code], "kind": kind, "odd": odd, "other": None, "vis": round(F._vis(code, kind, 0), 1), "key": f"{code}:{kind}"}


@functools.lru_cache(maxsize=1)
def flag_pool():
    """Every fair odd-flag round once, clearest first: {code, kind, odd, vis, key ...}."""
    import odd_flags as O
    rng = random.Random(7); out = []
    for kind in ("mirror", "vflip", "swap", "lookalike", "turn", "shade"):
        for c in F.NAMES:
            r = None if (c, kind) in NOT_ME else O.find(kind, [c], set(), rng)
            if r: out.append({**r, "vis": 18.0} if c == "kr" and kind in ("vflip", "turn") else r)  # scores 40 to 42, but the eye needs long to see it
    return sorted(out, key=lambda r: -r["vis"])


def flag_rounds(rng):
    pool = flag_pool(); h = _history("flags"); out = []
    for lv in (0, 1):
        ok = [x for x in EASY[lv] if x[0] not in {r["code"] for r in out}]; rng.shuffle(ok)
        out.append(easy_flag(*min(ok, key=lambda x: f"{x[0]}:{x[1]}" in h)))
    bands = [(26, 45), (23, 32), (20, 28), (17, 24), (14, 20)]  # visibility: easy to see -> barely
    for lo, hi in bands:
        used, kinds = {x["code"] for x in out}, [x["kind"] for x in out]
        ok = [r for r in pool if r["code"] not in used]
        hi = min(hi, out[-1]["vis"] - 0.5)  # never easier to see than the level before
        ok = [r for r in ok if lo <= r["vis"] <= hi] or [min(ok, key=lambda r: abs(r["vis"] - (lo + hi) / 2))]
        rng.shuffle(ok)
        out.append(min(ok, key=lambda r: (r["kind"] == "shade" and "shade" in kinds, h.index(r["key"]) + 1 if r["key"] in h else 0, kinds.count(r["kind"]), r["kind"] == "shade")))
    _remember("flags", [r["key"] for r in out], 60)
    rounds, last = [], None
    for lv, r in enumerate(out):
        g = GRIDS[lv]; pos = rng.choice([k for k in range(g * g) if last is None or (k % g, k // g) != last]); last = (pos % g, pos // g)
        why = f"That's {r['other']}!" if r["kind"] == "lookalike" else SHORT[r["kind"]]
        say = [HOOK_SAY, "Find the wrong one!", f"Now {r['name']}!", "Getting harder!", f"Quick! {r['name']}!", "Look closely!", "Level seven! Go!"][lv]
        rounds.append(dict(kind="flags", tiles=[r["code"]] * (g * g), pos=pos, img=r["odd"], grid=g, answer=why, why=why, say=say, say_answer=why,
                           head="FIND THE ODD ONE" if lv == 0 else r["name"], q=f"Find the odd {r['name']} flag ({r['kind']}, visibility {r['vis']})", vis=r["vis"]))
    return rounds


# One fake among four different flags: there is no right one next to it, so what counts is how well people know the flag and how big the change is,
# not how many pixels move. Picked by eye from all 160 fair fakes, 24 Dec 2026: famous and glaring -> a small emblem that stands on its head.
# Left out: fakes that read as another flag or sign (Switzerland swapped = Red Cross, Netherlands upside down = Yugoslavia, Hungary upside down = Iran's
# colours, Colombia upside down = Armenia's order), Canada upside down (a protest sign), and parts that vanish, except the blank US corner on level 1.
_pairs = lambda s: [tuple(x.split(":")) for x in s.split()]
FAKES = [_pairs(x) for x in (
    "ca:swap br:swap jp:swap se:swap us:swap us:missing",
    "us:mirror au:mirror nz:mirror de:vflip de:swap fr:swap it:swap es:swap au:vflip",
    "fr:mirror it:mirror ar:swap se:mirror gr:mirror cl:mirror za:mirror mx:mirror pt:mirror no:mirror fi:mirror",
    "be:mirror be:swap co:swap pk:mirror cz:mirror cz:vflip dk:mirror my:mirror cl:vflip jm:swap cu:mirror ph:mirror",
    "ro:mirror ro:swap rs:vflip si:vflip bg:vflip hu:swap sk:mirror gh:swap ec:vflip qa:mirror is:mirror sn:mirror eg:vflip hr:vflip",
    "si:mirror es:mirror rs:mirror sg:mirror cn:mirror cn:vflip bd:mirror au:swap tr:mirror pk:vflip",
    "vn:vflip ma:vflip br:vflip pe:vflip pt:vflip md:vflip kr:mirror kr:vflip")]
FAMOUS = "us gb ca au fr de it es br jp cn in mx ch se tr gr ar kr ie za".split()  # the three real flags of levels 1 and 2


def fake_rounds(rng):
    """Four different flags, one is altered (FAKES, a list per level). The three others never look like it or like each other."""
    h = _history("fakeflag"); alike = {frozenset(p) for p in F.LOOKALIKE}; out = []; seen = set()
    for lv in range(N):
        kinds = [k for _, k in out]; ok = [x for x in FAKES[lv] if x[0] not in {c for c, _ in out}]; rng.shuffle(ok)
        out.append(min(ok, key=lambda x: (h.index(":".join(x)) + 1 if ":".join(x) in h else 0, kinds.count(x[1]))))
    _remember("fakeflag", [":".join(x) for x in out], 60)
    fakes = {c for c, _ in out}; rounds = []
    for lv, ((code, kind), pos) in enumerate(zip(out, QF.answer_slots(N, rng))):
        r = easy_flag(code, kind); pool = [c for c in (FAMOUS if lv < 2 else F.NAMES) if c not in fakes]; rng.shuffle(pool); tiles = []
        for c in sorted(pool, key=lambda c: c in seen):  # new flags first
            if len(tiles) < 3 and not any(frozenset((c, x)) in alike for x in tiles + [code]): tiles.append(c)
        seen.update(tiles); tiles.insert(pos, code)
        say = [HOOK_SAY, "Which one is fake?", "Spot the fake!", "Getting harder!", "Quick! The fake?", "Look closely!", "Level seven! Go!"][lv]
        rounds.append(dict(kind="fakeflag", tiles=tiles, pos=pos, img=r["odd"], grid=2, answer=r["name"], why=r["name"] + "!", note=SHORT[kind], key=r["key"],
                           say=say, say_answer=r["name"] + "!", head="WHICH IS FAKE?", q=f"Which flag is fake? {', '.join(F.NAMES[c] for c in tiles)}: {r['name']}, {SHORT[kind]}"))
    return rounds


ROUNDS = {"emoji": emoji_rounds, "flags": flag_rounds, "fakeflag": fake_rounds}


# ---------------- pictures ----------------
@functools.lru_cache(maxsize=None)
def _rays():
    """16 light-ray masks, one turn step apart: they repeat, so the turning background costs one composite per frame."""
    y, x = np.mgrid[0:H // 2, 0:W // 2]; ang = np.arctan2(y - PIC[1] / 3, x - W / 4); out = []
    fall = np.clip(1.15 - np.hypot(y - PIC[1] / 3, x - W / 4) / (H / 2), 0.25, 1)
    for k in range(16):
        a = 0.5 + 0.5 * np.clip(np.sin(ang * 12 + 2 * math.pi * k / 16) * 6, -1, 1)
        out.append(Image.fromarray((a * fall * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR))
    return out


@functools.lru_cache(maxsize=None)
def _solid(level):
    c = COLS[level]; g = R.vgrad(W, H, R.lighten(c, 0.12), R.darken(c, 0.45)).convert("RGB")
    return g, Image.blend(g, Image.new("RGB", (W, H), (255, 255, 255)), 0.2)


def background(level, T): a, b = _solid(level); return Image.composite(b, a, _rays()[int(T * FPS / 1.5) % 16])


def word_img(ans, shown, done, hot=()):
    """The answer as letter tiles; `shown` letters are open, `hot` ones just opened."""
    def make():
        ls = lines_of(ans); n = max(map(len, ls)); tw = min(118 if len(ls) == 1 else 92, (SAFE["right"] - 60) // n); th = int(tw * 1.22); gap = 8
        im = Image.new("RGBA", (tw * n + 8, (th + 12) * len(ls) + 10), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = R.font("Black", int(tw * 0.86)); k = 0
        for j, l in enumerate(ls):
            x0 = (im.width - tw * len(l)) / 2
            for m, ch in enumerate(l):
                if ch != " ":
                    x, y = x0 + m * tw + gap / 2, j * (th + 12) + 2; on = done or k in shown
                    fill = GREEN if done else YEL if k in hot else (255, 255, 255) if on else (0, 0, 0, 120)
                    d.rounded_rectangle((x, y + 6, x + tw - gap, y + th + 4), 16, fill=(0, 0, 0, 130))
                    d.rounded_rectangle((x, y, x + tw - gap, y + th - 2), 16, fill=fill, outline=None if on else (255, 255, 255, 170), width=4)
                    if on: d.text((x + (tw - gap) / 2, y + th / 2 - 1), ch, font=f, fill=(255, 255, 255) if done else R.INK, anchor="mm")
                k += 1
        return im
    return R.cached(("ttword", ans, tuple(sorted(shown)), done, tuple(sorted(hot))), make)


def txt(s, size, fill=(255, 255, 255), max_w=850, lines=1): return R.text_img(s, "Black", size, fill=fill, stroke=8, stroke_fill=(10, 8, 24), max_w=max_w, max_lines=lines, min_size=40)


def level_bar(lv, done):
    """EASY ... IMPOSSIBLE: seven steps, the open ones coloured, the current one white until it is answered."""
    def make():
        im = Image.new("RGBA", (980, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = 980 / N
        d.rounded_rectangle((0, 58, 979, 122), 32, fill=(0, 0, 0, 150))
        for k in range(N):
            fill = R.lighten(COLS[k], 0.25) if k < lv or (k == lv and done) else (255, 255, 255) if k == lv else (255, 255, 255, 45)
            d.rounded_rectangle((k * w + 7, 65, (k + 1) * w - 7, 115), 24, fill=fill)
            d.text((k * w + w / 2, 90), str(k + 1), font=R.font("Black", 38), fill=R.INK if k == lv and not done else (255, 255, 255), anchor="mm")
        f = R.font("Black", 40); kw = dict(font=f, stroke_width=5, stroke_fill=(10, 8, 24))
        d.text((8, 24), "EASY", fill=(190, 255, 200), anchor="lm", **kw)
        d.text((972, 24), "IMPOSSIBLE", fill=(255, 150, 160), anchor="rm", **kw)
        return im
    return R.cached(("ttbar", lv, done), make)


def tile(img, w, h, border=6):
    im = Image.new("RGBA", (w + 2 * border, h + 2 * border + 8), (0, 0, 0, 0)); r = max(8, w // 28)
    im.paste((0, 0, 0, 150), (0, 8), R.rr_mask(w + 2 * border, h + 2 * border, r + border))
    im.paste(Image.new("RGB", (w + 2 * border, h + 2 * border), (255, 255, 255)), (0, 0), R.rr_mask(w + 2 * border, h + 2 * border, r + border))
    im.paste(img.convert("RGB").resize((w, h), Image.LANCZOS), (border, border), R.rr_mask(w, h, r)); return im


def layers(q):
    """The pictures of one round: [(image, x, y)] and, for flags, the zoomed answer."""
    mid = (PIC[0] + PIC[1]) / 2
    if q["kind"] == "emoji":
        n = len(q["emoji"]); size = {2: 490, 3: 400, 4: 300}[n]
        at = {2: [(280, mid - 30), (800, mid + 30)], 3: [(215, 480), (540, 690), (865, 480)], 4: [(300, 435), (780, 435), (300, 745), (780, 745)]}[n]
        ims = []
        for c in q["emoji"]:
            e = QF.emoji_img(c, size); o = Image.new("RGBA", (e.width + 24, e.height + 30), (0, 0, 0, 0))
            o.paste((0, 0, 0, 110), (12, 24), e.getchannel("A")); o.alpha_composite(e, (12, 6)); ims.append(o)
        return {"pics": [(i, x, y) for i, (x, y) in zip(ims, at)]}
    g = q["grid"]; gap = 14; b = 5 if g < 4 else 3
    th = min((PIC[1] - PIC[0] - gap * (g - 1)) // g - 2 * b, int(((1010 - gap * (g - 1)) / g - 2 * b) / 1.5)); tw = int(th * 1.5)
    px, py = tw + 2 * b + gap, th + 2 * b + gap; pics = []; made = {}
    for k, c in enumerate(q["tiles"]):
        key = "odd" if k == q["pos"] else c
        if key not in made: made[key] = tile(q["img"] if key == "odd" else F.load(c, (tw, th)), tw, th, b)
        pics.append((made[key], W / 2 + (k % g - (g - 1) / 2) * px, mid + (k // g - (g - 1) / 2) * py))
    real = F.load(q["tiles"][q["pos"]] if q["kind"] == "fakeflag" else q["tiles"][0 if q["pos"] else 1], (450, 300))
    pair = Image.new("RGBA", (1000, 440), (0, 0, 0, 0))
    for x, im, name, col in ((0, q["img"], "FAKE" if q["kind"] == "fakeflag" else "ODD", RED), (510, real, "REAL" if q["kind"] == "fakeflag" else "THE REST", GREEN)):
        pair.alpha_composite(tile(im, 462, 308, 12), (x, 60)); p = R.pill(name, 50, col, (255, 255, 255)); pair.alpha_composite(p, (int(x + 243 - p.width / 2), 5))
    return {"pics": pics, "pair": pair}


def sprites(q, L, lv, lt, think):
    """Everything on top of the background at `lt` seconds into round `lv`."""
    rev = lt - think; done = rev >= 0; beat = lt / BEAT % 1; pulse = 1 + 0.045 * math.exp(-beat * 5); out = []
    for k, (im, x, y) in enumerate(L["pics"]):
        s = A.lerp(0.8, 1, A.ease_out_back(A.prog(lt, 0.02 * (k % 7) if lv else 0, 0.22), 2.2))
        amp = 9 if q["kind"] == "emoji" else 3
        dy = amp * math.sin(2 * math.pi * lt / (2 * BEAT) + k * 1.7); hit = 1 + 0.14 * math.exp(-rev * 7) if done and q["kind"] == "emoji" else 1
        if done and "pair" in L:
            if k == q["pos"]: continue
            out.append(A.Sprite(im, x, y, 1.0, 0.3 if rev > 0.08 else 0.6)); continue
        out.append(A.Sprite(im, x, y + dy, s * (pulse if len(L["pics"]) < 17 else 1) * hit))
    if done and "pair" in L:  # the odd tile jumps out of the grid, next to the right flag
        im, x, y = L["pics"][q["pos"]]; k = A.prog(rev, 0, 0.12); mid = (PIC[0] + PIC[1]) / 2
        if k < 1: out.append(A.Sprite(im, A.lerp(x, 290, k), A.lerp(y, mid, k), 1 + k * max(0, 480 / im.width - 1)))
        else: out.append(A.Sprite(L["pair"], W / 2, mid, A.lerp(1.12, 1, A.ease_out_cubic(A.prog(rev, 0.12, 0.15))) * pulse))
    out.append(A.Sprite(level_bar(lv, done), W / 2, 215, 1 + (0.05 * math.exp(-rev * 6) if done else 0)))
    if not done:  # the clock
        w = int(870 * (1 - lt / think) / 6) * 6; col = YEL if lt < think - 2 * BEAT else RED
        def bar():
            im = Image.new("RGBA", (870, 34), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            d.rounded_rectangle((0, 0, 869, 33), 17, fill=(0, 0, 0, 140)); d.rounded_rectangle((5, 5, max(29, w - 6), 28), 12, fill=col); return im
        if w > 28: out.append(A.Sprite(R.cached(("ttclock", w, col), bar), CX, 925))
    pop = A.lerp(0.75, 1, A.ease_out_back(A.prog(lt, 0, 0.2), 2)); y0 = 1050
    if done: out += R.confetti(rev, CX, 1000, seed=lv * 13, n=26 if lv < N - 1 else 60)  # behind the words
    if q["kind"] == "emoji":
        b = lt / BEAT; shown = {k for at, k in q["hints"] if b >= at}; hot = {k for at, k in q["hints"] if at <= b < at + 0.8 and at}
        im = word_img(q["answer"], () if done else shown, done, () if done else hot)
        top = 968; out.append(A.Sprite(im, CX, top + 74 + im.height / 2, 1 + 0.16 * math.exp(-rev * 8) if done else pop))
        out.append(A.Sprite(R.pill(q["cat"].upper(), 50, (255, 255, 255)), CX, top + 32, pop)); low = top + 74 + im.height + 60
    else:
        im = txt(q["why"].upper() if done else q["head"].upper(), 108 if done else 92, YEL if done else (255, 255, 255), lines=1)
        out.append(A.Sprite(im, CX, y0, 1 + 0.2 * math.exp(-rev * 8) if done else pop)); low = y0 + im.height / 2 + 75
    note = q.get("note") if done else None
    if note: out.append(A.Sprite(txt(note.upper(), 72), CX, 1200, 1 + 0.2 * math.exp(-rev * 8)))  # what was wrong with the fake
    if lv == 0 and not note: out.append(A.Sprite(txt(HOOK, 84, YEL, lines=2), CX, 1290, pop * (1 + 0.03 * math.sin(math.pi * lt / BEAT) ** 2)))
    elif lv == N - 1 and done: out.append(A.Sprite(txt("WHAT LEVEL DID YOU REACH?", 76, YEL, lines=2 if low < 1250 and not note else 1), CX, 1330 if note else max(low + 40, 1290), A.lerp(0.6, 1, A.ease_out_back(A.prog(rev, 0.1, 0.2), 2))))
    elif not note: out.append(A.Sprite(txt(f"LEVEL {lv + 1}: {LEVELS[lv]}", 64), CX, max(low + 10, 1240), pop))
    if done:
        k = 9 * math.exp(-rev * 12); out = [s.moved(k * math.sin(rev * 90), k * math.cos(rev * 70)) for s in out]
    return out


@functools.lru_cache(maxsize=None)
def _iris(k):
    r = int(k * math.hypot(W, H) / 4 * 1.05); m = Image.new("L", (W // 2, H // 2), 0)
    ImageDraw.Draw(m).ellipse((W / 4 - r, H / 4 - r, W / 4 + r, H / 4 + r), fill=255); return m.resize((W, H), Image.BILINEAR)


IRIS = 5  # frames


def frame(rounds, Ls, fi):
    T = fi / FPS; per = round(ROUND * FPS); lv = min(N - 1, fi // per); f = fi - lv * per; lt = f / FPS
    img = A.compose(background(lv, T), sprites(rounds[lv], Ls[lv], lv, lt, THINK[lv]))
    rev = lt - THINK[lv]
    if 0 <= rev < 0.1: img = A.flash(img, 0.35 * (1 - rev / 0.1))
    if per - f <= IRIS: nx = (lv + 1) % N; img.paste(A.compose(background(nx, T), sprites(rounds[nx], Ls[nx], nx, 0, THINK[nx])), (0, 0), _iris(1 - (per - f) / (IRIS + 1)))
    return img


# ---------------- sound ----------------
def beat_track(total=TOTAL):
    """150 bpm loop that climbs: a semitone and one more layer per level, a stop right before every answer."""
    sr = SFX.SR; x = np.zeros(int(sr * total), np.float32); t = np.arange(int(sr * 0.3)) / sr
    kick = np.sin(2 * math.pi * (48 * t + 110 / 28 * (1 - np.exp(-28 * t)))) * np.exp(-t * 13)
    hat = SFX.band(SFX.noise(0.3, 3), 7000, 15000) * np.exp(-t * 70); hat /= np.abs(hat).max()
    clap = SFX.band(SFX.noise(0.3, 5), 1100, 6000) * np.exp(-t * 26); clap /= np.abs(clap).max()
    def add(at, a, g):
        s = int(at * sr); e = min(len(x), s + len(a))
        if s < len(x): x[s:e] += a[: e - s].astype(np.float32) * g
    def note(f, d, sq): u = np.arange(int(sr * d)) / sr; return sum(np.sin(2 * math.pi * f * h * u) / h for h in (1, 3, 5)[:sq]) * np.minimum(1, u / 0.004) * np.exp(-u * 9)
    for lv in range(N):
        root = 55 * 2 ** (lv / 12)
        for b in range(BEATS):
            at = (lv * BEATS + b) * BEAT; think = b * BEAT < THINK[lv] - 1e-6
            add(at, kick, 0.9)
            for h, deg in enumerate((0, 0) if b % 2 == 0 else (7, 10)): add(at + h * BEAT / 2, note(root * 2 ** (deg / 12), 0.19, 3), 0.42)
            add(at + BEAT / 2, hat, 0.22)
            if b % 2: add(at, clap, 0.4)
            if lv >= 2: add(at + BEAT / 4, hat, 0.12); add(at + 3 * BEAT / 4, hat, 0.12)
            if think:  # climbing plucks: higher with every beat of thinking and every level
                for h in range(2 if lv >= 1 else 1): add(at + h * BEAT / 2, note(root * 4 * 2 ** ([0, 3, 5, 7, 10, 12][b] / 12) * (1 + h), 0.16, 2), 0.16 + 0.015 * lv)
    return x


def hits(rounds):
    """(time, sound, gain dB, semitones)"""
    out = [(0.0, "impact", -9, 0)]
    for lv in range(N):
        t0 = lv * ROUND; rv = t0 + THINK[lv]
        if lv: out.append((t0, "whoosh", -13, 0))
        for k in (3, 2, 1): out.append((rv - k * BEAT, "tick_hi" if k == 1 else "tick", -13, lv))
        out += [(rv - BEAT / 2, "tick_hi", -13, lv + 2), (rv - 0.55, "riser", -15, 0), (rv, "correct", -8, lv), (rv, "impact", -9, 0), (rv + 0.02, "stamp", -9, 0)]
        for at, k in rounds[lv].get("hints", []):
            if at: out.append((t0 + at * BEAT, "pop2", -13, lv))
    return out


def _pitched(a, semi):
    n = len(a); return a if not semi else np.interp(np.arange(0, n, 2 ** (semi / 12)), np.arange(n), a).astype(np.float32)


def speech(rounds, voice, tts):
    """[(time, samples, text)]: the prompt at the start of a round, the answer on its beat. A line that would run into the next one is spoken
    faster (up to 1.6) and a prompt that still does not fit is left out; an answer always comes."""
    sr = R.SR; out, free = [], -0.04  # the first word starts with the first frame
    def fit(text, room):
        for sp in (SPEED, 1.45, 1.6):
            a = tts(text, voice, speed=sp); a = a * 10 ** ((-16 - R._rms_db(a)) / 20); loud = np.flatnonzero(np.abs(a) > 0.02); a = a[max(0, loud[0] - int(0.01 * sr)):] if loud.size else a  # no lead-in: the voice is on the beat
            if len(a) / sr <= room: return a, True
        return a, False
    for lv, q in enumerate(rounds):
        t0 = lv * ROUND; rv = t0 + THINK[lv]; at = max(t0, free + 0.04)
        a, ok = fit(q["say"], rv - at - 0.03)
        if ok: out.append((at, a, q["say"]))
        else: print(f"level {lv + 1}: no room for '{q['say']}'")
        room = TOTAL - rv if lv == N - 1 else ROUND - THINK[lv] + 0.35  # may run a little into the next round, never past the end
        a, ok = fit(q["say_answer"], room)
        if not ok and lv == N - 1: raise RuntimeError(f"the last answer is too long to say: {q['say_answer']}")
        out.append((rv, a, q["say_answer"])); free = rv + len(a) / sr
    return out


def build(fmt, voice, out_path, tts, seed):
    """Returns (seconds, rounds)."""
    t_start = time.time(); rng = random.Random(seed); keep = HIST.read_text() if HIST.exists() else None
    for attempt in range(4):
        rounds = ROUNDS[fmt](rng)
        try: lines = speech(rounds, voice, tts); break
        except RuntimeError as e:  # another draw instead of a cut-off word
            print(e); HIST.write_text(keep) if keep else HIST.unlink(missing_ok=True)
            if attempt == 3: raise
    tmp = Path(tempfile.mkdtemp(prefix="ttquiz")); n = round(TOTAL * FPS)
    vt = np.zeros(int(R.SR * TOTAL), np.float32)
    for at, a, _ in lines: s = int(at * R.SR); e = min(len(vt), s + len(a)); vt[s:e] += a[: e - s]
    st = np.zeros(int(R.SR_MIX * TOTAL), np.float32)
    for at, name, db, semi in hits(rounds):
        a = _pitched(SFX.load(name), semi) * 10 ** (db / 20); s = int(at * R.SR_MIX); e = min(len(st), s + len(a)); st[s:e] += a[: e - s]
    mus = beat_track(); mus = mus * 10 ** ((-20.5 - R._rms_db(mus)) / 20)
    R.master_audio(vt, st, mus, tmp / "final.wav", tmp)
    Ls = [layers(q) for q in rounds]
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", str(tmp / "final.wav"), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac",
                          "-b:a", "192k", "-t", f"{TOTAL:.3f}", "-movflags", "+faststart", str(out_path)], stdin=subprocess.PIPE)
    try:
        for fi in range(n): p.stdin.write(frame(rounds, Ls, fi).tobytes())
        p.stdin.close(); p.wait()
    finally:
        for f in tmp.glob("*"): f.unlink()
        tmp.rmdir()
    if p.returncode: raise RuntimeError("ffmpeg failed")
    build.last_render_s = round(time.time() - t_start, 1)
    print("said: " + " | ".join(f"{at:.1f}-{at + len(a) / R.SR:.1f} {s}" for at, a, s in lines)); print(f"render: {TOTAL:.1f} s video in {build.last_render_s} s")
    return TOTAL, rounds


build.last_render_s = None


def meta(fmt):
    """title, description, TikTok caption, tags"""
    if fmt == "emoji":
        return ("Emoji Quiz: can you reach level 7?", f"Guess it from the emojis, seven levels from easy to very hard. {ASK}\n\n#emojiquiz #quiz #shorts",
                f"Seven levels, the last one is the hardest. {ASK} 👇 #emojiquiz #quiz #fyp", ["emoji quiz", "emoji challenge", "quiz", "brain teaser"])
    what = "One flag is fake in every level" if fmt == "fakeflag" else "One flag is wrong in every level"
    return (f"{'Fake' if fmt == 'fakeflag' else 'Wrong'} Flag Quiz: can you reach level 7?", f"{what}, seven levels. {ASK}\n\n#flags #geography #quiz #shorts",
            f"{what}. {ASK} 👇 #flags #geography #fyp", ["flags", "flag quiz", "geography", "spot the difference", "brain teaser"])


def make(a, seed, rng):
    """make_video.py --pace tiktok: out/quiz-<time>.mp4 and .json. For posting by hand, so nothing goes into state/made.json (A/B tests)."""
    import make_video as M
    if a.channel != "quiz" or a.format not in FORMATS: raise SystemExit(f"--pace tiktok needs --channel quiz and --format {' | '.join(FORMATS)}")
    forced = dict(x.split("=", 1) for x in a.arm); voice = forced.get("voice") or rng.choice(M.VOICES)
    out = ROOT / a.out; out.mkdir(exist_ok=True); mp4 = out / f"quiz-{dt.datetime.now(dt.timezone.utc):%Y%m%d-%H%M}.mp4"
    dur, rounds = build(a.format, voice, mp4, M.tts_factory(), seed)
    title, desc, cap, tags = meta(a.format)
    mp4.with_suffix(".json").write_text(json.dumps({
        "file": mp4.name, "title": title, "description": desc, "tiktok_caption": cap, "tags": tags, "seed": seed, "duration": round(dur, 1),
        "arms": {"format": a.format, "pace": "tiktok", "voice": voice}, "render_s": build.last_render_s,
        "questions": [q["q"] for q in rounds], "answers": [q["answer"] for q in rounds]}, indent=2))
    print(json.dumps({"video": str(mp4), "duration": round(dur, 1), "title": title}))
