"""KDP paperback #2: "Why Does That Happen?" (6x9 interior PDF + full wrap cover PDF).

Different content from book 1 (fact_book.py uses scripts/facts): Part 1 = the long "explained" scripts
(scripts/longform_explained, one story per chapter with its sections), Part 2 = the psychology study stories
(scripts/facts_psych). Lines already printed in book 1 are dropped, so KDP sees no near-duplicate.
Own colours (deep teal + coral). Launch 2027-07-11 (KDP needs 18); this builds the stockpile.
Run: python products/fact_book2.py  ->  products/out/fact-book-2/interior.pdf, cover.pdf, info.json
"""
import glob, json, re
from pathlib import Path
import fact_book as fb
from common import ROOT, OUT, FONTS, clean, load_facts

TITLE = "Why Does That Happen?"
SUB = "{n} True Stories About Your Brain, Your Body and the World Around You, Explained"
D = OUT / "fact-book-2"
BG, ACCENT = (8, 52, 58), (255, 112, 90)
BLURB = ("Why does time speed up as you get older? Can your brain remember something that never happened? "
         "What does your body do when you stop eating? {n} true stories, each one explained from the first clue "
         "to the last surprise. Every story is checked against the studies and sources listed with it.")
PART1, PART2 = "Part 1: Explained", "Part 2: Your Brain Is Lying to You"


def _key(t):
    return re.sub(r"[^a-z0-9]", "", t.lower())[:45]


def load():
    """[(part, [story])]; story = {title, hook, sections: [(heading, [paragraph])], sources}."""
    seen = {_key(t) for g in load_facts().values() for e in g for t in e["body"]}  # book 1 lines
    titles, parts = set(), []
    for part, pat in [(PART1, "longform_explained/*/*.json"), (PART2, "facts_psych/*/*.json")]:
        stories = []
        for f in sorted(glob.glob(str(ROOT / "scripts" / pat))):
            d = json.loads(Path(f).read_text(encoding="utf-8"))
            title = clean(d.get("title"))
            if not title or title.lower() in titles:
                continue
            titles.add(title.lower())
            raw = d.get("chapters") or [{"heading": "", "lines": d.get("lines", [])}]
            sections = []
            for ch in raw:
                sents = []
                for l in ch.get("lines", []):
                    t = clean(l.get("text") if isinstance(l, dict) else l)
                    if t and _key(t) not in seen:
                        seen.add(_key(t)); sents.append(t)
                paras = [" ".join(sents[i:i + 4]) for i in range(0, len(sents), 4)]  # ~4 spoken lines = 1 paragraph
                if paras:
                    sections.append((clean(ch.get("heading")), paras))
            if sum(len(p.split(". ")) for _, ps in sections for p in ps) < 2:
                continue
            src = d.get("sources") or ([d["source"]] if d.get("source") else [])
            stories.append({"title": title, "hook": clean(d.get("hook")), "sections": sections,
                            "sources": [clean(s) for s in src if clean(s)]})
        parts.append((part, stories))
    return parts


