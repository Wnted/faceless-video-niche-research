# Long videos: what we know, what people look for, what comes next (24 December 2026)

Spec: sprint item `longform-demand-pass`. Numbers: `research/longform-demand/results.json` (measured 23 December 2026, 23:29 to 23:40 UTC, in GitHub Actions, 1,492 of at most 1,500 YouTube units on the main project). Measuring tool: `tools/longform_demand.py`, by hand: Actions > longform-demand.

## The short answer

1. **We cannot say yet why our long videos get 0 to 15 views.** The number that would decide it, how often YouTube showed them and how many people clicked, is missing.
2. **Our result is low, but not strange.** Most long videos of tiny channels get under 50 views. In our 12 topic searches with normal ranking the middle small channel got 6 to 204 views, except for Bible quizzes.
3. **The clearest thing we can change is the topic and the promise in the title.** Several of our queued titles are made by dozens of tiny channels, and almost none of them gets watched. A few promises do break out on tiny channels: "how long you'd last on every planet", "lost in space", "what scientists found inside ...", Bible quizzes, daily life in an old city for sleep. This holds for the new title of 019 too: we found 46 small-channel videos like it, the middle one had 94 views, and only 10 passed 1,000. The chance of a hit is better there than elsewhere, but most tries still fail.
4. So the queue is in a new order, 12 titles changed, and four new scripts are written for the strongest free topics (two are in the queue, two wait for their second check).

This does not promise views. It moves our tries to places where channels of our size have been watched.

## 1. Why the long videos get so few views

### Known (our own data, 23 December)

| | Quiz channel | Facts channel |
|---|---|---|
| Subscribers | 14 | 7 |
| Average Short | 893 views | 621 views |
| Long videos with numbers | 49-question quiz: 15 views; Christmas quiz: 3 to 4 | zipper: 2; compilation 1: 1; compilation 2: 0 |
| Watched | 49-question quiz: 4.4 minutes on average, 37% of the video; Christmas quiz: 13% | zipper: 16 seconds on average |
| Where the views came from | 72% suggested videos, 17% search, 11% direct | 2 views, both from suggested videos |
| Views that came from our Shorts | 0 | 0 |

- **Channel size:** both channels are almost empty, so no subscribers give a new video its first views.
- **Shorts do not feed long videos.** Not one long view is recorded as coming from a Short.
- **Titles and topics:** zipper, everyday objects and mixed general knowledge. We measured no demand for them, and the everyday-object scripts were already parked.
- **Length:** too few videos to say anything. The one quiz that was watched held people for 4.4 minutes, which is not bad for 13 strangers.
- **Compared with others:** of the long videos from channels under 10,000 subscribers in our weekly watch list (7 to 14 days old), the middle one had 42 views for sleep and space (44 videos) and 47 for quizzes (27 videos). About 7 in 100 passed 500 views.

### Missing

- **Impressions and click rate.** The Analytics API refuses that question, and the Reporting API is still switched off in both Google projects (`local-tasks/011`). Until then "YouTube never showed it" and "people saw it and did not click" look the same.
- **Time.** No long video was 7 days old on 23 December.
- **Numbers.** Five or six videos cannot show whether length, title or topic made the difference.
- **Thumbnails.** Nothing we have measures them. That is why the thumbnail words were left alone: all queued scripts already have a subject picture and at most three words. One exception: 018 now says DAYS, NOT WEEKS, because KIDNEYS SAVE WATER did not fit its new title.

## 2. Demand per topic

How to read it: "small" = the channel has under 20,000 subscribers. Every explained and quiz search asked for English videos from the last 365 days, 4 to 20 minutes long, ranked by relevance (sleep: over 20 minutes). "Middle" is the median. "1,000+" is how many small-channel videos passed 1,000 views. Wikipedia = readers of the matching article in 90 days. Views are totals so far, not views in the first week.

### Explained

