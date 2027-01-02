"""The fast TikTok cut (src/tiktok_quiz.py, --pace tiktok): timing, fair rounds, nothing behind TikTok's buttons, off by default."""
import random, sys, tempfile, unittest
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import flags as F
import phone_check as C
import phone_zones as Z
import quiz_formats as QF
import render as R
import tiktok_quiz as TQ

EMOJI = QF.available("emoji")


class TikTokQuiz(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); d = Path(self.dir.name); self.old = TQ.HIST, F.RECENT
        TQ.HIST, F.RECENT = d / "tt.json", d / "flags.json"

    def tearDown(self): TQ.HIST, F.RECENT = self.old; self.dir.cleanup()

    def all_rounds(self): return {f: TQ.ROUNDS[f](random.Random(3)) for f in TQ.FORMATS if f != "emoji" or EMOJI}

    def test_off_by_default(self):
        self.assertIn('choices=["std", "tiktok"], default="std"', (ROOT / "src/make_video.py").read_text(encoding="utf-8"))
        for w in (ROOT / ".github/workflows").glob("*.yml"): self.assertNotIn("--pace", w.read_text(encoding="utf-8"), w.name)

    def test_timing(self):
        self.assertAlmostEqual(TQ.THINK[0], 2.0); self.assertTrue(18 <= TQ.TOTAL <= 24 and 6 <= TQ.N <= 8)
        self.assertTrue(all(2 <= t <= 2.5 for t in TQ.THINK)); self.assertLess(TQ.TOTAL - (TQ.ROUND * (TQ.N - 1) + TQ.THINK[-1]), 1)
        self.assertEqual(round(TQ.TOTAL * TQ.FPS / 1.5) % 16, 0)  # the turning rays end where they start: no jump in the loop

    def test_emoji_rounds(self):
        if not EMOJI: self.skipTest("no colour emoji font")
        for seed in range(40):
            rs = TQ.emoji_rounds(random.Random(seed)); self.assertEqual(len({r["answer"] for r in rs}), TQ.N)
            self.assertEqual([r["difficulty"] for r in rs], ["easy"] * 2 + ["medium"] * 3 + ["hard"] * 2); self.assertIn(rs[-1]["answer"], TQ.TOP)
            for r in rs:
                n = sum(c != " " for c in r["answer"]); self.assertEqual(len({k for _, k in r["hints"]}), len(r["hints"]))
                self.assertLessEqual(len(r["hints"]), n / 2, r["answer"])  # the letters help, they do not give the answer away

    def test_no_repeat_in_a_week(self):
        if not EMOJI: self.skipTest("no colour emoji font")
        seen = [r["answer"] for s in range(7) for r in TQ.emoji_rounds(random.Random(s))]; self.assertEqual(len(seen), len(set(seen)))

    def test_one_odd_flag(self):
        for seed in range(5):
            rs = TQ.flag_rounds(random.Random(seed)); self.assertGreater(rs[1]["vis"], rs[-1]["vis"] + 10); self.assertFalse(any(r["tiles"][0] == "kr" for r in rs[:5] if r["why"] in ("Upside down!", "Turned around!"))); self.assertEqual(len({r["tiles"][0] for r in rs}), TQ.N)
            for r in rs:
                self.assertEqual(set(r["tiles"]), {r["tiles"][0]}); self.assertTrue(0 <= r["pos"] < r["grid"] ** 2 == len(r["tiles"]))
                self.assertGreaterEqual(F.visibility(F.load(r["tiles"][0], r["img"].size), r["img"]), F.MIN_VIS, r["q"])

    def test_no_plain_flag_is_stretched_up_or_down(self):
        """Vietnam's star a few pixels flatter went out as level 5 on 2 January 2027: nobody can see that on a phone."""
        self.assertEqual({c for c in ("vn", "jp", "tr", "ch", "cn", "ma", "bd", "kr", "au", "us", "at", "se") if TQ.lone_emblem(F.load(c, (300, 200)))}, {"vn", "jp", "tr", "ch", "cn", "ma", "bd", "kr"})
        bad = [r["key"] for r in TQ.flag_pool() if ":wide-y" in r["key"] and TQ.lone_emblem(F.load(r["code"], (300, 200)))]; self.assertEqual(bad, [])
        self.assertIn("vn:wide-x", {r["key"] for r in TQ.flag_pool()})  # sideways it is plain to see

    def test_easy_flags_are_fakes(self):
        for code, kind in TQ.EASY[0] + TQ.EASY[1]:
            r = TQ.easy_flag(code, kind); self.assertIsNone(F.real_match(r["odd"], code)); self.assertGreater(r["vis"], 38, r["key"])

    def test_swiss_cross_is_even(self):
        """The square flag is not pressed into 3:2 (it looked like the fake one): the cross is as wide as it is high, on the middle, in every size and when it is changed."""
        for img, swapped in [(F.load("ch", s), False) for s in ((430, 287), (450, 300), (300, 200), (150, 100), (200, 300))] + [(F.alter("ch", "swap", random.Random(0))[0], True), (F.alter("ch", "shade", random.Random(0))[0], False)]:
            a = np.asarray(img.convert("RGB"), np.int16)[..., 1]; m = a > 150 if not swapped else a < 150
            if swapped: m = m if m.mean() < 0.5 else ~m
            ys, xs = np.nonzero(m); w, h = np.ptp(xs) + 1, np.ptp(ys) + 1
            self.assertLessEqual(abs(w - h), 2, img.size); self.assertGreater(h, min(img.size) * 0.5)
            self.assertLessEqual(abs(xs.min() + xs.max() + 1 - img.width), 2); self.assertLessEqual(abs(ys.min() + ys.max() + 1 - img.height), 2)

    def test_answer_has_no_hole(self):
        """After the answer the two flags and the words stand close together, and the words stay apart: a long, a short and a two-line answer."""
        img = F.load("us", (300, 200)); base = dict(tiles=["us"] * 4, pos=1, img=img, grid=2, head="X")
        for kind, why, note in (("fakeflag", "United States!", "Colors swapped!"), ("fakeflag", "Greece!", "Mirrored!"), ("fakeflag", "South Africa!", "Upside down!"), ("flags", "Upside down!", None), ("flags", "Mirrored!", None)):
            q = dict(base, kind=kind, why=why, note=note); L = TQ.layers(q)
            for lv in (1, 6):
                ss = TQ.sprites(q, L, lv, TQ.THINK[lv] + 0.75, TQ.THINK[lv]); pair = next(k for k, s in enumerate(ss) if s.img is L["pair"])
                self.assertFalse([s for s in ss if any(s.img is p[0] for p in L["pics"])])  # no pale cards behind it
                bs = [self.box(ss[pair])] + sorted((self.box(s) for s in ss if s.img.info.get("lines")), key=lambda b: b[1]); self.assertGreaterEqual(len(bs), 2)
                self.assertTrue(0 < bs[1][1] - bs[0][3] < 170, (why, lv, bs))
                for a, b in zip(bs, bs[1:]): self.assertGreaterEqual(b[1], a[3] + 8, (why, lv))

    def test_flags_get_harder(self):
        for seed in range(12):
            rs = TQ.flag_rounds(random.Random(seed)); self.assertLessEqual(sum(r["why"] == "Wrong shade!" for r in rs), 2, seed)  # the dullest trick
            v = [r["vis"] for r in rs][2:]; self.assertEqual(v, sorted(v, reverse=True), seed)

    def test_fakes_are_fair(self):
        self.assertEqual(len(TQ.FAKES), TQ.N); flat = [x for l in TQ.FAKES for x in l]; self.assertEqual(len(flat), len(set(flat)))
        vis = [[TQ.easy_flag(*x)["vis"] for x in l] for l in TQ.FAKES]
        for x in flat:
            self.assertNotIn(x, TQ.NOT_ME | QF.UNFAIR_FAKES | F.TOO_HARD); self.assertIsNone(F.real_match(TQ.easy_flag(*x)["odd"], x[0]), x)
        self.assertGreater(min(vis[0]), 70); self.assertGreater(min(vis[1]), 38); self.assertLess(max(vis[5]), 50); self.assertLess(max(vis[6]), 41)
        self.assertEqual([x for l in TQ.FAKES[1:] for x in l if x[1] == "missing"], [])  # a hole in the flag is no late level

    def test_one_fake_flag(self):
        alike = {frozenset(p) for p in F.LOOKALIKE}
        for seed in range(12):
            for lv, r in enumerate(TQ.fake_rounds(random.Random(seed))):
                code = r["tiles"][r["pos"]]; self.assertEqual(F.NAMES[code], r["answer"]); self.assertEqual(len(set(r["tiles"])), 4)
                self.assertIn(tuple(r["key"].split(":")), TQ.FAKES[lv]); self.assertFalse(any(frozenset((a, b)) in alike for a in r["tiles"] for b in r["tiles"]))
        self.assertFalse(F.RECENT.exists())  # the YouTube rotation is not touched

    def test_fakes_rest(self):
        seen = [r["key"] for s in range(6) for r in TQ.fake_rounds(random.Random(s))]; self.assertEqual(len(seen), len(set(seen)))

    def test_safe_area_and_loop(self):
        for f, rs in self.all_rounds().items():
            Ls = [TQ.layers(q) for q in rs]
            for lv, q in enumerate(rs):
                for lt in (0.6, 1.9, TQ.THINK[lv] + 0.4):
                    own = {id(s.img) for s in R.confetti(lt - TQ.THINK[lv], TQ.CX, 1000, seed=lv * 13, n=26 if lv < 6 else 60)}
                    for s in TQ.sprites(q, Ls[lv], lv, lt, TQ.THINK[lv]):
                        if id(s.img) in own or max(s.img.size) < 40: continue
                        self.assertEqual(C.check_boxes({"it": self.box(s)}), [], (f, lv, lt))
            a, b = (np.asarray(TQ.frame(rs, Ls, k).resize((108, 192)), np.int16) for k in (0, 671))
            mid = (slice(20, 150), slice(10, 98)); self.assertLess(np.abs(a[mid] - b[mid]).mean(), 30, f)  # the last frame is mostly the first one again

    @staticmethod
    def box(s):
        """Where the picture really is: without its see-through border and its soft shadow."""
        b = s.img.getchannel("A").point(lambda v: 255 * (v > 200)).getbbox() or (0, 0, 1, 1); x, y = s.cx + s.dx - s.img.width * s.scale / 2, s.cy + s.dy - s.img.height * s.scale / 2
        return x + b[0] * s.scale, y + b[1] * s.scale, x + b[2] * s.scale, y + b[3] * s.scale

    def test_every_answer_fits(self):
        """Every answer of the pool: under the pictures, above the level row, never into one another."""
        for cat, em, ans, d in TQ.emoji_pool():
            q = dict(kind="emoji", emoji=em, cat=cat, answer=ans, hints=[])
            for lv in (4, 6):
                L = TQ.layers(q); ss = [s for s in TQ.sprites(q, L, lv, TQ.THINK[lv] + 0.75, TQ.THINK[lv]) if not s.img.info.get("behind")][len(L["pics"]):]
                bs = sorted((self.box(s) for s in ss), key=lambda b: b[1]); self.assertGreaterEqual(bs[0][1], L["low"], (ans, lv))
                for a, b in zip(bs, bs[1:]): self.assertGreaterEqual(b[1], a[3] - 6, (ans, lv))

    def test_something_moves_all_the_time(self):
        for f, rs in self.all_rounds().items():
            Ls = [TQ.layers(q) for q in rs]; fr = [np.asarray(TQ.frame(rs, Ls, k).resize((108, 192)), np.int16) for k in list(range(0, 10, 3)) + list(range(10, 672, 15))]
            for k in range(len(fr) - 1): self.assertGreater(np.abs(fr[k] - fr[k + 1]).mean(), 0.4, (f, k))

    def test_speech_never_overlaps(self):
        rs = TQ.flag_rounds(random.Random(1)); tts = lambda t, v, speed=1: np.ones(int(R.SR * (0.25 + 0.06 * len(t)) / speed), np.float32) * 0.2
        said = TQ.speech(rs, "af_heart", tts); self.assertEqual(said[0][0], 0); self.assertEqual(sum(x[2] == r["say_answer"] for r in rs for x in said) >= TQ.N, True)
        for a, b in zip(said, said[1:]): self.assertLessEqual(a[0] + len(a[1]) / R.SR, b[0] + 1e-3)
        self.assertLessEqual(said[-1][0] + len(said[-1][1]) / R.SR, TQ.TOTAL + 1e-3)


if __name__ == "__main__": unittest.main()
