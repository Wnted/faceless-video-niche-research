"""Launch-day listing kit: every product's store listing in one place, so on 2027-07-11 a chat only copy-pastes.

Run after the builders (build_all.py does): python products/listings.py
 -> products/out/listings.json, products/out/listings-shirts.md and docs/listings.md (committed, regenerate when products change).
Every count and page number comes from the info.json a builder wrote, never from this file: the build has to run first.
`python products/listings.py --check` writes nothing and fails when docs/listings.md is not what the build gives
(tests/test_products.py and products/build_all.py use it).

KDP royalty math (Amazon.com, paperback, black ink, white paper; KDP help G201834340, checked 2026-12-19):
 royalty = rate x list price - printing cost; rate 60% at list >= $9.99, 50% below (since June 2025).
 Printing: regular trim (6x9): 24-108 pages $2.30 flat, 110-828 pages $1.00 + $0.012/page.
           large trim (8.5x11): 24-108 pages $2.84 flat, 110-828 pages $1.00 + $0.017/page.
 EUR/GBP prices are set for the .de/.co.uk stores; their royalty is shown by KDP's calculator at upload.
Payhip: free plan 5% fee + Stripe/PayPal processing (~2.9% + $0.30); Payhip collects US sales tax since 2026-07-01.
Category and keyword picks follow the patterns of top sellers in each category (searched 2026-12-19:
 "Large Print" + puzzle count + "for Adults and Seniors" in title/subtitle, themed word lists sell best).
"""
import json, sys
from pathlib import Path
from common import OUT, ROOT

DOC = ROOT / "docs" / "listings.md"


MAIN, LOW = "main title", "ready, low expectation"
AI = ("Yes, AI-generated. Text: entire work, with minimal or no editing (choose \"extensive editing\" only if you edited the text yourself). Images: cover{inside} drawn by code an AI wrote, "
      "so also answer AI-generated. Translations: none. (Wording of the form may differ, see the owner's private launch checklist)")


def info(sub):
    f = OUT / sub / "info.json"
    if not f.exists():
        raise SystemExit(f"{f} is missing: run python products/build_all.py first")
    return json.loads(f.read_text(encoding="utf-8"))


def kdp_math(price, pages, large):
    if pages <= 108:
        cost = 2.84 if large else 2.30
    else:
        cost = 1.00 + pages * (0.017 if large else 0.012)
    rate = 0.6 if price >= 9.99 else 0.5
    return {"print_cost_usd": round(cost, 2), "royalty_rate": rate, "royalty_usd": round(rate * price - cost, 2)}