| Script | What people type (YouTube autocomplete) | Small channels: videos, middle, 1,000+ | Best small ones (views, subscribers, age, length) | Big channels | Wikipedia |
|---|---|---|---|---|---|
| 019 every planet | "how long would you survive on each planet" and 9 more; "what kills you first on every planet" (only 3 for that wording) | 46, 94, **10** | 1,432,325 (1,840 subs, 58 days, 15 min); 35,307 (880, 17 days, 11 min); 26,554 (3,820, 12 days, 10 min) | 3 videos, up to 14.3M (Fossil, 65,600 subs) | 2,132 (Space exposure) |
| 020 Voyager 1 | "where is voyager 1 right now 2026", "voyager 1 one light day" | sleep search only: 27, 204, 10 | 60,605 (19,200, 37 days, 124 min); 36,801 (2,480, 315 days, 145 min) | strong, up to 4.9M | 433,922 |
| 012 Moon gone | "what if the moon disappeared tonight" | 48, 13, 2 | 537,236 (6,800, 67 days, 6 min, "What If the Moon Fell and Couldn't Stop?"); 4,974 (1,290) | 1 video, 11,460 | 645,710 |
| 009 no sleep | "what happens if you stop sleeping", "sleep deprivation experiment" | 42, 8, 3 | 8,240 (14,100, 93 days, 16 min); 2,678 (252, 1 day, 12 min) | 8 videos, middle 226,652, up to 3.9M | 32,430 |
| 013 can't sleep | "why can't i sleep at night even when i'm tired"; 10 forms of "why do i wake up at 3am" | same search as 009 | same search as 009 | 3.9M is about waking at 3 AM | 53,359 (Insomnia) |
| 005 hole through the Earth | "what if you fell through the earth" | 47, 10, 2 | 1,821 (303, 28 days, 9 min); 1,758 (20, 71 days, 7 min) | none found | 2,698 |
| 011 blue sky | "why is the sky blue" (much of it for children) | 50, 8, 2 | 7,186 (12,700, 148 days, 5 min); 2,080 (184, 341 days, 15 min) | none found | 5,628 |
| 010 time speeds up | "why does time speed up as you get older" | 45, 6, 1 | 1,464 (7,070, 324 days, 13 min) | 4 videos, up to 1.16M | 18,813 |
| 006 false memories | no phrase for our wording | 49, 13, **0** | 369 (18, 65 days, 8 min) | none found | 38,842 |
| 015 fasting | "what happens to your body when you fast", also "for 3 days", "72 hours" | food and water together: 48, 14, 1 | 648 (102, 73 days, 10 min) | 367,757 | 24,477 |
| 018 no water | "what happens when you don't drink water for 3 days", "how long can you survive without water" | same search as 015 | 2,116 (2,040, 24 days, 8 min) | same search | 17,406 |
| 014 holding breath | "what happens when you hold your breath for too long" | not searched | not searched | not searched | 23,500 |
| 017 freezing | 2 phrases, about freezing to death | 49, 19, 1 | 1,248 (8, 17 days, 6 min) | 735,073 | 57,236 |
| 016 scared | nothing for our wording | not searched | not searched | not searched | 40,398 |
| 021 eclipse 2027 | "solar eclipse august 2 2027", "eclipse 2027 egypt", "luxor" | not searched | not searched | not searched | 54,356 |
| 007 microwave | "how was the microwave invented", "how the microwave was invented by accident" | not searched | not searched | not searched | 63,703 |

What stands out: two small channels tried both ways of asking the every-planet question. FAR SIGNAL (1,840 subscribers): "How Long You'd Last on Every Planet" 1,432,325 views, "What Kills You First on Every Planet" 419. First Last (880): "How Long Would You Survive on Every Planet?" 35,307, "What Kills You First on Every Planet?" 205. The second kind came later on both channels, so part of the gap can be repetition. But our title was the second kind.

### Quiz themes

