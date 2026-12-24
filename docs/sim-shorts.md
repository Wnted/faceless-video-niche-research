# Simulated what-if Shorts (test, OFF since 2026-12-24, being rebuilt at a faster pace)

**Status 2026-12-24:** the owner saw the first cow video and found it good but not stimulating enough ("like 50% of people to stay"). sim-001, 002 and 003 are rewritten and rebuilt at the pace below. The three scripts have their second fact check. The switch is off until the owner has seen the new cow video. sim-004 to 006 carry a `hold` and cannot post before they are rebuilt; sim-007 to 012 are still the old slow kind, and the pace rule refuses them too. One frame per second of each new video: docs/sim-sheets/sim-001.jpg, sim-002.jpg, sim-003.jpg.

## The pace rule
`pace()` in src/sim_core.py fails a render, before the pictures (from the plan) and again on the finished pictures (the cuts are measured in the frames by `find_cuts`):
- no shot over 3 s, none under 0.45 s, at least 11 shots, and never the same view twice in a row;
- at least one sound per 3 s and no gap of 3 s without one; every cut has its own sound (a test checks this);
- 22 to 28 s, 165 to 190 spoken words a minute, no pause in the voice over 0.2 s (longer ones are cut out).

The measured pace is stored as `render.pace`; without it (an animatic) `ready_error()` refuses the file. Most shots are about 1.2 to 1.6 s, quicker than the 1.5 to 2.5 s asked for: the longest is what the rule guards, because the owner found the first ones too slow.

What a rule cannot measure, so look for it in the animatic: every line makes something worse or odder, the character reacts, the camera changes place and size, the end pays off something from the start, and the last shot ends on the first frame.

Measured in the finished files (run 51598862016, 2026-12-24):

| Video | Length | Shots | Longest | Sounds | Words a minute | Longest pause | Loudness |
|---|---|---|---|---|---|---|---|
| sim-001 cow | 26.6 s | 22 | 2.3 s | 46 | 189 | 0.18 s | -14.3 LUFS |
| sim-002 stairs | 23.4 s | 15 | 2.4 s | 39 | 187 | 0.17 s | -14.2 LUFS |
| sim-003 jump | 27.1 s | 21 | 2.3 s | 46 | 188 | 0.18 s | -14.7 LUFS |

Two speech-to-text models wrote all three down. The smaller one heard "plane" as "queen" (sim-001) and "your shoe" as "you're sure" (sim-003), the larger one had both right; the other differences are only spelling or the way a number is written. No person has listened yet. Whether the new pace keeps more people is not known before they are posted.

## Write a fast script
Seven to fourteen short lines. `hook_shots` and `shots` on each line are lists of `{"view", "at", "sfx"}`: the view is a function in the scene (src/sim_fast_scenes.py), `at` is a word of the line or a share of it, `sfx` is a list of `[seconds after the cut, sound, loudness]` with names from src/sim_sounds.py or src/sfx.py. `note_line` is the one line that shows the assumption, 70 px high, once. Cuts on a word and captions follow the spoken `say` text, and a word after a breath starts where the voice does (`word_times`, `words_of`); no caption runs over a full stop. `note_y` 440 puts the assumption under the number, where the title of the app cannot cover it. `speed` is the reading speed, `bed` the rhythm under the voice (it opens up and gets louder with the story, and dips under every word). The number plate still comes from the calculation.

Build a scene with `Stage` in src/sim_fast.py: `S.view("name")` holds one shot, everything it does not show is hidden, so each shot can be a different place. The kit has faces with blinking eyes, a cow, a dog, a gull, people, balloons, bursts, wind and a plane.

Work in rounds: `gh workflow run sim-shorts.yml --ref <branch> -f ids='["sim-001"]' -f animatic=true` gives a small version with every third frame and the full sound in about ten minutes; look at it second by second, then make the full render.

One absurd question in the first second, answered by a Blender simulation with a running number, 20 to 35 s, with a twist that leads back to the question. Facts channel only. Built 2026-12-23 (sprint/simulated-whatif-shorts), switched on 2026-12-24 (sprint/sim-shorts-go-live) after the lead had looked at frames of all six and approved the look.

