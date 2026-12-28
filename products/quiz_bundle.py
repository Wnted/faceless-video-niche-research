"""Payhip product: one printable quiz bundle PDF from the four quiz packs and the picture pack.

Run after quiz_pack.py and picture_pack.py (build_all.py does):
python products/quiz_bundle.py -> products/out/quiz-bundle/quiz-bundle.pdf, info.json

The bundle is one US Letter PDF: a shared cover page with the contents, then every page of the
five packs in order. Page, round and question counts come from the built packs; the build stops
if a pack PDF does not match its info.json.
"""
import json, tempfile
from pathlib import Path
from fpdf import FPDF
from pypdf import PdfReader, PdfWriter
from common import OUT, FONTS

TITLE = "Big Brain Quiz Bundle"
PRICE = 12.99
D = OUT / "quiz-bundle"
PARTS = [
    ("quiz-pack", "quiz-night.pdf", "Big Brain Quiz Night"),
    ("quiz-pack", "quiz-night-kids.pdf", "Kids & Family Quiz Night"),
    ("quiz-pack", "quiz-night-movies-tv.pdf", "Movie & TV Quiz Night"),
    ("quiz-pack", "quiz-night-sports.pdf", "Sports Quiz Night"),
    ("picture-pack", "picture-round-quiz.pdf", "Picture Round Quiz Night"),
]


def part_infos():
    quiz = {v["file"]: v for v in json.loads((OUT / "quiz-pack" / "info.json").read_text(encoding="utf-8"))["variants"]}
    picture = json.loads((OUT / "picture-pack" / "info.json").read_text(encoding="utf-8"))
    out = []
    for folder, fname, label in PARTS:
        meta = picture if folder == "picture-pack" else quiz.get(fname)
        if not meta or "error" in meta:
            raise SystemExit(f"{folder}/{fname}: no info.json entry for the bundle")
        pdf = OUT / folder / fname
        if not pdf.exists():
            raise SystemExit(f"{pdf} is missing: run python products/build_all.py first")
        pages = len(PdfReader(str(pdf)).pages)
        if pages != meta["pages"]:
            raise SystemExit(f"{folder}/{fname}: {pages} pages, info.json says {meta['pages']}")
        out.append({**meta, "label": label, "path": pdf, "pages": pages})
    return out


def cover_pdf(parts, path):
    pdf = FPDF(unit="in", format="letter")
    pdf.set_margins(0.9, 0.8, 0.9)
    pdf.set_auto_page_break(False)
    pdf.add_font("inter", "", str(FONTS / "Inter-SemiBold.otf"))
    pdf.add_font("inter", "B", str(FONTS / "Inter-Black.otf"))
    L = dict(new_x="LMARGIN", new_y="NEXT")
    nq = sum(p["questions"] for p in parts)
    nr = sum(p["rounds"] for p in parts)

    pdf.add_page()
    pdf.set_text_color(24, 33, 60)
    pdf.set_y(1.5); pdf.set_font("inter", "B", 38); pdf.multi_cell(0, 0.58, TITLE, align="C", **L)
    pdf.set_font("inter", "", 16); pdf.multi_cell(0, 0.3, "Five printable quiz packs in one PDF", align="C", **L)
    pdf.set_draw_color(245, 197, 66); pdf.set_line_width(0.06); pdf.line(3.55, 3.1, 4.95, 3.1)
    pdf.set_y(3.45); pdf.set_font("inter", "B", 15)
    pdf.multi_cell(0, 0.32, f"{nr} rounds  |  {nq} questions", align="C", **L)
    pdf.ln(0.65)

    pdf.set_text_color(36, 40, 48)
    for p in parts:
        pdf.set_font("inter", "B", 13)
        pdf.multi_cell(0, 0.34, p["label"], **L)
        pdf.set_font("inter", "", 11)
        pdf.multi_cell(0, 0.28, f"{p['rounds']} rounds, {p['questions']} questions, {p['pages']} pages", **L)
        pdf.ln(0.24)

    pdf.set_y(9.55); pdf.set_font("inter", "", 11); pdf.set_text_color(60, 64, 72)
    pdf.multi_cell(0, 0.28, "Each pack has its own how-to-play page, answer sheet and answer key.", align="C", **L)
    pdf.multi_cell(0, 0.28, "US Letter PDF. Print at home or show the picture rounds on a TV.", align="C", **L)
    pdf.output(str(path))


def build():
    parts = part_infos()
    D.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        cover = Path(tmp) / "cover.pdf"
        cover_pdf(parts, cover)
        cover_pages = len(PdfReader(str(cover)).pages)
        writer = PdfWriter()
        writer.append(str(cover))
        start = cover_pages + 1
        entries = []
        for p in parts:
            entries.append({k: p[k] for k in ("label", "rounds", "questions", "pages")} |
                           {"file": p["path"].name, "start_page": start})
            writer.append(str(p["path"]))
            start += p["pages"]
        fname = "quiz-bundle.pdf"
        with open(D / fname, "wb") as f:
            writer.write(f)
    total = cover_pages + sum(p["pages"] for p in parts)
    if len(PdfReader(str(D / fname)).pages) != total:
        raise SystemExit("quiz bundle: page count changed while writing")
    info = {"title": TITLE, "file": fname, "price_usd": PRICE, "pages": total, "cover_pages": cover_pages,
            "rounds": sum(p["rounds"] for p in parts), "questions": sum(p["questions"] for p in parts),
            "packs": len(parts), "parts": entries}
    (D / "info.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    return info


if __name__ == "__main__":
    print(build())
