"""data/flags_master.json (195 flags), its pictures, its check log, and the rule that a made-up fake is never a real flag."""
import json, random, sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import flags as F

D = json.loads((ROOT / "data" / "flags_master.json").read_text(encoding="utf-8"))
FL = {f["code"]: f for f in D["flags"]}
ART = ROOT / "assets" / "flags" / "world"
# the 193 UN members (ISO codes), written out so that a swapped or missing country fails
UN = set("""af al dz ad ao ag ar am au at az bs bh bd bb by be bz bj bt bo ba bw br bn bg bf bi cv kh cm ca cf td cl cn co km cg cr
ci hr cu cy cz kp cd dk dj dm do ec eg sv gq er ee sz et fj fi fr ga gm ge de gh gr gd gt gn gw gy ht hn hu is in id ir iq ie il it
jm jp jo kz ke ki kw kg la lv lb ls lr ly li lt lu mg mw my mv ml mt mh mr mu mx fm mc mn me ma mz mm na nr np nl nz ni ne ng mk no
om pk pw pa pg py pe ph pl pt qa kr md ro ru rw kn lc vc ws sm st sa sn rs sc sl sg sk si sb so za ss es lk sd sr se ch sy tj th tl
tg to tt tn tr tm tv ug ua ae gb tz us uy uz vu vn ve ye zm zw""".split())


def test_exactly_the_195_of_the_definition():
    assert len(UN) == 193 and len(D["flags"]) == 195 == len(FL)
    assert {c for c, f in FL.items() if f["status"] == "UN member"} == UN
    assert {c for c, f in FL.items() if f["status"] == "UN observer"} == {"va", "ps"}
    names = [n.lower() for f in D["flags"] for n in [f["name"], *f["accepted"]]]
    assert len(names) == len(set(names))  # no answer fits two flags
    assert "193" in D["_meta"]["definition"] and "June 2027" in D["_meta"]["recheck"]


def test_every_field_is_filled():
    for c, f in FL.items():
        assert f["level"] in (1, 2, 3, 4, 5) and f["colors"] and f["art"] and f["checked"] == "2026-12-23", c
        assert f["source"] and all(s.startswith("https://") for s in f["source"]), c
        assert 4 <= len(f["tell"].split()) <= 19 and f["tell"].endswith(".") and "\u2014" not in f["tell"], c
        for o in f["lookalikes"]: assert c in FL[o]["lookalikes"] and o != c, (c, o)


def test_an_image_for_each_with_the_right_ratio():
    assert {p.stem for p in ART.glob("*.png")} == set(FL)
    for c, f in FL.items():
        w, h = Image.open(ART / f"{c}.png").size
        assert abs(w / h - f["ratio"]) < 0.02 and max(w, h) >= 800, (c, w, h)


def test_no_two_images_alike_unless_listed_as_lookalikes():
    codes, st = F._world()
    assert set(codes) == set(FL)
    for i in range(len(codes)):
        share = (np.abs(st[:i] - st[i]).max(-1) > F.REAL_STEP).mean((1, 2)) if i else []
        for j, s in enumerate(share):
            assert s > F.REAL_SHARE or codes[j] in FL[codes[i]]["lookalikes"], (codes[i], codes[j])


def test_the_check_log_covers_every_flag():
    log = json.loads((ROOT / "data" / "flags_check.json").read_text(encoding="utf-8"))
    assert set(log["flags"]) == set(FL)
    for c, r in log["flags"].items():
        assert r["name"] == FL[c]["name"] and r["same_flag_by_eye"] and r["tell_line_seen_with_lookalikes"] and len(r["compared_with"]) >= 2, c
        if (r["world_countries_diff"] or 0) > 0.17: assert r["note"], c  # a big difference needs a reason


def test_the_old_80_names_are_the_same_countries():
    for c, n in F.NAMES.items(): assert n in [FL[c]["name"], *FL[c]["accepted"]], c


def test_a_fake_never_is_a_real_flag():
    for a, k, b in (("ie", "mirror", "ci"), ("pl", "vflip", "mc"), ("ml", "mirror", "gn"), ("cl", "missing", "pl")):
        img, _ = F._alter(a, k, random.Random(0))
        assert F.real_match(img, a) in (b, "id"), (a, k)          # the check sees it
        assert F.alter(a, k, random.Random(0)) == (None, None)    # and no format gets it
    for c in F.NAMES:
        for k in F.KINDS:
            if k == "lookalike": continue
            for pick in range(6 if k in ("swap", "shade") else 1):
                img, _ = F.alter(c, k, random.Random(pick))
                assert img is None or F.real_match(img, c) is None, (c, k, pick)


