"""Which flags the odd-flag Shorts show: no (flag, trick) pair twice within 30 days. The puzzle itself is flags.py (find_round, build).

flags.make_rounds only rests flags, not pairs, and its rare tricks have few fair flags (mirrored 9, upside down 9, swapped 3, lookalike 4), so
the same pair came back after 4 videos (measured over 40 x 60 videos, 2026-12-23). Here every video has two rounds from the rare tricks and two
with a wrong shade (about 65 fair flags), plus two more sources: a flag turned by 180 degrees and Egypt / Iraq as lookalikes.
State: state/recent_odd_flags.json, strings "2026-12-23 us:mirror" (scripts/merge_state.py joins such lists).
"""
import datetime as dt, functools, json
from pathlib import Path
from PIL import Image
import flags as F

HIST = Path(__file__).resolve().parent.parent / "state" / "recent_odd_flags.json"
DAYS = 30
VERSION = "v5"  # arms["flags_version"]: v5 = flags.py v4 with rounds from here
LOOKALIKE = F.LOOKALIKE + [("eg", "iq")]  # visibility 26
TURN = ("gr", "es", "kr", "cn", "pe")  # turned by 180 degrees: 14 to 44 visible, and not the same picture as mirrored or upside down. Not the US
# flag: turned around it is a distress or protest sign, and leaving it out costs nothing (first repeat after 24 videos both ways)
TURN_SAY = "It's turned halfway around!"
RARE = ("mirror", "vflip", "swap", "lookalike", "turn")
SHADES = 2  # wrong-shade rounds per video while the rare tricks last


def history(today, days=DAYS):
    """Pairs shown in the last `days` days, each once, newest last."""
    try: rows = json.loads(HIST.read_text()) if HIST.exists() else []
    except ValueError as e: print("odd-flag history unreadable, starting fresh:", str(e)[:100]); rows = []
    since = (today - dt.timedelta(days=days)).isoformat()
    keys = [r.split(" ", 1)[1] for r in sorted(rows, key=lambda r: r[:10]) if r[:10] > since]
    return list(dict.fromkeys(reversed(keys)))[::-1]  # each pair once, at its latest showing


def key(code, kind, other=None):
    """A lookalike pair counts once, whichever of the two flags fills the grid."""
    return f"{'-'.join(sorted((code, other)))}:lookalike" if kind == "lookalike" else f"{code}:{kind}"


@functools.lru_cache(maxsize=None)
def _picture(code, kind, other=None):
    """A round with the flag of `other` (lookalike) or the flag itself turned by 180 degrees, or None if it is too easy or too hard to see."""
    size = (F.TW * 2, F.TH * 2); odd = F.load(other, size) if other else F.load(code, size).transpose(Image.Transpose.ROTATE_180)
    v = F.visibility(F.load(code, size), odd)
    if not F.MIN_VIS <= v <= F.MAX_VIS: return None
    return {"code": code, "name": F.NAMES[code], "kind": kind, "odd": odd, "other": F.NAMES[other] if other else TURN_SAY,
            "vis": round(v, 1), "key": key(code, kind, other)}


def find(kind, codes, seen, rng):
    """The first of `codes` with a fair round of this trick that is not in `seen`, or None."""
    for c in codes:
        if kind == "lookalike":
            for o in [b if a == c else a for a, b in LOOKALIKE if c in (a, b)]:
                r = key(c, kind, o) not in seen and _picture(c, kind, o)
                if r: return dict(r)
        elif key(c, kind) in seen: continue
        elif kind == "turn":
            r = c in TURN and _picture(c, kind)
            if r: return dict(r)
        else:
            r = F.find_round(kind, [c], rng)
            if r: return {**r, "key": key(c, kind)}
    return None


def make_rounds(rng, n=4, today=None):
    """n rounds with n different flags, longest rested first. Repeats the oldest pairs only when no fresh one is left."""
    today = today or dt.datetime.now(dt.timezone.utc).date(); hist = history(today)
    recent = json.loads(F.RECENT.read_text()) if F.RECENT.exists() else []
    codes = list(F.NAMES); rng.shuffle(codes); codes.sort(key=lambda c: F._rest(c, recent))
    rounds, seen = [], set(hist)
    def add(kinds):
        free = [c for c in codes if c not in {r["code"] for r in rounds}]
        have = [r for k in kinds if (r := find(k, free, seen | {r["key"] for r in rounds}, rng))]
        if have: rounds.append(min(have, key=lambda r: F._rest(r["code"], recent)))
        return bool(have)
    while len(rounds) < n:
        used = {r["kind"] for r in rounds}; rare = [k for k in RARE if k not in used]; rng.shuffle(rare)
        if len(rounds) < n - SHADES and add(rare): continue
        if add(["shade"]) or add(rare) or add(RARE): continue
        if not hist: raise RuntimeError("no fair odd-flag round left")
        seen.discard(hist.pop(0))  # everything was shown lately: free the oldest pair
    rounds.sort(key=lambda r: -r["vis"])  # as in flags.make_rounds: open on a medium one, then easy -> hard to see
    if len(rounds) > 2: rounds.insert(0, rounds.pop((n - 1) // 2))
    try: old = json.loads(HIST.read_text())
    except (OSError, ValueError): old = []
    HIST.parent.mkdir(exist_ok=True)
    HIST.write_text(json.dumps((old + [f"{today.isoformat()} {r['key']}" for r in rounds])[-400:], indent=0))
    F.RECENT.write_text(json.dumps((recent + [r["code"] for r in rounds])[-120:]))
    return rounds


def build(*args, **kw):
    """flags.build with the rounds from here; its own picker when this one fails. flags.py takes no rounds from outside, so its picker is
    swapped for the call (one video per process)."""
    own = F.make_rounds
    def pick(rng, n=4):
        try: return make_rounds(rng, n)
        except Exception as e: print("odd_flags failed, using flags.make_rounds:", repr(e)[:200]); return own(rng, n)
    F.make_rounds = pick
    try: return F.build(*args, **kw)
    finally: F.make_rounds = own
