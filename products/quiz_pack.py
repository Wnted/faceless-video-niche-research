"""Payhip/Gumroad product: printable quiz night pack (US Letter PDF) from src/quiz_bank.py.

Run: python products/quiz_pack.py  ->  products/out/quiz-pack/quiz-night.pdf (+ kids, movies-tv, sports), info.json
Two variants for a Payhip price test: adult pack ($4.99) and "Kids & Family" (8 rounds, $3.99: the rounds of
kids_bank.py, only in this pack, + easy rounds from the bank). "Opposite of hot?" lists are left out: they are filler.
Rounds of 10, one page per round, a blank answer sheet, answer key with short explanations at the back.
"""
import json, random, tempfile
from pathlib import Path
from fpdf import FPDF
from common import OUT, FONTS
import quiz_bank as B
from kids_bank import KIDS_ROUNDS
from theme_bank import MOVIE_ROUNDS, SPORTS_ROUNDS
from holiday_bank import HOLIDAY_ROUNDS

TITLE = "Big Brain Quiz Night"
HOLIDAY_TITLE = "Holiday & Family Quiz Night"
HOLIDAY_FLAGS = [("jp", "Japan"), ("ca", "Canada"), ("br", "Brazil"), ("in", "India"), ("mx", "Mexico"),
                 ("au", "Australia"), ("se", "Sweden"), ("ch", "Switzerland"), ("gr", "Greece"), ("kr", "South Korea")]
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


def holiday_rounds():
    return list(HOLIDAY_ROUNDS)


def holiday_picture_round():
    from picture_pack import bordered, flag_png
    rows = [(bordered(flag_png(code)[0]), name, "") for code, name in HOLIDAY_FLAGS]
    return ("Flags of the World", "Name the country for each flag.", rows)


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


