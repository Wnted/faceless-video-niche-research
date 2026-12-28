"""Checks every product PDF against KDP's print rules and our own honesty rules. Exit 1 when anything fails.

Run after the builders (build_all.py does): python products/preflight.py  ->  products/out/preflight.json
Needs pypdf and pypdfium2 (pip install pypdf pypdfium2).

Books: trim size, page count, inside/outside margins measured on the rendered page, no empty page, embedded fonts,
cover size = back + spine + front + bleed for this page count, spine text only above 79 pages and clear of the folds,
free barcode corner, 300 dpi. All PDFs: embedded fonts, image resolution, no overflow, banned claims. Between books:
no shared text. Quiz products: no question twice. Listings: no trademark words in titles, subtitles, keywords or tags, KDP length limits.
"""
import json, re, sys
from pathlib import Path
from common import OUT

SPINE, BLEED, DPI = 0.002252, 0.125, 300     # white paper; inches; KDP wants 300 dpi
PACK_DPI = 140       # our own limit for the printables people print at home; KDP's 300 is for the books
BOOKS = ["fact-book-2", "quiz-book", "sudoku", "word-search"]
# Left empty on purpose so that a section starts on the right-hand side; any other empty page is an error.
BLANK_OK = {"sudoku", "word-search"}
BANNED = [r"\b(only|top)\s+(1|one)\s?(%|percent)", r"\b1\s?% (of|can)\b", r"best[- ]?sell", r"#\s?1 (new|best|sell|book|quiz|rated)", r"number one (book|quiz)",
          r"guarantee", r"scientifically proven", r"clinically", r"prevents? (dementia|alzheimer)", r"mind[- ]?blow",
          r"money back", r"award[- ]winning", r"\b(boost|raise)s? your iq"]
TRADEMARKS = [r"bubble wrap", r"velcro", r"post-?its?", r"pok[eé]mon", r"pikachu", r"disney", r"pixar", r"marvel", r"star wars",
              r"harry potter", r"lego", r"barbie", r"nintendo", r"monopoly", r"scrabble", r"jeopardy", r"trivial pursuit",
              r"mensa", r"guinness", r"kindle", r"amazon", r"youtube", r"tiktok", r"netflix", r"olympics?", r"super bowl",
              r"nba", r"nfl", r"fifa", r"tylenol", r"coca-?cola", r"google", r"iphone", r"zippo", r"frisbee", r"jacuzzi",
              r"uncle john'?s?", r"national geographic", r"nasa"]
BOILER = re.compile(r"no part of this book may be reproduced|copyright \d{4}|all rights reserved")


def margins(pages):
    """KDP minimum (inside, outside) margin for a book without bleed."""
    return (0.375 if pages <= 150 else 0.5 if pages <= 300 else 0.625 if pages <= 500 else 0.75), 0.25


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def banned(text):
    return [m.group(0) for rx in BANNED for m in [re.search(rx, text, re.I)] if m]


def trademarks(text):
    return [m.group(0) for rx in TRADEMARKS for m in [re.search(rf"(?<![a-z]){rx}(?![a-z])", text, re.I)] if m]


def shared(a, b, n=10):
    """Runs of n equal words in two texts (legal lines excepted)."""
    def runs(t):
        w = words(BOILER.sub(" ", t.lower()))
        return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}
    return sorted(runs(a) & runs(b))


def repeats(questions):
    """Questions that occur more than once, capitals and punctuation ignored."""
    seen, out = set(), []
    for q in questions:
        k = " ".join(re.findall(r"\w+", q.lower()))
        if k in seen:
            out.append(q)
        seen.add(k)
    return out


def ink(page, scale):
    """(left, top, right, bottom) of everything printed on the page in inches, or None when it is empty."""
    from PIL import ImageOps
    im = page.render(scale=scale / 72).to_pil().convert("L")
    box = ImageOps.invert(im).point(lambda v: 255 if v > 12 else 0).getbbox()
    return box and tuple(v / scale for v in box)


def walk_xobjects(res, seen=None):
    seen = set() if seen is None else seen
    for x in ((res or {}).get("/XObject") or {}).values():
        o = x.get_object()
        if id(o) in seen:
            continue
        seen.add(id(o)); yield o
        if o.get("/Subtype") == "/Form":
            yield from walk_xobjects(o.get("/Resources"), seen)


def fonts_missing(reader):
    bad = set()
    for p in reader.pages:
        res = [p["/Resources"]] + [x["/Resources"].get_object() for x in walk_xobjects(p["/Resources"]) if "/Resources" in x]
        for f in [f for r in res for f in (r.get("/Font") or {}).values()]:
            f = f.get_object()
            d = f["/DescendantFonts"][0].get_object() if "/DescendantFonts" in f else f
            fd = d.get("/FontDescriptor")
            fd = fd.get_object() if fd else {}
            if not any(k in fd for k in ("/FontFile", "/FontFile2", "/FontFile3")):
                bad.add(str(f.get("/BaseFont")))
    return sorted(bad)


