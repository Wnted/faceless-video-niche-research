"""TikTok's covered zones (src/phone_zones.py) and the check that refuses a video that uses them (src/phone_check.py)."""
import random, subprocess, sys, tempfile, unittest
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import flags as F
import phone_check as C
import phone_zones as Z
import quiz_formats as QF
import render as R
import tiktok_quiz as TQ
import tiktok_scenes as TS
import worksheet as WS

FIX = ROOT / "tests/fixtures"


def page(*boxes, col=(255, 255, 255)):
    im = Image.new("RGB", (Z.W, Z.H), (40, 60, 120)); d = ImageDraw.Draw(im)
    for b in boxes: d.rectangle(b, fill=col)
    return im


FULL = [(240, y, 840, y + 160) for y in range(240, 1500, 220)]  # a proper page: on the middle, no hole
kinds = lambda ims: {k for _, k, _ in C.check_frames(ims)}


class PhoneCheck(unittest.TestCase):
    def test_zones(self):
        for z in (Z.WIDE, Z.NARROW):
            self.assertEqual((z[0] + z[2]) / 2, Z.CX); self.assertEqual(C.check_boxes({"main": z}), [])
        self.assertEqual(TQ.CX, 540)

    def test_the_old_layout_is_refused(self):
        """Frames of the three videos of 24 December, made before this check (the owner: off centre, covered by TikTok's text, empty space)."""
        for f in TQ.FORMATS: self.assertLessEqual({"covered", "off"}, kinds([Image.open(FIX / f"tiktok_old_{f}.jpg")] * 4), f)
        self.assertEqual(kinds([Image.open(FIX / "tiktok_old_fakeflag.jpg")] * 4), {"covered", "off", "empty"})

    def test_a_bad_video_never_keeps_its_name(self):
        with tempfile.TemporaryDirectory() as d:
            for name, im in (("bad", Image.open(FIX / "tiktok_old_fakeflag.jpg").resize((Z.W, Z.H))), ("good", page(*FULL))):
                p, mp4 = Path(d) / f"{name}.png", Path(d) / f"{name}.mp4"; im.save(p)
                subprocess.run(["ffmpeg", "-v", "error", "-loop", "1", "-i", str(p), "-t", "1", "-r", "10", "-pix_fmt", "yuv420p", str(mp4)], check=True)
            with self.assertRaises(SystemExit): C.refuse(Path(d) / "bad.mp4")
            self.assertFalse((Path(d) / "bad.mp4").exists()); self.assertTrue((Path(d) / "bad.refused.mp4").exists())
            C.refuse(Path(d) / "good.mp4"); self.assertTrue((Path(d) / "good.mp4").exists())

    def test_every_rule(self):
        self.assertEqual(kinds([page(*FULL)] * 4), set())
        for name, b in (("search", (400, 150, 700, 200)), ("icons", (920, 1000, 1000, 1080)), ("caption", (300, 1600, 700, 1680)), ("left", (10, 600, 40, 700)), ("right", (1040, 600, 1070, 700))):
            self.assertIn("covered", kinds([page(*FULL, b)] * 4), name)
        off = lambda dx: [(x0 + dx * (k == 2), y0, x1 + dx * (k == 2), y1) for k, (x0, y0, x1, y1) in enumerate(FULL)]
        self.assertEqual(kinds([page(*off(12))] * 4), set()); self.assertEqual(kinds([page(*off(-20))] * 4), {"off"})
        self.assertEqual(kinds([page(*(FULL[:2] + FULL[4:]))] * 4), {"empty"})
        flying = [page(*FULL, (880 + 60 * k, 900 + 90 * k, 900 + 60 * k, 930 + 90 * k)) for k in range(3)]
        self.assertEqual(kinds(flying), set())  # confetti is no text
        with self.assertRaises(ValueError): C.check_frames([])

    def test_passing_through_is_not_standing_there(self):
        """A pen that flies off over the icon column is no text under it; the same thing standing still there is refused."""
        at = lambda x: page(*FULL, (x, 1000, x + 60, 1100))
        self.assertIn("covered", kinds([at(930)] * 4))
        self.assertIn("covered", kinds([at(930), at(934), at(938), at(942)]))  # a slow drift is still standing there
        self.assertNotIn("covered", kinds([at(820), at(940), at(1090), at(1200)]))

    def test_specks_are_confetti_but_small_words_are_not(self):
        full = [(240, y, 840, y + 160) for y in range(240, 1500, 220)]
        self.assertIn("off", kinds([page(*full, (100, 280, 230, 330))] * 4))        # a piece of text beside the block pulls it off the middle
        self.assertEqual(kinds([page(*full, (110, 280, 140, 312), (120, 940, 150, 960))] * 4), set())  # two pieces of confetti do not
        im = page(*full); ImageDraw.Draw(im).text((900, 1000), "small", font=R.font("Bold", 34), fill=(255, 255, 255))
        self.assertIn("covered", kinds([im] * 4))                                    # letters are small, a word is not

    def test_confetti_that_crosses_itself(self):
        """Seen in rendered videos: two flying pieces overlap in three frames running, far left of the answers."""
        q = dict(q="In medical parlance, what is an AKA?", options=["The removal of a limb", "Return of the King", "Leonardo da Vinci", "Lt. Barbara Duran"], answer="Return of the King", difficulty="hard")
        sc = TS.Trivia(R.QTHEMES["midnight"], np.random.default_rng(1))
        ps = [R.P(kind="reveal", i=1, n=4, q=q, lt=t, T=t, cd=3.0, hook="", hook_until=2, words=[], opts_at=0, lead=0, last=False, closing_text="", ask=None, think=4.0, qd=2.0)
              for t in (4 / 30 + 0.4, 4 / 30 + 0.6, 4 / 30 + 0.8)]
        self.assertEqual(C.check_frames([R.A.compose(sc.bg.frame(p.T), sc.frame(p)) for p in ps]), [])

    def test_confetti_beside_a_word(self):
        """Seen in rendered trivia: beside a word that stands on the middle, different flying pieces are in one place three frames running."""
        q = dict(q="Who painted the ceiling of the Sistine Chapel in Rome, a work that took him four years?", options=["Jupiter", "Saturn", "Neptune", "Uranus"], answer="Uranus", difficulty="hard")
        sc = TS.Trivia(R.QTHEMES["ocean"], np.random.default_rng(1))
        ps = [R.P(kind="reveal", i=2, n=4, q=q, lt=f / 30, T=f / 30, cd=3.0, hook="", hook_until=2, words=[], opts_at=0, lead=0, last=False, closing_text="", ask=None, think=4.0, qd=2.0) for f in range(1, 80, 6)]
        ims = [R.A.compose(sc.bg.frame(p.T), sc.frame(p)) for p in ps]
        self.assertIn("off?", {k for j in range(len(ims) - 2) for k, _ in C.look([C.edges(i) for i in ims[j:j + 3]])})  # it is that case
        self.assertEqual(C.check_frames(ims), [])

    def test_a_small_thing_that_stays_is_refused(self):
        """As small as confetti, but it stands there: the block is off the middle. A bigger one is refused at once, as before."""
        small, big = page(*FULL, (190, 700, 226, 730)), page(*FULL, (190, 700, 236, 790))
        self.assertEqual(kinds([small] * C.LONG), {"off"}); self.assertEqual(kinds([page(*FULL)] * 3 + [small] * C.LONG), {"off"}); self.assertEqual(kinds([big] * C.SPAN), {"off"})

    def test_boxes_for_3d(self):
        self.assertEqual(C.check_boxes({"main subject": (300, 500, 780, 1300), "title": (200, 240, 880, 400)}), [])
        self.assertEqual(len(C.check_boxes({"main subject": (300, 500, 900, 1300), "title": (200, 100, 880, 300)})), 3)

    def test_fast_cut_fits(self):
        old = TQ.HIST, F.RECENT
        with tempfile.TemporaryDirectory() as d:
            TQ.HIST, F.RECENT = Path(d) / "tt.json", Path(d) / "flags.json"
            try:
                for f in TQ.FORMATS:
                    if not QF.available(f): continue
                    for lv, q in enumerate(TQ.ROUNDS[f](random.Random(5))):
                        L = TQ.layers(q)
                        for t in (0.0, 1.2, TQ.THINK[lv] + 0.02):
                            ims = [R.A.compose(TQ.background(lv, t), TQ.sprites(q, L, lv, t + k * 0.2, TQ.THINK[lv])) for k in range(4)]
                            self.assertEqual(C.check_frames(ims), [], (f, lv, t))
            finally: TQ.HIST, F.RECENT = old

    def test_slow_quizzes_fit(self):
        rng = np.random.default_rng(1); lf, _, _ = QF.listfill_questions(6, random.Random(2))
        tv = [dict(q=q, options=o, answer=o[1], difficulty="hard") for q, o in (
            ("Which planet has the most moons?", ["Jupiter", "Saturn", "Neptune", "Uranus"]),
            ("Who painted the ceiling of the Sistine Chapel in Rome, a work that took him four years?", ["Leonardo da Vinci", "Michelangelo Buonarroti", "Raphael", "Donatello"]))] * 2
        for cls, qs in ((TS.Trivia, tv), (type("LF", (TS.ListFill,), {"answers": [q["answer"] for q in lf]}), lf)):
            sc = cls(R.QTHEMES["midnight"], rng)
            for i, q in enumerate(qs, 1):
                for kind, lt in (("q", 0.3), ("count", 0.5), ("reveal", 0.8), ("reveal", 2.0)):
                    ps = [R.P(kind=kind, i=i, n=len(qs), q=q, lt=lt + 0.2 * k, T=lt + 0.2 * k, cd=3.0, hook="The last one is the hardest", hook_until=2, words=[], opts_at=0, lead=0,
                              last=i == len(qs), closing_text="Which one got you?", ask=None, think=4.0, qd=2.0) for k in range(4)]
                    self.assertEqual(C.check_frames([R.A.compose(sc.bg.frame(p.T), sc.frame(p)) for p in ps]), [], (cls.__name__, i, kind, lt))

    def test_wrong_answers_fade_but_stay_tiles(self):
        """After the reveal, on every background and with every tile as the right one: the faded tiles are still seen whole, not only the words at their left."""
        opts = ["The removal of a limb", "Return of the King", "Leonardo da Vinci", "Lt. Barbara Duran"]
        for name, th in R.QTHEMES.items():
            for k in range(4):
                sc = TS.Trivia(th, np.random.default_rng(1)); q = dict(q="In medical parlance, what is an AKA?", options=opts, answer=opts[k], difficulty="hard")
                for lt in (0.4, 1.2, 2.0):
                    ps = [R.P(kind="reveal", i=1, n=4, q=q, lt=lt + 0.2 * j, T=lt + 0.2 * j, cd=3.0, hook="", hook_until=2, words=[], opts_at=0, lead=0,
                              last=False, closing_text="", ask=None, think=4.0, qd=2.0) for j in range(3)]
                    self.assertEqual(C.check_frames([R.A.compose(sc.bg.frame(p.T), sc.frame(p)) for p in ps]), [], (name, k, lt))

    def test_phone_worksheet(self):
        packs = [p for p in WS.load_packs() if p["id"] in ("usa", "flags_by_sight", "unscramble_countries") or (p["id"] == "emoji_movies" and QF.available("emoji"))]
        for p in packs:
            qs = WS.pick_questions(p, random.Random(1), 7, opener=True); before = WS.page("Title", qs).tobytes()
            with WS.phone_sheet(): self.assertEqual(C.check_frames([WS.page(WS.for_rows(p["titles"][0], 7), qs)] * 4), [], p["id"])
            self.assertEqual(WS.page("Title", qs).tobytes(), before)  # the YouTube sheet is as it was
        self.assertEqual((WS.PAPER, WS.PHONE, WS.geo(7).h, WS.TICK_X), ((40, 112, 1040, 1588), None, 175, 972))

    def test_every_worksheet_question_fits_the_phone(self):
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        with WS.phone_sheet():
            g = WS.geo(7)
            for p in WS.load_packs():
                for q in p["questions"]:
                    if (q.get("img") or {}).get("emoji") and not QF.available("emoji"): continue
                    w = WS.q_maxw(q, 7); f = WS.fit_font(d, q["q"], "Bold", g.q_px, w, g.q_min)
                    if d.textlength(q["q"], font=f) <= w: continue
                    f, ls = R.wrap(d, q["q"], "Bold", g.q2_px, w, 2, min_size=g.q2_min)
                    self.assertTrue(len(ls) == 2 and max(d.textlength(l, font=f) for l in ls) <= w + 2, (p["id"], q["q"]))


if __name__ == "__main__": unittest.main()
