# Products (zero budget, zero owner work)

Same content as the channels, sold a second time. All platforms are free to start and take a cut only per sale.
Build locally or in CI (`pip install fpdf2 pillow`), outputs go to `products/out/` (git-ignored).

| Product | Builder | Platform | Price | Notes |
|---|---|---|---|---|
| Fact book "The Hidden Story Behind Everything" (6x9, ~68 pages, 131 facts) | `python products/fact_book.py` | Amazon KDP paperback | $9.99 | interior.pdf + cover.pdf. KDP: declare AI-generated text, white paper, no bleed |
| Trivia test book "Only 1% Can Pass" (6x9, 60 pages, 22 tests x 18 = 396 questions, answers at the back) | `python products/quiz_book.py` | Amazon KDP paperback | $9.99 | Text packs of data/worksheet_packs.json; declare AI-generated text at upload |
| Printable "Big Brain Quiz Night" (11 rounds, 110 questions) | `python products/quiz_pack.py` | Payhip | $4.99 | US Letter PDF with answer sheet + key |
| Printable "Picture Round Quiz Night" (9 rounds, 90 picture questions: flags, real-or-fake flags, emoji movies) | `python products/picture_pack.py` | Payhip | $3.99 | Colour PDF; flags public domain, emoji = Noto Color Emoji (OFL), fakes + emoji pre-rendered in assets/picture_pack/; questions from data/worksheet_packs.json |
| Fact shirts (19 designs, dark + light) | `python products/designs.py 20` | Redbubble, TeePublic | platform default markup | 4500x5400 transparent PNG, listings.json has titles, tags, descriptions |

Rules
- Paid products use only original content: `scripts/facts/*` and `src/quiz_bank.py`. Never Open Trivia DB (CC BY-SA).
- No parents (Jacob 2026-12-18). Owner is 17 until 2027-07-11, and KDP, Redbubble and payouts need 18, so: build a stockpile now, upload everything in Jacob's own name on 2027-07-11.
- Loop: `money-research.yml` (Sundays) reads `docs/money-log.md`, researches, rewrites `docs/money-research.md`, queues max 2 items in the backlog.
- Kill rule: no sale after 60 days live = no more work on that product.
- Uploading needs the account's browser session, so it is done by a chat on Jacob's PC via Chrome, never by CI.
