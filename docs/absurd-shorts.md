# Absurd 3D stories (format "absurd", OFF)

Pure nonsense told completely seriously, 45 to 50 s, a new 3D shot every 2 to 3 seconds. Built 2026-12-24 (sprint/absurd-3d-stories). No facts, no sources, no real people, clubs or brands. All 12 stories with their scores: docs/absurd-stories.md.

## The format, learned from what gets shared
An everyday thing turns impossible within 3 seconds, without an intro. The voice never laughs. The picture shows the word that is being said. One to three words on the screen. Every line is a new joke or a new problem. The end is a punchline or runs into the first picture. The jokes, figures, names and sentences are our own. The evidence is a handful of videos that had already won, so it shows how such videos are built, not how often a new one works.

## What a story may never show
Nothing that a child can copy and be hurt by, however silly the story is: nobody inside a fridge, washing machine, microwave, chest or lift gap, nobody on a roof or ledge, nobody running, lying or playing in a road, no fire, sockets, pills or knives. Read every line and look at every shot with that question. The first third story, a man who lives in the fridge, broke this rule (the boy ended up behind the closed door) and was taken out. Three readers who did not write it all marked it as dangerous.

**Remarks the lead must weigh.** A fourth AI reader, who saw only the final texts, still marked two lines (the first two); a reviewer of the fast film added the third:
- **abs-004:** "He had a car" comes shortly before "To lie on the ground behind him", and a child could take that as lying down behind a car. It asked to cut the car or to show the lying down on an empty path. The film does the second: the car is gone after its own shot, and he lies on a park path behind a walking figure, with no road or car in the picture. Cutting the car shot would be safer still and needs a new render.
- **abs-002:** a child could put a pet on a skateboard, or copy switching the hen off (a lampshade-like cover over her).
- **abs-001, the crash (28 s):** when gravity comes back, people, cars and the cow drop onto the street, and one figure lies under the cow for a moment. It is a cartoon fall that nobody can copy, but it does show people lying in a road, which the rule above forbids.

## Files
| What | Where |
|---|---|
| Scripts: lines, shots, sounds | scripts/absurd/queue/abs-001 (fast), 002 and 004 (003 is out) |
| Rules, switch, verdict | src/absurd_core.py |
| 61 shots | src/absurd_scenes.py |
| Figures, animals, things, rooms | src/absurd_kit.py, on top of src/sim_scenes.py |
| Voice, captions, sound, video | src/absurd_shorts.py |
| The fast kind: beats, music, captions, 36 shots | src/absurd_beat.py, src/absurd_energy.py |
| Expressive voices, casts, takes | src/absurd_voice.py, scripts/absurd/voice/ |
| Sounds, own synthesis, CC0 | src/absurd_sfx.py, listed in assets/audio/LICENSES.md |
| Render, never uploads | .github/workflows/absurd-shorts.yml |
| Finished videos that may be posted | scripts/absurd/ready/ (empty until the lead approves) |

## Make a video
`python src/absurd_shorts.py --id abs-001 --look 2 --scale .35 --samples 4` draws two small frames of every shot in about two minutes. `gh workflow run absurd-shorts.yml` renders the stories in full: eight machines share the frames of a story the way sim-shorts does it. The files come as a private draft release (delete it after the review) and as run artifacts. They hold the video, a sheet of every shot, the first 3 seconds frame by frame, the description, `<id>-render.json` and `<id>-heard.txt` (speech-to-text against the script).

`cap` in a line moves its caption when the usual place (two thirds down, under the faces) covers the thing the shot is about.

A new story needs a new shot function for every shot. That is the cost of this format, and the reason the shots are worth looking at.

## The fast kind (script with "bpm"), built 2026-12-24
The account owner watched abs-001 and abs-002: "good, but still not stimulating enough. The voices seem boring". abs-001 is now a new film: 36.6 seconds instead of 49.5, 36 shots of one second on average, cut to music of 160 beats per minute. abs-002 and abs-004 are still the calm kind. In small grey pictures two frames .23 s apart differ 2.4 times as much as in the old film (27.4 against 11.6). The weakest part is the dark ending, the last 3 seconds: only eyes on black (9.4, below the average of the old film), with a silence before the punchline. In the quietest three seconds before it the pictures still move more than the old average (16.5). No person has listened to it yet.

- **Beats, not speech, set the times.** Every line has a length in beats (src/absurd_beat.py). Another voice therefore needs no new frames, as long as it fits its lines (made up to 1.38 times faster). Render only the sound again: `gh workflow run absurd-shorts.yml -f ids='["abs-001"]' -f frames_from=RUN`. The run stops when the pictures changed since that run, or when that run was a small draft.
- **Shots:** src/absurd_energy.py. They use the finished sets of src/absurd_scenes.py with new cameras (push, whip, crash zoom), bigger faces, squash and stretch, and a second thing going on behind.
- **After Blender:** smear on a whip, flash on a hit, speed lines, captions that pop in; the stressed word (`hot`) is yellow, bigger and still growing. At their biggest they stay left of TikTok's buttons (x 930) and above its text (y 1440); a test measures every caption. `cap` may be a list with one height per shot. `pull` and `push` move the camera on the finished frame.
- **Music:** `music` lists the level from a beat on. It starts in the first frame, gets fuller, and level 0 is a dead stop, which also cuts the tails of the effects: once before everything falls down, once before the punchline.