def image_dpi(path):
    """Lowest effective resolution of the pictures in a PDF, or None without pictures."""
    import pypdfium2 as pdfium, pypdfium2.raw as raw
    low = None
    doc = pdfium.PdfDocument(str(path))
    for page in doc:
        for ob in page.get_objects(filter=[raw.FPDF_PAGEOBJ_IMAGE]):
            l, b, r, t = ob.get_bounds()
            w, h = ob.get_px_size()
            d = min(w / ((r - l) / 72), h / ((t - b) / 72))
            low = d if low is None else min(low, d)
    return low


def check_pages(path, inside, outside, twosided, allow_blank=False, scale=100):
    import pypdfium2 as pdfium
    bad, blanks, text = [], [], []
    doc = pdfium.PdfDocument(str(path))
    for i, page in enumerate(doc, 1):
        w, h = (v / 72 for v in page.get_size())
        text.append(page.get_textpage().get_text_range())
        box = ink(page, scale)
        if not box or (box[3] - box[1] < 0.25 and re.fullmatch(r"\s*\d*\s*", text[-1])):    # nothing, or only a page number
            blanks.append(i); continue
        left, right = (inside, outside) if i % 2 or not twosided else (outside, inside)
        room = (box[0] - left, box[1] - outside, w - right - box[2], h - outside - box[3])
        if min(room) < -0.011:
            side = ("left", "top", "right", "bottom")[room.index(min(room))]
            bad.append(f"page {i}: {side} margin is {-min(room):.2f} in too small")
    if blanks and not allow_blank:
        bad.append(f"empty pages: {blanks}")
    return bad, blanks, "\n".join(text)


def check_cover(path, pages, trim):
    from pypdf import PdfReader
    import pypdfium2 as pdfium
    bad = []
    tw, th = trim
    spine = pages * SPINE
    box = PdfReader(str(path)).pages[0].mediabox
    want = (2 * tw + spine + 2 * BLEED, th + 2 * BLEED)
    got = (float(box.width) / 72, float(box.height) / 72)
    if any(abs(a - b) > 0.01 for a, b in zip(want, got)):
        bad.append(f"cover is {got[0]:.3f} x {got[1]:.3f} in, {pages} pages need {want[0]:.3f} x {want[1]:.3f}")
        return bad
    dpi = image_dpi(path)
    if dpi is not None and dpi < DPI - 1:
        bad.append(f"cover picture has {dpi:.0f} dpi")
    im = pdfium.PdfDocument(str(path))[0].render(scale=DPI / 72).to_pil().convert("RGB")

    def plain(x0, y0, x1, y1):
        """True when nothing is printed in this box (inches), JPEG noise allowed."""
        ex = im.crop(tuple(round(v * DPI) for v in (x0, y0, x1, y1))).getextrema()
        return all(hi - lo < 60 for lo, hi in ex)
    fold = BLEED + tw
    if pages <= 79:
        if not plain(fold + 0.02, 0, fold + spine - 0.02, got[1]):
            bad.append("text on the spine of a book with 79 pages or fewer")
    else:
        for x0 in (fold + 0.01, fold + spine - 0.0625 + 0.005):
            if not plain(x0, 0, x0 + 0.0475, got[1]):
                bad.append("spine text is closer than 0.0625 in to a fold")
    if not plain(fold - 0.25 - 2.0, got[1] - BLEED - 0.25 - 1.2, fold - 0.25, got[1] - BLEED - 0.25):
        bad.append("the barcode corner of the back cover is not empty")
    return bad


def check_listing(b):
    bad = []
    if len(b["title"]) + len(b["subtitle"]) >= 200:
        bad.append("title + subtitle must stay under 200 characters")
    if len(b["keywords"]) != 7 or any(len(k) > 50 for k in b["keywords"]):
        bad.append("needs 7 keywords of at most 50 characters")
    for field in ("title", "subtitle", "keywords"):
        t = b[field] if isinstance(b[field], str) else " | ".join(b[field])
        bad += [f"trademark word in {field}: {w}" for w in trademarks(t)]
    for field in ("title", "subtitle", "keywords", "description"):
        bad += [f"banned claim in {field}: {w}" for w in banned(str(b[field]))]
    return bad


