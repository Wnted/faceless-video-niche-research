# Quiz design spec (Big Brain Quiz), 19 December 2026

One design for every quiz format. Built from 4 research passes: top quiz Shorts visuals, retention, voice, and an audit of our own renders.
Evidence is mostly vendor blogs plus a few large datasets; nothing is a controlled quiz-Shorts study. Lines marked **(guess)** are judgment calls: A/B test them, don't treat them as fact.
KPI for every change: YouTube Studio "Viewed vs swiped away" (target 70%+ viewed) and average % viewed, compared against our own channel baseline (~575 views/Short today).

## 0. Evidence from real top quiz Shorts (2026-12-19, research/quiz-study/, OVERRIDES blog-based parts below)
24 top English quiz Shorts of the last 30 days (8 searches, by views and by views/subscriber, tools/quiz_study.py pick):
- Breakouts on tiny channels are 60-90 s, not 20-35 s: "Only True 2000s Kids Can Pass This Nostalgia Quiz" 5.6M on 6.2k subs (75 s), "Only 1% Can Pass This USA Quiz" 950k on 1.4k (74 s), Bible quiz 2.2M on 5.4k (78 s), "Real or Fake? famous flags" 1.9M on 8.4k (70 s), "Name these 10 countries by their flag" 681k on 4.8k (67 s), "Opposite of these 10 words" 562k on 3.9k (70 s). ~7 s per question, 10 questions.
- Themed promise titles ("Only true 2000s kids / Only 1% can pass this <topic> quiz"), not generic "trivia".
- **Superseded 2026-12-23:** no "Only 1%", "Only true X" or "Most people" lines, they are invented (src/claims_lint.py fails them). Use lines that are true by construction: "Can You Get 10/10?", "8+ Is a Great Score". The no-voice arm and the trivia, this-or-that and genius Shorts are retired; theme, slot, title_bar, cap_size, music and end_cta are frozen in learn.FROZEN.
- Look (thumbnail grid): (1) the WHOLE quiz on one screen, numbered 1-10, answers fill in one by one (progress keeps people to 10); (2) physical/tactile: paper worksheet with a hand + pen circling answers, foam pointer hand, matching columns with images. None look like a Kahoot-style app UI with one slide per question.
- Consequence: main format = "worksheet": 10 numbered questions visible at once (or 5 per page, 2 pages), current one highlighted, pen/pointer moves to it, ~5 s think + tick, answer written/circled in, running score; themed packs; 60-90 s. Keep the slide-per-question redesign as the A/B challenger.
- Pending: research/quiz-study/<id>.jpg contact sheets + cuts/s, LUFS, words/s, transcripts from Jacob's PC (local task 009) for pacing, voice and music.

## 1. What is wrong now (audit, ranked by retention impact)
1. **No motion or sound in the first second.** Frame 0 is a finished static slide and 0-0.35 s is digital silence (Kokoro leading silence + AAC priming). Flags shows a title card until ~4.5 s (`flags.build`, `segs.append((0, d+0.3, "intro", None))`).
2. **Slideshow, not video.** Frames at 0/0.5/1/2/3 s are pixel-identical in trivia, emoji, thisorthat, genius and fakeflag. Only motion: a 0.25 s wipe between questions (`render.build`, only `i > 1`) and a thin timer bar. `gradient()` runs once in `Scene.__init__`.
3. **Empty bottom 35-55% and lopsided layout.** Content ends at y≈1260 (trivia) or ≈850 (emoji, thisorthat). Cards span x 60-900, centred on 480, not 540.
4. **Sound is a 2005 Flash game.** Sine ticks (`tone`), sine chord "ding", box-filtered noise whoosh, a pad at 0.035 amplitude (inaudible). Loudness misses -14 LUFS: -15.3 to -17.8, flags -25.2. Flags has 8 silent gaps of 0.5-0.9 s.
5. **Voice.** Kokoro at speed 1.15 (`make_video.tts_factory`), rotated across 7 voices (`VOICES`), so there's no recognisable host. am_michael and bm_george are C+/C graded. Reveal line is always `"It's {a}."`.
6. **Pacing.** flags 64 s (6 rounds x 6 s search), listfill 61 s (10 items). Trivia Q1 lasts ~9 s because hook and question are spoken in sequence.
7. **Hierarchy upside down.** Hook banner 76 px and "QUESTION 1/5" pill 48 px are as loud as the question, which shrinks to 48-52 px on 3 lines (`wrap(..., 60, 760, 3)`, min 34). Dots duplicate 1/5. Flag labels ~40 px, thisorthat pill ~20 px. `title_bar="persistent"` eats the top 250 px on every frame.
8. **Generic look.** Tailwind gradients, white cards, pastel options with almost no contrast, no shadows or outlines. 5 of 7 samples landed on the same green theme.
9. **Reveal has no payoff.** Hard cut to green/grey and a sine chord. No anticipation, no zoom, no sticker. Explanations are ~34 px.
10. **Timer creates no tension.** 34 px bar + 80 px circle, 2.1 s (`CD`). Flags puts a bare number at y=1540, inside the UI zone.

