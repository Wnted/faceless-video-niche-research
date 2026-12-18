# Quiz bank audit (2026-12-18)

Scope: every hand-written English quiz item (`src/quiz_bank.py`), the flag data (`assets/flags/names.json`, `LOOKALIKE` and fake flag logic) and the OpenTDB pipeline (`src/questions.py`).

| Bank | Checked | Fixed | Removed |
|---|---|---|---|
| Emoji guess | 64 | 4 | 0 |
| This or that | 31 | 3 | 1 |
| Flag names (code to name, PNG exists) | 79 | 0 | 0 |
| Lookalike flag pairs | 16 | 0 | 0 |
| Fake flag generator | 1 code path | 1 | 0 |

Totals: 190 checked, 8 fixed, 1 removed. No exact or near duplicates found. No `used` ids were touched (state only stores hashes of questions; emoji ids use the answer, this or that ids use question plus options, and the only changed this or that entries keep their key).

## Changes
- Emoji: Switzerland and Netherlands both used the cheese emoji, Ireland and Germany both the beer emoji, Little Mermaid and Finding Nemo both the fish. Clues now unique: Switzerland chocolate, watch, mountain; Netherlands tulip, bike; Ireland shamrock, clover; Little Mermaid mermaid, crab.
- This or that: "Which is faster?" cheetah vs falcon now says "at top speed". Saturn vs Jupiter moons: removed the "Jupiter under 100" claim that new discoveries can overturn. Wording kept the same answers.
- Removed: "Which has more lakes? Canada vs rest of the world". The disputed claim and the explanation ("larger lakes, 60 percent") did not match the question.
- Fake flag round: an altered flag could equal another real tile (Mali mirrored is Guinea, Ivory Coast mirrored is Ireland, Poland upside down is Indonesia and Monaco). Such rounds are now skipped, so there is only one odd tile.

## Verified, no change
Dates, sizes, speeds and counts in the other this or that items (Oxford, Harvard, sharks vs trees, fax, lighter, Aztec, pyramid vs mammoth, Cleopatra, T. rex, Nintendo, Australia vs Moon, Russia vs Pluto, Greenland, Alaska, Mauna Kea, Central Park, bones, trees, lightning, Africa, Venus, sound, time zones, Great Wall, ants, Venus day) match standard references.

## Not auditable here
Trivia and genius questions come live from OpenTDB and OpenTriviaQA, so they are not in the repo. They are filtered by `_ok` in `src/questions.py` (4 unique options, answer among options, length limits, no "all of the above").

## New check
`src/check_quiz.py` (run in the smoke-test `quiz` job): no duplicate emoji clues or answers, each emoji category has 4 unique answers, this or that has a valid correct side, distinct options, an explanation, no duplicate or reversed pairs, every flag name has a PNG, lookalike codes exist.