def interior(parts):
    n = sum(len(s) for _, s in parts)
    pdf = fb.Book(unit="in", format=(6, 9))
    pdf.set_margins(0.75, 0.75, 0.75)
    pdf.set_auto_page_break(True, 0.8)
    pdf.add_font("inter", "", str(FONTS / "Inter-SemiBold.otf"))
    pdf.add_font("inter", "B", str(FONTS / "Inter-Black.otf"))
    pdf.add_page(); pdf.set_y(2.6)
    pdf.set_font("inter", "B", 24); pdf.multi_cell(0, 0.42, TITLE, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(0.2); pdf.set_font("inter", "", 11); pdf.multi_cell(0, 0.22, SUB.format(n=n), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_y(7.4); pdf.multi_cell(0, 0.2, fb.AUTHOR, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.add_page(); pdf.set_y(6.6); pdf.set_font("inter", "", 7.5); pdf.set_text_color(90)
    pdf.multi_cell(0, 0.16, f"{TITLE}\nCopyright 2027 {fb.AUTHOR}. All rights reserved.\n"
                   "No part of this book may be reproduced without permission, except short quotes in reviews.\n"
                   "Facts are checked against the sources listed with each story. Numbers are rounded.", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0)
    pdf.add_page(); pdf.set_font("inter", "B", 16); pdf.cell(0, 0.4, "Contents", new_x="LMARGIN", new_y="NEXT")
    toc_y, toc_page = pdf.get_y(), pdf.page_no()
    toc_lines = sum(1 + len(s) for _, s in parts)
    for _ in range(max(0, -(-(toc_lines - 22) // 24))):  # extra contents pages (page 3 fits ~24 lines, the rest ~26)
        pdf.add_page()
    starts = []
    for part, stories in parts:
        if not stories:
            continue
        if pdf.page_no() % 2:  # parts start on a right-hand (odd) page
            pdf.add_page()
        pdf.add_page(); starts.append((part, pdf.page_no(), True))
        pdf.set_y(3.4); pdf.set_font("inter", "B", 22); pdf.multi_cell(0, 0.4, part, align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("inter", "", 10); pdf.multi_cell(0, 0.25, f"{len(stories)} stories", align="C", new_x="LMARGIN", new_y="NEXT")
        long_form = part == PART1
        for i, s in enumerate(stories):
            if long_form or i == 0 or pdf.get_y() > 5.6:
                pdf.add_page()
            else:
                pdf.ln(0.3)
            starts.append((s["title"], pdf.page_no(), False))
            pdf.set_font("inter", "B", 16 if long_form else 13)
            pdf.multi_cell(0, 0.3 if long_form else 0.24, s["title"], new_x="LMARGIN", new_y="NEXT")
            if s["hook"]:
                pdf.ln(0.08); pdf.set_font("inter", "B", 10); pdf.multi_cell(0, 0.2, s["hook"], new_x="LMARGIN", new_y="NEXT")
            for head, paras in s["sections"]:
                if head and long_form:
                    if pdf.get_y() > 7.4:
                        pdf.add_page()
                    pdf.ln(0.18); pdf.set_font("inter", "B", 11.5); pdf.multi_cell(0, 0.22, head, new_x="LMARGIN", new_y="NEXT")
                pdf.ln(0.06); pdf.set_font("inter", "", 10)
                for p in paras:
                    pdf.multi_cell(0, 0.2, p, new_x="LMARGIN", new_y="NEXT"); pdf.ln(0.08)
            if s["sources"]:
                pdf.ln(0.06); pdf.set_font("inter", "", 7.5); pdf.set_text_color(110)
                pdf.multi_cell(0, 0.15, "Sources: " + "; ".join(s["sources"]), new_x="LMARGIN", new_y="NEXT")
                pdf.set_text_color(0)
    assert all(p % 2 for _, p, is_part in starts if is_part), starts  # right-hand pages
    while pdf.page_no() % 2:
        pdf.add_page()
    last = len(pdf.pages)
    pdf.set_auto_page_break(False)
    pdf.page = toc_page; pdf.set_y(toc_y)
    for label, p, is_part in starts:
        if pdf.get_y() > 8.0:
            pdf.page += 1; pdf.set_y(0.75)
        pdf.set_font("inter", "B" if is_part else "", 10.5 if is_part else 9.5)
        if is_part:
            pdf.ln(0.08)
        txt = label if len(label) <= 52 else label[:50].rstrip() + "..."
        pdf.cell(4.0, 0.27, ("" if is_part else "   ") + txt); pdf.cell(0.5, 0.27, str(p), align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.page = last
    D.mkdir(parents=True, exist_ok=True)
    pdf.output(str(D / "interior.pdf"))
    return n, len(pdf.pages)


def main():
    parts = load()
    n, pages = interior(parts)
    fb.TITLE, fb.SUB, fb.D, fb.BG, fb.ACCENT, fb.BLURB = TITLE, SUB, D, BG, ACCENT, BLURB  # same cover code, own look
    w, h = fb.cover(n, pages)
    words = sum(len(p.split()) for _, st in parts for s in st for _, ps in s["sections"] for p in ps)
    info = {"title": TITLE, "subtitle": SUB.format(n=n), "author": fb.AUTHOR, "stories": n, "words": words,
            "parts": {p: len(s) for p, s in parts}, "pages": pages, "trim": "6x9", "paper": "white",
            "cover_px": [w, h], "price_usd": 10.99}
    (D / "info.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(info)


if __name__ == "__main__":
    main()
