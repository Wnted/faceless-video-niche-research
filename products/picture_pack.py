"""Payhip product: printable "Picture Round Quiz Night" (US Letter PDF), flags + real-or-fake flags + emoji movies.

Run: python products/picture_pack.py  ->  products/out/picture-pack/picture-round-quiz.pdf, info.json
Why: flag/emoji picture Shorts get ~1,000 avg views vs ~450 for text trivia, and competing Payhip trivia packs sell on
"incl. a picture round". Own content only: data/worksheet_packs.json picture packs (fact-checked by src/check_quiz.py),
assets/flags (national flags, public domain), colour emoji glyphs from Noto Color Emoji (OFL). No Open Trivia DB.
Rounds of 10 picture cards (2 x 5 grid, answer line under each), answer sheet, answer key that says WHY a flag is fake.
Fail soft: a round whose pictures cannot render (no emoji font, missing flag) is skipped, never a broken page.
"""
import json, random, sys, tempfile
from pathlib import Path
from fpdf import FPDF
from PIL import Image, ImageDraw
from common import OUT, FONTS, ROOT

TITLE = "Picture Round Quiz Night"
FLAGS = ROOT / "assets" / "flags"
NAMES = json.loads((FLAGS / "names.json").read_text(encoding="utf-8"))
# Pre-rendered fakes + emoji strips (committed), so products.yml (no numpy, no emoji font, and the bot cannot edit
# workflows) still builds every round. Missing files are rendered and saved when numpy / the emoji font exist.
CACHE = ROOT / "assets" / "picture_pack"
D = OUT / "picture-pack"
PER = 10
PRICE = 3.99
FAKE_SEED = "ws:{code}:{kind}"   # same seed as src/worksheet.flag_img, so the fakes match the Shorts' answers
# 20 flags not in the flags_by_sight pack (all in assets/flags/names.json), for two harder bonus rounds
EXTRA_FLAGS = [("Flags of Europe", ["pt", "be", "at", "no", "dk", "fi", "pl", "hr", "hu", "ro"]),
               ("Flags of the World", ["nz", "za", "cl", "co", "eg", "il", "sa", "th", "ph", "cu"])]
LVL = {"easy": 0, "medium": 1, "hard": 2}


def packs():
    d = json.loads((ROOT / "data" / "worksheet_packs.json").read_text(encoding="utf-8"))
    return {p["id"]: p for p in d["packs"]}


def flag_png(code, kind=None):
    """Flag at native aspect (300 px wide source), or a deterministic fake + the reason it is fake."""
    nat = Image.open(FLAGS / f"{code}.png").size
    if not kind:
        return Image.open(FLAGS / f"{code}.png").convert("RGB"), None
    c, meta = CACHE / f"fake_{code}_{kind}.png", CACHE / "fakes.json"
    reasons = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
    if c.exists() and f"{code}:{kind}" in reasons:
        return Image.open(c).convert("RGB"), reasons[f"{code}:{kind}"]
    import flags as F
    alt, detail = F.alter(code, kind, random.Random(FAKE_SEED.format(code=code, kind=kind)))
    if alt is None:
        raise ValueError(f"cannot make a {kind} fake of {code}")
    reason = {"mirror": "it is mirrored", "vflip": "it is upside down"}.get(kind) or (detail or "it was changed")
    alt = alt.resize(nat, Image.LANCZOS)
    CACHE.mkdir(parents=True, exist_ok=True); alt.save(c, optimize=True)
    meta.write_text(json.dumps({**reasons, f"{code}:{kind}": reason}, indent=1, sort_keys=True), encoding="utf-8")
    return alt, reason


