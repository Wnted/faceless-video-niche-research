"""Products: the book text is well formed, listings match the build, preflight finds what it should find, and the site has
no empty slots. Tests marked `built` need `python products/build_all.py` first (products.yml runs it) and skip without it.
Run: python -m pytest -q tests/test_products.py"""
import json, re, subprocess, sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "products"), str(ROOT / "site")]
pytest.importorskip("fpdf")
import fact_book2 as fb2  # noqa: E402
import listings  # noqa: E402
import preflight  # noqa: E402
from common import OUT  # noqa: E402

PARTS = fb2.load()
STORIES = [s for p in PARTS for s in p["stories"]]
built = pytest.mark.skipif(not all((OUT / k / f).exists() for k, f in
                                   [(b, "interior.pdf") for b in preflight.BOOKS] + [("quiz-pack", "info.json"), ("picture-pack", "info.json"), ("quiz-bundle", "info.json"), ("designs", "listings.json")]),
                           reason="run python products/build_all.py first")


def body(s):
    return " ".join(t for k, t in s["blocks"] if k != "fig")


# ---- the book text
def test_every_story_has_sources_and_every_source_is_cited():
    assert len({s["id"] for s in STORIES}) == len(STORIES) == 58
    for s in STORIES:
        cited = {int(n) for n in re.findall(r"\[(\d+)\]", body(s))}
        assert cited == set(range(1, len(s["refs"]) + 1)), s["id"]
        assert all(st == "o" for _, st in s["refs"]), s["id"]    # the source was opened and the passage was read


def test_every_reference_is_on_record():
    """sources.json: the address opened for each printed reference, and what became of the 143 first-edition ones."""
    rec = {r["story"]: r for part in json.loads((ROOT / "products/book2_text/sources.json").read_text(encoding="utf-8")).values() for r in part}
    assert set(rec) == {s["id"] for s in STORIES}
    for s in STORIES:
        r = rec[s["id"]]
        assert [fb2.smart(x["reference"]) for x in r["now"]] == [t for t, _ in s["refs"]], s["id"]
        assert all(x["opened"].startswith("https://") and x["supports"] for x in r["now"]), s["id"]
        assert all(x["status"] in ("opened", "replaced") and (x["reason"] or x["status"] == "opened") for x in r["original"]), s["id"]
    assert sum(len(r["original"]) for r in rec.values()) == 143


def test_every_diagram_is_used_once():
    used = [t for s in STORIES for k, t in s["blocks"] if k == "fig"]
    assert sorted(used) == sorted(fb2.FIGS) and len(used) == 20


def test_text_reads_as_a_book():
    spoken = r"in this video|subscribe|let'?s dive|stick around|you won.t believe|but wait|here.s the (thing|kicker)|guess what|keep watching|comment below|today we"
    for s in STORIES:
        t = s["title"] + " " + body(s) + " ".join(r for r, _ in s["refs"])
        assert not re.search("[\u2013\u2014]", t), s["id"]
        assert not re.search(spoken, t, re.I), s["id"]
        assert not preflight.banned(t), s["id"]
        assert t.count("“") == t.count("”"), s["id"]


def test_check_digit_in_the_barcode_drawing():
    from figures import upc_bits
    digits, bits = upc_bits("03600029145")          # the usual textbook code, check digit 2
    assert digits[-1] == 2 and len(bits) == 95


# ---- no 1% claims, no filler
def test_quiz_book_has_no_invented_percentage():
    import quiz_book
    src = Path(quiz_book.__file__).read_text(encoding="utf-8")
    assert "1%" not in quiz_book.TITLE + quiz_book.SUB + str(quiz_book.TIERS)
    assert src.count("1%") == 1                     # only the note that says why it is gone
    assert all(len(qs) == quiz_book.PER for _, qs in quiz_book.tests())


def test_quiz_book_asks_nothing_twice():
    import quiz_book
    qs = [q for _, t in quiz_book.tests() for q, _, _ in t]
    assert len(qs) == 414 and preflight.repeats(qs) == []
    assert not [q for q in qs if q.lower().startswith("opposite of")]
    assert preflight.repeats(["Capital of France?", "capital of france", "Capital of Peru?"]) == ["capital of france"]


