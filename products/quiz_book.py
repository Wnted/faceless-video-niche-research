"""KDP paperback: "Only 1% Can Pass" trivia test book (6x9 interior PDF + full wrap cover PDF).

Run: python products/quiz_book.py  ->  products/out/quiz-book/interior.pdf, cover.pdf, info.json
Content: the text packs of data/worksheet_packs.json (original questions, adversarially fact-checked 2026-12-19, the
same "Only true X can pass" tests the quiz Shorts use). One pack = one test of 18 questions, easy -> hard, two pages
with write-in lines and a score box; all answers at the back. Picture packs are left out (black-and-white interior),
and so is the kids-level Opposites pack. Q&A format, so KDP sees nothing in common with either fact book.
KDP: 6x9, white paper, no bleed, margins 0.75 in; cover via fact_book.cover with its own colours.
"""
import json
from common import OUT, FONTS, ROOT
import fact_book as fb

TITLE = "Only 1% Can Pass"
SUB = "{n} Trivia Questions in {t} Tests, From Easy to Genius. How Many Can You Pass?"
D = OUT / "quiz-book"
BG, ACCENT = (44, 16, 84), (163, 230, 53)  # deep purple + lime: different from both fact books
SKIP = {"opposites"}
LVL = {"easy": 0, "medium": 1, "hard": 2}
TIERS = [(0.95, "Top 1%"), (0.8, "Genius"), (0.6, "Brainiac"), (0.4, "Smart"), (0, "Rookie")]
L = dict(new_x="LMARGIN", new_y="NEXT")


def tests():
    d = json.loads((ROOT / "data" / "worksheet_packs.json").read_text(encoding="utf-8"))
    out = []
    for p in d["packs"]:
        if p["id"] in SKIP or any(q.get("img") for q in p["questions"]):
            continue
        qs = sorted(p["questions"], key=lambda q: LVL.get(q.get("difficulty"), 1))  # stable: pack order inside a level
        out.append((p["name"], [(q["q"], q["a"], q.get("difficulty", "medium")) for q in qs]))
    return out


