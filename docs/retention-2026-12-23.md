# First seconds of our Shorts, and first views of our long-forms (23 December 2026)

Data: state/report_history.json of 23 December (YouTube Analytics, about 2 days behind), state/videos.json, state/videos_facts.json, state/weights.json, state/report.md. Only Shorts with engaged-view data and at least 20 views count: 15 quiz, 8 facts. Outside sources: "opened" means the passage was read. "Excerpt" means only a search result was seen, because support.google.com and blog.youtube are blocked from here.

## Short version
- Most views end almost at once. 57 of 100 quiz views and 71 of 100 facts views (medians) never become an "engaged" view. Whoever stays watches about 26 s (quiz) and 14.5 s (facts), by YouTube's own average.
- Our data shows where it leaks. It cannot show what fixes it: too few videos, and format, topic, voice and look changed together.
- Shorts earn nothing now and cents later. The money is in long-form hours, and our Shorts have sent 0 measured viewers there. So a link from Shorts to long-forms ranks above any new opening, but it needs a browser.
- Built: a facts opening test (starts at the next fitting script) and a worksheet test (queued behind it). They never run together.

## What our own data supports

| Finding | Numbers | How sure |
|---|---|---|
| Facts lose more people at the start than quiz | median engaged share 29% (n=8, range 20-51%) against 43% (n=15, 13-55%) | Direction. Other channel, other topics |
| "3 to 16 seconds" is seconds per view with swipes included | median 4.9 s for facts (3.9-23.8), 12.9 s for quiz (3.6-20.0) | Measured |
| Viewers who stay watch much longer | YouTube's average view duration: median 14.5 s facts, 26 s quiz. Watch minutes divided by engaged views gives more: 18.3 s and 28.9 s | Measured. We do not know why the two differ |
| Shorts with a higher engaged share have more views | rank correlation 0.62 facts (n=8), 0.38 quiz (n=15) | Weak. Cause unknown |
| Longer quiz Shorts have a lower engaged share | rank correlation -0.74 (n=15) | Mixed up with format: the long ones are mostly old flags and trivia |
| Flag Shorts with a title card until about 4.5 s did worse than one with the puzzle on frame 0 | 21%, 21%, 29% before the 19 December redesign, 42% after | 3 against 1. More than the card changed |
| Emoji holds best | 45%, 48%, 50%, 55% (n=4) | Direction |
| Our Shorts do not feed our long-forms | 25,651 Shorts views, 0 recorded long-form views from Shorts | Measured. No related-video link has been set by our code |
| Long-form views so far | 22 in all on 5 live videos. Of 20 with a listed source, 15 came from suggested videos (13 of them on one video), 3 from search, 2 had no known link | Far too few to judge anything |

## What is only a guess
- That space topics hold better: 42% and 45% (n=2) against a median of 28% for the other six, but a candy-bar and microwave Short has the highest share of all (51%).
- That the big hook card helps: 29%, 42%, 51% with it (n=3), 20-28% without (n=4). It is already the frozen default.
- Voice, style, hook wording and upload hour. Every one has 1 to 4 videos per option.
- Why long-forms get no views. We have no impressions yet, so "not shown" and "not clicked" look the same (local-tasks/011 turns the data on).

