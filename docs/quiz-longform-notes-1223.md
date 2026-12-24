# Quiz long-form: notes from watching it (23 Dec 2026)

Input for sprint item `quiz-longform-rebuild` (docs/sprint-1222.json). Built in src/quiz_theme.py (themed standard episode), with 50 questions on the curve 7/3/0, 5/5/0, 4/5/1, 2/4/4, 0/3/7 and the last round worth double. The goal in the hook and title is therefore in points (48 of 60 = the "Genius" band).

**What was looked at:** frame sheets of a full New Year render (776 s, 60 questions) and a short standard render (149 s), both made from main d0d3bb1, plus the code. The published videos themselves were not watched. Nobody listened to the sound.
**How strong the numbers are:** weak. First standard episode: 15 views, 243 s average, 34% watched, 12 of 14 counted views from suggested videos. Every link from a fault to lost viewers below is an assumption.

## Dates
- Wed 23 Dec 14:00 UTC cron: by date this should be the New Year episode. It goes out as it is.
- Sat 26 Dec 14:00 UTC cron: should be a standard episode with OpenTDB questions. If Wednesday fails, New Year moves to Saturday.

## Do before Saturday (small, no rebuild needed)
1. **Untrue hooks.** `HOOKS` still holds "Only Geniuses Score 40+", "Can You Beat the Average Score?" and "Are You Smarter Than Average?". No average is ever known. Use lines that are true: "Can You Get 40 of {n}?", "How Many Can You Get?". Change `ES["hooks"]` and `THUMB_WORDS` too, and delete the matching `PENDING` lines in src/claims_lint.py.
2. **"Each one gets harder" is false.** Every round uses the same plan (4 easy, 4 medium, 2 hard), so difficulty restarts each round. Say "each round starts easy and ends hard". Same in the Christmas text ("every round gets harder"); check the New Year and spring texts.

## The rebuild, in order of expected value
3. **Question 1 at 0:00.** Now: the same still intro card from 0:00 to about 0:12, a round card to 0:16, then the first question (seen in the New Year frames). Cause: `t = max(10.5, d + 0.8)` plus the round 1 card. Drop both cards, start the voice within 0.5 s, move "keep score" to after answer 1. First chapter = "Round 1" at 0:00, which also removes the 10 s chapter problem. Seasonal episodes too.
4. **Say why.** The reveal only says "The answer is X". Show the bank's `why` line on every reveal, but speak it on about 2 of 5 (hard or surprising). Reason: the 150 `why` lines have a median of 16 words and 148 are over 11, so about 5.7 s spoken (estimate at 2.8 words/s), while the spec allows 4 s. Add a `why_short` of at most 10 words for the spoken ones. Use 40 questions, not 50. Drop the words "The answer is".
5. **One rising curve over the whole video.** Easy/medium/hard per round of 10: 6/4/0, 4/5/1, 2/6/2, 1/5/4, 0/4/6 when the theme has enough questions. The current bank has 18/20/12 per theme, so for 40 questions use for example 6/4/0, 4/5/1, 2/5/3, 0/4/6 (12/18/10). Only then may the voice say it gets harder.
6. **Make rounds different.** Now 60 repeats of one card at about 12.4 s each on one background. Per round: own background colour and one twist (true/false, picture, fast round, double points on the last question). After each round 3 s of "Score so far?" and name one real question from the next round. Tiles move in, the right answer pops.
7. **Countdown by difficulty:** 3 s easy, 4 s medium, 6 s hard, beep only on the last 3 s. Now 60 x 5 s = 5 of 13 minutes is countdown, with a beep every second. Update "5 SECONDS EACH" and the description.
8. **Title and thumbnail with a theme:** "Animal Quiz: 40 Questions, Easy to Hard", a striking animal, no "#N", no "General Knowledge", no pink brain.
9. **Outro.** Keep the score table on the left half, leave the right half free for end-screen videos, name the next quiz, end the voice within 1 s of the end. End-screen elements must be set by hand in YouTube Studio.

## Questions
- Proof render: Animals. On data/original_trivia.json (branch sprint/original-quiz-bank) three themes are finished (Animals, The Human Body, World Geography, 50 each). Space, history and inventions sets exist under research/original_quiz_bank/ on that branch but are not in the data file yet. Three themes at two uploads a week last about a week and a half, so publish the rebuilt quiz once a week at first. Update 2026-12-23: all six themes are now in the data file, 300 questions.
- Fallback: when OpenTDB fails, src/questions.py quietly uses old unchecked questions all marked MEDIUM, while the video still promises easy to hard. Fall back to original_trivia.json first. If over 20% still comes from the old set, log it and make the worksheet episode instead.
- New Year bank: replace giveaways such as "What do crowds shout together at the stroke of midnight...?" and "How many days are in a leap year?" for next year.

## How to prove the rebuild
First frame at 0:00 is question 1; first chapter 0:00 and all chapters 10+ s; no "#", "General Knowledge" or untrue hook in 200 generated titles; no easy question in the last round; estimated length 9-14 min; contact sheet viewed by someone who did not build it.

## The five-round pub quiz (24 December 2026, src/pub_quiz.py)
Why: docs/longform-demand-2026-12-24.md, quizzes made of different rounds did better there than lists of 50 on small channels. An episode kind of its own, since 24 December 2026 on every second Wednesday from 30 December on (dates, first episode, stop rule: docs/pub-quiz.md).
- **Start one:** Actions > longform-quiz > Run workflow > `special` = `pub`. Look first with `upload` = `false`. Or `python src/longform_quiz.py --special pub`.
- **Rounds:** Quick Start (11, four answers, from the question bank), Emoji Code (12), Odd One Out (12: 6 picture rows, 6 flag rows), True or False (12 claims), Beat the Choices (8 hard questions: 3 points before the choices show, 1 after). 55 questions, 71 points. A score card and a spoken bridge after every round.
- **Pace:** the only viewer numbers are averages (15 views, 262 s of 714 s; no retention curve). So the third game has to start before 262 s, and tests/test_pub_quiz.py holds it there. Clocks: `CLOCK` and `OPEN`.
- **Material:** `python src/pub_quiz.py` prints how many whole episodes are left without a repeat (6 on 24 December 2026). Claims and odd-one-out rows are in data/pub_quiz.json, what was used is in state/used_pub_quiz.json. When a round is empty the run stops with an error, it does not repeat rows.
- **The price:** the first pub quiz takes questions from five themes (`DONORS`: Movies and TV, Music, History's Strange Moments, Everyday Inventions, Inventions and Everyday Things). A themed episode needs all 50 questions of its theme, so those five themes then leave the themed queue.
- **Rows:** in `odd_pictures` the odd one stands last (the game shuffles them); `apart` lists pairs on one subject that are kept out of the same episode. A push that changes the quiz files also renders a five-question pub quiz as a smoke test.
- **By hand:** end-screen elements go on the right half of the last card.
