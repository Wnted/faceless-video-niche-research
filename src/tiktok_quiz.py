"""The fast TikTok cut of the emoji and flag quizzes: python src/make_video.py --format emoji|flags|fakeflag --pace tiktok

Why: the first quiz posted on TikTok kept people for 3.8 of 22.9 s, they left before the first answer (24 Dec 2026, one post, 60 views).
Here the first answer comes at 2.0 s, seven levels run on one 150 bpm beat (14 bars, 22.4 s) and the last answer falls in the final second.
Every round is 8 beats: think, then the answer. A round ends in a circle that opens on the next one; the last circle opens on level 1, so the
loop has no seam. Everything stands on the middle of the phone and in the part TikTok leaves free (phone_zones.py): the pictures fill the wide part
above the icon column, the words, the clock and the level row stand under them. phone_check.py refuses a video that breaks this.
YouTube Shorts do not use this file; state/ of the A/B tests is not touched (only state/recent_tiktok_quiz.json, the rounds shown lately).
"""
import datetime as dt, functools, json, math, random, subprocess, tempfile, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import anim as A
import flags as F
import phone_zones as Z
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
CX = Z.CX
PIC = (Z.Y0 + 6, Z.WIDE[3] - 10)           # the pictures fill the part above the icons; room for the beat (they grow a little) and the shadow
COL_W = 684                                # words, clock and level row: the widest that stands on the middle beside the icon column
BAR_Y = 1476                               # middle of the level row, just above the name and the caption
SAFE = dict(right=930, right_from=880, bottom=1440)  # an older guess, only for the captions of absurd_beat.py; measured on a phone: phone_zones.py
WORDS_Y1 = 1384                            # the words end here, the level row starts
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


def _remember(fmt, keys, keep=2000):  # years: a puzzle that drops out of the list counts as never shown and comes back too early (it was 90, 13 videos)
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
       "The Book Thief", "The Kite Runner", "Inside Out", "Forrest Gump",
       "The Martian", "Groundhog Day", "Inception", "Whiplash", "The Truman Show", "La La Land", "Checkmate", "Bulldozer", "Nightmare",
       "Sandwich", "Hedgehog", "Toadstool", "Password", "Landlord", "Haywire", "Blockbuster", "Jump the gun", "Sink or swim", "Fight or flight",
       "Read the room", "Safe and sound", "Icarus", "Achilles", "Hannibal Lecter", "Quasimodo", "Edward Cullen", "Pisa", "Table Mountain",
       "Cape Town", "Alcatraz"}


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
        if lv == 0: ok = [x for x in ok if x[0] in ("movie", "country", "word", "character", "place") and len(x[2]) <= 9]  # the quick win: everybody knows it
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


SHORT = {"mirror": "Mirrored!", "vflip": "Upside down!", "turn": "Turned around!", "swap": "Colors swapped!", "shade": "Wrong shade!", "missing": "Detail missing!", "wide": "Wrong shape!"}
GRIDS = [2, 3, 3, 4, 4, 5, 5]  # tiles per side
# upside down the US flag is a distress or protest sign (odd_flags.py leaves it out turned around for the same reason)
# Lebanon without its tree reads as Austria, Ethiopia without its emblem is an old civil flag.
# Austria with its colours swapped is white, red, white: the old flag of Belarus, still flown by the opposition there
NOT_ME = {("us", "vflip"), ("us", "turn"), ("at", "swap"), ("lb", "missing"), ("et", "missing")}


