# Simulated what-if Shorts (test, OFF)

One absurd question in the first second, answered by a Blender simulation with a running number, 20 to 35 s, with a twist that leads back to the question. Facts channel only. Built 2026-12-23 (sprint/simulated-whatif-shorts).

## What the evidence says, and what it does not
- **The hint:** the owner liked three TikToks of this kind (0.55M to 1.9M views). Only their captions are known, three picks are not a sample, and TikTok is not YouTube. Nothing was copied from them: no title, character, sound, team or brand.
- **Our own data (public view counts in state/winners/*.json):** "What If You Kept Digging Straight Down?" 4.8M views on a channel of 23.7k, "What If You Dug a Hole Through the Entire Earth?" 1.30M on 2.1k, "What If a Cookie Ate the Speaker's Magnets?" 1.31M on 1.1k, "What If You Drove a Car to the Moon?" 0.75M on 9.6k. In docs/winners.md the physical what-if had the highest median of 22 niches.
- **The limit of that data:** the list was collected because the videos won. It shows that small channels can win with the idea, not how often they fail.
- **Not found:** no independent study of simulated what-if Shorts. Course sellers claim success; that is advertising.
- **A risk:** YouTube's inauthentic-content policy covers mass-made template videos (read in search excerpts only, the policy page was not opened). So each Short has its own scene, camera and joke, the test stops at 6, and at least 4 other Shorts sit between two of them.

## Files
| What | Where |
|---|---|
| Scripts, each with its calculation and opened sources | scripts/facts_sim/queue/sim-001 to 006 |
| Numbers, counter, rules, switch, verdict | src/sim_core.py |
| Six scenes, drawn from code | src/sim_scenes.py |
| Voice, overlay, sound, video | src/sim_shorts.py |
| Dry render, never uploads | .github/workflows/sim-shorts.yml |
| Place in the rotation | make_facts and make_sim in src/make_video.py |
| Earth texture | assets/sim/earth.png, drawn from Natural Earth coastlines (public domain) |

`python src/sim_core.py` recalculates every script and prints the steps. A spoken number that differs from its calculation, or has none, is an error and does not render. The number on screen comes from the same calculation.

## Turn it on
1. **Second fact check.** Someone who did not write the scripts opens the sources, repeats the calculations and sets `fact_check` to `{"date": ..., "pass": 2, "by": ...}`. Until then a script is skipped, also with the switch on.
2. Set `"on": true` in data/sim_shorts.json. `gap` = other Shorts between two simulated ones, `max` = size of the test.

A simulated Short takes the place of a normal one, so the number of uploads stays the same. Dated scripts and follow-ups of a hit go first. If the render fails or passes 27 minutes, the slot gets its normal Short. Uploads carry `arms.format = "sim"`.

## When to continue, when to stop
`python src/sim_core.py --verdict` applies this rule to state/videos_facts.json. Compared are the views after 24 h and the engaged share, both as medians, against all other facts Shorts published since the first simulated one (at least 6).
- **Stop early:** 3 or more simulated Shorts are measured and every one has less than half the median of the others.
- **Continue** after 6: at least 1.25 times the median views of the others, and an engaged share that is not lower. Then write 6 more with new scenes and raise `max`.
- **Stop** after 6 in every other case, a draw included: this format costs a new scene and a long render each time, so equal is not enough. Set `"on": false`.

Six Shorts against about 24 is a small test. It can show a large difference, not a small one.