## What the evidence says, and what it does not
- **The hint:** the owner liked three TikToks of this kind (0.55M to 1.9M views). Only their captions are known, three picks are not a sample, and TikTok is not YouTube. Nothing was copied from them: no title, character, sound, team or brand.
- **Our own data (public view counts in state/winners/*.json):** "What If You Kept Digging Straight Down?" 4.8M views on a channel of 23.7k, "What If You Dug a Hole Through the Entire Earth?" 1.30M on 2.1k, "What If a Cookie Ate the Speaker's Magnets?" 1.31M on 1.1k, "What If You Drove a Car to the Moon?" 0.75M on 9.6k. In docs/winners.md the physical what-if had the highest median of 22 niches. The narrower group that fits these six best is weaker: what-ifs about space, the body and the physical Earth had a median of 331,000 views, from 113,000 to 1.30M, over only 6 videos.
- **The limit of that data:** the list was collected because the videos won. It shows that small channels can win with the idea, not how often they fail.
- **Public web (read in search excerpts of 2026-12-23, the pages were not opened):** vidIQ reports that the 3D animator Jake Fellman passed 1.5 billion views in about 80 days with short 3D animations, at five to eight hours of work for under 30 seconds. Another creator reports about 15,000 views a video after 30 days of 3D simulation Shorts. So 3D can win big, and can also stay small.
- **Not found:** no independent study of simulated what-if Shorts. Winners get written about, failures do not.
- **A risk:** YouTube's inauthentic-content policy covers mass-made template videos (read in search excerpts only, the policy page was not opened). So each Short has its own scene, camera and joke, the test stops at 6 unless the rule below says continue, and at least 4 other Shorts sit between two of them.

## Files
| What | Where |
|---|---|
| Scripts, each with its calculation and opened sources | scripts/facts_sim/queue/: sim-001 to 006 are the test, sim-007 to 012 wait for a later check |
| Numbers, counter, rules, switch, verdict | src/sim_core.py |
| Fast scenes (sim-001 to 003) and their kit | src/sim_fast_scenes.py, src/sim_fast.py |
| Cartoon sounds, all made from code (CC0, assets/audio/LICENSES.md) | src/sim_sounds.py |
| Older slow scenes | src/sim_scenes.py (4 to 6, the base kit and the renderer), src/sim_scenes2.py (7 to 12) |
| Voice, overlay, sound, video | src/sim_shorts.py |
| Listening check by speech-to-text | tools/sim_listen.py |
| Dry run of the next days | tools/sim_schedule.py |
| One frame per second of the fast videos | docs/sim-sheets/ |
| Finished videos that may be posted | scripts/facts_sim/ready/ |
| Render, never uploads | .github/workflows/sim-shorts.yml |
| Place in the rotation | make_facts and make_sim in src/make_video.py |
| Earth texture | assets/sim/earth.png, drawn from Natural Earth coastlines (public domain) |

`python src/sim_core.py` recalculates every script and prints the steps. A spoken number that differs from its calculation, or has none, is an error and does not render. That covers digits and number words in the lines, the title, the question on screen, the note and the claim in the description. The number on screen comes from the same calculation, and the description lists every input with its source. Every input with a source needs a quote that states exactly that number, converted by the unit that stands in the quote (`_UNITS` in src/sim_core.py), so a slip of 10, 100 or 1000 is an error. Every source must back a number.

The first frame shows the absurd thing itself, never the empty stage, and the last frame is the same picture. In a slow script the assumption line stays the whole time, 54 px high (5% of the picture width). `card_y` in a script moves the question on screen when it would cover the picture. `tags` on a line put a short label under the counter; a number in it must be spoken in that line.

## Make a video
`gh workflow run sim-shorts.yml -f ids='["sim-001"]'` makes the voice, shares the frames between eight machines (one machine would need well over an hour) and joins them. The run ends in a private draft release `sim-shorts-<run id>` (every run by hand makes one; delete it after the review) with the video, a sheet of 20 frames, the description, `<id>-render.json` and `<id>-heard.json`. A push to main that changes the scenes only renders six small frames per script.

1. Look at the video, not only at the sheet.
2. Put it in scripts/facts_sim/ready/ and copy `<id>-render.json` into the script as `render`, with `looked` = who looked and when.
3. Listening check: `python src/sim_core.py --heard sim-001 out/sim-001-heard.json`. The file comes from two speech-to-text models that wrote down the finished mp4 (tools/sim_listen.py, a step of the workflow). The script then says `how: speech-to-text`, the model names, the misheard words and the sha256 of the file. It never says that a person listened. A person who did listen is stored with `--heard sim-001 "name"`. Without a record of exactly this file the video is not posted.

The posting job never renders. It posts exactly the file that was looked at: another file, or a script that changed after its render, is skipped.

The repository is public, so a video in scripts/facts_sim/ready/ can be downloaded by anyone before it is posted, and it stays in the git history. Commit only finished versions.

## How the first, slow versions looked and sounded (2026-12-24, history)
All six were rendered again and are in ready/: sim-001 and 002 in run 51522416296, sim-005 and 006 in run 51522437157, sim-003 and 004 after the review in run 51538676501. Length 21.3 to 27.2 s, loudness -14.3 to -15.6 LUFS.

Changed since the first review: every opening shows the absurd thing itself (the flying cow, the stairs with the whole Moon, everybody in the air, a full glass box, pizzas to the horizon); the question no longer covers the balloons; the assumption line is bigger; the sea reaches the horizon, is dry both after 4.2 trillion years alone and after 529 years together, and keeps its crowd to the end; labels say what the air molecule and the red bar are; the counter of the box ends on 0.001 like the voice; the parasol is a striped dome; the Moon has a round outline.

Listening check: faster-whisper small.en and medium.en wrote down all six files. **No person has listened.** Misheard words, one model each time while the other one had it right:

| Video | Second | Script | Heard | Model |
|---|---|---|---|---|
| sim-004 | 21.4 | put | pick | small.en |
| sim-005 | 17.1 | one thousandth | 1,000th (the same words in digits) | medium.en |

A model guesses from the sentence, so it can miss a word that sounds odd to a person.

The dry run of 14 days puts sim-001 to 006 in slots 1, 6, 11, 16, 21 and 26 of 28.

Honest verdict on the frames: a clean, consistent toy look, simple cartoon 3D, not realistic 3D.

## The next six (sim-007 to 012), waiting
How many mice weigh as much as an elephant, digging through Earth with a spoon, one noodle around Earth, a bedroom full of popcorn, a cloud on a scale, ants that carry you off in bed. Written 2026-12-24, sim-012 rendered in run 51522867161, sim-007 to 011 again after the review in run 51538679578. They stand at `pass: 1`, so nothing can post them. The videos are only in the draft releases `sim-shorts-51522867161` (use only its sim-012) and `sim-shorts-51538679578` (sim-007 to 011): keep both until the later check, then put the approved files in ready/ and set `max` as written below.

Both speech-to-text models heard them. Misheard: sim-007 "seesaw" as "seashore" (both models, so listen to that word or change it before it is approved), sim-011 "tonnes. 3,400" as "tons, 3 ,400" (both, only the way it is written). sim-011 uses 0.3 g of water per cubic meter, the same number as facts script 156.

## The switch
`"on"` in data/sim_shorts.json. `gap` = other Shorts between two simulated ones, `max` = size of the test. A script is posted only when all of this holds, and it is checked again right before each post:
1. A second fact check (`pass: 2`) by someone who did not write it: sources opened, calculations repeated, then `python src/sim_core.py --checked sim-007 "name"`. That stores a fingerprint of the text, claim, sources and calculation, so any later edit needs a new check. The body weight table opens through the NCBI service: efetch.fcgi?db=pmc&id=3408371.
2. A finished video that was looked at, with a listening check, whose file and script are both unchanged since then.
3. The rule below does not say STOP, and after the first six it says CONTINUE. sim_core.pick() checks this by itself.

A simulated Short takes the place of a normal one, so the number of uploads stays the same. Dated scripts and follow-ups of a hit go first. On any fault, a broken switch file included, the slot gets its normal Short. A fault in the next approved script holds the test back until it is mended (the log names it); no later simulated Short takes its place. The test suite fails while an approved script in the queue cannot be posted, so this is seen before the slot comes. A script without a second fact check is no fault and is passed over. Uploads carry `arms.format = "sim"`.

`python tools/sim_schedule.py` runs the real rotation code for the next 14 days in a temporary copy, without rendering or uploading, and compares every simulated Short with the approved file. `--fault sim-002:changed` puts a fault in.

## When to continue, when to stop
`python src/sim_core.py --verdict` applies this rule to state/videos_facts.json. Compared are the views after 24 h and the engaged share, both as medians, against all other facts Shorts published since the first simulated one (at least 6).
- **Stop early:** 3 or more simulated Shorts are measured and every one has less than half the median of the others.
- **Continue** after 6: at least 1.25 times the median views of the others, and an engaged share that is not lower. Then give sim-007 to 012 their second check, a look and the listening check, and raise `max` from 6 to 12, the largest value the test suite accepts. With `max` at 12 the seventh is still held back until the rule says CONTINUE. A new scene needs its name in SCENES in src/sim_core.py.
- **Stop** after 6 in every other case, a draw included: this format costs a new scene and a long render each time, so equal is not enough. Set `"on": false`.

Six Shorts against about 24 is a small test. It can show a large difference, not a small one.
