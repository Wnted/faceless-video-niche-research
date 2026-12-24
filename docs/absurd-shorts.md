# Absurd 3D stories (format "absurd", OFF)

Pure nonsense told completely seriously, 45 to 50 s, a new 3D shot every 2 to 3 seconds. Built 2026-12-24 (sprint/absurd-3d-stories). No facts, no sources, no real people, clubs or brands. All 12 stories with their scores: docs/absurd-stories.md.

## The format, learned from what gets shared
An everyday thing turns impossible within 3 seconds, without an intro. The voice never laughs. The picture shows the word that is being said. One to three words on the screen. Every line is a new joke or a new problem. The end is a punchline or runs into the first picture. The jokes, figures, names and sentences are our own. The evidence is a handful of videos that had already won, so it shows how such videos are built, not how often a new one works.

## Files
| What | Where |
|---|---|
| Scripts: lines, shots, sounds | scripts/absurd/queue/abs-001 to 003 |
| Rules, switch, verdict | src/absurd_core.py |
| 64 shots | src/absurd_scenes.py |
| Figures, animals, things, rooms | src/absurd_kit.py, on top of src/sim_scenes.py |
| Voice, captions, sound, video | src/absurd_shorts.py |
| Sounds, own synthesis, CC0 | src/absurd_sfx.py, listed in assets/audio/LICENSES.md |
| Render, never uploads | .github/workflows/absurd-shorts.yml |
| Finished videos that may be posted | scripts/absurd/ready/ (empty until the lead approves) |

## Make a video
`python src/absurd_shorts.py --id abs-001 --look 2 --scale .35 --samples 4` draws two small frames of every shot in about two minutes. `gh workflow run absurd-shorts.yml` renders the stories in full: eight machines share the frames of a story the way sim-shorts does it. The files come as a private draft release (delete it after the review) and as run artifacts. They hold the video, a sheet of every shot, the first 3 seconds frame by frame, the description, `<id>-render.json` and `<id>-heard.txt` (speech-to-text against the script).

A new story needs a new shot function for every shot. That is the cost of this format, and the reason the shots are worth looking at.

## Labels
- **TikTok:** direct posts are always sent with `is_aigc: true` (src/tiktok.py). A video that goes to the TikTok inbox carries no label from us: whoever posts it switches "AI-generated content" on by hand.
- **YouTube:** the upload sets `containsSyntheticMedia: true` (key `ai_label` in the video's json) and category 24, Entertainment. According to search excerpts of YouTube's help page (read 2026-12-24, the page itself did not open from here) clearly unrealistic animation does not need this label. We set it anyway, because the voice is AI.
- **Description:** "Absurd fiction. Nothing in this video is true." and that the animation is made in Blender and the voice is AI.

## State on 2026-12-24
All three are rendered in full twice (runs 51545776931 and 51554496904). After the first render these were fixed: a first shot of the fridge from the kitchen, captions that lay on the price, the yoghurt pot and the green man, Colin hidden behind the crowd, a bare kitchen wall, the cat missing from the crash. Speech-to-text on the second render hears every word of all three; the only differences are figures and spelling (450 for four fifty, neighbor for neighbour). No person has listened yet.

| Story | Length | Shots | Words | Builder's opinion, not a test with viewers |
|---|---|---|---|---|
| abs-001 Grandma Returned Gravity | 48.4 s | 21 | 122 | Best pictures and best end. Things only start to float at 4 s |
| abs-002 Our Internet Is a Chicken | 45.7 s | 20 | 116 | Best first second, works without sound. Joke gets darker at the end: the family eats the chicken |
| abs-003 The Man in Your Fridge Quit | 51.2 s | 23 | 121 | Good turn at the end, needs the voice more than the others, old basic idea |

## Turn it on
1. The lead looks at the video and decides. A person listens to it. Put the file in scripts/absurd/ready/, copy `<id>-render.json` into the script as `render`, then `python src/absurd_core.py --looked abs-001 "name"`, `--heard abs-001 "name"` and `--approved abs-001 "name"`. Without all three it is never posted. The repository is public, so a file in ready/ can be seen by anyone.
2. Set `"on": true` in data/absurd_shorts.json. `channel` = where they go, `gap` = other Shorts between two of them, `max` = size of the test.

A story takes the place of a normal Short, so the number of uploads stays the same. Dated scripts and follow-ups go first, and on any fault the slot gets its normal Short.

**Where:** nonsense between sourced facts can confuse the viewers of a facts channel and the system that picks an audience for it. TikTok is where this format was seen to work, so post there first. If the switch is set to the facts channel, that is a trade the lead has to want.

## When to continue, when to stop
`python src/absurd_core.py --verdict` applies this to state/videos_<channel>.json: median views after 24 h of the absurd Shorts against all other Shorts of the channel published since the first one (at least 6).
- **Continue** after 3: at least 1.25 times the median of the others. Write 5 more and raise `max` to 8.
- **Three more** when the median is between half and 1.25 times the others, but one of the three was clearly above: raise `max` to 6, then decide.
- **Stop** in every other case, a draw included. Set `"on": false`.
- **On TikTok** count by hand after 7 days: shares per 100 views. The absurd videos that were studied had 4 to 6. Continue at 2 or more, stop when all three are under 1.

Three videos are a very small test. It can show a hit, it can not prove a failure of the idea.