**Which voice.** The six readings of the bake-off were ranked by pitch range (today's voice 6 semitones, the new ones 16 to 30) and by speech-to-text on the clip with music. The cast `comedian` won: every character invented from a description, one direction per line. The cow is from the cast `cartoon`.

**Voices.** src/absurd_voice.py speaks a story with a cast of scripts/absurd/voice/casts.json, several takes of every line, and keeps the take in which speech-to-text hears the right words, then the livelier one. Run it with `gh workflow run absurd-voice.yml -f cast=NAME`, fetch the branch it names, then `python src/absurd_voice.py keep`. No person listens in that choice. Only built-in or synthetic voices: the samples that Chatterbox imitates are spoken by Kokoro.

| Engine | Licence of code, weights | Weights last changed | Used |
|---|---|---|---|
| Chatterbox (Resemble AI) | MIT, MIT | 2026-06-10 | yes. Exaggeration setting. Spells out some words in capitals: the takes are checked for it |
| Qwen3-TTS 1.7B VoiceDesign and CustomVoice | Apache 2.0, Apache 2.0 | 2026-01-29 | yes. Follows a direction per line ("whispering", "outraged") |
| Kokoro 82M | Apache 2.0, Apache 2.0 | 2025-04-10 | yes. Clear and fast, acts the least, even with voices mixed and pitch moved |
| Chatterbox Turbo | MIT, MIT | 2025-12-15 | tried, more unclear words |
| Parler mini 1.1, VoxCPM2, Orpheus 3B | weights Apache 2.0 | 2024-10-30, 2026-11-09, 2025-05-06 | not tried |
| Fish S2 Pro | weights: research licence | 2026-03-11 | no, not for commercial use |
| IndexTTS 2 | no licence stated on the model page | 2026-01-20 | no |

Licences and dates come from the model pages (Hugging Face interface) and GitHub, read by run 51596125568 on 2026-12-24.

## Labels
- **TikTok:** direct posts are always sent with `is_aigc: true` (src/tiktok.py). A video that goes to the TikTok inbox carries no label from us: whoever posts it switches "AI-generated content" on by hand. The inbox is the setting today, and the run then shows a warning that names the video.
- **YouTube:** the upload sets `containsSyntheticMedia: true` (key `ai_label` in the video's json) and category 24, Entertainment. According to search excerpts of YouTube's help page (read 2026-12-24, the page itself did not open from here) clearly unrealistic animation does not need this label. We set it anyway, because the voice is AI.
- **Description:** "Absurd fiction. Nothing in this video is true." and that the animation is made in Blender and the voice is AI.

- **Not known:** TikTok's own rule page was not read at the source, and `containsSyntheticMedia` was never tried in a real upload.
- **What the upload adds:** like every Short, the affiliate line and the line to the newest long video. On a facts channel that puts links to sourced videos next to "Nothing in this video is true".

## State on 2026-12-24
abs-001 and abs-002 come from run 51568037818, abs-004 from run 51575654718, all in full size. After the first full render of the shadow story these were fixed: faces that came through the closed lift doors, a dentist hidden behind his chair, a hammer that pointed away from the sign, the boy standing in the road next to the bus. Speech-to-text hears every word of all three; the only differences are figures and spelling (450 for four fifty, 5g, neighbor). **No person has listened yet.** Changed after the two reviews: things float in the first frame of abs-001, the coins fly away, the shelf label is free, the egg shows that it is a film, the antivirus works until five, nobody runs on a road.

| Story | Length | Shots | Words | Builder's opinion, not a test with viewers |
|---|---|---|---|---|
| abs-001 Grandma Returned Gravity (calm version, now replaced) | 49.5 s | 21 | 123 | Most jokes per second and a strong end |
| abs-002 Our Internet Is a Chicken | 45.8 s | 20 | 116 | Clearest first second. The family eats the chicken at the end: funny for a teenager, sad for a small child |
| abs-004 My Shadow Got a Better Job | 50.5 s | 20 | 119 | Most original picture and the best last line. The duck, giraffe and cow part is slower than the rest |

The captions stay two thirds down instead of in the middle: the faces are in the middle.

## Turn it on
1. The lead looks at the video and decides. A person listens to it. Put the file in scripts/absurd/ready/, copy `<id>-render.json` into the script as `render`, then `python src/absurd_core.py --looked abs-001 "name"`, `--heard abs-001 "name"` and `--approved abs-001 "name"`. Without all three it is never posted. The repository is public, so a file in ready/ can be seen by anyone.
2. Set `channel` and `"on": true` in data/absurd_shorts.json. `channel` is empty on purpose, so switching on alone posts nothing: it is a facts channel name such as `facts`, because the story takes a slot of make_fact. **That run posts to YouTube first and then to TikTok, Instagram and Facebook.** There is no switch for TikTok alone: for that, post the approved file by hand. `gap` = other Shorts between two of them, `max` = size of the test.

A story takes the place of a normal Short, so the number of uploads stays the same. Dated scripts and follow-ups go first, and on any fault, a broken setting included, the slot gets its normal Short.

**Where:** nonsense between sourced facts can confuse the viewers of a facts channel and the system that picks an audience for it. TikTok is where this format was seen to work, so post there first, by hand. If the switch is set to the facts channel, that is a trade the lead has to want.

## When to continue, when to stop
`python src/absurd_core.py --verdict` applies this to state/videos_<channel>.json, and after the first three posts the switch obeys it by itself (no more stories before CONTINUE or MORE): median views after 24 h of the absurd Shorts against all other Shorts of the channel published since the first one (at least 6).
- **Continue** after 3: at least 1.25 times the median of the others. Write 5 more and raise `max` to 8.
- **Three more** when the median is between half and 1.25 times the others, but one of the three was clearly above: raise `max` to 6, then decide.
- **Stop** in every other case, a draw included. Set `"on": false`.
- **On TikTok** count by hand after 7 days: shares per 100 views. The absurd videos that were studied had 4 to 6. Continue at 2 or more, stop when all three are under 1.

Three videos are a very small test. It can show a hit, it can not prove a failure of the idea.