def test_ai_answer_claims_no_human_editing():
    assert "minimal or no editing" in listings.AI
    assert listings.AI.startswith("Yes, AI-generated. Text: entire work, with minimal or no editing")
    assert "only if you edited the text yourself" in listings.AI and "Translations: none" in listings.AI
    assert listings.DOC.read_text(encoding="utf-8").count("AI question: Yes, AI-generated. Text: entire work, with minimal or no editing") == 4


def test_launch_checklist_stays_private():
    """This repo is public: the checklist with the owner's private details lives in the owner's own notes."""
    assert not list((ROOT / "docs").glob("launch-day*"))
    assert "owner's private launch checklist" in listings.AI


def test_quiz_packs_have_no_opposites():
    import quiz_pack
    kids = quiz_pack.kids_rounds()
    assert len(kids) == 8 and all(len(qs) == 10 for _, qs in kids + quiz_pack.rounds())
    assert not [q for _, qs in kids + quiz_pack.rounds() for q, _, _ in qs if q.lower().startswith("opposite of")]


def test_holiday_pack_has_six_rounds_and_picture():
    import quiz_pack
    rs = quiz_pack.holiday_rounds()
    assert len(rs) == 6 and all(len(qs) == 10 for _, qs in rs)
    pic = quiz_pack.holiday_picture_round()
    assert len(pic[2]) == 10
    assert not [q for _, qs in rs for q, _, _ in qs if "1%" in q]


@built
def test_holiday_pack_info():
    info = json.loads((OUT / "quiz-pack" / "info.json").read_text(encoding="utf-8"))
    hol = [v for v in info["variants"] if v["file"] == "quiz-night-holiday.pdf"][0]
    assert hol["rounds"] == 7 and hol["questions"] == 70
    assert len(hol["round_names"]) == 7


@built
def test_quiz_bundle_page_counts_match():
    pypdf = pytest.importorskip("pypdf")
    info = json.loads((OUT / "quiz-bundle" / "info.json").read_text(encoding="utf-8"))
    sources = {v["file"]: v for v in json.loads((OUT / "quiz-pack" / "info.json").read_text(encoding="utf-8"))["variants"]}
    picture = json.loads((OUT / "picture-pack" / "info.json").read_text(encoding="utf-8"))
    sources[picture["file"]] = picture
    parts = info["parts"]
    for p in parts:
        assert p["pages"] == sources[p["file"]]["pages"]
        assert p["questions"] == sources[p["file"]]["questions"]
        assert p["rounds"] == sources[p["file"]]["rounds"]
    reader = pypdf.PdfReader(str(OUT / "quiz-bundle" / info["file"]))
    assert len(reader.pages) == info["pages"] == info["cover_pages"] + sum(p["pages"] for p in parts)
    assert info["questions"] == sum(p["questions"] for p in parts)
    assert info["rounds"] == sum(p["rounds"] for p in parts)
    start = info["cover_pages"] + 1
    for p in parts:
        assert p["start_page"] == start
        assert len(reader.pages) >= start - 1 + p["pages"]
        start += p["pages"]


# ---- listings
@built
def test_listings_match_the_build():
    assert listings.stale(listings.DOC.read_text(encoding="utf-8")) == []


@built
def test_a_number_changed_by_hand_is_found():
    text, data = listings.DOC.read_text(encoding="utf-8"), listings.collect()
    numbers = [m for m in re.finditer(r"\d+(?= (?:pages|questions|puzzles|rounds|True Stories|Trivia Questions))", text)]
    assert len(numbers) > 10
    for m in numbers:
        changed = text[:m.start()] + str(int(m.group()) + 1) + text[m.end():]
        assert listings.stale(changed, data), m.group()


@built
def test_the_retired_title_is_gone():
    text = listings.DOC.read_text(encoding="utf-8")
    assert "Hidden Story" not in text and not re.search(r"1\s?%|1 percent", text)
    assert text.count("- Status: ready, low expectation") == 3


# ---- preflight
@built
def test_preflight_passes():
    pytest.importorskip("pypdf"); pytest.importorskip("pypdfium2")
    assert {k: v for k, v in preflight.run()[0].items() if v} == {}


