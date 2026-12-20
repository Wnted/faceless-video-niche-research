"""Launch-day listing kit: every product's store listing in one place, so on 2027-07-11 a chat only copy-pastes.

Run after the builders (build_all.py does): python products/listings.py
 -> products/out/listings.json and docs/listings.md (committed copy, regenerate when products change).
Page counts come from each product's info.json when it exists, else the last known count below.

KDP royalty math (Amazon.com, paperback, black ink, white paper; KDP help G201834340, checked 2026-12-19):
 royalty = rate x list price - printing cost; rate 60% at list >= $9.99, 50% below (since June 2025).
 Printing: regular trim (6x9): 24-108 pages $2.30 flat, 110-828 pages $1.00 + $0.012/page.
           large trim (8.5x11): 24-108 pages $2.84 flat, 110-828 pages $1.00 + $0.017/page.
 EUR/GBP prices are set for the .de/.co.uk stores; their royalty is shown by KDP's calculator at upload.
Payhip: free plan 5% fee + Stripe/PayPal processing (~2.9% + $0.30); Payhip collects US sales tax since 2026-07-01.
Category and keyword picks follow the patterns of top sellers in each category (searched 2026-12-19:
 "Large Print" + puzzle count + "for Adults and Seniors" in title/subtitle, themed word lists sell best).
"""
import json
from pathlib import Path
from common import OUT, ROOT

DOC = ROOT / "docs" / "listings.md"


def info(sub, default_pages):
    p = OUT / sub / "info.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {"pages": default_pages}


def kdp_math(price, pages, large):
    if pages <= 108:
        cost = 2.84 if large else 2.30
    else:
        cost = 1.00 + pages * (0.017 if large else 0.012)
    rate = 0.6 if price >= 9.99 else 0.5
    return {"print_cost_usd": round(cost, 2), "royalty_rate": rate, "royalty_usd": round(rate * price - cost, 2)}