| Theme | What people type | What small channels got |
|---|---|---|
| The Bible | "bible quiz questions and answers", "hard", "for kids" | 33 videos, middle **11,255**, 30 of them over 1,000. 1,318,830 and 1,062,785 (18,600 subs); 239,878 (8,550); 63,543 (4,030); 14,321 (84 subs) |
| Animals | full list of phrases | 32 videos, middle 45, 5 of 35 in the whole search over 1,000. 260,571 (10,300, 104 days, 9 min); 9,053 (118, 297 days, 10 min) |
| World Geography | "world geography quiz questions and answers", "hard" | no search. In the channel lists: question quizzes 1,359 to 7,375 (10,500 to 18,600 subs); country games without vowels or from A to Z 71,714 to 425,124 (10,300 subs, another format) |
| The Human Body | "human body quiz hard", school grades | in the channel lists: 55,511 (10,300, 110 days) and 475 on the same channel, 4,456 (18,600); inside the animal search 867 (1,010) |
| Space | "space quiz hard", "100 questions" | inside the animal search: up to 50 |
| Food, Sports, Movies and TV, Music, History | full lists; "food trivia questions and answers", "movie trivia questions and answers" | no search |
| Inventions, Everyday Things | 3 and 2 phrases only | no search |

Two warnings about the Bible. Almost all of those channels make only Bible quizzes, and only one had under 1,000 subscribers. So 11,255 is not what we should expect. It is still the only quiz theme where small channels are watched again and again.

One more: Quizink (10,500 subscribers), the only channel of this kind that we looked at closely. Its videos from the last four months, 2 to 116 days old:

| Kind of quiz | Videos | Views | Middle |
|---|---|---|---|
| Ten rounds on mixed topics, 27 minutes | 3 | 27,993 to 62,396 | 47,821 |
| Ten rounds on video games, 27 minutes | 1 | 15,230 | |
| Five rounds on mixed topics ("5 Round Pub Quiz"), 14 minutes | 14 | 9,507 to 26,551 | about 17,300 |
| Five different rounds inside one theme or decade (TV, 1990s, animals, music, Halloween) | 26 | 6,904 to 31,111 | about 13,300 |
| 50 questions of one kind in a row (one theme, general knowledge, or animal pictures) | 5 | 3,619 to 7,980 | 5,281 |

So a theme by itself does not hurt: its TV quiz got 28,492, its 1990s quiz 20,237, its animal quizzes 9,221 and 16,703. What does worse there is one long list of the same kind of question, and that is how our episodes are built. Rounds that differ from each other (pictures, who said that, logos) do better, and the ten-round quizzes do best, which can be the length as well as the mix. Older videos had more time to collect views, and it is one channel. Not changed here: it is a new format, see "Open" below.

### Sleep

| Episode | What people type | Small channels |
|---|---|---|
| 003 a day in ancient Rome | "daily life in ancient rome", "ancient rome history for sleep" | history search: 41 videos, middle 49. **88,417** and 40,018 on Rome (2,960 subs, 113 and 70 days, 190 and 147 min); big channels up to 3.1M |
| 004 bread, 1,000 years ago | "medieval life for sleep", "history of bread" | Daily life in medieval Paris 36,897, London 23,928, Venice 26,041; "What Medieval Peasants Actually Ate" only 498 (all the same 2,960 subs channel) |
| 005 lighthouse keeper | "lighthouse stories for sleep" | none seen |
| 011 Voyager | "voyager documentary", "space documentary for sleep" | space search: 27 videos, middle 204, 10 over 1,000. "What Voyager Found at the Edge ..." 36,801 (2,480) and 1,125 (92) |
| 012 moons | "moons of the solar system documentary" | "... Exploring EVERY Moon" 11,210; two about one planet's moons about 15,000 (all 5,390 subs) |
| 013 life of the Sun | "life of the sun from birth to death" | "entire life of a star" 991 on the same channel, a tenth of its usual result |

People also type "no ads", "not ai" and "no ai" behind "history for sleep" and "space documentary for sleep". Part of this audience is avoiding videos like ours. The hits run 110 to 270 minutes; our episodes 003 to 005 are about 64.

## 3. What changed

Dates, cron lines, upload counts, live videos and sleep 001, 002, 006 and 010 were not touched.

**Explained, new order** (the two styles still alternate, so the first scene script and the first explained script follow each other):

