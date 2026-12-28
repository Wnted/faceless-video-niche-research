# Products (zero budget, zero owner work)

All platforms are free to start and take a cut only per sale. Build with `pip install fpdf2 pillow pypdf pypdfium2` and
`python products/build_all.py`; outputs go to `products/out/` (git-ignored), CI keeps them as an artifact (products.yml).
Counts, pages and prices are not repeated here: docs/listings.md is generated from the build and a test compares the two.

| Product | Builder | Platform | Status |
|---|---|---|---|
| Book "Why Does That Happen?" | `products/fact_book2.py`, text in `products/book2_text/` | KDP paperback | **main title** |
| Trivia tests "How Many Can You Pass?" | `products/quiz_book.py` | KDP paperback | ready, low expectation |
| Large Print Sudoku | `products/sudoku.py` | KDP paperback | ready, low expectation |
| Large Print Word Search | `products/word_search.py` | KDP paperback | ready, low expectation |
| Quiz night printables (adult, kids, film, sport, holiday family) | `products/quiz_pack.py` | Payhip | ready |
| Picture round printable | `products/picture_pack.py` | Payhip | ready |
| Complete quiz bundle (all five packs in one PDF + shared cover) | `products/quiz_bundle.py` | Payhip | ready |
| Fact shirts | `products/designs.py 40` | Redbubble | ready |

"Ready, low expectation" = finished and worth one upload, no more work until it sells: these shelves are full of near-identical books.
Retired 2026-12-22: "The Hidden Story Behind Everything" (read-aloud video text; its best stories are rewritten in the book).
No new titles before the first one has sold.

## The book
- `products/book2_text/part*.md` is the only text source; the video scripts are not touched. Format in fact_book2.py's docstring.
- Every source line ends in `| o`: the source was opened and the passage that supports the story was read. This is not printed. `products/book2_text/sources.json` lists, per reference, the address that was opened and what happened to each of the 143 original references (opened, replaced or cut, with the reason).
- Two covers are built: `cover.pdf` (tunnel through the Earth, chosen) and `cover-b.pdf` (zipper on a night sky). Side by side at
  160 px: `cover-compare-160.png`. The tunnel won because its title and picture both stay readable at that size and it shows a story from the book.
- Price $9.99: the lowest price with the 60% royalty.

## Checks
- `python products/preflight.py`: trim, margins, empty pages, fonts, spine, 300 dpi, shared text, banned claims, trademark words.
- `python products/listings.py --check`: fails when docs/listings.md is not what the build gives.

## Amazon check, February-March 2027 (about 60 minutes)
Question: do new books without reviews sell at all next to ours? Fill in a copy of `docs/amazon-check-template.csv` (10 rows per book).
1. Private browser window, amazon.com. Set "Deliver to" to a US address code (10001), otherwise prices and results differ.
2. Choose "Books" and type the row's `search_phrase`. Sort by "Publication date" if offered, else add "Last 90 days" on the left.
3. Take the first 10 **paperbacks** that are published 2-12 months before today **and** have fewer than 50 reviews. Skip "Sponsored"
   results, Kindle-only books, famous publishers and other formats of a book already listed. Fewer than 10 found: write down how many and stop.
4. Open each book, scroll to "Product details" and copy: publication date, "Best Sellers Rank" (the number for *Books*, not the
   subcategory), print length, dimensions, publisher, ASIN. From the top: price of the paperback, number of reviews, stars.
   No rank shown = write `none` (that means no recorded sale), not 0.
5. In `notes`: one thing the cover or first page does better than ours, in at most 10 words.
6. Look at the same 10 books again 14 days later and add the second rank to `notes` as `rank2=`.
7. Save as `docs/amazon-check-2027-03.csv` and commit.

How to decide, fixed now so the numbers cannot be explained away later (these limits are our own choice, not an Amazon rule):
- 3 or more of the 10 have a rank better than 300,000 both times: upload as planned, price within $1 of the middle price of those books.
- 1 or 2: upload, expect little, spend no more time on that title.
- None: upload "Why Does That Happen?" anyway as the one test. Leave the other title out unless uploading costs under 15 minutes.

## Rules
- Paid products use only original content. Never Open Trivia DB (CC BY-SA).
- Everything is uploaded on launch day, 2027-07-11, from the owner's own accounts. Follow the owner's private launch checklist (not in this public repo).
- Loop: `money-research.yml` (Sundays) reads `docs/money-log.md`, researches, rewrites `docs/money-research.md`, queues max 2 items in the backlog.
- Kill rule: no sale after 60 days live = no more work on that product.
- Uploading needs the account's browser session, so it is done by a chat on Jacob's PC via Chrome, never by CI.