Also: OpenTDB questions are long and obscure, difficulty doesn't actually ramp, flag odd-one difficulty is random.

## 2. Target look

### 2.1 Canvas and zones (1080x1920, 30 fps)
Platform UI: Shorts needs ~120 px clear at the top, ~300 px at the bottom, ~100 px on the right; TikTok's right rail and caption are bigger. Rule: **nothing readable below y=1600, nothing readable right of x=960 between y=900 and y=1600.**

| Zone | y range | x range | Content |
|---|---|---|---|
| Top margin | 0-150 | full | background only |
| Hook strip | 150-330 | 60-1020 | hook text (Q1 only, first 2.5 s), then small progress chip `Q2/5` (44 px) at x 60-260 |
| Question card | 340-720 | 60-1020 | question, max 2 lines, 84 px Inter Black (min 68). Card height hugs text |
| Visual slot | inside card or 340-760 | centred | emoji row / flag / image when the format has one |
| Options | 750-1290 | 80-960 | 4 tiles, 120 px tall, 20 px gaps (4x120 + 3x20 = 540) |
| Timer | 1320-1560 | centred x=520 | 220 px drain ring, number 130 px |
| Dead zone | 1600-1920 | full | background only (channel name, caption, subscribe) |

Centre everything on x=540 except options (x 80-960, centre 520): the 20 px left shift keeps the check mark and text clear of the right rail. **(guess on exact rail width; QA step: overlay the Kapwing Shorts + TikTok safe-zone PNGs on a test frame before shipping.)**

### 2.2 Type
- Font: keep Inter Black / Bold (already in `assets/fonts`). Weight and outline matter more than family.
- Every text gets a 6 px black stroke (`stroke_width=6`) or sits on a solid tile. Minimum 44 px for anything visible.
- Sizes: hook 96 px, question 84 px (68 min), options 62 px Bold (50 min, 1 line), explanation 56 px, chip 44 px, timer number 130 px.
- Questions: max 12 words / 70 characters (filter in `questions._ok`).

### 2.3 Colour system
Dark saturated background, white text, **one accent used only for the timer, the active highlight and the reveal**. Green (34,197,94) is reserved for "correct", red (239,68,68) for "wrong" and the last timer second.
Option tiles each get their own colour (Kahoot-style, for variety and instant A/B/C/D reading): A blue (37,99,235), B magenta (219,39,119), C amber (217,119,6), D violet (124,58,237). Tiles have a 6 px white outline at 25% alpha, a hard drop shadow (0,10 px offset, black 60%) and a 2-stop vertical gradient (top +12% lighter) so they read as buttons.