BOOKS = [
    {"key": "fact-book", "default_pages": 66, "large": False, "usd": 9.99, "eur": 9.99, "gbp": 8.99,
     "title": "The Hidden Story Behind Everything",
     "subtitle": "130 Mind-Blowing Facts About the Things You Use, Eat and See Every Day",
     "keywords": ["fun facts book for adults", "trivia book gift for men and women", "did you know facts",
                  "weird but true facts", "bathroom reader for adults", "interesting facts about everyday things",
                  "science and history trivia"],
     "categories": ["Books > Humor & Entertainment > Trivia & Fun Facts",
                    "Books > Reference > Curiosities & Wonders",
                    "Books > Science & Math > Popular Science"],
     "description": "<p><b>Why does an octopus have blue blood? Who invented the microwave by accident?</b></p>"
                    "<p>Short, true stories behind the things you see, eat and use every day. Each fact takes a "
                    "minute to read and sticks for years.</p><ul><li>Everyday things, food and technology</li>"
                    "<li>Your body and brain</li><li>Animals and the ocean</li><li>Space and wild Earth</li>"
                    "<li>History and forbidden places</li></ul><p>Perfect for curious minds, long trips, the "
                    "bathroom shelf and as a gift for anyone who loves trivia.</p>"},
    {"key": "fact-book-2", "default_pages": 110, "large": False, "usd": 10.99, "eur": 10.99, "gbp": 9.99,
     "title": "Why Does That Happen?",
     "subtitle": "48 True Stories About Your Brain, Your Body and the World Around You, Explained",
     "keywords": ["psychology facts book", "why does that happen book", "explained science for adults",
                  "brain facts and famous experiments", "curious questions answered", "popular psychology gift",
                  "human body facts book"],
     "categories": ["Books > Science & Math > Popular Science",
                    "Books > Medical Books > Psychology > Experimental Psychology",
                    "Books > Humor & Entertainment > Trivia & Fun Facts"],
     "description": "<p><b>Why does time speed up as you get older? Can your brain remember something that never "
                    "happened?</b></p><p>Clear, true answers to the questions you have always wondered about, "
                    "plus the famous psychology studies that changed how we see ourselves.</p><ul><li>18 everyday "
                    "mysteries explained step by step</li><li>30 real experiments, told as stories</li><li>No jargon, "
                    "each chapter readable in 5 minutes</li></ul><p>A great gift for curious teens and adults.</p>"},
    {"key": "quiz-book", "default_pages": 60, "large": False, "usd": 9.99, "eur": 9.99, "gbp": 8.99,
     "title": "Only 1% Can Pass",
     "subtitle": "396 Trivia Questions in 22 Tests, From Easy to Genius. How Many Can You Pass?",
     "keywords": ["trivia quiz book for adults", "general knowledge quiz questions and answers", "only 1 percent can pass",
                  "brain teaser trivia tests", "road trip games for adults and teens", "pub quiz book",
                  "trivia gift for men and women"],
     "categories": ["Books > Humor & Entertainment > Trivia & Fun Facts",
                    "Books > Humor & Entertainment > Puzzles & Games > Trivia",
                    "Books > Reference > Questions & Answers"],
     "description": "<p><b>Think you are smart? Prove it.</b></p><p>22 trivia tests, 18 questions each, every one "
                    "going from easy to genius. Write your answers in the book, check them at the back and score "
                    "yourself: Rookie, Smart, Brainiac, Genius or Top 1%.</p><ul><li>USA, history, geography and "
                    "capitals</li><li>Space, science, the human body, animals and the ocean</li><li>Music legends, "
                    "Disney, cartoons, sport and car logos</li><li>90s kids, 2000s kids, the Bible, food and mental "
                    "math</li></ul><p>Great for road trips, game nights, waiting rooms and as a gift for anyone who "
                    "loves a challenge.</p>"},
    {"key": "sudoku", "default_pages": 144, "large": True, "usd": 9.99, "eur": 9.99, "gbp": 8.99,
     "title": "Large Print Sudoku",
     "subtitle": "200 Easy to Expert Puzzles for Adults and Seniors, One Solution Each, Solutions Included",
     "keywords": ["sudoku puzzle book for adults large print", "sudoku for seniors easy to hard",
                  "big print sudoku 2 per page", "brain games for seniors", "logic puzzles gift for grandparents",
                  "sudoku book easy medium hard expert", "number puzzles for adults"],
     "categories": ["Books > Humor & Entertainment > Puzzles & Games > Sudoku",
                    "Books > Humor & Entertainment > Puzzles & Games > Logic & Brain Teasers",
                    "Books > Health, Fitness & Dieting > Aging"],
     "description": "<p><b>200 sudoku puzzles printed big, two per page, with plenty of room to write.</b></p>"
                    "<ul><li>4 levels: 50 Easy, 50 Medium, 50 Hard, 50 Expert</li><li>Every puzzle has exactly one "
                    "solution, checked by computer</li><li>Large, bold numbers on 8.5 x 11 inch pages, easy on the "
                    "eyes</li><li>All solutions at the back</li></ul><p>A relaxing gift for puzzle lovers, seniors "
                    "and anyone who wants to keep their mind sharp.</p>"},
    {"key": "word-search", "default_pages": 130, "large": True, "usd": 9.99, "eur": 9.99, "gbp": 8.99,
     "title": "Large Print Word Search",
     "subtitle": "100 Themed Puzzles for Adults and Seniors: Animals, Space, Food, History and More, Solutions Included",
     "keywords": ["word search for adults large print", "word search books for seniors", "word find puzzle book",
                  "themed word search gift for women", "big print puzzles for elderly", "brain games for adults",
                  "wordsearch puzzle book 100 puzzles"],
     "categories": ["Books > Humor & Entertainment > Puzzles & Games > Word Search",
                    "Books > Humor & Entertainment > Puzzles & Games > Puzzles",
                    "Books > Health, Fitness & Dieting > Aging"],
     "description": "<p><b>100 relaxing word search puzzles in big, clear letters, one full page each.</b></p>"
                    "<ul><li>100 themes: ocean animals, space, baking day, Ancient Egypt, Greek myths, gardening and "
                    "more</li><li>1,500 words to find in 15 x 15 grids</li><li>Puzzles 1 to 50 are gentle, 51 to 100 "
                    "hide words backwards too</li><li>Large print on 8.5 x 11 inch pages, all solutions at the "
                    "back</li></ul><p>A perfect gift for puzzle lovers, grandparents and seniors.</p>"},
]

