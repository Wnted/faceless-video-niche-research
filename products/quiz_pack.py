"""Payhip/Gumroad product: printable quiz night pack (US Letter PDF) from src/quiz_bank.py.

Run: python products/quiz_pack.py  ->  products/out/quiz-pack/quiz-night.pdf, info.json
Rounds of 10, one page per round, a blank answer sheet, answer key with short explanations at the back.
"""
import json, random
from fpdf import FPDF
from common import OUT, FONTS
import quiz_bank as B

TITLE = "Big Brain Quiz Night"
D = OUT / "quiz-pack"
PER = 10


def rounds():
    rnd = random.Random(7)  # stable output between builds
    out = []
    tot = list(B.THIS_OR_THAT)
    for i in range(0, len(tot) - PER + 1, PER):
        qs = [(f"{q} {a} or {b}?", a if c == "a" else b, why) for q, a, b, c, why in tot[i:i + PER]]
        out.append(("This or That", qs))
    for cat, (tmpl, _, items) in B.LISTFILL.items():
        items = sorted(items, key=lambda x: ["easy", "medium", "hard"].index(x[2]) if x[2] in ("easy", "medium", "hard") else 1)
        for i in range(0, len(items) - PER + 1, PER):
            qs = [(tmpl.format(p=p), ans, "") for p, ans, _ in items[i:i + PER]]
            out.append((cat.title(), qs))
    rnd.shuffle(out)
    return out


def build():
    rs = rounds()
    pdf = FPDF(unit="in", format="letter")
    pdf.set_margins(0.9, 0.8, 0.9)
    pdf.set_auto_page_break(True, 0.8)
    pdf.add_font("inter", "", str(FONTS / "Inter-SemiBold.otf"))
    pdf.add_font("inter", "B", str(FONTS / "Inter-Black.otf"))
    L = dict(new_x="LMARGIN", new_y="NEXT")

    pdf.add_page(); pdf.set_y(3.2); pdf.set_font("inter", "B", 40); pdf.multi_cell(0, 0.6, TITLE, align="C", **L)
    pdf.set_font("inter", "", 15)
    pdf.multi_cell(0, 0.3, f"{len(rs)} ready-to-play rounds, {len(rs) * PER} questions\n"
                   "Print it, split into teams, play. Answer key at the back.", align="C", **L)
    pdf.add_page(); pdf.set_font("inter", "B", 20); pdf.cell(0, 0.5, "How to play", **L)
    pdf.set_font("inter", "", 12)
    for t in ["1. Split into teams of 2 to 5 and give each team an answer sheet.",
              "2. The quizmaster reads one round (10 questions). Teams write their answers.",
              "3. Swap sheets, read the answers from the key, 1 point per correct answer.",
              "4. Highest score after all rounds wins. Tie? Closest guess to the year the Eiffel Tower opened (1889)."]:
        pdf.multi_cell(0, 0.28, t, **L); pdf.ln(0.08)

    for n, (name, qs) in enumerate(rs, 1):
        pdf.add_page(); pdf.set_font("inter", "B", 24); pdf.cell(0, 0.5, f"Round {n}: {name}", **L); pdf.ln(0.15)
        pdf.set_font("inter", "", 14)
        for i, (q, _, _) in enumerate(qs, 1):
            pdf.multi_cell(0, 0.3, f"{i}. {q}", **L); pdf.ln(0.18)

    pdf.add_page(); pdf.set_font("inter", "B", 22); pdf.cell(0, 0.5, "Answer sheet", **L)
    pdf.set_font("inter", "", 12); pdf.cell(0, 0.4, "Team: ________________________    Round: ____", **L); pdf.ln(0.2)
    for i in range(1, PER + 1):
        pdf.cell(0, 0.55, f"{i}.  ______________________________________________", **L)
    pdf.cell(0, 0.6, "Score: ____ / 10", **L)

    pdf.add_page(); pdf.set_font("inter", "B", 22); pdf.cell(0, 0.5, "Answer key", **L)
    for n, (name, qs) in enumerate(rs, 1):
        if pdf.get_y() > 8.6:
            pdf.add_page()
        pdf.set_font("inter", "B", 13); pdf.cell(0, 0.35, f"Round {n}: {name}", **L)
        pdf.set_font("inter", "", 10)
        for i, (_, a, why) in enumerate(qs, 1):
            pdf.multi_cell(0, 0.2, f"{i}. {a}" + (f"  ({why})" if why else ""), **L)
        pdf.ln(0.12)
    D.mkdir(parents=True, exist_ok=True)
    pdf.output(str(D / "quiz-night.pdf"))
    info = {"title": TITLE, "rounds": len(rs), "questions": len(rs) * PER, "pages": len(pdf.pages), "price_usd": 4.99}
    (D / "info.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(info)


if __name__ == "__main__":
    build()