# Levels 1 and 2: well-known flags with a change that jumps out (odd_flags.py leaves these out as too easy). Picked by eye from all 130, 24 and 26 Dec 2026.
# Left out: Turkey swapped (the Red Crescent), Croatia swapped (Serbia's colours), India upside down (an insult there), Ukraine, Israel and Vietnam changed (read as a statement), pairs whose two tricks give the same picture.
EASY = [[("ca", "swap"), ("de", "vflip"), ("fr", "mirror"), ("it", "mirror"), ("br", "swap"), ("jp", "swap"), ("es", "swap"), ("mx", "mirror"), ("nl", "vflip"),
         ("pt", "mirror"), ("ar", "swap"), ("za", "mirror"), ("co", "vflip"), ("ro", "mirror"), ("be", "mirror"),
         ("cn", "swap"), ("dk", "swap"), ("gr", "swap"), ("de", "swap"), ("it", "swap"), ("fr", "swap"), ("gb", "swap"), ("pe", "swap"), ("us", "swap"),
         ("se", "swap"), ("mx", "swap"), ("in", "swap"), ("be", "swap"), ("nl", "swap"), ("za", "swap")],
        [("us", "mirror"), ("au", "mirror"), ("se", "mirror"), ("cl", "mirror"), ("pk", "mirror"), ("cu", "mirror"), ("my", "mirror"), ("fi", "mirror"),
         ("gr", "mirror"), ("nz", "mirror"), ("dk", "mirror"), ("cz", "mirror"), ("sk", "mirror"), ("no", "mirror"),
         ("cl", "swap"), ("fi", "swap"), ("pk", "swap"), ("my", "swap"), ("cu", "swap"), ("ve", "swap"), ("cz", "vflip"), ("ma", "swap"),
         ("bd", "swap"), ("ie", "swap"), ("pt", "swap"), ("ph", "mirror"), ("sn", "mirror"), ("ke", "swap"), ("qa", "swap"), ("eg", "vflip")]]


def easy_flag(code, kind):
    odd, _ = F.alter(code, kind, random.Random(0))
    return {"code": code, "name": F.NAMES[code], "kind": kind, "odd": odd, "other": None, "vis": round(F._vis(code, kind, 0), 1), "key": f"{code}:{kind}"}


def stretched(img, axis, d):
    """The flag with its first third (left for "x", top for "y") or its last third (right for "x2", bottom for "y2") made wider by the share d and the
    rest squeezed: a stripe is too wide, a cross or an emblem stands off its place."""
    if axis[1:]:
        turn = Image.FLIP_LEFT_RIGHT if axis[0] == "x" else Image.FLIP_TOP_BOTTOM
        return stretched(img.transpose(turn), axis[0], d).transpose(turn)
    n = img.width if axis == "x" else img.height; a, b = round(n / 3), round(n * (1 / 3 + d)); o = Image.new("RGB", img.size)
    box = (lambda s, e: (s, 0, e, img.height)) if axis == "x" else (lambda s, e: (0, s, img.width, e))
    size = (lambda k: (k, img.height)) if axis == "x" else (lambda k: (img.width, k))
    o.paste(img.crop(box(0, a)).resize(size(b), Image.LANCZOS), (0, 0))
    o.paste(img.crop(box(a, n)).resize(size(n - b), Image.LANCZOS), (b, 0) if axis == "x" else (0, b)); return o


WIDE = [i / 100 for i in range(8, 21)]  # under 8% of the flag the shift is a few pixels on the 5 x 5 grid: nobody finds that on a phone
SIDE = 0.15


def changed(a, b, edge=False):
    """Share of the flag (or only of its edge) whose colour is clearly another in b."""
    d = np.linalg.norm(F._lab(a) - F._lab(b), axis=-1)
    if edge: d = np.concatenate([d[4], d[-5], d[:, 4], d[:, -5]])
    return float((d > 5).mean())