# {name} fields are filled from the product's info.json (see books())
BOOKS = [
    {"key": "fact-book-2", "status": MAIN, "large": False, "eur": 9.99, "gbp": 8.99,
     "keywords": ["popular science gift for curious adults", "psychology experiments explained", "how everyday things work",
                  "bathroom reader for adults", "interesting facts about everyday objects", "human body and brain facts",
                  "short true stories nonfiction"],
     "categories": ["Books > Science & Math > Popular Science",
                    "Books > Humor & Entertainment > Trivia & Fun Facts",
                    "Books > Reference > Curiosities & Wonders"],
     "description": "<p><b>Why does the tab stay on the can? How long would it take to fall through the Earth? Can you "
                    "remember something that never happened?</b></p><p>{stories} short true stories about ordinary "
                    "things, each with its sources.</p><ul><li>{p0} stories about everyday objects, from the zipper to "
                    "the barcode</li><li>{p1} about the ground, the sky and the Moon</li><li>{p2} about what your body "
                    "and brain are doing</li><li>{p3} famous experiments, including the ones that did not hold up</li>"
                    "</ul><p>With {diagrams} line diagrams, an index and {references} numbered references. Most stories "
                    "take a few minutes, so you can start anywhere.</p>"},
    {"key": "quiz-book", "status": LOW, "large": False, "eur": 9.99, "gbp": 8.99,
     "keywords": ["trivia quiz book for adults", "general knowledge quiz questions and answers", "trivia tests with answers",
                  "road trip games for adults and teens", "pub quiz book", "family game night trivia",
                  "trivia gift for men and women"],
     "categories": ["Books > Humor & Entertainment > Trivia & Fun Facts",
                    "Books > Humor & Entertainment > Puzzles & Games > Trivia",
                    "Books > Reference > Questions & Answers"],
     "description": "<p><b>{questions} questions in {tests} tests. How many can you pass?</b></p><p>Each test has "
                    "{per_test} questions that start easy and end hard. Write your answers in the book, check them at the "
                    "back and give yourself a rank from Rookie to Quiz Master.</p><ul><li>History, geography and "
                    "capitals</li><li>Space, science, the human body, animals and the ocean</li><li>Music, cartoons, "
                    "sport and cars</li><li>The 1990s, the 2000s, the Bible, food and mental math</li></ul><p>For road "
                    "trips, game nights and waiting rooms. A score card at the front keeps your results together.</p>"},
    {"key": "sudoku", "status": LOW, "large": True, "eur": 9.99, "gbp": 8.99,
     "keywords": ["sudoku puzzle book for adults large print", "sudoku for seniors easy to hard",
                  "big print sudoku 2 per page", "brain games for seniors", "logic puzzles gift for grandparents",
                  "sudoku book easy medium hard expert", "number puzzles for adults"],
     "categories": ["Books > Humor & Entertainment > Puzzles & Games > Sudoku",
                    "Books > Humor & Entertainment > Puzzles & Games > Logic & Brain Teasers",
                    "Books > Health, Fitness & Dieting > Aging"],
     "description": "<p><b>{puzzles} sudoku puzzles printed big, two per page, with plenty of room to write.</b></p>"
                    "<ul><li>{levels}</li><li>Every puzzle has exactly one solution, checked by computer</li>"
                    "<li>Large, bold numbers on 8.5 x 11 inch pages</li><li>All solutions at the back, from page "
                    "{solutions}</li></ul>"},
    {"key": "word-search", "status": LOW, "large": True, "eur": 9.99, "gbp": 8.99,
     "keywords": ["word search for adults large print", "word search books for seniors", "word find puzzle book",
                  "themed word search gift for women", "big print puzzles for elderly", "brain games for adults",
                  "wordsearch puzzle book with solutions"],
     "categories": ["Books > Humor & Entertainment > Puzzles & Games > Word Search",
                    "Books > Humor & Entertainment > Puzzles & Games > Puzzles",
                    "Books > Health, Fitness & Dieting > Aging"],
     "description": "<p><b>{puzzles} word search puzzles in big, clear letters, one full page each.</b></p>"
                    "<ul><li>{puzzles} themes: ocean animals, space, baking day, Ancient Egypt, Greek myths, gardening "
                    "and more</li><li>{words_fmt} words to find</li><li>The first {half} puzzles are gentle, the rest "
                    "hide words backwards too</li><li>Large print on 8.5 x 11 inch pages, solutions from page "
                    "{solutions_page}</li></ul>"},
]