def build_holiday(rs=None, fname="quiz-night-holiday.pdf", price=4.99):
    """6 themed text rounds + 1 picture round, host guide, answer sheet, team score sheet and answer key."""
    rs = list(rs or holiday_rounds())
    pic_name, pic_how, pic_rows = holiday_picture_round()
    n_rounds = len(rs) + 1
    nq = sum(len(qs) for _, qs in rs) + len(pic_rows)
    pdf = FPDF(unit="in", format="letter")
    pdf.set_margins(0.9, 0.8, 0.9)
    pdf.set_auto_page_break(True, 0.8)
    pdf.add_font("inter", "", str(FONTS / "Inter-SemiBold.otf"))
    pdf.add_font("inter", "B", str(FONTS / "Inter-Black.otf"))
    L = dict(new_x="LMARGIN", new_y="NEXT")

    pdf.add_page(); pdf.set_y(2.8); pdf.set_font("inter", "B", 36); pdf.multi_cell(0, 0.56, HOLIDAY_TITLE, align="C", **L)
    pdf.set_font("inter", "", 15)
    pdf.multi_cell(0, 0.3, f"{n_rounds} ready-to-play rounds, {nq} questions\n"
                   "Six themed rounds and a picture round. Host guide, score sheet and answer key at the back.",
                   align="C", **L)
    pdf.add_page(); pdf.set_font("inter", "B", 20); pdf.cell(0, 0.5, "How to play", **L)
    pdf.set_font("inter", "", 12)
    for t in ["1. Split into teams of 2 to 5 and give each team an answer sheet and a team score sheet.",
              "2. The quizmaster reads one round (10 questions). Teams write their answers.",
              "3. Show the picture round page on a TV or print one copy per team.",
              "4. Swap sheets, read the answers from the key, 1 point per correct answer. Write each team's score on the score sheet.",
              "5. Highest score after all rounds wins. Tie? Closest guess to the year the first modern Olympic Games were held (1896)."]:
        pdf.multi_cell(0, 0.28, t, **L); pdf.ln(0.08)

    for n, (name, qs) in enumerate(rs, 1):
        pdf.add_page(); pdf.set_font("inter", "B", 24); pdf.cell(0, 0.5, f"Round {n}: {name}", **L); pdf.ln(0.15)
        pdf.set_font("inter", "", 14)
        for i, (q, _, _) in enumerate(qs, 1):
            pdf.multi_cell(0, 0.3, f"{i}. {q}", **L); pdf.ln(0.18)

    pdf.set_auto_page_break(False)
    pdf.add_page(); pdf.set_font("inter", "B", 24); pdf.cell(0, 0.45, f"Round {n_rounds}: {pic_name}", **L)
    pdf.set_font("inter", "", 12); pdf.cell(0, 0.3, pic_how, **L)
    cw, ch, top = 3.4, 1.78, 1.7
    with tempfile.TemporaryDirectory() as tmp:
        for i, (im, _, _) in enumerate(pic_rows):
            col, row = i % 2, i // 2
            x, y = 0.75 + col * (cw + 0.1), top + row * ch
            p = Path(tmp) / f"r{i}.png"; im.save(p)
            bw, bh = 2.1, 1.05
            k = min(bw / im.width, bh / im.height); w, h = im.width * k, im.height * k
            pdf.set_font("inter", "B", 16); pdf.set_xy(x, y + 0.05); pdf.cell(0.4, 0.35, f"{i + 1}.")
            pdf.image(str(p), x=x + 0.45 + (bw - w) / 2, y=y + 0.05 + (bh - h) / 2, w=w, h=h)
            pdf.set_draw_color(120, 120, 120); pdf.line(x + 0.45, y + 1.6, x + 0.45 + 2.6, y + 1.6)
    pdf.set_auto_page_break(True, 0.8)

    pdf.add_page(); pdf.set_font("inter", "B", 22); pdf.cell(0, 0.5, "Answer sheet", **L)
    pdf.set_font("inter", "", 12); pdf.cell(0, 0.4, "Team: ________________________    Round: ____", **L); pdf.ln(0.2)
    for i in range(1, PER + 1):
        pdf.cell(0, 0.55, f"{i}.  ______________________________________________", **L)
    pdf.cell(0, 0.6, "Score: ____ / 10", **L)

    pdf.add_page(); pdf.set_font("inter", "B", 22); pdf.cell(0, 0.5, "Team score sheet", **L); pdf.ln(0.15)
    pdf.set_font("inter", "", 10)
    headers = ["Team"] + [str(i) for i in range(1, len(rs) + 1)] + ["Picture", "Total"]
    widths = [1.4] + [0.5] * len(rs) + [0.9, 0.8]
    for h, w in zip(headers, widths):
        pdf.cell(w, 0.36, h, border=1, align="C")
    pdf.ln(0.36)
    for team in range(1, 9):
        for j, w in enumerate(widths):
            pdf.cell(w, 0.5, str(team) if j == 0 else "", border=1, align="C")
        pdf.ln(0.5)

    pdf.add_page(); pdf.set_font("inter", "B", 22); pdf.cell(0, 0.5, "Answer key", **L)
    for n, (name, qs) in enumerate(rs, 1):
        pdf.set_font("inter", "", 10)
        lines = sum(1 + int(pdf.get_string_width(f"{i}. {a}  ({why})") / 6.6) for i, (_, a, why) in enumerate(qs, 1))
        if pdf.get_y() + 0.35 + 0.2 * lines > 10.15:
            pdf.add_page()
        pdf.set_font("inter", "B", 13); pdf.cell(0, 0.35, f"Round {n}: {name}", **L)
        pdf.set_font("inter", "", 10)
        for i, (_, a, why) in enumerate(qs, 1):
            pdf.multi_cell(0, 0.2, f"{i}. {a}" + (f"  ({why})" if why else ""), **L)
        pdf.ln(0.12)
    if pdf.get_y() + 2.6 > 10.15:
        pdf.add_page()
    pdf.set_font("inter", "B", 13); pdf.cell(0, 0.35, f"Round {n_rounds}: {pic_name}", **L)
    pdf.set_font("inter", "", 10)
    for i, (_, a, note) in enumerate(pic_rows, 1):
        pdf.multi_cell(0, 0.2, f"{i}. {a}" + (f"  ({note})" if note else ""), **L)

    D.mkdir(parents=True, exist_ok=True)
    pdf.output(str(D / fname))
    return {"title": HOLIDAY_TITLE, "file": fname, "rounds": n_rounds, "questions": nq, "pages": len(pdf.pages),
            "price_usd": price, "round_names": [r[0] for r in rs] + [pic_name]}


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
    try:
        info.setdefault("variants", []).append(build_holiday())
    except Exception as e:
        print("holiday pack skipped:", e)
    (D / "info.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(info)
