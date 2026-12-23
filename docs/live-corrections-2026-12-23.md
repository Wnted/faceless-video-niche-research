# Corrections for videos that are already live (23 December 2026)

Status: **applied 23 Dec 2026** with `tools/fix_live.py` and `live-corrections-2026-12-23.json` (12 videos; the wombat and Triceratops note, the pinned comments and two optional rows were not done; RR4PVyz_5YA, TazmYvCIlg4 and ZEbYhM6pZ-0 are unlisted). This is the list to work from. It comes from a read-only audit of 39 upload records.
YouTube could not be opened during the audit, so the "now" titles come from `state/`. Read the live title and description first,
change only the parts named here, and keep the rest (links, hashtags, sources).

- One title/description edit is one `videos.update` call, 50 quota units. The 12 edits in parts 1 and 2 are about 600 units over two Google projects.
- A new title does not change text burned into the video. That is why several items also get a note in the description.
- Fact sources behind these corrections were read as search excerpts, not opened pages, unless the item says otherwise.
- "Add line 1" = put the text above everything else in the description.

## 1. Fix first

### i0cu8xBcM98 (quiz, flags Ep 1): "Only 1%" is an invented statistic
- Now: `Only 1% find all 6. 🚩 Find the odd flag (Ep 1) #flags #geography #shorts`
- Title: `Can you find all 6? 🚩 Find the odd flag (Ep 1) #flags #geography #shorts`
- Add line 1: `Note: the "1%" in the video is only a dare, not a real statistic.`

### a3JV0XbkyW4 (quiz, planets): same invented statistic
- Now: `Only 1% Can Pass This Planets Quiz 📝`
- Title: `Can You Get 10/10 On This Planets Quiz? 📝`
- Description: replace the opening `Only 1% Can Pass This Planets Quiz:` with `Can you get 10/10?`, then add `Note: the "1%" in the video is only a dare, not a real statistic.`
- Remove the tag `only 1% can pass`.

### CG4O57TAc_E (quiz, baby animals): nobody measured where people stop
- Now: `Guess the 6 Baby Animals: Most people stop at number 6 🔥`
- Title: `Guess the 6 Baby Animals: Can you get number 6? 🔥`
- Add line 1: `Note: "most people stop at number 6" is only a dare. A baby platypus has no official name. "Puggle" is the popular word, and some keep it for echidnas.`

### 4NCWcaFcOm4 (quiz, general knowledge): "only geniuses" is untrue
- Now: `General Knowledge Quiz: Only geniuses get all 5 🔥`
- Title: `General Knowledge Quiz: Can you get all 5? 🔥`

### RR4PVyz_5YA (facts, food): the title is false and one line is unsupported
- Now: `Foods you've been eating wrong your whole life #foodfacts #shorts`
- Best option: unlist it (5 views at the audit).
- If it stays, title: `5 Food Facts: Honey, Bananas, Ketchup, Peanuts, Carrots #foodfacts #shorts`
- If it stays, add line 1: `Correction: honey can last a very long time, but there is no reliable record of anyone eating honey from an Egyptian tomb.`

### TazmYvCIlg4 (facts compilation #1): 97 counts script lines, not facts, and not every one holds
- Now: `97 Facts That Sound Fake But Are True | Compilation #1`
- Best option: unlist it (1 view at the audit).
- If it stays, title: `17 Short Fact Chapters, From Space to Skyscrapers | Compilation #1`
- If it stays, replace the first description sentence with: `17 short chapters. Corrections: Scott Kelly said he grew about 1.5 inches, not 2. Most people take a reflex breath before they pass out. A day on Venus is longer than its year only if you count one full spin; sunrise to sunrise is about 117 Earth days.`
- Look at the thumbnail: if it still says 97, replace it.

### ZEbYhM6pZ-0 (facts compilation #2): 78 counts script lines, and one chapter has the order backwards
- Now: `78 Facts That Will Change How You See the World | Compilation #2`
- Title: `Why Are Lighthouse Lenses Covered in Rings? + 9 More Questions Answered | Compilation #2`
- Replace the first description sentence with: `10 questions about everyday engineering. Corrections: the safety match (1855) came before the 1888 matchgirls' strike, not after it. Washington Roebling was partly paralyzed.`
- Look at the thumbnail: if it still says 78, replace it.

## 2. Next