def wide_pool():
    """Stretched flags, one for each direction a flag allows, spread over the four hard levels. The flags with sacred text stay as they are."""
    out = []; full = [0, 0, 0, 0]; bands = [(27, 32), (22, 27), (18, 22), (14, 18)]
    for axes in (("x", "y"), ("x2", "y2")):
      for c in F.NAMES:
        if c in F.SACRED: continue
        img = F.load(c, (F.TW * 2, F.TH * 2)).convert("RGB")
        for ax in axes:
            # no stripe or cross moves, only the emblem slides up or down by a few pixels: Vietnam scored 25.8 on 2 Jan 2027 and nobody could find it
            if ax[0] == "y" and changed(img, stretched(img, ax, WIDE[-1]), edge=True) < 0.01: continue
            if (c, ax) in {("us", "y2"), ("gr", "x"), ("gr", "x2"), ("si", "x2"), ("ae", "x2")}: continue  # a second viewer did not see these in time
            fit = {}
            for d in WIDE:
                v = F.visibility(img, stretched(img, ax, d))
                if ax[0] == "x":  # the score counts pixels, the eye hardly sees an emblem that slid sideways (a second viewer, 27 Dec): far more stretch, and it counts as harder
                    if d < SIDE: continue
                    v *= 0.6
                for k, (lo, hi) in enumerate(bands):
                    if lo <= v < hi: fit[k] = (d, v)  # the widest stretch of the band: the clearest to the eye
            if not fit: continue
            k = min(fit, key=lambda k: full[k]); d, v = fit[k]; odd = stretched(img, ax, d)
            if F.real_match(odd, c) not in (None, c): continue
            full[k] += 1
            out.append({"code": c, "name": F.NAMES[c], "kind": "wide", "odd": odd, "other": None, "vis": round(v, 1), "key": f"{c}:wide-{ax}"})
    return out


def shade_pool():
    """A second wrong shade for flags where another colour can be wrong too (odd_flags.py takes one per flag)."""
    out = []
    for c in F.NAMES:
        seen = {}
        for pick in range(6):
            v = F._vis(c, "shade", pick)
            if v is None or not F.MIN_VIS <= v <= F.MAX_VIS: continue
            odd, why = F.alter(c, "shade", random.Random(pick))
            if changed(F.load(c, odd.size), odd) < 0.05: continue  # only the thin star of Morocco or the small ones of China: not to be seen on a phone
            seen.setdefault(why, (pick, odd, v))
        for why, (pick, odd, v) in seen.items():
            out.append({"code": c, "name": F.NAMES[c], "kind": "shade", "odd": odd, "other": why, "vis": round(v, 1), "key": f"{c}:shade:{why.split()[1]}"})
    return out


@functools.lru_cache(maxsize=1)
def flag_pool():
    """Every fair odd-flag round once, clearest first: {code, kind, odd, vis, key ...}."""
    import odd_flags as O
    rng = random.Random(7); out = []
    for kind in ("mirror", "vflip", "swap", "lookalike", "turn"):
        for c in F.NAMES:
            r = None if (c, kind) in NOT_ME else O.find(kind, [c], set(), rng)
            if r: out.append({**r, "vis": 18.0} if c == "kr" and kind in ("vflip", "turn") else r)  # scores 40 to 42, but the eye needs long to see it
    return sorted(out + wide_pool() + shade_pool(), key=lambda r: -r["vis"])


