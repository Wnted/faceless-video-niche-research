"""python tests/test_tiktok_daily.py   The daily TikTok quiz: retries, history, page, and that no clean-up deletes the page."""
import datetime as dt, json, re, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import tiktok_daily as D

GOOD = dict(title="Emoji Quiz", tiktok_caption="Seven levels #fyp", duration=22.6, questions=[f"q{i}" for i in range(7)], answers=[f"a{i}" for i in range(7)])
OK = (22.6, 1080, 1920, True)


class Daily(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = Path(self.t.name); self.hist, self.log = self.d / "h.json", self.d / "log.json"
        self.hist.write_text('{"emoji": ["Old"]}'); self.pictures, D.pictures = D.pictures, lambda *a: None

    def tearDown(self): D.pictures = self.pictures; self.t.cleanup()

    def run_with(self, results):
        """results: per try an exception, or (meta, probe)."""
        seq = iter(results); self.asked = []

        def render(fmt, folder):
            self.asked.append(fmt); self.hist.write_text(json.dumps({"emoji": ["Old", f"try{len(self.asked)}"]}))
            self.now = next(seq)
            if isinstance(self.now, Exception): raise self.now
            (folder / "v.mp4").write_bytes(b"x"); return folder / "v.mp4", self.now[0]
        return D.make(dt.date(2026, 12, 28), self.d / "out", render=render, probe=lambda p: self.now[1], hist=self.hist, log=self.log)

    def test_first_try_is_kept(self):
        i = self.run_with([(GOOD, OK)])
        self.assertEqual((i["day"], i["format"], i["refused"]), ("2026-12-28", "emoji", [])); self.assertIn("try1", self.hist.read_text())
        self.assertEqual((self.d / "out/caption.txt").read_text(), "Seven levels #fyp\n"); self.assertIn("2026-12-28", self.log.read_text())

    def test_refused_tries_leave_no_trace(self):
        i = self.run_with([RuntimeError("under the buttons"), ({**GOOD, "answers": GOOD["answers"][:6]}, OK), (GOOD, OK)])
        self.assertEqual(self.asked, ["emoji", "emoji", "flags"]); self.assertEqual(len(i["refused"]), 2)
        self.assertEqual(json.loads(self.hist.read_text())["emoji"], ["Old", "try3"])

    def test_all_refused_is_a_red_run_and_history_is_back(self):
        with self.assertRaises(SystemExit) as e: self.run_with([RuntimeError("no")] * 4)
        self.assertTrue(str(e.exception).startswith("no quiz today")); self.assertEqual(self.hist.read_text(), '{"emoji": ["Old"]}'); self.assertFalse(self.log.exists())

    def test_problems(self):
        self.assertEqual(D.problems(GOOD, *OK), [])
        for meta, p in ((GOOD, (5, 1080, 1920, True)), (GOOD, (22, 720, 1280, True)), (GOOD, (22, 1080, 1920, False)), ({**GOOD, "tiktok_caption": " "}, OK),
                        ({**GOOD, "questions": ["same"] * 7}, OK)):
            self.assertEqual(len(D.problems(meta, *p)), 1, (meta, p))

    def test_every_weekday_has_three_formats(self):
        for n in range(7): self.assertEqual(set(D.plan(dt.date(2026, 12, 28) + dt.timedelta(n))), {"emoji", "flags", "fakeflag"})

    def test_page(self):
        s = self.d / "s"; s.mkdir(); (s / "quiz.mp4").write_bytes(b"0" * 300_000); (s / "cover.jpg").write_bytes(b"j")
        (s / "info.json").write_text(json.dumps(dict(day="2026-12-28", caption="What <level>? & 👇", answers=["A & B"])), encoding="utf-8")
        D.page(s, self.d / "p"); t = (self.d / "p/index.html").read_text(encoding="utf-8")
        self.assertIn("Made for Monday 28 December", t); self.assertIn("What &lt;level&gt;? &amp; 👇", t); self.assertIn("<li>A &amp; B</li>", t); self.assertNotRegex(t, r"__[A-Z]+__")
        (s / "quiz.mp4").write_bytes(b"0"); self.assertRaises(SystemExit, D.page, s, self.d / "p")

    def test_stock_counts_days_to_the_first_repeat(self):
        import tiktok_quiz as T
        h = self.d / "all.json"; h.write_text(json.dumps({"emoji": [x[2] for x in T.emoji_pool()], "flags": [], "fakeflag": []})); old = T.HIST
        s = D.stock(dt.date(2026, 12, 27), 14, h)
        self.assertEqual(s["emoji"], 0); self.assertGreater(s["flags"], 0); self.assertEqual(T.HIST, old)

    def test_cleanup_never_deletes_the_page(self):
        for w in (ROOT / ".github/workflows").glob("*.yml"):
            for line in w.read_text(encoding="utf-8").splitlines():
                if "gh release delete" in line: self.assertIn('tiktok-today', line, w.name)


if __name__ == "__main__": unittest.main()
