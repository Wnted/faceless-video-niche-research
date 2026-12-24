# Simulated what-if Shorts (test, OFF)

One absurd question in the first second, answered by a Blender simulation with a running number, 20 to 35 s, with a twist that leads back to the question. Facts channel only. Built 2026-12-23 (sprint/simulated-whatif-shorts).

## What the evidence says, and what it does not
- **The hint:** the owner liked three TikToks of this kind (0.55M to 1.9M views). Only their captions are known, three picks are not a sample, and TikTok is not YouTube. Nothing was copied from them: no title, character, sound, team or brand.
- **Our own data (public view counts in state/winners/*.json):** "What If You Kept Digging Straight Down?" 4.8M views on a channel of 23.7k, "What If You Dug a Hole Through the Entire Earth?" 1.30M on 2.1k, "What If a Cookie Ate the Speaker's Magnets?" 1.31M on 1.1k, "What If You Drove a Car to the Moon?" 0.75M on 9.6k. In docs/winners.md the physical what-if had the highest median of 22 niches. The narrower group that fits these six best is weaker: what-ifs about space, the body and the physical Earth had a median of 331,000 views, from 113,000 to 1.30M, over only 6 videos.
- **The limit of that data:** the list was collected because the videos won. It shows that small channels can win with the idea, not how often they fail.
- **Public web (read in search excerpts of 2026-12-23, the pages were not opened):** vidIQ reports that the 3D animator Jake Fellman passed 1.5 billion views in about 80 days with short 3D animations, at five to eight hours of work for under 30 seconds. Another creator reports about 15,000 views a video after 30 days of 3D simulation Shorts. So 3D can win big, and can also stay small.
- **Not found:** no independent study of simulated what-if Shorts. Winners get written about, failures do not.
- **A risk:** YouTube's inauthentic-content policy covers mass-made template videos (read in search excerpts only, the policy page was not opened). So each Short has its own scene, camera and joke, the test stops at 6, and at least 4 other Shorts sit between two of them.

## Files
| What | Where |
|---|---|
| Scripts, each with its calculation and opened sources | scripts/facts_sim/queue/sim-001 to 006 |
| Numbers, counter, rules, switch, verdict | src/sim_core.py |
| Six scenes, drawn from code | src/sim_scenes.py |
| Voice, overlay, sound, video | src/sim_shorts.py |
| Finished videos that may be posted | scripts/facts_sim/ready/ |
| Render, never uploads | .github/workflows/sim-shorts.yml |
| Place in the rotation | make_facts and make_sim in src/make_video.py |
| Earth texture | assets/sim/earth.png, drawn from Natural Earth coastlines (public domain) |

`python src/sim_core.py` recalculates every script and prints the steps. A spoken number that differs from its calculation, or has none, is an error and does not render. That covers digits and number words in the lines, the title, the question on screen, the note and the claim in the description. The number on screen comes from the same calculation, and the description lists every input with its source.

## Make a video
`gh workflow run sim-shorts.yml -f ids='["sim-001"]'` makes the voice, shares the frames between eight machines (one machine would need well over an hour) and joins them. The run ends in a private draft release `sim-shorts-<run id>` (every run by hand makes one; delete it after the review) with the video, a sheet of 20 frames, the description and `<id>-render.json`. A push to main that changes the scenes only renders six small frames per script.

1. Look at the video, not only at the sheet.
2. Put it in scripts/facts_sim/ready/ and copy `<id>-render.json` into the script as `render`, with `looked` = who looked and when.

3. Listen to it, then `python src/sim_core.py --heard sim-001 "name"`. Without it the video is not posted.

The posting job never renders. It posts exactly the file that was looked at: another file, or a script that changed after its render, is skipped.

The repository is public, so a video in scripts/facts_sim/ready/ can be downloaded by anyone before it is posted, and it stays in the git history. Commit only finished versions.

## How the first six look (2026-12-24)
All six were rendered in run 51497995457, after the review points were fixed, and are in ready/. The slowest single job took 22 minutes. Six Shorts in one run took about 46 minutes, most of it waiting for free machines. Length 21.3 to 27.2 s, loudness -14.3 to -15.6 LUFS.

Honest verdict on the frames: a clean, consistent toy look, not cheap, and the last frame runs into the first. It is simple cartoon 3D, not realistic 3D. Best first: the cow (sim-001), the stairs (sim-002) and the jump (sim-003). Weakest: the opening of the box (sim-005) is an empty field, and the sea (sim-004) looks like a pool. Nobody has listened to the sound yet, only its loudness was measured.

## Turn it on
1. **Second fact check.** Someone who did not write the scripts opens the sources, repeats the calculations and runs `python src/sim_core.py --checked sim-001 "name"`. That also stores a fingerprint of the text, sources and calculation: any later edit of them needs a new check. The body weight table (World row, 4630 million adults, 62.0 kg) opens through the NCBI service: efetch.fcgi?db=pmc&id=3408371. Until this is done a script is skipped, also with the switch on.
2. **Listen** to all six and save it with `--heard` (see above).
3. Set `"on": true` in data/sim_shorts.json. `gap` = other Shorts between two simulated ones, `max` = size of the test.

A simulated Short takes the place of a normal one, so the number of uploads stays the same. Dated scripts and follow-ups of a hit go first. On any fault the slot gets its normal Short. Uploads carry `arms.format = "sim"`.

## When to continue, when to stop
`python src/sim_core.py --verdict` applies this rule to state/videos_facts.json. Compared are the views after 24 h and the engaged share, both as medians, against all other facts Shorts published since the first simulated one (at least 6).
- **Stop early:** 3 or more simulated Shorts are measured and every one has less than half the median of the others.
- **Continue** after 6: at least 1.25 times the median views of the others, and an engaged share that is not lower. Then write 6 more with new scenes (add each scene name to SCENES in src/sim_core.py) and raise `max` to 12, the largest value the test suite accepts.
- **Stop** after 6 in every other case, a draw included: this format costs a new scene and a long render each time, so equal is not enough. Set `"on": false`.

Six Shorts against about 24 is a small test. It can show a large difference, not a small one.