PACKS = [
    {"file": "quiz-night.pdf", "usd": 4.99, "title": "Big Brain Quiz Night: Printable Trivia Pack ({questions} Questions)",
     "description": "Host a quiz night in 5 minutes. {rounds} ready-to-play rounds, {questions} questions, a printable "
                    "answer sheet and an answer key. {pages}-page US Letter PDF, print at home. For family nights, "
                    "parties, classrooms and pub quizzes."},
    {"file": "quiz-night-kids.pdf", "usd": 3.99, "title": "Kids & Family Quiz Night: Printable Trivia for Ages 7+",
     "description": "{rounds} easy rounds ({questions} questions) about animals, space, food, your body and the world, "
                    "made for kids and parents playing together. Answer sheet and key included. {pages}-page PDF."},
    {"file": "quiz-night-movies-tv.pdf", "usd": 4.99, "title": "Movie & TV Quiz Night: Printable Trivia Pack ({questions} Questions)",
     "description": "{rounds} rounds on animated hits, blockbusters, superheroes, TV classics, famous quotes, movie music "
                    "and more. {questions} original questions, answer sheet and key. {pages}-page PDF."},
    {"file": "quiz-night-sports.pdf", "usd": 4.99, "title": "Sports Quiz Night: Printable Trivia Pack ({questions} Questions)",
     "description": "{rounds} rounds on football, the Olympics, basketball, tennis, motor racing, legends and the rules "
                    "of the game. {questions} original questions, answer sheet and key. {pages}-page PDF."},
    {"file": "quiz-night-holiday.pdf", "usd": 4.99,
     "title": "Holiday & Family Quiz Night: Printable Trivia Pack ({questions} Questions)",
     "description": "A family quiz for holidays and parties. {rounds} rounds ({questions} questions): Christmas "
                    "traditions, holidays around the world, New Year, party food, birthdays, and holiday songs and "
                    "films, plus a picture round. Host guide, answer sheet, team score sheet and answer key. "
                    "{pages}-page US Letter PDF, print at home."},
    {"file": "../picture-pack/picture-round-quiz.pdf", "usd": 3.99,
     "title": "Picture Round Quiz Night: Printable Flag & Emoji Trivia ({questions} Questions)",
     "description": "{rounds} picture rounds: name the flag (warm-up to expert), spot the fake flag (mirrored, upside "
                    "down or recoloured) and guess the movie from emojis. {questions} full-colour picture questions, "
                    "answer sheet and an answer key that says why each fake is fake. {pages}-page US Letter PDF, print "
                    "at home or show on a TV."},
    {"file": "../quiz-bundle/quiz-bundle.pdf", "usd": 12.99,
     "title": "Big Brain Quiz Bundle: 5 Printable Quiz Packs ({questions} Questions)",
     "description": "All five packs in one PDF: adult, kids and family, movie and TV, sports, and picture rounds. "
                    "{rounds} rounds and {questions} questions, each with an answer sheet and answer key. {pages}-page "
                    "US Letter PDF, print at home or show the picture rounds on a TV."},
]