def run():
    """{pdf or listing: [problems]} plus notes."""
    from pypdf import PdfReader
    result, notes, texts = {}, [], {}
    for key in BOOKS:
        d = OUT / key
        info = json.loads((d / "info.json").read_text(encoding="utf-8"))
        trim = tuple(float(v) for v in info["trim"].split("x"))
        r = PdfReader(str(d / "interior.pdf"))
        n = len(r.pages)
        bad = []
        if n != info["pages"]:
            bad.append(f"{n} pages, info.json says {info['pages']}")
        if n % 2 or not 24 <= n <= 828:
            bad.append(f"{n} pages: KDP needs an even number between 24 and 828")
        if any(abs(float(p.mediabox.width) / 72 - trim[0]) > 0.005 or abs(float(p.mediabox.height) / 72 - trim[1]) > 0.005 for p in r.pages):
            bad.append(f"a page is not {info['trim']} in")
        bad += [f"font not embedded: {f}" for f in fonts_missing(r)]
        more, blanks, text = check_pages(d / "interior.pdf", *margins(n), True, key in BLANK_OK)
        bad += more
        if blanks:
            notes.append(f"{key}: pages {blanks} are empty (section start or even page count; that builder is outside this change)")
        dpi = image_dpi(d / "interior.pdf")
        if dpi is not None and dpi < DPI - 1:
            bad.append(f"interior picture with {dpi:.0f} dpi")
        texts[key] = text
        bad += [f"banned claim: {w}" for w in banned(text + " " + info.get("blurb", ""))]
        result[f"{key}/interior.pdf"] = bad
        for c in sorted(d.glob("cover*.pdf")):
            result[f"{key}/{c.name}"] = check_cover(c, n, trim)
    import quiz_book, quiz_pack
    result["quiz-book/questions"] = [f"question asked twice: {q}" for q in repeats(q for _, qs in quiz_book.tests() for q, _, _ in qs)]
    for name, rs in [("quiz-night", quiz_pack.rounds()), ("quiz-night-kids", quiz_pack.kids_rounds()),
                     ("quiz-night-movies-tv", quiz_pack.MOVIE_ROUNDS), ("quiz-night-sports", quiz_pack.SPORTS_ROUNDS),
                     ("quiz-night-holiday", quiz_pack.holiday_rounds())]:
        result[f"quiz-pack/{name} questions"] = [f"question asked twice: {q}" for q in repeats(q for _, qs in rs for q, _, _ in qs)]
    for i, a in enumerate(BOOKS):
        for b in BOOKS[i + 1:]:
            s = shared(texts[a], texts[b])
            result[f"text in both {a} and {b}"] = [f"{len(s)} runs of 10 words, first: {s[0]}"] if s else []
    for f in sorted([*(OUT / "quiz-pack").glob("*.pdf"), *(OUT / "picture-pack").glob("*.pdf"),
                     *(OUT / "quiz-bundle").glob("*.pdf")]):     # printed at home
        bad = [f"font not embedded: {x}" for x in fonts_missing(PdfReader(str(f)))]
        more, _, text = check_pages(f, 0.5, 0.5, False)
        bad += more + [f"banned claim: {w}" for w in banned(text)]
        bad += ["filler question (Opposite of ...)"] if re.search(r"opposite of", text, re.I) else []
        dpi = image_dpi(f)
        if dpi is not None:
            notes.append(f"{f.name}: lowest picture resolution {dpi:.0f} dpi (printed at home, {PACK_DPI} wanted)")
            if dpi < PACK_DPI:
                bad.append(f"picture with {dpi:.0f} dpi")
        result[f"{f.parent.name}/{f.name}"] = bad
    import listings
    data = listings.collect()
    for b in data["kdp"]:
        result[f"listing: {b['title']}"] = check_listing(b)
    for p in data["payhip"]:
        result[f"listing: {p['title']}"] = [f"trademark word in title: {w}" for w in trademarks(p["title"])] + \
            [f"banned claim: {w}" for w in banned(p["title"] + " " + p["description"])]
    for s in data["redbubble"]:
        t = s["title"] + " | " + " | ".join(s["tags"])
        bad = [f"trademark word: {w}" for w in trademarks(t)] + [f"banned claim: {w}" for w in banned(t)]
        if bad:
            result[f"shirt: {s['title']}"] = bad
    return result, notes


def main():
    result, notes = run()
    (OUT / "preflight.json").write_text(json.dumps({"problems": result, "notes": notes}, indent=1), encoding="utf-8")
    for name, bad in result.items():
        print(("FAIL " if bad else "ok   ") + name)
        for b in bad[:8]:
            print("       " + b)
    for n in notes:
        print("note " + n)
    failed = sum(bool(b) for b in result.values())
    print(f"preflight: {len(result) - failed} ok, {failed} failed")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