def stripes(way, *cols):
    """A flag drawn here, not by flags.py: (colour, share) stripes."""
    a = np.zeros((60, 90, 3), np.uint8); size = 60 if way == "h" else 90; at = 0; whole = sum(n for _, n in cols)
    for hx, n in cols:
        to = at + round(size * n / whole); s = slice(at, to); at = to
        a[(s, slice(None)) if way == "h" else (slice(None), s)] = tuple(bytes.fromhex(hx))
    return Image.fromarray(a)


W = "ffffff"
# plain civil flags, written out by hand so that a gap in the generator's own list shows
CIVIL = {"cr": stripes("h", ("002b7f", 1), (W, 1), ("ce1126", 2), (W, 1), ("002b7f", 1)), "bo": stripes("h", ("d52b1e", 1), ("f5e02c", 1), ("007934", 1)),
         "pe": stripes("v", ("d91023", 1), (W, 1), ("d91023", 1)), "ht": stripes("h", ("00209f", 1), ("d21034", 1)),
         "sv": stripes("h", ("0f47af", 1), (W, 1), ("0f47af", 1)), "ec": stripes("h", ("ffdd00", 2), ("034ea2", 1), ("ed1c24", 1)),
         "es": stripes("h", ("c60b1e", 1), ("ffc400", 2), ("c60b1e", 1)), "rs": stripes("h", ("c6363c", 1), ("0c4076", 1), (W, 1)),
         "sm": stripes("h", (W, 1), ("5eb6e4", 1)), "gt": stripes("v", ("4997d0", 1), (W, 1), ("4997d0", 1)),
         "ar": stripes("h", ("74acdf", 1), (W, 1), ("74acdf", 1)), "ad": stripes("v", ("10069f", 8), ("fedd00", 9), ("d50032", 8))}


def test_a_fake_never_is_a_plain_civil_flag():
    share = lambda a, b: float((np.abs(np.asarray(a.convert("RGB").resize((90, 60), Image.BOX), np.int16) - np.asarray(b, np.int16)).max(-1) > F.REAL_STEP).mean())
    assert set(CIVIL) | {"do"} == set(F.PLAIN)
    for c, im in CIVIL.items(): assert share(F.plain(c), im) <= 0.03, c  # an edge may be one pixel off
    seen = 0
    for a, k, seed, b in (("th", "swap", 4, "cr"), ("gh", "missing", 0, "bo"), ("ru", "vflip", 0, "rs"), ("nl", "swap", 1, "rs")):
        img, _ = F._alter(a, k, random.Random(seed))
        assert share(img, CIVIL[b]) <= F.REAL_SHARE and F.real_match(img, a) == b, (a, k)
        assert F.alter(a, k, random.Random(seed)) == (None, None), (a, k)
    for c in F.NAMES:
        for k in F.KINDS:
            if k == "lookalike": continue
            for pick in range(12 if k in ("swap", "shade") else 1):
                img, _ = F.alter(c, k, random.Random(pick))
                if img is None: continue
                seen += 1
                for b, im in CIVIL.items():
                    if b != c: assert share(img, im) > F.REAL_SHARE, (c, k, pick, b)
    assert seen > 500


def test_a_flag_without_its_emblem_is_not_a_fake_of_itself():
    assert F.real_match(F.plain("es"), "es") == "es" and F.real_match(F.plain("pe"), "pe") == "pe"
    for c in F.PLAIN:
        if c in F.NAMES: assert F.real_match(F.load(c, (300, 200)), c) != c, c  # the untouched flag is never refused as its own plain one
    a = np.asarray(F.plain("do")); h, w = a.shape[:2]
    assert (a[:, w // 2] == 255).all() and (a[h // 2] == 255).all()


def test_enough_fakes_are_left():
    left = {k: sum(F.alter(c, k, random.Random(0))[0] is not None for c in F.NAMES) for k in F.KINDS if k != "lookalike"}
    assert all(n >= 20 for n in left.values()), left
    rounds = [F.find_round(k, list(F.NAMES), random.Random(1)) for k in ("mirror", "vflip", "swap", "shade")]
    assert all(rounds)


def test_every_world_flag_matches_only_itself():
    codes, _ = F._world()
    for c in codes:
        m = F.real_match(Image.open(ART / f"{c}.png").convert("RGBA"), c)
        assert m is None or m in FL[c]["lookalikes"], (c, m)