def books():
    out = []
    for b in BOOKS:
        i = info(b["key"])
        f = dict(i)
        if "parts" in i:
            f.update({f"p{k}": n for k, n in enumerate(i["parts"].values())})
        if b["key"] == "sudoku":
            from sudoku import SECTIONS
            f["levels"] = f"{len(SECTIONS)} levels: " + ", ".join(f"{n} {name}" for name, n, _ in SECTIONS)
            f["solutions"] = i["sections"]["Solutions"]
        if b["key"] == "word-search":
            f.update(words_fmt=f"{i['words']:,}", half=i["puzzles"] // 2)
        inside = " and diagrams" if i.get("diagrams") else ""
        assert len(b["keywords"]) == 7 and all(len(k) <= 50 for k in b["keywords"]), b["key"]
        out.append({**b, "title": i["title"], "subtitle": i["subtitle"], "author": i["author"], "usd": i["price_usd"],
                    "description": b["description"].format(**f), "pages": i["pages"], "trim": i["trim"],
                    "ai": AI.format(inside=inside), **kdp_math(i["price_usd"], i["pages"], b["large"])})
    return out


def packs():
    built = {v["file"]: v for v in info("quiz-pack")["variants"]}
    built["../picture-pack/picture-round-quiz.pdf"] = info("picture-pack")
    built["../quiz-bundle/quiz-bundle.pdf"] = info("quiz-bundle")
    return [{**p, "title": p["title"].format(**built[p["file"]]), "description": p["description"].format(**built[p["file"]]),
             "usd": built[p["file"]]["price_usd"], "pages": built[p["file"]]["pages"],
             "net_usd": round(built[p["file"]]["price_usd"] * (1 - 0.05 - 0.029) - 0.30, 2)} for p in PACKS]


def shirts():
    out = json.loads((OUT / "designs" / "listings.json").read_text(encoding="utf-8"))
    extra = ["fun fact", "trivia", "nerd", "science", "did you know", "facts", "gift for nerds", "geek", "curious",
             "smart", "teacher", "funny", "knowledge", "true facts", "brain", "quiz", "history", "nature"]
    from preflight import trademarks
    out = [s for s in out if not trademarks(s["title"])]   # e.g. the Bubble Wrap shirt: a brand name on a shirt is asking for trouble
    for s in out:  # Redbubble allows 15 tags: fill up with generic ones
        s["tags"] = list(dict.fromkeys(s["tags"] + extra))[:15]
    return out


def collect():
    return {"kdp": books(), "payhip": packs(), "redbubble": shirts()}


def render(data):
    """docs/listings.md as text."""
    md = ["# Launch-day listings (generated by products/listings.py, do not edit by hand)", "",
          "Upload day 2027-07-11, first read the owner's private launch checklist. Files: run `python products/build_all.py`, outputs in "
          "products/out/. Copy each field as is. Check the royalty in KDP's calculator before publishing (rates below are "
          "Amazon.com). \"Ready, low expectation\" means: finished, worth uploading once, no more work until it sells.",
          "", "## KDP paperbacks", ""]
    for b in data["kdp"]:
        md += [f"### {b['title']}", f"- Status: {b['status']}", f"- Subtitle: {b['subtitle']}", f"- Author: {b['author']}",
               f"- Files: products/out/{b['key']}/interior.pdf + cover.pdf; trim {b['trim']}, white paper, black ink, no bleed; {b['pages']} pages",
               f"- Price: ${b['usd']} / EUR {b['eur']} / GBP {b['gbp']}",
               f"- Royalty (Amazon.com): {int(b['royalty_rate'] * 100)}% x ${b['usd']} - ${b['print_cost_usd']:.2f} print = **${b['royalty_usd']:.2f} per copy**",
               f"- AI question: {b['ai']}",
               "- Keywords (one per box):"] + [f"  {i}. {k}" for i, k in enumerate(b["keywords"], 1)] + \
              ["- Categories:"] + [f"  - {c}" for c in b["categories"]] + \
              ["- Description (paste in the HTML field):", "", "```html", b["description"], "```", ""]
    md += ["## Payhip (printable PDFs, products/out/quiz-pack/, picture-pack/ and quiz-bundle/)", ""]
    for p in data["payhip"]:
        md += [f"### {p['title']}", f"- File: {p['file']}", f"- Price: ${p['usd']} (net about ${p['net_usd']:.2f} after 5% + card fee)",
               f"- Description: {p['description']}", ""]
    md += ["## Redbubble", "", "The shirts are picked from the fact scripts, so the list changes whenever a script is added. The build writes the "
           "current one, with titles, tags and file names, to products/out/listings-shirts.md (in the products artifact)."]
    return "\n".join(md) + "\n"


def render_shirts(shirts):
    return "\n".join([f"# Redbubble: {len(shirts)} designs in products/out/designs/, upload the -dark and -light PNG of each", ""]
                     + [f"- **{s['title']}** (file {s['file']}): tags: {', '.join(s['tags'])}" for s in shirts]) + "\n"


def stale(text, data=None):
    """Lines of `text` (docs/listings.md) that differ from the build; empty = up to date."""
    import difflib
    return [d for d in difflib.unified_diff(text.splitlines(), render(data or collect()).splitlines(), "docs/listings.md", "build", lineterm="", n=0)]


def main():
    data = collect()
    (OUT / "listings.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    (OUT / "listings-shirts.md").write_text(render_shirts(data["redbubble"]), encoding="utf-8")
    if "--check" in sys.argv:
        diff = stale(DOC.read_text(encoding="utf-8"), data)
        if diff:
            print("\n".join(diff[:40]))
            raise SystemExit("docs/listings.md is not what the build gives: run python products/listings.py and commit it")
    else:
        DOC.write_text(render(data), encoding="utf-8")
    print(f"listings: {len(data['kdp'])} KDP, {len(data['payhip'])} Payhip, {len(data['redbubble'])} Redbubble; royalties "
          + ", ".join(f"{b['key']} ${b['royalty_usd']:.2f}" for b in data["kdp"]))


if __name__ == "__main__":
    main()