def make_pdf(path, pages, x=1.0, font="embedded"):
    from fpdf import FPDF
    pdf = FPDF(unit="in", format=(6, 9)); pdf.set_auto_page_break(False)
    pdf.add_font("inter", "", str(ROOT / "assets" / "fonts" / "Inter-Bold.otf"))
    for i in range(pages):
        pdf.add_page(); pdf.set_font("inter" if font == "embedded" else "helvetica", "", 12)
        if i != 1:
            pdf.text(x, 2, "Text")
    pdf.output(str(path))


def test_preflight_finds_faults(tmp_path):
    pypdf = pytest.importorskip("pypdf"); pytest.importorskip("pypdfium2")
    f = tmp_path / "a.pdf"
    make_pdf(f, 4)
    bad, blanks, _ = preflight.check_pages(f, 0.375, 0.25, True)
    assert blanks == [2] and bad == ["empty pages: [2]"]
    make_pdf(f, 4, x=0.3)                                           # fine outside (left pages), too close to the spine on right pages
    bad, _, _ = preflight.check_pages(f, 0.375, 0.25, True, allow_blank=True)
    assert [b[:12] for b in bad] == ["page 1: left", "page 3: left"]
    assert preflight.fonts_missing(pypdf.PdfReader(str(f))) == []
    make_pdf(f, 3, font="core")
    assert preflight.fonts_missing(pypdf.PdfReader(str(f)))


def test_preflight_checks_the_spine(tmp_path):
    pytest.importorskip("pypdf"); pytest.importorskip("pypdfium2")
    from PIL import Image, ImageDraw
    from fact_book import cover_size
    w, h = cover_size(100)
    im = Image.new("RGB", (w, h), (20, 30, 60)); im.save(tmp_path / "c.pdf", resolution=300)
    assert preflight.check_cover(tmp_path / "c.pdf", 100, (6, 9)) == []
    assert "need" in preflight.check_cover(tmp_path / "c.pdf", 160, (6, 9))[0]          # spine for another page count
    x = int(6.125 * 300)
    ImageDraw.Draw(im).rectangle([x + 4, 900, x + 60, 1500], fill="white"); im.save(tmp_path / "c.pdf", resolution=300)
    assert "fold" in " ".join(preflight.check_cover(tmp_path / "c.pdf", 100, (6, 9)))
    im = Image.new("RGB", (w // 2, h // 2), (20, 30, 60)); im.save(tmp_path / "c.pdf", resolution=150)
    assert "150 dpi" in " ".join(preflight.check_cover(tmp_path / "c.pdf", 100, (6, 9)))


def test_preflight_words():
    assert preflight.banned("Only 1% Can Pass") and preflight.banned("find out if you are in the top 1%")
    assert not preflight.banned("respond to a change of only 1 or 2 percent")
    assert preflight.trademarks("bubble wrap facts") and preflight.trademarks("Pokémon quiz") and not preflight.trademarks("Large Print Sudoku")
    a = "the quick brown fox jumps over the lazy dog and runs away home"
    assert preflight.shared(a, "Yesterday " + a) and not preflight.shared(a, a[:30])


# ---- the public site
def test_site_has_no_empty_slots(tmp_path):
    r = subprocess.run([sys.executable, str(ROOT / "site" / "build.py"), "--offline", "--out", str(tmp_path / "s")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    pages = {str(p.relative_to(tmp_path / "s")): p.read_text(encoding="utf-8") for p in (tmp_path / "s").rglob("*.html")}
    assert set(pages) == {"index.html", "404.html", "privacy/index.html", "quiz/index.html", "facts/index.html"}
    for name, t in pages.items():
        assert not re.search(r"coming soon|muy pronto|stoic|stoa|español|>Shop<", t, re.I), name
        assert "https://wnted.github.io/faceless-video-niche-research/" in t


def test_newest_long_form_is_first():
    import build
    vids = [dict(id=i, short=s, published=p) for i, s, p in
            [("a", True, "2026-12-22"), ("b", False, "2026-12-20"), ("c", True, "2026-12-21"), ("d", False, "2026-12-18")]]
    assert [v["id"] for v in build.long_first(vids)] == ["b", "a", "c", "d"]
    assert [v["id"] for v in build.long_first(vids[:1])] == ["a"] and build.long_first([]) == []
