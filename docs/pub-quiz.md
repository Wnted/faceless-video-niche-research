# The five-round pub quiz, live from Wednesday 30 December 2026

Code: `src/pub_quiz.py`. Why it exists: `docs/longform-demand-2026-12-24.md`. How a round works: `docs/quiz-longform-notes-1223.md`.

## When it runs
- It takes the Wednesday slot of `longform-quiz` on 30 December and then every second Wednesday (13 and 27 January, 10 and 24 February, 10 March). It replaces the episode of that slot, so there is no extra upload and no extra quota.
- A late cron or a catch-up run counts for the slot until 13:00 UTC on Thursday. One slot never gets two pub quizzes.
- Any fault (no voice, broken or silent file, a render over 45 minutes) gives the slot to the next themed quiz. A failed pub quiz leaves no file and no state behind.
- A season with less than a week left goes first. Otherwise the season takes the next slot: Valentine's Day moves from 13 to 16 January.
- The banks hold 6 episodes (24 December). When they are empty the slot goes back to the normal quiz by itself.
- Anything chosen by hand (`special`, `theme`) wins. `special` = `pub` still makes one by hand and then fails loudly instead of falling back.

## The calendar
`python tools/quiz_calendar.py` runs the real program for every slot, without voice, pictures, network or upload. Result of 24 December, with the state of that day:

| Date | Quiz | Date | Quiz |
|---|---|---|---|
| Sat 26 Dec | The Bible | Sat 30 Jan | worksheets |
| **Wed 30 Dec** | **pub quiz 1** | Wed 3 Feb | Easy Bible |
| Sat 2 Jan | flags and emojis | Sat 6 Feb | World Geography |
| Wed 6 Jan | Super Bowl | **Wed 10 Feb** | **pub quiz 4** |
| Sat 9 Jan | worksheets | Sat 13 Feb | Human Body |
| **Wed 13 Jan** | **pub quiz 2** | Wed 17 Feb | St. Patrick's Day |
| Sat 16 Jan | Valentine's Day | Sat 20 Feb | Bible Characters |
| Wed 20 Jan | worksheets | **Wed 24 Feb** | **pub quiz 5** |
| Sat 23 Jan | Animals | Sat 27 Feb | Space |
| **Wed 27 Jan** | **pub quiz 3** | | |

19 slots, 19 videos, no question back within 60 days, also not in other words and not from the Christmas and New Year quizzes of 20 and 23 December (10 random seeds, a cron that is 9.6 hours late, and the pub quiz broken on every date). The first version of this check compared exact words only and said "no repeats" when there were some: "Chambers in the human heart?" on a worksheet and "How many chambers does the human heart have?" two weeks later. Now `worksheet_long.same_question` decides: the same answer, and most of the words or one very rare word in common. All same-answer pairs of the banks were also gone through by eye once. What changed:
- A long worksheet never asks what a themed or seasonal quiz also asks (11 rows of the normal text packs, more in the Christmas and New Year packs). The Shorts keep those rows.
- Two sheets of one episode no longer ask the same question. Geography and Ocean Life share some.
- A themed question that the Christmas or New Year quiz asked in other words waits 60 days (LEGO, Play-Doh, the teddy bear, the northern lights). So `python src/pub_quiz.py` shows 5 episodes until 18 February and one more after that.
- The worksheet and flag/emoji episodes had no memory. They drew from the same 18 questions a pack every time, and from the same emoji puzzles as the pub quiz. `state/seen_long_quiz.json` now remembers 60 days. When too little is left, the slot becomes a themed quiz. That is why there are more themed quizzes in February than before, and why the Easy Bible and Bible Characters quizzes come earlier than the 6 March that the older simulation gave. There are still two other themes between them.
- "How many chambers does the human heart have?" stood in the Valentine's bank and in the Human Body quiz. The Valentine's one is now about the stethoscope.

Not covered: the two mixed quizzes of 19 December, because their questions are stored only as codes. Shorts draw from the emoji packs too and keep their own list. An emoji puzzle can be in a Short and in a long quiz.

## The first episode
It is fixed in `data/pub_quiz.json` (`planned`), so that exactly the checked rows go out. If one of them is gone or used, the episode is drawn like the later ones.