4 themes, **fixed per format** (recognisable format, more variety across the channel, which helps against YouTube's "inauthentic content" rule):

| Theme | bg top | bg bottom | accent | used by |
|---|---|---|---|---|
| Midnight | (11,16,38) | (27,31,94) | (255,212,0) yellow | trivia, genius |
| Grape | (26,11,46) | (74,21,114) | (0,229,255) cyan | emoji, listfill |
| Ocean | (3,27,46) | (11,79,108) | (255,107,154) pink | flags, fakeflag |
| Ember | (26,10,10) | (90,16,16) | (255,193,7) amber | thisorthat |

### 2.4 Background (always moving)
Theme gradient + a diagonal stripe pattern (white, 4% alpha, 80 px period) that scrolls 40 px/s, + 3 soft blobs that drift on 8-12 s sine paths. Implement as a precomputed 1080x(1920+80) stripe tile rolled per frame (`np.roll`, cheap) composited over the gradient. **(guess: the specific pattern; the requirement "something always moves" is from the audit.)**

### 2.5 Motion per element (seconds relative to the segment start)
Easing: easeOutBack (overshoot 1.4) for pops, easeOutCubic for slides.
- **Frame 0 (Q1):** question card already on screen at scale 1.0 (readable in frame 1), hook text punches in from scale 1.35 to 1.0 over 0.20 s, white flash overlay 40% → 0 over 0.15 s.
- **Question read:** active word highlighted in the accent colour karaoke-style. Word times estimated from character count over the TTS clip length (no Whisper needed). **(guess that it helps; cheap)**
- **Options:** pop in after the question audio ends: each slides up 60 px + fades in over 0.18 s, staggered 0.08 s (A, B, C, D), a "pop" SFX on each.
- **Idle:** question card "breathes" scale 1.00 ↔ 1.015, 1.6 s period, while nothing else moves.
- **Countdown:** see 2.6.
- **Reveal:** see 2.7.
- **Between questions:** current layout slides out left 0.18 s, next slides in from right 0.22 s (easeOutCubic) with a whoosh. Total transition 0.3 s (overlap). Applies to Q1→Q2 and every later one.
- **Hook strip after Q1:** hook text shrinks into the `Q2/5` chip over 0.25 s. No persistent banner.

### 2.6 Countdown
- Length: 3.0 s rapid formats, 5.0 s genius (consensus 3-5 s; longer = where swipes happen).
- Ring: 220 px diameter, 18 px stroke, drains clockwise in accent colour; number 3-2-1 in the centre, each number pops 1.25 → 1.0 over 0.15 s on change.
- Last second: ring and number turn red, ring shakes ±6 px at 12 Hz, screen edge vignette pulses red 15% alpha.
- No voice during the countdown. Tick every second (faster tick, 2/s, in the last second).

### 2.7 Reveal (3 beats, ~1.6-2.2 s)
1. t=0: ticks stop, 0.15 s silence + white flash 30% alpha.
2. t=0.15: correct tile turns green, scales 1.0 → 1.10 → 1.05 (easeOutBack, 0.25 s), green glow (blurred copy, 30 px), check icon stamps in (scale 2 → 1, 0.15 s). Wrong tiles fade to 35% opacity and shake ±8 px once (0.2 s). Ding + crowd "ooh/yeah".
3. t=0.4: voice reads a varied reveal line (pool of ~8: "It's {a}!", "{a}! Did you get it?", "Yep, {a}.", ...) and, if there's a fact, a 56 px explanation card pops in under the options (y 1300-1500, replaces the ring).

### 2.8 Ending and loop
Last reveal ends on the same layout as Q1, with one short question per format in the hook strip ("Which one got you?", quiz_formats.ASK; trivia and es / pt keep "Comment your score!"). Last 0.3 s cross-fades into the exact frame 0 so the Short loops (loops count as views since March 2025). Keep the existing `ending="comment_q"` arm logic but move its pills to y 1320-1520.

### 2.9 Sound design (all $0)
Sources: SFX from **Kenney audio packs** (CC0: "Interface Sounds", "UI Audio", "Digital Audio") and **freesound.org CC0-filtered** (tick, crowd ooh, riser). Music: **YouTube Audio Library** tracks with "no attribution required" (safe from Content ID on YouTube); download once into `assets/audio/`, record each file's licence in `assets/audio/LICENSES.md`. One fixed track per format family (upbeat 110-128 BPM, no vocals).
Levels (measured on the final mix, before the limiter):
| Layer | Level |
|---|---|
| Voice | -16 LUFS short-term while speaking |
| Music bed under voice | -30 LUFS (sidechain duck 10 dB, attack 20 ms, release 250 ms) |
| Music during countdown / no voice | -22 LUFS |
| Tick | peaks -20 dBFS |
| Option pop / whoosh | peaks -18 dBFS |
| Reveal ding + crowd | peaks -12 dBFS |
| Opening impact at t=0 | peaks -10 dBFS |
Master: **2-pass loudnorm to -14 LUFS integrated, true peak -1.0 dBTP**, then `alimiter=limit=0.89`. Same chain in `flags.build`. Sound starts at t=0 (impact + music), never silence.

### 2.10 Voice
- **House voice: Kokoro `af_bella`** (A- grade, the expressive one), **speed 1.08**. Stop rotating 7 voices. Challenger arm: `af_heart` (A, most natural). Drop am_michael, am_adam, bm_george, af_nicole, am_eric.
- Trim leading/trailing samples below -40 dB on every TTS clip (`tts_factory`), so the first word lands at ~0.1 s.
- One TTS call per sentence; write energy into text ("!", short sentences, numbers as words).
- Chain: `highpass=f=80, acompressor=threshold=-20dB:ratio=3:attack=5:release=80, equalizer=f=3000:t=q:w=1:g=2`.
- Hook and question spoken **together with** Q1 on screen (hook ≤ 1.2 s, e.g. "Can you get all five?"), not hook then question.
- Next (separate task): benchmark Kyutai Pocket TTS (MIT, CPU) and Chatterbox-Nano/Turbo (MIT, archived repo) in Actions on one 30 s script; adopt only if clearly better by blind listen and < 3 min/clip. F5-TTS and XTTS-v2 are non-commercial, don't use.

### 2.11 Length and two cuts
- YouTube Shorts: **20-35 s** (datasets favour 11-30 s by median views). 4-5 rounds at 3 s countdown.
- TikTok: Creator Rewards only pays on videos **over 60 s**, so render a second cut of the same quiz with more rounds (8-10), 61-70 s. **(guess on whether the long cut keeps enough retention; measure.)**
- Order: easy first, hardest last (sort by difficulty/ length proxy).

## 3. Per format
- **trivia:** 4-5 questions, 3.0 s countdown, ≤12-word questions, sorted easy → hard. Remove difficulty pill and dots (chip `Q2/5` only). Midnight theme.
- **genius:** 1 question, 5.0 s countdown with a heartbeat bass under the tick, total 12-15 s, loop ending mandatory. Hook honest: "One hard question. Five seconds." Reveal adds a one-line fact card.
- **emoji:** emoji row at 230 px each inside the question card (card 340-720), category word above (52 px). 3.0 s countdown, 5 rounds. Emojis pop in one by one (0.1 s stagger) before options appear, so the guess starts before the timer.
- **flags:** delete the intro segment; round 1 grid on screen from frame 0 with the hook overlaid. 4 rounds (was 6), search `CD` 3.5 s (was 6.0), grids capped at 4x6 and 5x7 (fewer, bigger tiles, ~150 px wide) in zone y 340-1290. Timer ring at y 1320-1560 (not a bare number at 1540). Target 30-35 s.
- **fakeflag:** 2x2 grid of big flags (each ~430x290) in y 380-1100, labels 52 px under each. Countdown 3.5 s (was 4.0). Reveal: fake tile gets red outline + "FAKE" stamp, explanation card 56 px.
- **listfill:** 6 items (was 10), countdown 3.0 s; items reveal into a numbered list that fills the 340-1290 zone (each row 140 px). Hook "Number {k} is the real test" stays honest only if k really is the hardest.
- **thisorthat:** vertical split: option A tile y 360-800, big "VS" badge (160 px circle, accent) at y 830, option B tile y 860-1300, each tile 900 px wide with its own colour. Reveal: winner grows to 1.06 and turns green, loser dims to 35%; explanation card under it. 4 rounds, 3.0 s.

## 4. A/B tests (learn.py arms, few and big)
Replace the current noisy arms (`voice` x7, `theme` x6, `title_bar` x3) with these four. Everything else ships as the default.
1. `voice`: `af_bella` | `af_heart` | `none` (no voice: music + SFX + text). Biggest open question; pure-graphic channels (TriviawithIbiza, 4.6M top Short) win without voice.
2. `count` (rounds): `4` | `6` on Shorts. Tests the 11-30 s length data on our own channel.
3. `music`: `bed` | `none` (SFX only). Unproven either way.
4. `hook`: `question_first` (Q1 is the hook, no extra line) | `challenge` ("Can you get all 5?" spoken + text). Keep wording honest.
Read with "Viewed vs swiped away" + avg % viewed, not just views. Don't start arm 3 until 1 and 2 have ~20 uploads each **(guess on sample size)**.

## 5. Implementation plan (in order)
1. **New `src/anim.py`:** easing (`ease_out_cubic`, `ease_out_back`), `Sprite` (RGBA image + x, y, scale, alpha, shake) and `compose(bg, sprites)`. Pure Pillow + numpy.
2. **`render.Scene` refactor:** replace `question()` (one flattened image) with `layers(i, n, q)` returning cached sprites: chip, question card, 4 option tiles (normal + correct + dim variants), check icon, explanation card. Keep `question()` as a thin wrapper (static frame) for thumbnails and QA.
3. **`render.Scene.frame(kind, i, lt, dur)`:** builds the frame from layers using the timings in 2.5-2.7. Background from a new `LiveBg` (gradient + rolled stripe tile + drifting blobs) replacing the one-off `gradient()` call.
4. **`render.build` loop:** replace `base(kind, i)` / `sc.timer` / the `i > 1` slide-in with `sc.frame(...)`; transitions apply to every question. Hook spoken over Q1 (remove the sequential `hd = say(hook, 0.05)` lead; hook ≤1.2 s then question). Ending cross-fades to frame 0.
5. **`render.Scene.timer` → ring timer** (2.6), centred x=520, y 1320-1560. Drop `timer_y` clamp logic.
6. **Layout constants and themes:** new `THEMES` (2.3, 4 rows), `FORMAT_THEME` map, `OPT_COLS`, zone constants at the top of `render.py`. Remove dots, difficulty pill, `title_bar="persistent"`.
7. **Audio:** `assets/audio/` (music + Kenney/freesound SFX + `LICENSES.md`); replace `tone`/`whoosh`/`pad` with sample loaders; sidechain duck in ffmpeg (`sidechaincompress`); 2-pass loudnorm + `alimiter` replacing `LOUDNORM`; impact at t=0.
8. **Voice:** `make_video.VOICES = ["af_bella", "af_heart"]`, `tts_factory(speed=1.08)`, silence trim, voice EQ/compressor chain, reveal-line pool in `render.UI["en"]` (`answer` becomes a list).
9. **Formats:** `quiz_formats.EmojiScene`, `ThisOrThatScene`, `FakeFlagScene`, `ListFillScene` and `flags.FlagScene` move to the layer API with the section 3 layouts; `COUNTDOWN`/`ROUNDS` and `flags.CD`, `GRIDS`, `make_rounds(n=4)` updated; delete the flags intro segment.
10. **Content:** `questions._ok` max 70 chars / 12 words; sort rounds easy → hard.
11. **Arms:** `learn`/`make_video` arm specs per section 4; theme becomes `FORMAT_THEME[fmt]`, not an arm.
12. **TikTok long cut:** `make_video` renders a second file with 8-10 rounds (61-70 s) for the TikTok uploader.
13. **QA gate (CI smoke test):** render one of each format, assert (a) frame 0 and frame 15 differ, (b) first 0.1 s audio > -40 dBFS, (c) integrated loudness -14 ±1 LUFS, (d) no text pixels in y > 1600, (e) render time per Short < 2x realtime on the Actions runner. Save a contact sheet as an artifact.

## 6. Sources
- Layout, colour, reveal, timers, voice-on-reveal: typito.com/blog/trivia-video-design-guide, /why-timers-in-trivia-videos-work-and-how-to-use-them-well, /trivia-videos-voiceover, /why-image-trivia-outperforms, /quiz-channel (search snippets only, site blocked here).
- Safe zones: kapwing.com/video-editor/youtube-shorts/safe-zone, kapwing.com/video-editor/tiktok/safe-zone, adaptlypost.com/blog/social-media-safe-zones-2026-complete-guide.
- Captions/fonts: clipmatch.io, blitzcutai.com/blog/best-caption-fonts-youtube-shorts-2026; muted viewing: digiday.com (Verizon/Publicis 69%), Meta 85% via kapwing.com/resources/subtitle-statistics.
- Length data: virlo.ai/data/how-long-should-a-youtube-short-be, quso.ai/research/youtube-shorts-length, overseeros.com/blog/best-youtube-shorts-length, fanpagekarma.com/insights/optimal-tiktok-video-length.
- Hook: ads.tiktok.com Auction_Ads_Creative_Tips.pdf, vidiq.com/blog/post/viral-video-hooks-youtube-shorts.
- Loops/views: techcrunch.com 2025-03-26 Shorts view counting; vidiq.com/blog/post/double-youtube-watch-time-looping-shorts.
- Policy: techcrunch.com 2025-07-09 YouTube mass-produced content crackdown.
- TikTok rewards (>60 s): ttcalculator.net/learn/creator-rewards-program, manychat.com/blog/tiktok-creator-rewards-program.
- Voice: huggingface.co/hexgrad/Kokoro-82M VOICES.md (grades), raw.githubusercontent.com/kyutai-labs/pocket-tts README, raw.githubusercontent.com/resemble-ai/chatterbox README + LICENSE, huggingface.co/SWivid/F5-TTS/discussions/7 (non-commercial weights), syllaby.io pacing (150-180 wpm).
- Our own audit: contact sheets + ebur128/silencedetect on 7 sample renders (19 December 2026).

## 7. v2.1 changes after the fake-viewer panel (19 December 2026)
A 3-persona panel (scroller, trivia fan, designer) scored v2 at 4.5-5/10. Changed:
- Whole puzzle on screen from the first frame of every question (options no longer wait for the voice); no empty transition frames (emoji row, fakeflag tiles, this-or-that options ride in with the slide).
- Hook text always on screen for the first ~2.2 s in the accent colour, fitted to the strip; the `hook` arm now only decides whether it is also spoken.
- No white flash on frame 0, no red full-screen pulse in the last second, Q1 punch 1.04 (1.12 bled off the edges).
- Layout fills 150-1600: tiles 150 px / 70 px Black text, ring at y 1480; emoji card 420 px with 270 px emojis; listfill and this-or-that get pictures (emoji / country flag); flag grids 4x5 and 5x6 with 16 px gutters; fakeflag 40 px gutters.
- Background: bright saturated gradient + slowly rotating soft sunburst + drifting blobs (replaces the dark scrolling stripes; still always moving). Costs ~11 ms/frame (upscale).
- Reveal: answer stamps in big where the timer was (formats without a fact card), confetti burst, 0.3 s screen shake, red circle + zoom (kept on screen) on the odd flag.
- Content order: open on a medium item, rest easy -> hard, hardest last (trivia, listfill, flags, fakeflag); emoji: last third from a new hard set, opener never an instant one, distractors never another round's answer; fakeflag: a different trick every round and no fake that equals a real flag (Guinea swapped = Mali).
- Audio: bed -2 dB, reveal/impact SFX +2 dB; TTS speed 1.15 (1.08 measured 162 wpm; 1.15 ~172, inside 150-180); no karaoke highlight when voice is "none".
- comment_q end card asks "Question 3 or Question 4" instead of answer words.
Not changed (see the commit): made-up stats ("2% get this"), forcing a voice (the `voice=none` arm stays), hiding fakeflag labels, photos.

## 8. v2.2 changes after the second panel (19 December 2026)
- Timer ring is on screen from frame 0 of every question and drains over the whole think window (voice + countdown). `cd` is now the minimum think time from the question's first frame; at least `Scene.min_after` s (2.0, this-or-that 1.2) of countdown after the voice. Ticks only after the voice. Overrides 2.6 "no voice during the countdown" for the ring only.
- Hook stays on screen for all of Q1 and shrinks into the chip at the Q1 reveal. Final question gets a red `Qn/n HARD` (or `LAST`) chip plus a sting. Mid-video "Keeping score? Comment it!" beat on the reveal of question n/2 (n >= 4). No round counts in hooks.
- Confetti drawn behind everything. Check mark 35 px further from the right rail; option text stops before it. Hook strip max width 940 (60 px margins).
- Karaoke highlight off (estimated word times hit the wrong words).
- Fact cards: first sentence only, 62 px Black, max 2 lines; reveal hold timed to that sentence. Fake / odd flag reasons name the colour ("The blue and red are swapped.", "The yellow detail is missing.").
- Emoji Shorts (2026-12-23): half of the rounds from the worksheet packs with a "cat" (quiz_formats.pack_puzzles, their "choices" are the wrong options), half from quiz_bank.EMOJI.
- Odd flag: flags with sacred text (flags.SACRED: Saudi Arabia never, Iraq and Iran only "shade") are never flipped, mirrored or erased, in any format. The UK is not mirrored or flipped in the odd-flag grid (only thin diagonals move).
- Content: listfill uses only medium + hard items; Brazil and New Zealand emoji are easy (not openers or final); trivia / genius reject estimate stats (`questions.STAT`).

## 9. Worksheet format v1.1 (src/worksheet.py, 19 December 2026)
Main format per section 0, A/B-tested against the slide formats through the `format` arm (learn.FORMAT_PRIOR, since 2026-12-23 emoji 0.65, worksheet 0.60, listfill 0.45, flags 0.25, until every prior format has 4 ripe uploads). voice / music / hook_style arms apply; count does not (rows arm instead).
- Paper worksheet on a desk, themed title (data/worksheet_packs.json: 23 packs, 414 original fact-checked questions, 4 titles each), 10 numbered rows visible from frame 0 with EASY / MED / HARD tags, 3 easy + 4 medium + 3 hard sorted easy -> hard.
- Per row: highlighter sweep, 124 px ring with the seconds inside (blue, orange <= 2 s, red last second, pulse per tick), think 3.0 / 4.4 / 5.4 s by difficulty (unscramble 3.6 / 5.0 / 7.0), pen writes the answer in blue handwriting (Caveat, OFL) with a scribble sound, red tick. Red circle = question counter "Q3/10"; end: "?/10" + sticky note over the title ("Which row got you? Comment it!" + tier key 0-4 Rookie ... 10 Genius), all answers stay visible, loop fade.
- `rows` arm (worksheet only, 23 December 2026): `10` (the sheet above) vs `7`: medium, easy, 2 medium, 3 hard, rows 175 px high instead of 123, questions up to 64 px (long ones on two lines), think times 2.8 / 4.0 / 4.6 s, about 45 s instead of about 64 s. Title ("Get 7/7", "6+ Is a Great Score"), counter, score line, tiers and the "Number seven" hook follow the row count; arms.hook keeps the title as written for 10. No sheet has the same answer twice.
- `ws_loop` arm (worksheet only, 20 December 2026): `off` (the render above, byte-identical) vs `real_test`. Why: avg view time on our 30-65 s quiz Shorts is 3.4-15.7 s, so most viewers never see row 10 or the end card. `real_test` = open loop from frame 0: row 10 carries a red rubber stamp "THE REAL TEST" (Black 42 px, tilted 8 deg, ink texture) instead of its HARD tag, pulsing 1 -> 1.15 -> 1 with the row-10 stamp sound; the hook slot says "Number ten is the real test." (sped up to fit 1.2 s, also with hook_style question_first). The row-10 answer and question are sized to stay clear of the stamp.
- Fake-viewer panel (3 personas) on v1 scored 5, 6, 6/10. v1.1 fixed: pen parks at the right paper edge while you think (never covers text / ring / score), row 1 + ring from frame 0 with the hook spoken over it, bigger ring with a digit, difficulty pacing (~63 s instead of 69), question text stops at x 880, end card no longer covers answers, counter instead of a self-graded 10/10.
- Fake-out row (v1.2): on the first of rows 5, 6, 4, 7 whose question has a `wrong` field (152 medium questions, verified wrong), the pen writes the common wrong answer, pauses 0.45 s, scribbles it out in red, the voice says "Nope! <answer>" and the right answer is written next to it. Mid-video pattern break + comment bait.
- Render ~0.4x realtime on the dev box (cached base pages, only the current row is redrawn).
