"""Payhip/Gumroad product: printable quiz night pack (US Letter PDF) from src/quiz_bank.py.

Run: python products/quiz_pack.py  ->  products/out/quiz-pack/quiz-night.pdf (+ kids, movies-tv, sports), info.json
Two variants for a Payhip price test: adult pack ($4.99) and "Kids & Family" (8 rounds, $3.99: the rounds of
kids_bank.py, only in this pack, + easy rounds from the bank). "Opposite of hot?" lists are left out: they are filler.
Rounds of 10, one page per round, a blank answer sheet, answer key with short explanations at the back.
"""
import json, random
from fpdf import FPDF
from common import OUT, FONTS
import quiz_bank as B
from kids_bank import KIDS_ROUNDS
from theme_bank import MOVIE_ROUNDS, SPORTS_ROUNDS

TITLE = "Big Brain Quiz Night"
D = OUT / "quiz-pack"
PER = 10
FILLER = {"opposites"}


def rounds():
    rnd = random.Random(7)  # stable output between builds
    out = []
    tot = list(B.THIS_OR_THAT)
    for i in range(0, len(tot) - PER + 1, PER):
        qs = [(f"{q} {a} or {b}?", a if c == "a" else b, why) for q, a, b, c, why in tot[i:i + PER]]
        out.append(("This or That", qs))
    for cat, (tmpl, _, items) in B.LISTFILL.items():
        if cat in FILLER:
            continue
        items = sorted(items, key=lambda x: ["easy", "medium", "hard"].index(x[2]) if x[2] in ("easy", "medium", "hard") else 1)
        for i in range(0, len(items) - PER + 1, PER):
            qs = [(tmpl.format(p=p), ans, "") for p, ans, _ in items[i:i + PER]]
            out.append((cat.title(), qs))
    rnd.shuffle(out)
    return out


def kids_rounds():
    """8 rounds: the 6 kids-only rounds + the easiest baby animals and capitals from the bank."""
    out = list(KIDS_ROUNDS)
    lvl = {"easy": 0, "medium": 1, "hard": 2}
    for cat, n in (("baby animals", 1), ("capitals", 1)):
        tmpl, _, items = B.LISTFILL[cat]
        items = sorted(items, key=lambda x: lvl.get(x[2], 1))
        for k in range(n):
            out.append((cat.title(), [(tmpl.format(p=p), ans, "") for p, ans, _ in items[k * PER:(k + 1) * PER]]))
    random.Random(11).shuffle(out)
    return out[:8]


def build(rs=None, title=TITLE, fname="quiz-night.pdf", price=4.99, blurb="Print it, split into teams, play."):
    rs = rs or rounds()
    pdf = FPDF(unit="in", format="letter")
    pdf.set_margins(0.9, 0.8, 0.9)
    pdf.set_auto_page_break(True, 0.8)
    pdf.add_font("inter", "", str(FONTS / "Inter-SemiBold.otf"))
    pdf.add_font("inter", "B", str(FONTS / "Inter-Black.otf"))
    L = dict(new_x="LMARGIN", new_y="NEXT")

    pdf.add_page(); pdf.set_y(3.2); pdf.set_font("inter", "B", 40); pdf.multi_cell(0, 0.6, title, align="C", **L)
    pdf.set_font("inter", "", 15)
    pdf.multi_cell(0, 0.3, f"{len(rs)} ready-to-play rounds, {len(rs) * PER} questions\n"
                   f"{blurb} Answer key at the back.", align="C", **L)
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
        pdf.set_font("inter", "", 10)
        lines = sum(1 + int(pdf.get_string_width(f"{i}. {a}  ({why})") / 6.6) for i, (_, a, why) in enumerate(qs, 1))
        if pdf.get_y() + 0.35 + 0.2 * lines > 10.15:   # a round never runs over to the next page
            pdf.add_page()
        pdf.set_font("inter", "B", 13); pdf.cell(0, 0.35, f"Round {n}: {name}", **L)
        pdf.set_font("inter", "", 10)
        for i, (_, a, why) in enumerate(qs, 1):
            pdf.multi_cell(0, 0.2, f"{i}. {a}" + (f"  ({why})" if why else ""), **L)
        pdf.ln(0.12)
    D.mkdir(parents=True, exist_ok=True)
    pdf.output(str(D / fname))
    return {"title": title, "file": fname, "rounds": len(rs), "questions": len(rs) * PER, "pages": len(pdf.pages),
            "price_usd": price}


if __name__ == "__main__":
    info = build()
    try:  # price/variant test; never blocks the adult pack
        kids = build(kids_rounds(), "Big Brain Quiz Night: Kids & Family", "quiz-night-kids.pdf", 3.99,
                     "Easy and fun for ages 7 and up, play together as a family.")
        info = {**info, "variants": [dict(info), kids]}
    except Exception as e:
        print("kids pack skipped:", e)
    for rs, t, f, blurb in [  # quiz pack #2: themed packs, original questions (theme_bank.py)
            (MOVIE_ROUNDS, "Movie & TV Quiz Night", "quiz-night-movies-tv.pdf", "Films, shows, quotes and cartoons."),
            (SPORTS_ROUNDS, "Sports Quiz Night", "quiz-night-sports.pdf", "Football, Olympics, legends and rules.")]:
        try:
            info.setdefault("variants", [dict(info)]).append(build(list(rs), t, f, 4.99, blurb))
        except Exception as e:
            print(t, "skipped:", e)
    (D / "info.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(info)