def emoji_png(text, px=160):
    c = CACHE / ("emoji_" + "-".join(f"{ord(ch):x}" for ch in text) + f"_{px}.png")
    if c.exists():
        return Image.open(c).convert("RGB")
    import quiz_formats as QF
    if QF.emoji_font() is None:
        raise ValueError("no colour emoji font (apt install fonts-noto-color-emoji)")
    ims = [QF.emoji_img(ch, px) for ch in text if ch not in "\ufe0f\u200d"]
    if not ims or any(i is None for i in ims):
        raise ValueError(f"missing emoji glyph in {text!r}")
    gap = px // 6
    out = Image.new("RGB", (sum(i.width for i in ims) + gap * (len(ims) - 1), px), (255, 255, 255))
    x = 0
    for i in ims:
        out.paste(i, (x, (px - i.height) // 2), i); x += i.width + gap
    CACHE.mkdir(parents=True, exist_ok=True); out.save(c, optimize=True)
    return out


def bordered(im):
    out = Image.new("RGB", (im.width + 4, im.height + 4), (60, 64, 84)); out.paste(im, (2, 2)); return out


def rounds():
    """[(name, how_to, [(img, answer, note), ...][, labels])], easy -> hard inside each pack. A section that cannot
    render (no emoji font, missing flag) is skipped on its own; the rest of the pack still builds."""
    P, out = packs(), []
    for sec in (flag_rounds, fake_rounds, emoji_rounds):
        try:
            out += sec(P)
        except Exception as e:
            print(f"picture pack: {sec.__name__} skipped:", str(e)[:200])
    return out


def flag_rounds(P):
    out = []
    fl = sorted(P["flags_by_sight"]["questions"], key=lambda q: LVL.get(q["difficulty"], 1))
    for k, lab in enumerate(["Warm-up", "Challenge", "Expert"]):
        qs = fl[k * PER:(k + 1) * PER]
        if len(qs) == PER:
            out.append((f"Flags: {lab}", "Name the country for each flag.",
                        [(bordered(flag_png(q["img"]["flag"])[0]), q["a"], "") for q in qs]))
    for name, codes in EXTRA_FLAGS:
        out.append((name, "Name the country for each flag.",
                    [(bordered(flag_png(c)[0]), NAMES[c], "") for c in codes]))
    return out


def fake_rounds(P):
    out = []
    rf = P["real_or_fake_flags"]["questions"]
    real = [q for q in rf if not q["img"].get("fake")]; fake = [q for q in rf if q["img"].get("fake")]
    for k in range(2):  # 5 real + 5 fake per round, order shuffled with a fixed seed
        qs = real[k * 5:(k + 1) * 5] + fake[k * 5:(k + 1) * 5]
        if len(qs) < PER:
            continue
        random.Random(20 + k).shuffle(qs)
        rows = []
        for q in qs:
            im, why = flag_png(q["img"]["flag"], q["img"].get("fake"))
            label = q["q"].split(":")[0]
            rows.append((bordered(im), q["a"].split(" - ")[0], f"{label}" + (f": {why}" if why else "")))
        out.append((f"Real or Fake Flags {k + 1}", "Each flag is labelled with its country. Write REAL or FAKE.",
                    rows, [q["q"].split(":")[0] for q in qs]))
    return out


def emoji_rounds(P):
    out = []
    em = sorted(P["emoji_movies"]["questions"], key=lambda q: LVL.get(q["difficulty"], 1))
    for k in range(len(em) // PER):
        qs = em[k * PER:(k + 1) * PER]
        out.append((f"Emoji Movies {k + 1}", "Guess the movie from the emojis.",
                    [(emoji_png(q["img"]["emoji"]), q["a"], "") for q in qs]))
    return out


def build(rs, fname="picture-round-quiz.pdf"):
    pdf = FPDF(unit="in", format="letter")
    pdf.set_margins(0.75, 0.6, 0.75)
    pdf.set_auto_page_break(False)
    pdf.add_font("inter", "", str(FONTS / "Inter-SemiBold.otf"))
    pdf.add_font("inter", "B", str(FONTS / "Inter-Black.otf"))
    L = dict(new_x="LMARGIN", new_y="NEXT")
    tmp = Path(tempfile.mkdtemp())
    nq = sum(len(r[2]) for r in rs)

    pdf.add_page(); pdf.set_y(3.0); pdf.set_font("inter", "B", 40); pdf.multi_cell(0, 0.6, TITLE, align="C", **L)
    pdf.set_font("inter", "", 15)
    pdf.multi_cell(0, 0.3, f"{len(rs)} picture rounds, {nq} questions\nFlags, real-or-fake flags and emoji movies.\n"
                   "Print it, split into teams, play. Answer key at the back.", align="C", **L)
    pdf.add_page(); pdf.set_font("inter", "B", 20); pdf.cell(0, 0.5, "How to play", **L)
    pdf.set_font("inter", "", 12)
    for t in ["1. Print one copy of each round per team (or show the page on a TV).",
              "2. Teams write their answer on the line under each picture, or on the answer sheet.",
              "3. Swap sheets, read the answers from the key, 1 point per correct answer.",
              "4. Real or Fake rounds: the fakes are mirrored, upside down or have one colour or detail changed.",
              "5. Highest score after all rounds wins. Tie? First team to name the only non-rectangular national "
              "flag (Nepal)."]:
        pdf.multi_cell(0, 0.28, t, **L); pdf.ln(0.08)

    cw, ch, top = 3.4, 1.78, 1.35   # card grid: 2 columns x 5 rows
    for n, r in enumerate(rs, 1):
        name, how, rows = r[0], r[1], r[2]
        labels = r[3] if len(r) > 3 else None
        pdf.add_page(); pdf.set_font("inter", "B", 24); pdf.cell(0, 0.45, f"Round {n}: {name}", **L)
        pdf.set_font("inter", "", 12); pdf.cell(0, 0.3, how, **L)
        for i, (im, _, _) in enumerate(rows):
            col, row = i % 2, i // 2
            x, y = 0.75 + col * (cw + 0.1), top + row * ch
            p = tmp / f"r{n}_{i}.png"; im.save(p)
            bw, bh = 2.1, 1.05
            k = min(bw / im.width, bh / im.height); w, h = im.width * k, im.height * k
            pdf.set_font("inter", "B", 16); pdf.set_xy(x, y + 0.05); pdf.cell(0.4, 0.35, f"{i + 1}.")
            pdf.image(str(p), x=x + 0.45 + (bw - w) / 2, y=y + 0.05 + (bh - h) / 2, w=w, h=h)
            if labels:
                pdf.set_font("inter", "", 11); pdf.set_xy(x + 0.45, y + 1.12); pdf.cell(bw, 0.2, labels[i], align="C")
            pdf.set_draw_color(120, 120, 120); pdf.line(x + 0.45, y + 1.6, x + 0.45 + 2.6, y + 1.6)

    pdf.add_page(); pdf.set_font("inter", "B", 22); pdf.cell(0, 0.5, "Answer sheet", **L)
    pdf.set_font("inter", "", 12); pdf.cell(0, 0.4, "Team: ________________________    Round: ____", **L); pdf.ln(0.2)
    for i in range(1, PER + 1):
        pdf.cell(0, 0.55, f"{i}.  ______________________________________________", **L)
    pdf.cell(0, 0.6, "Score: ____ / 10", **L)

    pdf.add_page(); pdf.set_font("inter", "B", 22); pdf.cell(0, 0.5, "Answer key", **L)
    for n, r in enumerate(rs, 1):
        if pdf.get_y() > 8.2:
            pdf.add_page()
        pdf.set_font("inter", "B", 13); pdf.cell(0, 0.35, f"Round {n}: {r[0]}", **L)
        pdf.set_font("inter", "", 10)
        for i, (_, a, note) in enumerate(r[2], 1):
            pdf.multi_cell(0, 0.2, f"{i}. {a}" + (f"  ({note})" if note else ""), **L)
        pdf.ln(0.12)
    D.mkdir(parents=True, exist_ok=True)
    pdf.output(str(D / fname))
    return {"title": TITLE, "file": fname, "rounds": len(rs), "questions": nq, "pages": len(pdf.pages),
            "price_usd": PRICE, "round_names": [r[0] for r in rs]}


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "src"))
    try:
        rs = rounds()
        info = build(rs) if rs else {"error": "no round rendered"}
    except Exception as e:  # never blocks the other products in build_all
        info = {"error": str(e)[:300]}
    D.mkdir(parents=True, exist_ok=True)
    (D / "info.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(info)