PACKS = [
    {"file": "quiz-night.pdf", "usd": 4.99, "title": "Big Brain Quiz Night: Printable Trivia Pack (140 Questions)",
     "description": "Host a quiz night in 5 minutes. 14 ready-to-play rounds, 140 questions, a printable answer "
                    "sheet and an answer key with short explanations. US Letter PDF, print at home. For family "
                    "nights, parties, classrooms and pub quizzes."},
    {"file": "quiz-night-kids.pdf", "usd": 3.99, "title": "Kids & Family Quiz Night: Printable Trivia for Ages 7+",
     "description": "8 easy, fun rounds (80 questions) about animals, space, food and the world, made for kids "
                    "and parents playing together. Answer sheet and key included. Instant PDF download."},
    {"file": "quiz-night-movies-tv.pdf", "usd": 4.99, "title": "Movie & TV Quiz Night: Printable Trivia Pack (100 Questions)",
     "description": "10 rounds on animated hits, blockbusters, superheroes, TV classics, famous quotes, movie music "
                    "and more. 100 original questions, answer sheet and key. Print and play tonight."},
    {"file": "quiz-night-sports.pdf", "usd": 4.99, "title": "Sports Quiz Night: Printable Trivia Pack (100 Questions)",
     "description": "10 rounds on football, the Olympics, basketball, tennis, motor racing, legends and the rules "
                    "of the game. 100 original questions, answer sheet and key. Great for game day and pub quizzes."},
    {"file": "../picture-pack/picture-round-quiz.pdf", "usd": 3.99,
     "title": "Picture Round Quiz Night: Printable Flag & Emoji Trivia (90 Questions)",
     "description": "9 picture rounds that every quiz night needs: name the flag (warm-up to expert), spot the "
                    "fake flag (mirrored, upside down or recoloured) and guess the movie from emojis. 90 full-colour "
                    "picture questions, answer sheet and an answer key that says why each fake is fake. US Letter "
                    "PDF, print at home or show on a TV."},
]


def main():
    books = []
    for b in BOOKS:
        i = info(b["key"], b["default_pages"])
        pages = i.get("pages") or b["default_pages"]
        b = {**b, "subtitle": i.get("subtitle", b["subtitle"]), "author": i.get("author", "Big Brain Puzzles")}  # fact counts change when scripts are added
        assert len(b["keywords"]) == 7 and all(len(k) <= 50 for k in b["keywords"]), b["key"]
        books.append({**{k: v for k, v in b.items() if k != "default_pages"}, "pages": pages,
                      "trim": "8.5x11" if b["large"] else "6x9", **kdp_math(b["usd"], pages, b["large"])})
    packs = []
    for p in PACKS:
        net = p["usd"] * (1 - 0.05 - 0.029) - 0.30
        packs.append({**p, "net_usd": round(net, 2)})
    try:
        shirts = json.loads((OUT / "designs" / "listings.json").read_text(encoding="utf-8"))
    except Exception:
        shirts = []
    extra = ["fun fact", "trivia", "nerd", "science", "did you know", "facts", "gift for nerds", "geek", "curious",
             "smart", "teacher", "funny", "knowledge", "true facts", "brain", "quiz", "history", "nature"]
    for s in shirts:  # Redbubble allows 15 tags: fill up with generic ones
        s["tags"] = list(dict.fromkeys(s["tags"] + extra))[:15]
    out = {"kdp": books, "payhip": packs, "redbubble": shirts}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "listings.json").write_text(json.dumps(out, indent=1), encoding="utf-8")

    md = ["# Launch-day listings (generated by products/listings.py, do not edit by hand)", "",
          "Upload day 2027-07-11. Files: run `python products/build_all.py`, outputs in products/out/. "
          "Copy each field as is. Check the royalty in KDP's calculator before publishing (rates below are Amazon.com).",
          "", "## KDP paperbacks", ""]
    for b in books:
        md += [f"### {b['title']}", f"- Subtitle: {b['subtitle']}", f"- Author: {b['author']}",
               f"- Files: products/out/{b['key']}/interior.pdf + cover.pdf; trim {b['trim']}, white paper, black ink, no bleed; {b['pages']} pages",
               f"- Price: ${b['usd']} / EUR {b['eur']} / GBP {b['gbp']}",
               f"- Royalty (Amazon.com): {int(b['royalty_rate'] * 100)}% x ${b['usd']} - ${b['print_cost_usd']} print = **${b['royalty_usd']} per copy**",
               "- Keywords (one per box):"] + [f"  {i}. {k}" for i, k in enumerate(b["keywords"], 1)] + \
              ["- Categories:"] + [f"  - {c}" for c in b["categories"]] + \
              ["- Description (paste in the HTML field):", "", "```html", b["description"], "```", ""]
    md += ["## Payhip (printable PDFs, products/out/quiz-pack/)", ""]
    for p in packs:
        md += [f"### {p['title']}", f"- File: {p['file']}", f"- Price: ${p['usd']} (net about ${p['net_usd']} after 5% + card fee)",
               f"- Description: {p['description']}", ""]
    md += [f"## Redbubble ({len(shirts)} designs, products/out/designs/, upload the -dark and -light PNG of each)", ""]
    for s in shirts:
        md += [f"- **{s['title']}** (file {s['file']}): tags: {', '.join(s['tags'])}"]
    DOC.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"listings: {len(books)} KDP, {len(packs)} Payhip, {len(shirts)} Redbubble; royalties "
          + ", ".join(f"{b['key']} ${b['royalty_usd']}" for b in books))


if __name__ == "__main__":
    main()