### bQq_ktoKkbQ (quiz long-form #1): no average score exists, two weak questions
- Now: `49 Trivia Questions - Can You Beat the Average Score? | General Knowledge Quiz #1`
- Title: `How Many of These 49 Questions Can You Answer? | General Knowledge Quiz #1`
- First check in the video that the wombat pouch and Triceratops questions are there (they were matched by question hash only). If so, add this to the description and pin it as a comment: `Two corrections. Wombats are not the only marsupials with a backward pouch: marsupial moles have one too. And the first Triceratops horns were found in 1887; 1888 is the year of the first good skull. Count both as correct if you argued with us.`

### _s57BpzHYS0 (facts explained, zipper): title is fine, some spoken lines were corrected later
- Add to the description and pin as a comment: `Corrections: the company took the name Hookless Fastener Company in 1913, not 1917. Zipper teeth lock because a bump on one sits in the hollow of the next, not because they are springy. We found no good source for "NASA developed airtight zippers"; B.F. Goodrich is usually credited. Schott says it was the first to put zippers on jackets, which is not the same as the first zipper in clothing.`

### JJqHo7KHKxQ (facts, honey): "never" is too strong
- Now: `Why Does Honey Never Go Bad? #everydayobjectsfacts #shorts`
- Title: `Why Does Honey Last So Long? #everydayobjectsfacts #shorts`
- Add line 1: `Correction: honey can last for a very long time, but there is no reliable record of anyone eating 3,000-year-old honey. Honey is not safe for babies under one.`

### EsW7CZozwt0 (quiz, geography Ep 3): no average was measured
- Now: `Are you smarter than average? | Geography Quiz (Ep 3) 🧠 #geographyquiz #shorts`
- Title: `Geography Quiz: Can you beat it? (Ep 3) 🧠 #geographyquiz #shorts`

### 3SVl8zCNFC4 (quiz, Bible): untrue as a claim
- Now: `Only True Bible Readers Pass This 📝`
- Title: `Can You Get 10/10 On This Bible Quiz? 📝`
- Remove the tag `only 1% can pass`.

## 3. Optional

| Video | Change |
|---|---|
| gn997ZO9p8g | Remove the tag `only 1% can pass`. Title is fine. |
| Cco8qaiD3_s | Title `Geography Quiz: Can you get 5 out of 5? 🔥` |
| 7ll8h5_pm9A | Title `Geography Quiz: Can you get 5 out of 5? 🧠` |
| 8xUlvgCdrvc | Title `Can you find the odd flag in all 4 rounds? 🚩` (now it says the same thing twice) |
| WpOcK3sbS44 | Title `The Planet Where It May Rain Glass Sideways #spacefacts #shorts` |
| lSIYnTpoFvk | Pinned comment: `Small print: one spin of Venus takes 243 Earth days, longer than its 225-day year. Sunrise to sunrise is about 117 days.` |
| a2tj1Spg3x8 | Description: `The candy bar story is how it is usually told. Colleagues remembered a more gradual discovery by several people.` |

## 4. Not checked
- Questions in EsW7CZozwt0, tdbiuF8O4LA, Cco8qaiD3_s and 7ll8h5_pm9A, the rounds of i0cu8xBcM98 and Fz84t1vnk9E, and 37 of the 50 questions in bQq_ktoKkbQ (no video file kept).
- Thumbnails, live descriptions and TikTok posts.

## 5. Where the code made these titles
- Quiz Shorts (titles, hooks, tags): already fixed on main by `sprint/quiz-shorts-honest`, with `src/claims_lint.py` as the guard.
- Facts long-form: the invented fact count was already gone. The spoken promise that every fact is true is now gone too, in five languages (`src/longform_facts.py`).
- `data/winning_patterns.json`: the four "Only 1%" quiz templates are replaced, so nobody copies them back in.
- **Still open, belongs to quiz-longform-rebuild** (`src/longform_quiz.py`; the lint prints these as warnings):
  - `HOOKS` -> `["How Many Can You Answer?", "Can You Score 40+?", "Test Your Brain", "Keep Score to the End"]` (keep `40+`, long episodes swap it for `80+`)
  - Spanish hooks -> `["¿Cuántas puedes acertar?", "¿Puedes acertar más de 40?", "Pon a prueba tu cerebro", "Lleva la cuenta hasta el final"]`
  - `THUMB_WORDS` must match the new hooks. Delete the tag `only 1% can pass`. Then empty `PENDING` in `src/claims_lint.py`.
  - Until then, a new quiz long-form can still get an untrue title.