def flag_rounds(rng):
    pool = flag_pool(); h = _history("flags"); out = []
    for lv in (0, 1):
        ok = [x for x in EASY[lv] if x[0] not in {r["code"] for r in out}]; rng.shuffle(ok)
        out.append(easy_flag(*min(ok, key=lambda x: h.index(":".join(x)) + 1 if ":".join(x) in h else 0)))  # never shown first, then the oldest
    bands = [(26, 45), (23, 32), (20, 28), (17, 24), (14, 20)]  # visibility: easy to see -> barely
    for b, (lo, hi) in enumerate(bands):
        used, kinds = {x["code"] for x in out}, [x["kind"] for x in out]
        ok = [r for r in pool if r["code"] not in used]
        hi = min(hi, out[-1]["vis"] - 0.5)  # never easier to see than the level before
        ok = [r for r in ok if lo <= r["vis"] <= hi] or [min(ok, key=lambda r: abs(r["vis"] - (lo + hi) / 2))]
        rng.shuffle(ok)
        out.append(min(ok, key=lambda r: (r["kind"] == "shade" and kinds.count("shade") > 1, h.index(r["key"]) + 1 if r["key"] in h else 0,
                                          (r["kind"] == "shade") != (len(out) > 4),
                                          sum(x <= r["vis"] <= y for x, y in bands[b + 1:]),  # what a harder level needs too is saved for it
                                          kinds.count(r["kind"]))))  # shades on the last two levels: the other tricks are scarce there
    _remember("flags", [r["key"] for r in out])
    rounds, last = [], None
    for lv, r in enumerate(out):
        g = GRIDS[lv]; pos = rng.choice([k for k in range(g * g) if last is None or (k % g, k // g) != last]); last = (pos % g, pos // g)
        why = f"That's {r['other']}!" if r["kind"] == "lookalike" else SHORT[r["kind"]]
        say = [HOOK_SAY, "Find the wrong one!", f"Now {r['name']}!", "Getting harder!", f"Quick! {r['name']}!", "Look closely!", "Level seven! Go!"][lv]
        rounds.append(dict(kind="flags", tiles=[r["code"]] * (g * g), pos=pos, img=r["odd"], grid=g, answer=why, why=why, say=say, say_answer=why,
                           head="FIND THE ODD ONE" if lv == 0 else r["name"], q=f"Find the odd {r['name']} flag ({r['kind']}, visibility {r['vis']})", vis=r["vis"]))
    return rounds


# One fake among four different flags: there is no right one next to it, so what counts is how well people know the flag and how big the change is,
# not how many pixels move. Picked by eye from all 160 fair fakes, 24 and 26 Dec 2026, 13 or more per level (90 days): famous and glaring -> a small emblem that stands on its head.
# Left out: fakes that read as another flag or sign (Switzerland swapped = Red Cross, Turkey swapped = Red Crescent, Denmark swapped = England, Finland swapped = Shetland, Netherlands upside down = Yugoslavia, Hungary upside down = Iran's
# colours, Colombia upside down = Armenia's order), Canada upside down (a protest sign), and parts that vanish, except the blank US corner on level 1.
_pairs = lambda s: [tuple(x.split(":")) for x in s.split()]
FAKES = [_pairs(x) for x in (
    "ca:swap br:swap jp:swap se:swap us:swap us:missing cn:swap gb:swap mx:swap pt:swap in:swap ie:swap de:swap",
    "us:mirror au:mirror nz:mirror de:vflip fr:swap it:swap es:swap au:vflip nz:vflip pk:swap cu:swap pe:swap",
    "fr:mirror it:mirror ar:swap se:mirror gr:mirror cl:mirror za:mirror mx:mirror pt:mirror no:mirror fi:mirror cl:swap ma:swap",
    "be:mirror be:swap co:swap pk:mirror cz:mirror cz:vflip dk:mirror my:mirror cl:vflip jm:swap cu:mirror ph:mirror ve:swap",
    "ro:mirror ro:swap rs:vflip si:vflip bg:vflip hu:swap sk:mirror gh:swap ec:vflip qa:mirror is:mirror sn:mirror eg:vflip hr:vflip",
    "si:mirror es:mirror rs:mirror sg:mirror cn:mirror cn:vflip bd:mirror au:swap tr:mirror pk:vflip gr:vflip kr:swap",
    "vn:vflip ma:vflip br:vflip pe:vflip pt:vflip md:vflip kr:mirror kr:vflip mx:vflip es:vflip lb:vflip sn:vflip")]
FAMOUS = "us gb ca au fr de it es br jp cn in mx ch se tr gr ar kr ie za".split()  # the three real flags of levels 1 and 2


def fake_rounds(rng):
    """Four different flags, one is altered (FAKES, a list per level). The three others never look like it or like each other."""
    h = _history("fakeflag"); alike = {frozenset(p) for p in F.LOOKALIKE}; out = []; seen = set()
    for lv in range(N):
        kinds = [k for _, k in out]; ok = [x for x in FAKES[lv] if x[0] not in {c for c, _ in out}]; rng.shuffle(ok)
        out.append(min(ok, key=lambda x: (h.index(":".join(x)) + 1 if ":".join(x) in h else 0, kinds.count(x[1]))))
    _remember("fakeflag", [":".join(x) for x in out])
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
        ls = lines_of(ans); ws = ans.upper().split()
        if len(ls) == 1 and len(ans) > 9 and len(ws) > 1: ls = min(([" ".join(ws[:k]), " ".join(ws[k:])] for k in range(1, len(ws))), key=lambda o: max(map(len, o)))  # bigger letters
        n = max(map(len, ls)); tw = min(118 if len(ls) == 1 else 92, COL_W // n); th = min(int(tw * 1.5), 128 if len(ls) == 1 else 100); gap = 8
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


def txt(s, size, fill=(255, 255, 255), lines=1):
    """Outlined text on one line, or broken into two where that makes it bigger; never wider than COL_W, never a word cut in two."""
    def make():
        ws = s.split(); d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        def fits(ls): return max([z for z in range(40, size + 1, 2) if max(d.textlength(l, font=R.font("Black", z)) for l in ls) <= COL_W - 20] or [36])
        z, ls = max(((fits(o), o) for o in [[s]] + ([[" ".join(ws[:k]), " ".join(ws[k:])] for k in range(1, len(ws))] if lines > 1 else [])), key=lambda x: (x[0], -max(map(len, x[1]))))
        f = R.font("Black", z); lh = int(z * 1.04); im = Image.new("RGBA", (COL_W + 40, lh * len(ls) + z), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for k, l in enumerate(ls): d.text((im.width / 2, 12 + k * lh), l, font=f, fill=fill, anchor="ma", stroke_width=8, stroke_fill=(10, 8, 24))
        im = im.crop(im.getbbox()); im.info["lines"] = len(ls); return im
    return R.cached(("tttxt", s, size, fill, lines), make)


def level_bar(lv, done):
    """EASY ... IMPOSSIBLE: seven steps, the open ones coloured, the current one white until it is answered."""
    def make():
        im = Image.new("RGBA", (COL_W, 156), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = COL_W / N
        d.rounded_rectangle((0, 62, COL_W - 1, 155), 46, fill=(0, 0, 0, 150))
        for k in range(N):
            fill = R.lighten(COLS[k], 0.25) if k < lv or (k == lv and done) else (255, 255, 255) if k == lv else (255, 255, 255, 45)
            d.rounded_rectangle((k * w + 7, 69, (k + 1) * w - 7, 148), 32, fill=fill)
            d.text((k * w + w / 2, 109), str(k + 1), font=R.font("Black", 52), fill=R.INK if k == lv and not done else (255, 255, 255), anchor="mm")
        f = R.font("Black", 44); kw = dict(font=f, stroke_width=5, stroke_fill=(10, 8, 24))
        d.text((8, 28), "EASY", fill=(190, 255, 200), anchor="lm", **kw)
        d.text((COL_W - 8, 28), "IMPOSSIBLE", fill=(255, 150, 160), anchor="rm", **kw)
        return im
    return R.cached(("ttbar", lv, done), make)


def clock(w, col):
    def make():
        im = Image.new("RGBA", (COL_W, 38), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, COL_W - 1, 37), 19, fill=(0, 0, 0, 140)); d.rounded_rectangle((5, 5, max(33, w - 6), 32), 14, fill=col); return im
    return R.cached(("ttclock", w, col), make)


def stack(make, y0, y1, gap=18):
    """Things under each other from y0 to y1, on the middle: [(image, y)]. make(k) gives [(image, how high it looks)] with the text at k times its full
    size; the largest k that fits is taken (0 = only what has to be there) and what is left over goes evenly between the things."""
    for k in (1, 0.94, 0.88, 0.82, 0.76, 0.7, 0.64, 0.58, 0.52, 0):
        its = make(k); free = y1 - y0 - sum(h for _, h in its)
        if free >= gap * len(its): break
    g = max(0, free) / len(its); y = y0 + g / 2; out = []
    for im, h in its: out.append((im, y + h / 2)); y += h + g
    return out


def tile(img, w, h, border=6):
    im = Image.new("RGBA", (w + 2 * border, h + 2 * border + 8), (0, 0, 0, 0)); r = max(8, w // 28)
    im.paste((0, 0, 0, 150), (0, 8), R.rr_mask(w + 2 * border, h + 2 * border, r + border))
    im.paste(Image.new("RGB", (w + 2 * border, h + 2 * border), (255, 255, 255)), (0, 0), R.rr_mask(w + 2 * border, h + 2 * border, r + border))
    im.paste(img.convert("RGB").resize((w, h), Image.LANCZOS), (border, border), R.rr_mask(w, h, r)); return im


def big_emoji(ch, size):
    """One emoji enlarged with clean edges. Pillow draws the glyph onto see-through black, so its soft pixels come out dark: that is the same as colours
    already multiplied by their alpha ("RGBa"), and read like that they enlarge without a dark rim."""
    c = Image.new("RGBA", (220, 220), (0, 0, 0, 0)); ImageDraw.Draw(c).text((20, 20), ch, font=QF.emoji_font(), embedded_color=True)
    e = c.crop(c.getchannel("A").point(lambda v: 255 * (v > 60)).getbbox()); s = size / max(e.size)
    return Image.frombytes("RGBa", e.size, e.tobytes()).resize((max(1, round(e.width * s)), max(1, round(e.height * s))), Image.BICUBIC).convert("RGBA")


def sticker(e, b=8):
    """An emoji with a white edge like the flags have: a pale one (steam, ice, a ghost) stands out from the light rays as well."""
    m = Image.new("L", (e.width + 4 * b, e.height + 4 * b + 12), 0); m.paste(e.getchannel("A").point(lambda v: 255 * (v > 60)), (2 * b, 2 * b))
    m = m.filter(ImageFilter.MaxFilter(2 * b + 1)).filter(ImageFilter.GaussianBlur(1.2)); o = Image.new("RGBA", m.size, (0, 0, 0, 0))
    sh = Image.new("L", m.size, 0); sh.paste(m, (0, 12)); o.paste((0, 0, 0, 120), (0, 0), sh); o.paste((255, 255, 255, 255), (0, 0), m)
    o.alpha_composite(e, (2 * b, 2 * b)); return o


def layers(q):
    """The pictures of one round: [(image, x, y)] and, for flags, the zoomed answer."""
    mid = (PIC[0] + PIC[1]) / 2
    if q["kind"] == "emoji":
        n = len(q["emoji"]); size = {2: 456, 3: 350, 4: 318}[n]; gap = 26
        ims = [big_emoji(c, size) for c in q["emoji"]]; pics = []; y = mid if n == 2 else PIC[0] + size / 2 + 12
        for r in (ims[:2], ims[2:]):  # two in a row, each row on the middle; the third one or the second pair stands lower
            x = CX - (sum(i.width for i in r) + gap * (len(r) - 1)) / 2
            for k, e in enumerate(r):
                pics.append((sticker(e), x + e.width / 2, y + ((-26, 26)[k] if n == 2 else 0))); x += e.width + gap
            y += size + 26
        return {"pics": pics, "low": {2: PIC[1], 3: PIC[0] + 2 * size + 46, 4: PIC[0] + 2 * size + 46}[n]}
    g = q["grid"]; gap = 12; b = 5 if g < 4 else 3
    th = min((PIC[1] - PIC[0] - gap * (g - 1)) // g - 2 * b, int(((Z.WIDE[2] - Z.WIDE[0] - gap * (g - 1)) / g - 2 * b) / 1.5)); tw = int(th * 1.5)
    px, py = tw + 2 * b + gap, th + 2 * b + gap; pics = []; made = {}
    for k, c in enumerate(q["tiles"]):
        key = "odd" if k == q["pos"] else c
        if key not in made: made[key] = tile(q["img"] if key == "odd" else F.load(c, (tw, th)), tw, th, b)
        pics.append((made[key], W / 2 + (k % g - (g - 1) / 2) * px, mid + (k // g - (g - 1) / 2) * py))
    real = F.load(q["tiles"][q["pos"]] if q["kind"] == "fakeflag" else q["tiles"][0 if q["pos"] else 1], (450, 300))
    pair = Image.new("RGBA", (926, 440), (0, 0, 0, 0))
    for x, im, name, col in ((0, q["img"], "FAKE" if q["kind"] == "fakeflag" else "ODD", RED), (472, real, "REAL" if q["kind"] == "fakeflag" else "THE REST", GREEN)):
        pair.alpha_composite(tile(im, 430, 287, 12), (x, 60)); p = R.pill(name, 50, col, (255, 255, 255)); pair.alpha_composite(p, (int(x + 227 - p.width / 2), 5))
    return {"pics": pics, "pair": pair, "low": PIC[1]}


def sprites(q, L, lv, lt, think):
    """Everything on top of the background at `lt` seconds into round `lv`."""
    rev = lt - think; done = rev >= 0; beat = lt / BEAT % 1; pulse = 1 + 0.035 * math.exp(-beat * 5); out = []
    for k, (im, x, y) in enumerate(L["pics"]):
        s = A.lerp(0.8, 1, A.ease_out_back(A.prog(lt, 0.02 * (k % 7) if lv else 0, 0.22), 2.2))
        amp = 9 if q["kind"] == "emoji" else 5
        dy = amp * math.sin(2 * math.pi * lt / (2 * BEAT) + k * 1.7); hit = 1 + 0.05 * math.exp(-rev * 7) if done and q["kind"] == "emoji" else 1
        if done and "pair" in L:  # the whole grid goes, also the place of the odd one: a hole there pulled the picture to one side, pale leftovers looked like dirt
            if rev <= 0.08: out.append(A.Sprite(im, x, y, 1.0, 0.5))
            continue
        s *= (pulse if len(L["pics"]) < 17 else 1) * hit; y += dy
        if q["kind"] == "emoji": y = max(y, Z.Y0 - 12 + im.height * s / 2)  # a tall one never jumps under the search field
        out.append(A.Sprite(im, x, y, s))
    if done and "pair" in L:  # the odd tile jumps out of the grid, next to the right flag
        im, x, y = L["pics"][q["pos"]]; k = A.prog(rev, 0, 0.12); mid = (PIC[0] + PIC[1]) / 2 + 45  # lower than the grid: no hole above the words
        if k < 1: out.append(A.Sprite(im, A.lerp(x, 304, k), A.lerp(y, mid, k), 1 + k * max(0, 440 / im.width - 1)))
        else: out.append(A.Sprite(L["pair"], W / 2, mid, A.lerp(1.04, 1, A.ease_out_cubic(A.prog(rev, 0.12, 0.15))) * pulse))
    out.append(A.Sprite(level_bar(lv, done), CX, BAR_Y, 1 + (0.015 * math.exp(-rev * 6) if done else 0)))
    if done: out += R.confetti(rev, CX, 1000, seed=lv * 13, n=26 if lv < N - 1 else 60)  # behind the words
    if not done:
        w = int(COL_W * (1 - lt / think) / 6) * 6
        if w > 28: out.append(A.Sprite(clock(w, YEL if lt < think - 2 * BEAT else RED), CX, L["low"] + 38))
    pop = A.lerp(0.75, 1, A.ease_out_back(A.prog(lt, 0, 0.2), 2)); punch = 1 + 0.2 * math.exp(-rev * 8) if done else pop
    fit = lambda im, k: A.Sprite(im, 0, 0, min(k, max(1.0, (COL_W + 12) / im.width)))  # never into the icon column, not even for one beat
    end = lv == N - 1 and done
    def under(k):  # what stands below the word or the question
        if lv == 0 or end: return [txt(HOOK if lv == 0 else ASK.upper(), max(48, int(100 * k)), YEL, lines=2 if k > 0.75 else 1)]
        if not k: return []  # the level row says it as well
        return [txt(f"LEVEL {lv + 1}: {LEVELS[lv]}", int(92 * k))]
    if q["kind"] == "emoji":
        b = lt / BEAT; shown = {k for at, k in q["hints"] if b >= at}; hot = {k for at, k in q["hints"] if at <= b < at + 0.8 and at}
        word = word_img(q["answer"], () if done else shown, done, () if done else hot); cat = R.pill(q["cat"].upper(), 60 if len(q["emoji"]) == 2 else 50, (255, 255, 255))
        make = lambda k: [(cat, cat.height - 40)] * (not end or len(q["emoji"]) == 2) + [(word, word.height)] + [(i, i.height) for i in under(k)]; grow = {id(word): punch}
    else:
        def make(k):
            if not done: ims = [txt(q["head"].upper(), int(190 * k), lines=2)]
            else:
                ims = [txt(q["why"].upper(), int(190 * k), YEL, lines=2)]  # a name on two lines leaves the note one
                if q.get("note"): ims.append(txt(q["note"].upper(), int(100 * k), lines=1 if end or ims[0].info["lines"] == 2 else 2))
            grow.clear(); grow.update({id(i): punch for i in ims}); return [(i, i.height) for i in ims + (under(k) if not (done and q.get("note")) or end else [])]
        grow = {}
    for im, y in stack(make, L["low"] + (-50 if done and "pair" in L else 62), WORDS_Y1):  # no clock over the answer
        sp = fit(im, grow.get(id(im), pop)); out.append(A.Sprite(im, CX, y, sp.scale))
    if done:
        k = 5 * math.exp(-rev * 12); out = [s.moved(k * math.sin(rev * 90), k * math.cos(rev * 70)) for s in out]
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
    """make_video.py --pace tiktok: out/quiz-<time>.mp4 and .json. For posting by hand, so nothing goes into state/made.json (A/B tests).
    The finished video is looked at (phone_check.py): one that puts something under TikTok's buttons is refused."""
    import make_video as M, phone_check, tiktok_scenes as TS
    if a.channel != "quiz" or a.format not in FORMATS + TS.FORMATS: raise SystemExit(f"--pace tiktok needs --channel quiz and --format {' | '.join(FORMATS + TS.FORMATS)}")
    forced = dict(x.split("=", 1) for x in a.arm); voice = forced.get("voice") or rng.choice(M.VOICES)
    out = ROOT / a.out; out.mkdir(exist_ok=True); mp4 = out / f"quiz-{dt.datetime.now(dt.timezone.utc):%Y%m%d-%H%M}.mp4"
    if a.format in FORMATS:
        dur, rounds = build(a.format, voice, mp4, M.tts_factory(), seed); title, desc, cap, tags = meta(a.format)
        questions, answers, arms, render_s = [q["q"] for q in rounds], [q["answer"] for q in rounds], {}, build.last_render_s
    else:
        dur, title, desc, cap, tags, questions, answers, arms = TS.build(a.format, a, voice, mp4, M.tts_factory(), seed, rng); render_s = R.build.last_render_s
    phone_check.refuse(mp4)
    mp4.with_suffix(".json").write_text(json.dumps({
        "file": mp4.name, "title": title, "description": desc, "tiktok_caption": cap, "tags": tags, "seed": seed, "duration": round(dur, 1),
        "arms": {**arms, "format": a.format, "pace": "tiktok", "voice": voice}, "render_s": render_s, "questions": questions, "answers": answers}, indent=2))
    print(json.dumps({"video": str(mp4), "duration": round(dur, 1), "title": title}))