| Place | Script | Old place | New title (old title) |
|---|---|---|---|
| 1 | 019 | 4 | How Long Would You Survive on Every Planet, and What Gets You First? (What Would Kill You First on Every Planet?) |
| 2 | 020 | 5 | Where Is Voyager 1 Right Now, and What Surrounds It? (What Is Voyager 1 Flying Through Right Now?) |
| 3 | 012 | 1 | same |
| 4 | 009 | 6 | same |
| 5 | 005 | 2 | same |
| 6 | 011 | 3 | same |
| 7 | 010 | 8 | same |
| 8 | 006 | 7 | same |
| 9 | 007 | 9 | The Melted Candy Bar: How the Microwave Was Invented (The Melted Candy Bar That Changed Every Kitchen) |
| date | 021 | date | Solar Eclipse August 2, 2027: Six Minutes of Night (The 2027 Eclipse: Six Minutes of Night) |

**Scene videos:**

| Place | Script | Old place | New title (old title) |
|---|---|---|---|
| 1 | 013 | 1 | Why You Can't Sleep, and Why You Wake Up at 3 AM (What Your Brain Does When You Can't Sleep, now the reserve title) |
| 2 | 015 | 3 | What Happens to Your Body When You Fast, Hour by Hour (What Your Body Does When You Stop Eating) |
| 3 | 018 | 6 | How Long Can You Survive Without Water, and What Happens First? (What Your Body Does When You Don't Drink Water, now the reserve title) |
| 4 | 014 | 2 | What Happens When You Hold Your Breath Too Long? (What Your Body Does When You Hold Your Breath) |
| 5 | 017 | 5 | same |
| 6 | 016 | 4 | same |

**Quiz themes:** The Bible, Animals, The Bible: Easy Mix, World Geography, The Human Body, The Bible: Characters, Space, Food and Drink, Sports, The Bible: Hard, Movies and TV, Music, History's Strange Moments, Everyday Inventions, Inventions and Everyday Things. The standard title is now "Bible Quiz: 50 Questions and Answers, Easy to Hard", because "questions and answers" is what people type.

**Sleep:** 003 moves up behind 012, 013 goes behind 003 and before 004. New titles:

- 003: Daily Life in Ancient Rome, Hour by Hour
- 004: One Year of Medieval Village Life, From Field to Bread
- 011: What Voyager Found on the Long Way Out of the Solar System
- 012: The Major Moons of the Solar System, One by One

Each new title was held against its script. 003 to 005 and 011 to 013 still wait for approved clips or checks, so the order counts only when those are done.

## 4. The next 10 long videos

Views are what small channels got, so they are the best cases and not a forecast. "What scientists found" was searched by most views, so its numbers are only top results. "Written" scripts wait in `scripts/longform_explained/to_check/` until a second session has checked them; "checked" ones stand in `queue/`.

| # | Topic and working title | Evidence (views, subscribers, age) | What makes ours different | State |
|---|---|---|---|---|
| 1 | What Happens If an Astronaut Drifts Away From the Space Station? | "What Actually Happens to an Astronaut Lost in Space?" 2,301,499 (3,820, 33 days, 11 min) | our own orbit calculation: which push brings you back after 93 minutes; the real empty suit of 2006 | 023, checked, in the queue, place 2 |
| 2 | What Scientists Found Under the 37-Mile Crack in Ethiopia | "What Scientists Found Inside the 26-Foot Crack in Ethiopia" 377,196 (468, 22 days, 14 min). That channel's other videos got 283 to 967, so it was the topic | corrects the myth of one open canyon; pools of magma per second; what happened in 2025 | 022, checked, in the queue, place 4 |
| 3 | How Long You'd Last Near Every Kind of Black Hole | "How Long You'd Last Near Every Black Hole" 61,350 (3,820, 16 days). The 197,163 (4 days) on the same channel is about how long the Earth would last, another angle. Against it: "How Long You'd Last Falling Into Different Black Holes" got 398 in 7 days on the 1,840 channel that had the 1.4 million hit | our own numbers: from the point where it hurts to the center is 0.095 seconds for every size; the gentlest one is the one whose light cooks you | written: 024, needs the second check |
| 4 | How Long You'd Last in Every Era of Earth's History | 14,256,524 (Fossil, 65,600 subs, 135 days, 16 min): a middle-sized channel, no small one seen | same two-round game as 019, with the air of each era; on a one-year calendar the air is good only from 28 November | written: 025, needs the second check |
| 5 | What Scientists Found Inside Ötzi, the 5,300-Year-Old Iceman | 352,964 (1,420, 28 days, 16 min); famous bodies 1,942,730 (4,270, 53 days) | last meal, arrow, tattoos and genes, only from the papers | checked, in the queue: 026 |
| 6 | What Happens to the Planets Over a Trillion Years | 105,622 (880, 10 days, 14 min) | one clock on screen, one step per chapter | checked, in the queue: 028 |
| 7 | What Scientists Found in the DNA of the Dodo and the Tasmanian Tiger | 697,613 (3,360, 72 days); 508,824 (2,000, 43 days). A repeat of the tiger on the same channel: 11,008 | what DNA can and cannot bring back | checked, in the queue: 027 |
| 8 | Can Anybody Hear a Stradivarius? What the Blind Tests Found | 176,213 (957, 10 days); follow-ups 24,661, 6,952, and the blind-test angle itself only 454 | lead with the wood, not with the test | checked, in the queue: 029 |
| 9 | How Long You'd Last on Every Moon | 13,707 (1,840, 56 days); "earth moved to every planet's orbit" 14,886 (880, 8 days) | follow-up only if 019 works | idea |
| 10 | The Rainforest That Grew Beside the South Pole | 3,286,890 (3.19M subs, 81 days); small: 20 discoveries in Antarctica 55,869 (1,420, 10 days) | the drill core, step by step | idea |

For 9 and 10 no source has been opened yet. The claims in other people's titles were not checked. One of the "found" hits in the search is about a metal cube in a meteorite and looks invented. We copy the promise, never the claims.

## 5. Limits of this measurement

- One search per topic, one evening. YouTube's relevance ranking decides which videos we saw.
- The animal search asked for four themes at once and returned almost only animal quizzes.
- Not searched on YouTube, only autocomplete and Wikipedia: 007, 014, 016, 021, sleep 005 and most quiz themes. There was no quota left for them.
- The channels we looked at closely were chosen because they had a hit. That shows what works on them, not how many channels tried and failed.
- Our estimate for the main project on 23 December (Pacific day) is about 9,340 of 10,000 units with this measurement in it. That is worked out from the workflows, not read in the Google console.

## 6. Open

- Done 24 December (sprint/longform-scripts-check): second fact check of 022 and 023. The order is now 019, 023, 020, 022, 012, 009, 005, 011: 023 has the strongest evidence of a small channel (2.3 million views at 3,820 subscribers with the same length), 022 the next (377,196 at 468). 020 is made one slot later, so read its Voyager post again before that day. Dabbahu, Gabho and Krafla are no longer spoken, because no source gives an English pronunciation; Hayli Gubbi and Erta Ale are.
- Second fact check of 024 and 025 by somebody who did not write them, then their pictures and the queue. What to look at first stands in `fact_check.note` of each script.
- The names in the Bible quiz (Shadrach, Balaam, Eutychus, Israelites and 14 more) were read wrong by the voice until 24 December. The respellings and their speech-to-text check come from sprint/voice-quiz-leftovers. A machine listened, no person did: hear the first Bible episode when it is up on 26 December.
- Judge 019 and the first Bible quiz after 14 days. Three more Bible sets of 50 new questions are ready (sprint/bible-quiz-2): Easy Mix, Characters and Hard. By the simulation of 24 December they come on 23 January, 6 March and 1 May 2027. If the first Bible quiz stays under 100 views, move them down in ORDER of `src/quiz_theme.py`.
- Test one quiz with five clearly different rounds against our plain list of 50 questions, on one theme or mixed (Quizink's numbers above: the variety of the rounds matters more than the theme). Starts on 30 December: docs/pub-quiz.md.
- Impressions: switch on the Reporting API (`local-tasks/011`).