What was weak and is changed:
- After question 1 the voice only said "every round is a different game". Now a card shows the five games and lights each one up when the voice names it, inside the first 20 seconds.
- Flag questions took about 17 seconds because the voice read two long sentences. Now: "Which country is not in Africa?", "Jamaica. It's in the Caribbean."
- In round one the right answer was A five times out of eleven, once three times in a row. Now it never stands in the same place twice in a row.
- Long emoji answers were small. They now use two lines.
- "Corn, rice, rice plant, potato" is gone from the bank (now: tennis, badminton, table tennis, bowling), and a second row with musical instruments is out of this episode.
- The Emmy line said "Engineers nicknamed that part the Immy", which sounds like "the Emmy". Now: "The nickname of that part was Immy, with an I."
- The final ends on a question that people can get without the choices.
- One voice for every pub quiz, the best-graded English one in `docs/quiz-design.md`. Before it was one of four at random.

Every answer and every fact line of the 31 bank questions was read again on 24 December on its own source page. For three fact lines another Wikipedia page was needed (Jean-Baptiste Lully, Robert Chesebrough, Gymnasium). The emoji codes, picture rows and flag rows were gone through one by one. The regions come from the CIA World Factbook folders.

A full render of 24 December (GitHub Actions, the program chose the episode by itself for 30 December): 12:30 long, menu at 0:11, round two at 2:14, the third game at 4:00. Frames of every question and answer, of every transition and of each of the first 35 seconds were looked at. The whole sound was turned back into text and compared with the script: all 55 answers are spoken and match; the 9 places that differ are mishearings of short words by the speech model. No silent gap longer than 2.5 seconds. Nobody has listened to it by ear. The new Emmy line came after that render.

Episodes 2 to 5 were drawn by the program and then read row by row as whole episodes on 27 December (answers, wrong choices, no subject twice). They stand under `planned` and run by themselves; a row that another quiz used up first is swapped for one of the same kind and level (simulated to 24 March: 2 to 5 emoji puzzles an episode). One question about the stethoscope left episode 2, because the Valentine quiz three days later has it too. Episode 6 (10 March) is drawn from what is left; those rows are checked, the episode as a whole is not.

## Title and thumbnail
- Title: **Pub Quiz in 5 Rounds: Emoji Codes, Odd One Out, True or False + More**
- Thumbnail: crossed swords + dove = ?, over 5-ROUND PUB QUIZ. It is a real code from round two (War and Peace) and can be solved on the spot. Later episodes use a code of their own.
- Compared with: Quizink, 10,500 subscribers, the only small channel with this format in our measurement (`research/longform-demand/results.json`). All 14 of its videos called "5 Round Pub Quiz" open with the number of rounds and "pub quiz" and then name the five rounds. They have 9,507 to 26,551 views. Its three lists named only by a topic and "Trivia Quiz - 50 Questions" have 4,604 to 6,286. One channel, and the format differs as well as the title, so this is a hint. We use the same two promises in our own words, and all of them are true.
- Not compared: its thumbnails. The image server of YouTube cannot be reached from the build session.

## Continue or stop
The program applies this rule itself in every pub quiz slot. To read the numbers: `python src/pub_quiz.py --verdict`.
- Every video is measured at the same age, from the first daily report in which it is 28 to 35 days old: views and minutes watched. A report without the minutes (YouTube Analytics did not answer) is skipped and the next day counts.
- The middle pub quiz is compared with the middle themed quiz. Two of each are needed.
- **Two or three pub quizzes:** stop when both numbers are under two thirds of the themed ones.
- **Four or more:** stop when both numbers are lower.
- Otherwise it goes on. After a stop the Wednesdays go back to the normal quiz.
- By the calendar the first decision falls in the slot of 24 February: two pub quizzes (30 December, 13 January) and two themed ones (26 December, 23 January) have their 28 days by then.

Read it with care. The numbers are small, the first themed quiz is about the Bible, the theme with the most demand, and views in the Christmas weeks are not like views in January. A result of 30 against 45 views says very little. "Stop" only means that the slot goes to the other quiz again.