def interior(ts):
    n = sum(len(qs) for _, qs in ts)
    pdf = fb.Book(unit="in", format=(6, 9))
    pdf.set_margins(0.75, 0.75, 0.75)
    pdf.set_auto_page_break(False)
    pdf.add_font("inter", "", str(FONTS / "Inter-SemiBold.otf"))
    pdf.add_font("inter", "B", str(FONTS / "Inter-Black.otf"))

    # 1 title, 2 copyright, 3 contents, 4 how to play
    pdf.add_page(); pdf.set_y(2.6); pdf.set_font("inter", "B", 28); pdf.multi_cell(0, 0.5, TITLE, align="C", **L)
    pdf.ln(0.2); pdf.set_font("inter", "", 11); pdf.multi_cell(0, 0.22, SUB.format(n=n, t=len(ts)), align="C", **L)
    pdf.set_y(7.4); pdf.multi_cell(0, 0.2, fb.AUTHOR, align="C", **L)
    pdf.add_page(); pdf.set_y(6.6); pdf.set_font("inter", "", 7.5); pdf.set_text_color(90)
    pdf.multi_cell(0, 0.16, f"{TITLE}\nCopyright 2027 {fb.AUTHOR}. All rights reserved.\n"
                   "No part of this book may be reproduced without permission, except short quotes in reviews.\n"
                   "Answers are checked against public sources at the time of writing.", **L)
    pdf.set_text_color(0)
    pdf.add_page(); pdf.set_font("inter", "B", 16); pdf.cell(0, 0.4, "Contents", **L)
    toc_y = pdf.get_y()
    pdf.add_page(); pdf.set_font("inter", "B", 16); pdf.cell(0, 0.45, "How it works", **L)
    pdf.set_font("inter", "", 10.5)
    for t in [f"There are {len(ts)} tests. Each has {len(ts[0][1])} questions that start easy and end hard.",
              "Write your answer on the line, then check the answers at the back of the book.",
              "Score 1 point per correct answer and write it in the score box.",
              "Rookie, Smart, Brainiac, Genius or Top 1%: the score box tells you where you land.",
              "Play alone, read them out on a road trip, or race a friend: who passes more tests?"]:
        pdf.multi_cell(0, 0.22, t, **L); pdf.ln(0.12)

    starts = {}
    for k, (name, qs) in enumerate(ts, 1):
        if pdf.page_no() % 2 == 0:  # each test starts on a left-hand (even) page, so both pages face each other
            pdf.add_page()
        pdf.add_page(); starts[name] = pdf.page_no()
        pdf.set_font("inter", "B", 18); pdf.multi_cell(0, 0.34, f"Test {k}: {name}", **L)
        pdf.set_font("inter", "", 9); pdf.set_text_color(90)
        pdf.cell(0, 0.24, f"{len(qs)} questions. Easy first, hardest last. Pass mark: {round(0.6 * len(qs))}.", **L)
        pdf.set_text_color(0); pdf.ln(0.1)
        half = (len(qs) + 1) // 2
        for i, (q, _, lvl) in enumerate(qs, 1):
            if i == half + 1:
                pdf.add_page(); pdf.set_font("inter", "B", 12); pdf.cell(0, 0.3, f"Test {k}: {name} (continued)", **L)
                pdf.ln(0.1)
            pdf.set_font("inter", "B", 11); pdf.multi_cell(0, 0.22, f"{i}. {q}", **L)
            y = pdf.get_y() + 0.3
            pdf.set_draw_color(150, 150, 150); pdf.line(1.0, y, 5.25, y); pdf.set_y(y + 0.18)
        pdf.ln(0.1); pdf.set_draw_color(0); x, y = pdf.get_x(), pdf.get_y()
        pdf.rect(x, y, 4.5, 0.62); pdf.set_xy(x + 0.12, y + 0.06); pdf.set_font("inter", "B", 11)
        pdf.cell(0, 0.24, f"Score: ______ / {len(qs)}", **L); pdf.set_x(x + 0.12); pdf.set_font("inter", "", 8)
        cuts = []
        for frac, lab in TIERS:
            cuts.append(f"{lab} {max(0, round(frac * len(qs)))}+" if frac else f"{lab} 0+")
        pdf.cell(0, 0.22, "  ·  ".join(reversed(cuts)), **L)

    if pdf.page_no() % 2 == 0:
        pdf.add_page()
    pdf.add_page(); ans = pdf.page_no()
    pdf.set_font("inter", "B", 20); pdf.cell(0, 0.5, "Answers", **L)
    for k, (name, qs) in enumerate(ts, 1):
        need = 0.32 + 0.17 * len(qs)
        if pdf.get_y() + need > 8.3:
            pdf.add_page()
        pdf.set_font("inter", "B", 11); pdf.cell(0, 0.3, f"Test {k}: {name}", **L)
        pdf.set_font("inter", "", 8.5)
        for i, (_, a, _) in enumerate(qs, 1):
            pdf.cell(0, 0.17, f"{i}. {a}", **L)
        pdf.ln(0.08)
    while pdf.page_no() % 2 or pdf.page_no() < 24:  # even page count, KDP minimum 24
        pdf.add_page()
    pdf.page = 3; pdf.set_y(toc_y); pdf.set_font("inter", "", 9.5)
    for k, (name, p) in enumerate(starts.items(), 1):
        pdf.cell(4.0, 0.235, f"Test {k}: {name}"); pdf.cell(0.5, 0.235, str(p), align="R", **L)
    pdf.cell(4.0, 0.235, "Answers"); pdf.cell(0.5, 0.235, str(ans), align="R", **L)
    pdf.page = len(pdf.pages)
    D.mkdir(parents=True, exist_ok=True)
    pdf.output(str(D / "interior.pdf"))
    return n, len(pdf.pages)


if __name__ == "__main__":
    ts = tests()
    n, pages = interior(ts)
    sub = SUB.format(n=n, t=len(ts))
    blurb = (f"Think you are smart? {len(ts)} tests on history, science, space, sport, music, movies, the Bible and "
             f"more. {n} questions, each test going from easy to genius. Score yourself, beat your friends, "
             "and find out if you are in the top 1%.")
    fb.TITLE, fb.SUB, fb.D, fb.BG, fb.ACCENT, fb.BLURB = TITLE, sub.replace("{", "{{").replace("}", "}}"), D, BG, ACCENT, blurb
    w, h = fb.cover(n, pages)
    info = {"title": TITLE, "subtitle": sub, "author": fb.AUTHOR, "tests": len(ts), "questions": n, "pages": pages,
            "trim": "6x9", "paper": "white", "cover_px": [w, h], "price_usd": 9.99}
    (D / "info.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(info)