## Outside evidence
- **Opened:** Snap measured 90,000 short videos (arXiv 2410.00289). The share of viewers who pass 5 seconds tracks the (length-normalized) average share watched with a correlation of 0.926. The authors also say platforms typically show a new video to a restricted number of users first, for example one hundred. It is Snapchat, not YouTube.
- **Opened:** a 2025 paper on two public micro-video datasets, MVA and KuaiRand-Pure, finds most skips in the first five seconds (arXiv 2504.03107).
- **Excerpt:** YouTube counts a Short view when it starts or replays, and an engaged view when the viewer keeps watching. Program pay and eligibility use engaged views (https://support.google.com/youtube/answer/2991785).
- **Excerpt:** the related-video link on a Short is set in YouTube Studio (https://support.google.com/youtube/answer/14075157). A tool vendor says the public API cannot set it (https://help.opus.pro/docs/article/link-shorts-to-original-video.md). Unverified.
- **Excerpt:** for long-form, YouTube's help page says a good first 30 seconds is one that matches the title and thumbnail (https://support.google.com/youtube/answer/1715160).
- **Not found:** any controlled test of hook wording, question openings or pacing on Shorts, or measured data on how small channels get their first long-form views. The "70% viewed" target and "the first 3 frames decide" come from blogs without a method. We do not use them.

So the outside evidence supports one idea: get people past 5 seconds. It does not say how.

## Ranked changes, by expected money
No dollar figure is given: nothing we have supports one.

1. **Set the related-video link on Shorts to a fitting long-form. Not built, needs a decision.** It is the only change here that can add long-form hours directly. For scale only: if 1 in 1,000 of our Shorts views had tapped, that is about 26 long-form views, more than all five long-forms have. It needs a signed-in browser and changes live videos. Test: link every second new Short, compare "Shorts" traffic in the long-form report.
2. **Long-forms people search for, with clear thumbnails. Already being built by others** (themed flags, subject thumbnails). Judge when impressions are in.
3. **Facts Shorts: ask "Real or fake?" on the hook and answer it before line 1. Built, first in line.** Facts has the lowest engaged share. Quiz gives the viewer a job on frame 0 and facts does not. That this is the reason is our guess, so it is a test.
4. **Worksheet quiz: first answer sooner. Built, queued.** With a spoken hook the first answer now lands after 6.3 s, without one after 4.4 s (medians over 72 generated sheets, voice lengths estimated). In the flags and emoji Shorts rendered today it came at 3.3 s and 4.2 s. The test version answers at 4.5 s and 3.0 s.

There is no fifth. New voices, looks or hook lines cannot be measured at 2 Shorts a day.

## The two tests (learn.OPENING_TESTS)

| | opening (facts) | row1 (quiz worksheet) |
|---|---|---|
| Control | std: today's start | std: normal think time on row 1 |
| New | guess: REAL OR FAKE? pills from frame 0, asked by the voice, "It's real." with a stamp before line 1 | fast: 1 s of countdown after the voice on row 1, answer never before 3 s, rest unchanged |
| Runs on | scripts in data/opening_guess.json: 28 queued scripts whose hook is a plain checked fact | every worksheet Short |
| Size | 12 of each | 12 of each |
| Starts | now | after opening is full and the quiz content tests are done |

- **One at a time:** learn.opening_state allows one running opening test over all channels. The versions are dealt in random pairs, so upload dates stay balanced. The older facts arms (voice, style, labels, 3D shots, ending) keep running and are not balanced across the versions. The report names any option that differs by 3 or more Shorts; check those before trusting a verdict.
- **Honest hooks:** what-ifs, "probably", sky events on a coming date and danger advice are not on the list, because "It's real." would be wrong or silly there. If a hook is edited, the script drops off the list by itself. A new script joins only when someone adds it.
- **Reading it:** state/report.md has a "First-seconds tests" section. Verdict on the engaged share: keep a version if a shuffle test gives p under 0.1 and seconds per view are not lower. Otherwise "no clear difference". Seconds per view = watch minutes divided by all views. After 12 each, both versions keep being made as a normal arm until someone freezes the winner; the report then says what to add to learn.FROZEN. The worksheet test may start while the facts verdict still waits for its last views: they run on different channels.
- **What it can see:** the engaged share varies by about 11 points between facts Shorts, so 12 against 12 finds a difference of about 13 points in 4 of 5 cases. A smaller gain will look like nothing.
- **How long:** 28 of 65 queued scripts fit, so at 2 Shorts a day expect about 4 weeks.
- **Known limit:** "guess" also makes the Short about 2 s longer. Part of any effect could come from that. And the answer is always "real": regular viewers may notice.

## Before and after
Same script and picture, frames at 0, 1, 2, 3, 4, 5 and 6 s. Local renders: NASA pictures (PIA19400, PIA24622) stand in for the stock clips.

Facts, std (top) and guess (bottom, 2.3 s longer in this sample):

![facts](img/retention-facts-before-after.jpg)

Worksheet, std (top, first answer at 5.2 s) and fast (bottom, at 3.8 s), same moments:

![worksheet](img/retention-row1-before-after.jpg)
