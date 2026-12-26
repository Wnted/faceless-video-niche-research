# Castle in a haystack, the short version: every picture
**26 December 2026, 16:00.** 24 pictures, 0.00 to 35.04 s, 1051 frames at 30 a second. **This file is the master for the short version**; `docs/castle-shots.md` is the master for the long one. Voice `assets/castle/short_c.flac`, word times `scripts/castle/words_short_c.json`, made by `scripts/castle/make_short.py`. Look: `docs/castle-guide.md`. Pictures 1 to 4 are finished in `src/castle_shots_open.py`.
Cut "b" (29.6 s) won a test with fresh readers (all four understood that he loses and why). "c" adds what they missed as spoken words: the rule is real, the clock starts at the finish, years later he has to knock it down. That gave three new pictures: 12b, 12c and 19b; 19 is longer. **Nothing from picture 5 on has been drawn or shown to anybody yet.**

## The story with the sound off
A farmer hides a castle in a haystack. He is afraid: in a thought cloud a council woman finds it, grows into a giant with a red cross on a sign and pushes it over. He swats the cloud away with a law book. The rule is on a fairground tower: red cross at the bottom, 4 YEARS up it STAYS. His letter box for OBJECTIONS is empty. The years climb, the box grows a cobweb, the bell rings, he chokes it. Down comes the straw. Much later the council woman slaps DEMOLISH on his door; he shows her the four years; she shakes her head, tears a label off a roll under his nose and sticks it on the tower at START: WHEN IT'S FINISHED. A judge sweeps toy straw off a toy castle, gives the farmer a builder's helmet for the BUILDING WORK, and takes the last bale away: JUST FINISHED. Then the little castle falls back to START, beside her label. A flat stare. Years later he has to knock it down. The council woman looks for it with binoculars. Empty field. He nods: nobody can see it.

## Truth: what this cut may never say
The film tells a true story, so a cut or a picture may leave things out but may not turn them round. What happened: the first June deadline passed, he then argued bats and newts, got a suspended sentence with a new deadline a year later, and only then took it down.
- **No picture and no text may suggest that he obeyed the first deadline, or that he tore it down soon after the ruling.** The voice says "Years later" over the first frame of picture 19, and the caption shows it: both must stay.
- Pictures 3 and 4 never happened: the council learned of the castle after the straw was down. So the cloud edge round them is not decoration and may not be dropped.
- The notice did not come on the day the straw fell. The dates do not even agree: search summaries give May 2006, July 2006 and 2004 for the bales, and 16 February or March 2007 for the notice; the pages themselves could not be opened from here (hosts blocked). So picture 11 shows old straw and grown grass, but **no month and no year is written anywhere** until somebody has opened a source.
- The rule was real, only his count was wrong. Hence the law book in 5. It was the rule then: search summaries of section 115 of the Levelling-up and Regeneration Act 2023 (legislation.gov.uk, page not opened) say England has had ten years since 25 April 2024 (buildings finished before that day keep the four). Hence ENGLAND, EARLY 2000s so early, and one line in the caption under the video.
- A planning inspector gave the reason about the straw first and the High Court agreed. One judge stands for both: a fair shortening.
- Left out: the family who lived there (the line under the video names them), bats, newts, the suspended sentence, the patio. No newt in this version.
- The new gags are ours and only stand for something: OBJECTIONS box, helmet, plate, fairground tower, her label, her binoculars. (In law the four years ran out against the council's own action, not against letters from neighbours; the box only pictures the narrator's word "objecting".)

## Rules for all pictures
All rules of `castle-shots.md` hold (one move and then hold; straw up to the battlements while he hides it; sun of picture 1; judge never as a sleeve alone; nobody moves his lips; cannon never fires; nothing important in the right 15 % or below 80 %). What is different or new:
- **Cuts** lie on the first frame of a spoken word. A cut is the frame in which the word begins (nearest frame), so the caption comes in the same or the next frame, and the old caption goes with the old picture (`_edge()` in `castle_film.py`; before, eight cuts of this version would have shown the old words for one frame on the new picture).
- **Held pictures** get a slow push of at most 3 % afterwards, except 18 and 20, which stand still. Pictures 1, 2, 3, 4, 12b, 19, 20 and 21 move to their last frame.
- **Spoken captions** at 71 %, groups as in `CAPS` of `castle_film.py` (the lines of `words_short_c.json`). Never higher: the red cross of the tower sits at 64 to 66 % in 6, 8 and 16.
- **Extra text**, only one: ENGLAND, EARLY 2000s (picture 2), white and yellow, size 84, one line at 9 % of the height. STARTS WHEN IT'S FINISHED, YEARS LATER and HE HAS TO are gone: the voice says them now, so the captions show them.
- **Every cut and every gag gets a sound within 0.1 s**, or is silent on purpose (18).
- **What has to be read** is at least 40 pixels high at 1080x1920 (capital letters). Measured with the real font (Inter Black): LAW 62, BUILDING 41, DEMOLISH 40, FINISHED 65, YEARS and STAYS 59 or more. Only words that the voice or a bigger word says anyway may be smaller: COUNCIL on her jacket, on the notice and on the order, OBJECTIONS, PLANNING (27).
- **Arms:** 0.60 m from shoulder to wrist. The still tests in `castle_props.py` stretched them to about 0.9; more looks like rubber. So the bell hangs low (next chapter) and nothing is grabbed farther away.
- **COUNCIL** stands on her in every picture: 3, 4, 11, 12, 12b, 19b.

## The one device: the year tower
As in `castle-shots.md`, but easier to read: START, then only the numbers 1, 2, 3, then **4 YEARS** as large as **STAYS**. Red cross lamp at START (radius 0.18, white X, middle 0.52 left of the middle of the board). At most one thing is lit in 6. **The bell does not hang on top (2.7 m, he would need an arm of 1.6 m to choke it in 9) but on a bracket at the left edge of the board, its middle 0.51 left of the middle of the board and 1.75 high,** beside his face. 4 YEARS does not fit on the step (0.40 x 0.32) at the size of STAYS (0.232): it gets its own plate, 0.55 wide, from the track to 0.10 past the right edge of the board, z 1.72 to 2.21, in two lines, 4 (size 0.235) over YEARS (size 0.19).

| Picture | Little castle | STAYS and tick | Red cross |
|---|---|---|---|
| 6 learn it, 7 | START (7: not in the picture) | dark | lit |
| 8 four years pass | climbs to 4 | dark | lit, goes out at 4 |
| 9 won, he thinks | 4 | green, bell | dark |
| 12 his claim, 12b her answer | 4 (12b: only the lit STAYS corner shows) | green at "four", she shakes her head | dark |
| 12c where the clock starts | not in the picture | not in the picture | dark; her label WHEN IT'S FINISHED goes on the board under START and stays there in 16 |
| 16 the ruling | falls from 4 to START | goes dark first | lights up last |

**The ruling is now two pictures:** 15 = why (last bale gone, JUST FINISHED, time to read), 16 = what follows (STAYS out, castle falls to START and her label, cross on). In 16 the plate and the bale are still in the picture, so cause and effect stay together.

## Where things stand (metres, x right, y away from us, z up)
- Yard, court and sizes as in `castle-shots.md`. Tower in the yard at (0.45, -2.0), facing us; in 12 at (0.10, -1.95).
- Farmer: 5 (-0.42, -2.20); 6 (-0.52, -2.13); 7 (-0.20, -2.45); 8 (-0.44, -1.93); 9 (-0.52, -2.06); 10 (0.36, -1.42); 12 (0.90, -1.93); 17 (0, -2.0); 18 (0, -3.1). Letter box: 7 (-1.02, -2.3), turned 36 degrees so that its front looks at the camera; 8 (-1.08, -2.12), turned 12 degrees.
- 5: thought cloud 1.56 m wide, middle (0.36, -2.30, 2.86).
- 11: council woman (0.80, -0.66); notice, 0.75 wide, middle (0, -0.18, 1.55), top at 1.91; pile of two old bales (-0.93, -0.72), its top at 0.84. 12: council woman (-0.90, -1.80), order (-0.505, -2.30, 1.735); it hides the low bell, which is only heard there.
- Court (13 to 16 as built, constants in `src/castle_short_court.py`, class `Toy`): toy castle 0.54 m wide ON the bench at (-0.475, 0.02); its drawbridge turns at (-0.475, -0.082, 2.222) and carries the straw; when it is up, its underside is the plate, middle at z 2.40, 0.42 x 0.21 m. Judge's face at (-0.40, 0.055, 3.12) in 13 and 15 (0.11 higher in 16, where toy and tower both stand on oak blocks 0.06 high); in 14 at (0.44, -0.12, 3.05). In 14 the farmer stands at (-0.30, -0.46) on a step 0.35 m high, label from 1.38 to 1.65 (below his chin). In 16 the tower stands on the bench at (0.40, 0.16) at 0.85 of its size.
- 19: farmer (0.02, 0.02), last tower at (-1.13, 0.30), sign far behind it (-2.42, 2.6). 21: he sits at (0, -1.45), seat 0.42.

## Line 1: the question
**1 to 4 are finished: do not touch their action, camera or timing.** What the short version adds: one line of text over 2, the cloud edge over 3 and 4, and COUNCIL on the woman in 3 and 4. Descriptions in full: `castle-shots.md`, pictures 1 to 4.

### 1. 0.00 to 1.36 (41 frames, move ends at 1.36) "Why would you build a castle,"
- **From:** `castle-shots.md` 1
- **In it:** Buried castle, lit window in the last hole, the farmer with the last bale in his arms.
- **Camera:** `CAM1, AIM1, LENS1` in `src/castle_base.py`: close, low, 9 degrees to the right
- **Move:** He rams the bale home (0.60), another shoots out beside him (0.79), he slaps his hand on the second window (1.07).
- **Face:** strained, smirk, "oh", then the grin at us with too many teeth
- **Sound:** straw push, bale thud 0.60, straw burst 0.79, thud 1.07 (in the code)
- **Needs:** `last_bale()`, finished

### 2. 1.36 to 2.89 (46 frames, move ends at 2.89) "and then hide it in a haystack?"
- **From:** `castle-shots.md` 2
- **In it:** He leans on two bales, the cannon high above him under a bale.
- **Camera:** in the code: full, low, 11 degrees to the left, slow push in
- **Move:** Elbow down (1.56), whistling, the bale slides off the cannon and lands on his head (2.18), one finger lifts the cap (2.50), grin.
- **Face:** smirk, whistling "oh", clenched, grin
- **Sound:** in the code
- **On screen:** **ENGLAND, EARLY 2000s**, 1.36 to 2.89, one line at 9 %, laid on afterwards. Tried on the finished frames: it stands in the blue sky and touches neither bale nor cannon. The one exception to "no text in the first 3 seconds": at 6 s it came too late and looked like a jump in time
- **Needs:** `nobody_will_notice()`, finished; text

### 3. 2.89 to 4.45 (47 frames, move ends at 4.45) "Because if the council sees it,"
- **From:** `castle-shots.md` 3
- **In it:** He throws himself before the haystack, arms spread; the council woman strolls past eating.
- **Camera:** in the code: full, 7 degrees to the left
- **Move:** The whole front comes down (3.11 to 3.65), the sandwich falls (3.62), she points (4.02), he grins.
- **Face:** in the code
- **Sound:** in the code, plus one soft "whoomp" as the cloud opens (2.89)
- **On screen:** **a thought cloud's edge all round the picture:** white puffs, soft, laid on afterwards by `castle_film.py` (`cloud()`). It opens out of the farmer's head in 5 frames, starts at 70 % of its size with round corners, never smaller, or the first frame is a white flash. Then 3 to 6 % wide at top and bottom and almost nothing at the sides; it breathes a little and runs on into 4 without a jump. **Built**
- **Needs:** `the_council()`; COUNCIL across the front of her jacket (only with `--film short`). **Built**

### 4. 4.45 to 5.91 (43 frames, move ends at 5.91) "they can make you tear it down."
- **From:** `castle-shots.md` 4
- **In it:** The same woman as big as a house bends over the bare castle, red sign with white cross in her other hand.
- **Camera:** in the code: very wide, low, 20 degrees to the left, slow push in
- **Move:** Finger back (4.80), hit (4.98), push (5.08), the tower breaks up on "tear" (5.19).
- **Face:** in the code
- **Sound:** in the code
- **On screen:** the cloud edge stays, without a jump from 3 to 4
- **Needs:** `the_giant()`; a white band with COUNCIL under the cross of her sign, because her chest is hidden behind the tower (only with `--film short`). **Built**

## Line 3: the rule, and what is real
### 5. 5.91 to 7.18 (38 frames, move ends at 7.05) "He's counting on a rule:"
- **From:** `castle-shots.md` 13+4
- **In it:** The buried haystack castle again, whole, straw up to the battlements, both windows covered, nobody in the lane. So nothing has happened. The farmer stands left of the middle. A fat white thought cloud hangs over him, joined to his cap by two small puffs, and in it, small, moves the end of picture 4: the giant, the red cross sign, the falling tower. In his hand a ridiculously big, thick red book with PLANNING LAW on its cover in cream letters: LAW as wide as the cover, PLANNING smaller above it.
- **Camera:** 4.0 m away, 1.25 m high, 14 degrees to the right, looking up 10 degrees; with the swat it moves in on him and the book (6.60 to 6.96). `cam (1.05, -5.95, 1.25) aim (0.10, -2.1, 1.93) lens 35`, then `cam (0.58, -5.12, 1.42) aim (-0.10, -2.2, 1.70)` (nearer than first planned: he and the book were small under much sky)
- **Move:** Hugging the book he looks up at the cloud, turns away to wind up, and swats backhand: the book meets the cloud at 6.57 (on "rule"), it bursts at 6.63 and is gone at about 6.95. A small hop with the blow. The swing ends with the book beside his face, cover to us. Hold.
- **Face:** scared for the first quarter second, then relief, then sly: one brow up, lids .35, eyes on us
- **Sound:** the rumble of picture 4 cut off as if a door shut, whoosh 6.53, soft puff 6.66, book thump 6.77
- **On screen:** PLANNING LAW on the book, both words 0.455 m wide; COUNCIL on the sign inside the cloud. No other text
- **Needs:** Built in `src/castle_short_yard.py`, `picture_5()`, `law_book()` and `ThoughtCloud` in `castle_props.py`, moving picture in the cloud: `assets/castle/cloud/00..19.jpg`, 20 rendered frames of picture 4 (frames 155 to 174, short version). If picture 4 changes, render them again
- **Why:** The book says it with the sound off: the rule was real, only his sum was wrong

### 6. 7.18 to 8.38 (36 frames, move ends at 8.11) "four years without anyone"
- **From:** `castle-shots.md` 13+14
- **In it:** The year tower, planted in the lawn before the haystack, with his face beside it. Simpler than in the long film: START, the bare numbers 1, 2, 3, then 4 YEARS in letters as big as STAYS on the top plate. The little castle sits on START and beside it burns the round red cross that everybody has just seen in the giant's hand. Nothing else is lit. Chimney, flag and the right stone crown look out of the straw behind (of the cannon at most the muzzle shows, top left).
- **Camera:** 4.1 m away, 0.66 m high, 23 degrees to the left, looking up 3 degrees. `cam (-1.50, -5.75, 0.66) aim (0.09, -1.95, 0.90) lens 35`, a bale near the lens at the bottom left (lower than first planned: START and the red cross lay under the captions)
- **Move:** His finger runs up the board from the red cross past 1, 2, 3 to 4 (7.63 to 7.76, on "years"), and on tiptoe it taps the board just under the tick of STAYS (8.00). Hold there.
- **Face:** whispering "oh", then a small sure smile; eyes follow the finger
- **Sound:** four rising ticks, one soft wood knock at 8.00
- **On screen:** START, 1, 2, 3, 4 YEARS, STAYS, painted on the tower; white cross on the red lamp
- **Needs:** Built in `src/castle_short_yard.py`, `picture_6()`

### 7. 8.38 to 9.88 (45 frames, move ends at 9.88) "objecting, and it can stay."
- **From:** new (letter box and moth are those of 7 in `castle-shots.md`)
- **In it:** Seen from above, so that we look INTO it: a red letter box on a post, OBJECTIONS painted on its front. He stands at its right end, one hand on the rim, the open lid behind it. The box is dark inside with a pale bare bottom, so one sees that it is empty; the big pale moth stands out against the dark. Farther back at the right the tower: 4 YEARS and STAYS, dark.
- **Camera:** 3.6 m away, 3.72 m high, 33 degrees to the left, looking down 46 degrees. `cam (-1.62, -4.22, 3.72) aim (-0.27, -2.12, 1.17) lens 34`
- **Move:** He throws the lid open on "objecting" (8.38 to 8.59). It is empty. One moth (3 times its size in the long film) flies up out of it (8.69 to 9.21) and flutters on slowly to the end of the picture.
- **Face:** worried brow, one look in, eyes after the moth, then a slow delighted smile into the camera, which is there on "stay" (9.36)
- **Sound:** tin lid squeak 8.38, clank 8.59, tiny flutter, one happy "tick" at 9.36
- **On screen:** OBJECTIONS on the box
- **Needs:** Built in `src/castle_short_yard.py`, `picture_7()`, `LetterBox(inside=True)`. The tower stands at x 0.36 here, or STAYS is cut off

## Line 4: four years, then down with it
### 8. 9.88 to 10.72 (26 frames, move ends at 10.63) "About four years,"
- **From:** `castle-shots.md` 18
- **In it:** Tower, farmer and letter box side by side in time-lapse: box left, he in the middle with folded arms, tower right. The straw turns pale, long grass grows up round his boots and the post, and a cobweb closes the slot of the letter box: nobody has ever written.
- **Camera:** 4.5 m away, 0.66 m high, 7 degrees to the right, looking up 5 degrees. `cam (0.38, -6.45, 0.66) aim (-0.215, -1.98, 1.02) lens 36`, a bale near the lens at the bottom right (nearly from the front: from the side the stone crown sat on his head like a hat)
- **Move:** The little castle climbs START, 1, 2, 3, 4, one step on each click, and arrives on "years" (10.40 to 10.58). Each step lights up green; the red cross goes out as it reaches 4. One long shadow sweeps once over the lawn. No flickering days and nights.
- **Face:** frozen smile, nothing of him moves but his shadow
- **Sound:** four rising clicks, wind
- **On screen:** as painted. STAYS stays dark until 9
- **Needs:** Built in `src/castle_short_yard.py`, `picture_8()`, `Cobweb` in `castle_props.py`. The shadow is the sun itself, which goes round once; the straw pales through its `old` value

### 9. 10.72 to 11.50 (23 frames, move ends at 11.10) "not a word,"
- **From:** `castle-shots.md` 19
- **In it:** Closer and from below, his face, the low bell and the upper half of the tower side by side; behind them the edge of the haystack with chimney, flag and one stone crown, and blue sky. Little castle on 4.
- **Camera:** 3.1 m away, 1.32 m high, 21 degrees to the left, looking up 7 degrees. `cam (-1.05, -4.85, 1.32) aim (0.06, -2.02, 1.68) lens 32`
- **Move:** The bell rings, STAYS and the tick light up bright green (10.78). He starts, and on "word" (10.97) his left hand is clamped over the bell; at 11.07 the right one lays a finger on his lips. Hold.
- **Face:** eyes wide to us, lids .1, "oh"
- **Sound:** DING at 10.78, choked at 10.97, then silence
- **On screen:** STAYS, lit
- **Needs:** Built in `src/castle_short_yard.py`, `picture_9()`

### 10. 11.50 to 12.86 (41 frames, move ends at 12.86) "so down come the bales."
- **From:** `castle-shots.md` 20
- **In it:** We lie before the haystack. He stands right of the middle, half turned to us, so that his face shows. Behind the straw that comes down the castle stands bare: towers, gable, big lit window, cannon.
- **Camera:** 5.1 m away, 0.95 m high, nearly straight in front, looking up 6 degrees. `cam (-0.35, -6.1, 0.95) aim (0, -1, 1.46) lens 33` (from 0.4 m the first bale that landed hid him and the castle)
- **Move:** Whistling, he tugs one bale out (11.67), and the whole front comes over towards us like a wall and breaks up into its bales (11.90 to about 12.6), which stay lying one layer deep up to the lens. The ones over him go past him on both sides. He is left standing in it, straw and dust still sink to the cut.
- **Face:** whistling, then a small round "oh" at 12.08
- **Sound:** straw creak 11.67, straw burst 11.90, six soft thuds, gust
- **Needs:** Built in `src/castle_short_yard.py`, `picture_10()`, class `Topple` there; `haystack(loose=...)` in `castle_base.py`

## Line 5: too late
### 11. 12.86 to 13.85 (30 frames, move ends at 13.85) "They want it gone."
- **From:** `castle-shots.md` 23
- **In it:** **Not the same day.** Left of the oak castle door two of the fallen bales, piled up, grey and sunken, with long grass grown round and through them up to the upper one. The upper bale must stand clear of the lower 20 % of the picture, or the jump in time is lost. The council woman stands at the right edge with her back half to us, COUNCIL across her shoulders.
- **Camera:** 4.0 m away, 1.9 m high, 6 degrees to the right, looking down 8 degrees. `cam (0.42, -4.05, 1.90) aim (0.03, -0.1, 1.34) lens 34` (from farther right her arm and head hid DEMOLISH)
- **Move:** She comes in with the notice in her hand and slaps it on the door on "gone" (13.31). The whole castle shivers once and one roof tile hops off the slope of the gable and lands on the old bales (13.70).
- **Face:** not in it
- **Sound:** her steps on gravel from 12.88, paper slap 13.31, roof tile "tock" 13.70
- **On screen:** on the notice, from top to bottom: COUNCIL 0.62 m wide on a white strip, the round red mark with the white cross, DEMOLISH 0.665 m wide (both about 45 pixels high)
- **Needs:** Built in `src/castle_short_yard.py`, `picture_11()`, `demolish_notice()` and `roof_tile()` in `castle_props.py`

### 12. 13.85 to 15.94 (62 frames, move ends at 15.94) "He says too late, it's been four years."
- **From:** `castle-shots.md` 24
- **In it:** Two against each other before the bare castle: she left, he right. She holds out the order, white paper with COUNCIL and the big red cross, at the height of her face. Between them a gap. Two of the fallen bales lie near the lens.
- **Camera:** 4.6 m away, 0.95 m high, 14 degrees to the left, looking up 6 degrees. `cam (-1.00, -6.35, 0.95) aim (0.10, -1.9, 1.43) lens 37`
- **Move:** He bangs the tower down into the gap on "late" (14.39): castle on 4, steps green, red cross dark. On "four" (15.04) the bell rings (heard; it hangs behind her order) and STAYS lights up. **She slowly shakes her head, twice (15.28 to 15.74), and the order does not sink.** So the green light is his claim and not a verdict.
- **Face:** farmer: smug, lids .45, and at 15.64 the smile gets a crack. Council woman: flat, lids half shut, never looks at STAYS
- **Sound:** wood thump 14.39, DING 15.04, one dry cough 15.59
- **On screen:** COUNCIL and red cross on the order; STAYS on the tower
- **Needs:** Built in `src/castle_short_yard.py`, `picture_12()`, `council_order()` in `castle_props.py`, 1.17 times its size

## Line 5b: when the clock starts
### 12b. 15.94 to 17.19 (38 frames, move ends at 17.19) "But the four years only"
- **From:** new, changed after the test of cut c (26 December): the first version showed the tower for the third time, and three of four readers named a moment around it as the place to swipe away
- **In it:** Two faces, close: the council woman left, COUNCIL on her jacket, the farmer right, still smug. Between them she holds a flat, wide reel of label tape: thick brown core, white tape with a red line along both edges. Of the tower only the lit STAYS corner shows behind them.
- **Camera:** 3.3 m away, 1.60 m high, 38 degrees to the right, looking down 5 degrees. `cam W(-.045, -3.3, 1.60) aim W(-.045, 0, 1.335) lens 50 fstop 2` (W = the turned axes in the code). She (-0.40, -2.95), he 0.35 right of the middle, tower as in 12. A soft lamp beside the camera lights his face
- **Move:** On "But" she already pulls. The tape comes off the round side of the reel, right through under his nose (to 16.60), and she tears it off (16.89, on "only"): the hand jerks up, the piece with its toothed end drops and swings from her two fingers, a short tongue stays on the reel. Its print is on her side: we do not read it yet. His eyes follow it, and the smile goes.
- **Face:** she: flat, one brow up. He: smug, then "oh" at 16.89
- **Sound:** long sticky rip, sharp tear 16.89
- **On screen:** nothing to read
- **Needs:** **Built** (26 December, `src/castle_short_end.py`).
- **Why:** An action with a question in it (what does it say?) instead of the board again; 12c answers

### 12c. 17.19 to 18.78 (47 frames, move ends at 18.28) "start when the building's finished."
- **From:** new
- **In it:** The bottom of the tower: 1, the dark START board, her hand; at the left edge the farmer's face, down on the lawn, at the height of the label. The reel lies in the grass in front.
- **Camera:** 1.38 m away, straight in front, 0.37 m high. `cam (X + .0925, Y - 1.42, .37) aim (X + .0925, Y - .04, .30) lens 24.3`, X, Y = the tower; START at 40 % of the height, the label at 45 to 57 %, its right end at 85 %
- **Move:** Her flat hand slaps a white label right under START (17.72, on "building's"): **WHEN IT'S FINISHED**. He blinks. The palm strokes it smooth to the right and leaves over the corner (to 18.15). He reads it from left to right, looks at us, and his face falls (18.06 to 18.22). **Then hold: 0.5 s, the words can be read from 18.0 on, 0.8 s in all.**
- **Face:** farmer, half of it: smug, a blink at the slap, reading, then brows up and mouth down
- **Sound:** paper slap 17.72, one squeak of the palm 17.80
- **On screen:** START, and on her label WHEN IT'S FINISHED, at least 60 pixels high
- **Needs:** **Built** (26 December, `src/castle_short_end.py`).
- **Why:** The missing link of the whole film: the four years count from the finish. Said, written on the tower, and now it also hits somebody

## Line 6: the ruling
### 13. 18.78 to 20.76 (60 frames, move ends at 20.50) "And a judge says taking down the straw"
- **From:** `castle-shots.md` 25+26
- **In it:** Bright courtroom, tall windows, blue sky. The judge, long white wig, long nose, red robe, leans over the bench: face and wig fill the upper half. Under his nose stands a toy of the castle. Its drawbridge is down on two chains, and on the drawbridge five toy bales are stacked in front of the castle.
- **Camera:** 2.9 m away, 2.75 m high, 27 degrees to the left, looking down 5 degrees. `cam (-1.75, -2.5, 2.75) aim (-0.42, 0.1, 2.5) lens 46` (camera of the long film's picture 26)
- **Move:** He leans in (to 19.36), and with the back of his right hand wipes the toy straw off on "taking down" (19.58 to 19.90). Four little bales tumble over the edge with loose stalks and have left the picture by 20.45; one last bale stays on the drawbridge, in front of the door.
- **Face:** lids .5, brows up, very exact
- **Sound:** wood creak 18.85, one cough in the room 19.06, straw rustle 19.60, four soft taps on the floor 20.33 to 20.56
- **Needs:** COURT; judge, toy castle, five toy bales. Team 2

### 14. 20.76 to 21.88 (33 frames, move ends at 21.30) "was part of the build."
- **From:** `castle-shots.md` 27, new action
- **In it:** Both faces in one picture, side by side: left the farmer on a low step in front of the bench, facing us, right and a little higher the judge leaning out over the bench. The farmer holds a bale of straw between his hands (0.60 x 0.31 m), and tied to its twine hangs a buff label, smaller than the bale, so that there is straw all round it: BUILDING WORK. Lower right the real bales, brought into court as evidence. No toy castle here.
- **Camera:** 4.0 m away, 1.86 m high, 11 degrees to the right, level. `cam (0.85, -4.35, 1.86) aim (0.05, -0.4, 1.795) lens 44` (farmer at (-0.30, -0.46), judge's face at (0.44, -0.12, 3.05): beside him and not above, so that hand and helmet stay clear of his chin)
- **Move:** The judge holds a yellow builder's helmet by its rim and sets it on the farmer's cap on "part" (20.86 to 21.15); his fingers stay on the rim. Straw in his hands, label on the straw, helmet on his head: moving straw was building.
- **Face:** judge: satisfied, lids .4. Farmer: flat; at the bump his eyes go up to the helmet
- **Sound:** plastic "bonk" 21.15
- **On screen:** BUILDING WORK on the label, two lines, 0.48 x 0.27 m, BUILDING 40 pixels high, a quarter of the width of the picture
- **Needs:** COURT; judge, farmer, helmet, armful of straw with label, step, four old bales. Team 2
- **Why:** The readers took a helmet that fell from nowhere for a random gag. Now the judge does it and the label says why. **If a rough still does not explain itself to somebody new, drop the picture and give its second to 15**

### 15. 21.88 to 23.40 (46 frames, move ends at 22.46) "So it's only just finished,"
- **From:** `castle-shots.md` 28, first half
- **In it:** Close: the toy castle on the edge of the bench, the last toy bale on its drawbridge, right above it the judge's face, mouth visible.
- **Camera:** 3.0 m away, 2.60 m high, 10 degrees to the left, level. `cam (-0.82, -2.9, 2.60) aim (-0.34, 0.02, 2.585) lens 55` (toy 0.54 wide at (-0.475, 0.02), with a flat back, no side walls and no flag: his chest is behind it. Face at (-0.40, 0.055, 3.12). He holds the bale up by one corner at (-0.125, -0.27, 2.69))
- **Move:** Thumb and one finger take the last bale off the drawbridge by its corner on "only" (22.06 to 22.28) and let it dangle. Without the weight the drawbridge snaps up against the castle (22.19 to 22.29), its two chains run into the towers, and its underside is a white plate: JUST FINISHED. So it is the missing straw that makes the sign appear. **Then nothing moves for almost a second (22.46 to 23.40): time to read.** No tower in this picture.
- **Face:** judge: lids .4, mouth flat, looks at the plate
- **Sound:** tiny "plip" of straw 22.08, plate claps against the stone with a rattle of chain 22.29
- **On screen:** JUST FINISHED, two lines, black on white, 0.42 m wide, 42 % of the width of the picture
- **Needs:** COURT; judge, toy castle with drawbridge and plate, toy bale. Team 2

### 16. 23.40 to 25.35 (58 frames, move ends at 24.81) "and the four years have only just started."
- **From:** `castle-shots.md` 28, second half, and 29
- **In it:** The same bench a moment later, a step back: left the judge, the bale still dangling from two fingers, under him the toy castle with JUST FINISHED; right beside it ON the bench (no table any more) the year tower: castle on 4, steps green, STAYS lit, red cross dark. START and her label end up at the same height as JUST FINISHED.
- **Camera:** 4.2 m away, 2.94 m high, 6 degrees to the right, level. `cam (0.65, -4.15, 2.94) aim (0.195, 0.07, 2.905) lens 45.8` (tower at 0.885 of its size on a low oak base at (0.40, 0.16); from the right, so that the wall clock hides behind it)
- **Move:** Only now the tower gives way: STAYS goes dark (23.49), the little castle falls 4, 3, 2, 1 to START on "four years" (23.62 to 24.12), each step going dark as it passes, and the red cross lights up beside it (24.15). On "started" (24.69) the word START lights up red. Hold.
- **Face:** judge: flat, looks at us over the plate; only when the castle has landed he turns his head and looks at it (24.15 to 24.42), one brow up
- **Sound:** lamp "tink" 23.49, four falling clicks, thud 24.12, one dull bell 24.69
- **On screen:** on the tower START, and under it her label WHEN IT'S FINISHED from 12c, all at least 40 pixels high; no extra text. After 24.42 nothing moves but the START lamp
- **Needs:** COURT; judge, toy castle, plate, toy bale, year tower on the bench. Team 2

## Lines 7 to 9: worth nothing, and the plan
### 17. 25.35 to 26.67 (40 frames, move ends at 26.34) "So all that hiding is worth"
- **From:** `castle-shots.md` 30
- **In it:** From above: the bare castle, before it all the fallen straw, he in it to his knees. On the door behind him the same red notice as in 11 (1.2 times as large, middle 1.62 m up), so that COUNCIL, the cross and, once he has sunk, DEMOLISH stand above his cap.
- **Camera:** 5 m away, 3.95 m high, 22 degrees to the left, looking down 32 degrees. `cam (-1.95, -6.55, 3.95) aim (.02, -1.75, .98) lens 45`: closer than in the long film, he fills a third of the height. He stands at (.02, -2.45)
- **Move:** The armful of straw he has flung up hangs over his head from the first frame, his arms are still up; it comes down round him and on his cap (25.49 to 26.09), four stalks stay on it, and his arms sink.
- **Face:** sad, mouth flat
- **Sound:** straw rustle, a crow at 26.19
- **Needs:** **Built** (26 December, `src/castle_short_end.py`).

### 18. 26.67 to 27.93 (38 frames, move ends at 27.69) "exactly fuck all,"
- **From:** `castle-shots.md` 31
- **In it:** His face fills the picture, from the peak of the cap to the braces. One straw across his nose.
- **Camera:** 1.5 m away, 1.70 m high, straight in front, looking down 8 degrees. `cam (0, -4.62, 1.70) aim (0, -3.1, 1.50) lens 50`; the mouth ends above the caption
- **Move:** Nothing. One slow blink (27.37 to 27.64). Up to the blink it is one single frame, copied.
- **Face:** completely flat, lids .25, eyes on us
- **Sound:** silence, the blink a soft "tik"
- **Needs:** **Built** (26 December, `src/castle_short_end.py`).

### 19. 27.93 to 30.13 (66 frames, move ends at 30.13) "Years later, he has to knock it down."
- **From:** `castle-shots.md` 46
- **In it:** Years later. The farmer, moustache, brows and hair grey now, in the yellow helmet, with a big wooden mallet. Gable and right tower are heaps of stone, only the left tower stands. Far behind it the round red sign with the white cross: it comes into view when the tower has gone.
- **Camera:** 5.25 m away, 0.86 m high, 20 degrees to the right, looking up 7 degrees. `cam (1.42, -5.05, .86) aim (-.41, 0, 1.50) lens 50`. He stands at (.02, .02) and fills more than half of the height; sign at (-2.42, 2.6)
- **Move:** Tired, the mallet hangs at the foot of the tower. He winds up behind his left shoulder (28.30 to 28.90, "he has"), one full swing round in front of him (28.98 to 29.15), hit on "knock": chips fly, the tower shivers, breaks at its foot (29.38, thick dust, stones) and goes over to the left (to 29.95, "down"). The dust stays left of him and behind him.
- **Face:** tired; teeth in the swing; eyes shut tight from the hit on
- **Sound:** wood creak 28.55, swing 28.99, mallet and stone 29.15, crunch 29.38, boom 29.86
- **On screen:** nothing extra: the caption says YEARS LATER from the first frame
- **Needs:** **Built** (26 December, `src/castle_short_end.py`).

### 19b. 30.13 to 31.39 (38 frames, move ends at 31.30) "So now nobody can see"
- **From:** `castle-shots.md` 50, without the gate
- **In it:** Close: the council woman, COUNCIL on her jacket, with big binoculars at her eyes, turned half towards us. Behind her only lawn, hedge and sky.
- **Camera:** 2.3 m away, 1.30 m high, 16 degrees to the right, looking up 3 degrees. `cam (.63, -2.21, 1.30) aim (0, -.05, 1.395) lens 43.5`; she stands at (0, 0), COUNCIL under the lowered binoculars at 62 % of the height
- **Move:** She sweeps quickly from left to right (30.18 to 30.66), stops, lowers the binoculars (30.74 to 30.96) and looks at us; on "can see" (31.06) one brow goes up. Lowered earlier than planned: with 31.21 she would have looked at us for a sixth of a second only.
- **Face:** mouth a small "oh", then one brow up; her face in the light
- **Sound:** the boom of 19 cut off, wind, tiny squeak of the binoculars
- **Needs:** **Built** (26 December, `src/castle_short_end.py`).

### 20. 31.39 to 32.47 (32 frames, move ends at 32.47) "his castle."
- **From:** `castle-shots.md` 49
- **In it:** The very first view again, same light, same hedge, same clouds: no haystack, no castle, no farmer. Grass and a paler patch in the shape of the castle's floor. Empty on the word "his", so that "castle" is said over nothing.
- **Camera:** **exactly the camera of picture 1, from the code**: `CAM1, AIM1, LENS1` in `src/castle_base.py`, imported, never typed over
- **Move:** Three straws blow across the empty lawn, to the last frame. Nothing else.
- **Face:** nobody
- **Sound:** wind, one bird
- **Needs:** **Built** (26 December, `src/castle_short_end.py`). The patch (towers, house, doorstep and side walls of the castle) lies 1.3 m nearer to us than the castle stood: at its real place it would be exactly behind the caption. The same patch in 21

### 21. 32.47 to 35.04 (77 frames, move ends at 35.04) "Which, to be fair, was the plan."
- **From:** `castle-shots.md` 51+52, without the newt
- **In it:** On the pale patch he sits on one straw bale, grey moustache, green cap, hands on his knees, a second bale beside him, empty field all round him.
- **Camera:** 3 m away, 1.12 m high, 17 degrees to the left, level. `cam (-.86, -4.28, 1.12) aim (.02, -1.45, .955) lens 40`
- **Move:** He turns his head to us on "fair" (32.98 to 33.28), nods once on "plan" (33.55 to 33.88), then takes the bale beside him (33.92), lifts it before his chest (34.36) and shoves it into the lens (34.40 to 34.83) until there is only straw. The last frames are straw from edge to edge: the join to picture 1.
- **Face:** calm, one brow up, a small satisfied smile
- **Sound:** one plucked note 32.98, dry nod "tok" 33.70, straw 34.06, shove 34.44
- **Needs:** **Built** (26 December, `src/castle_short_end.py`).

## Under the video
Why would you hide a castle in a haystack? True story from England: he lived in it with his family. The four-year rule was real back then; today it is ten. #truestory #castle #england #3danimation
(TRUE STORY stands here and not in the film. **"Today it is ten" only goes in once somebody has opened the law's page.**)

# Test of cut c, 26 December, plan as text, four new readers
Silent without captions 7 and 6 of 10, with sound 7 and 7 ("how much would you watch on"). **All four: he loses, because the clock starts at the finish and the straw was part of the build.** With sound both understood the helmet at once; silent both half guessed it right, so **14 stays**. Changed after it: 12b is a new action; the wellingtons in 11 are out (nobody of four knew what they were for). Left as it is: the empty box (two asked how anyone could object to something hidden: that is the joke), "Years later" (two asked why so long: true, and we may not claim more). Limits: text, not pictures; machine readers, no people. Next test: the rough stills, then the film.

# What the test asked for
| Nr | Wanted | Where |
|---|---|---|
| 1 | say that the clock runs from the finish | spoken, 12b and 12c, label also in 16 |
| 2 | the rule was real | spoken ("He's counting on a rule"), law book in 5, caption |
| 3 | say the outcome | spoken, 19 |
| 4 | split JUST FINISHED into steps, take the time from the sad look | 15 and 16; the sad look at the tower (long film 29) is gone |
| 5 | straw = building work | 14: the judge gives the helmet, label BUILDING WORK; else drop it |
| 6 | 3 and 4 are in his head from the start | cloud edge; in 5 the same cloud hangs over him |
| 7 | name the woman | COUNCIL in 3, 4, 11, 12 |
| 8 | drop the second thought cloud | gone |
| 9 | simpler board | numbers only, 4 YEARS = STAYS, one lamp lit |
| 10 | "nobody objects" as a picture | 7 and the cobweb in 8 |
| 11 | ENGLAND, EARLY 2000s earlier | 2 |
| 12 | the green light is only his claim | she shakes her head in 12 |
| 13 | time between straw and notice | old straw, grown grass in 11; dates: search summaries only |
| 14 | true story | caption |
| 15 | last bale into the lens | kept as the loop, 21 |
| 16 | test again on the rendered video with sound | still to do, see the end |

**The three lines are recorded (26 December, 15:50), same machine voice, every word heard back by speech recognition; no person has listened.** 1: "He's counting on a rule". 2: "But the four years only start when the building's finished. And a judge says ...". 3: "Years later, he has to knock it down." ("So he has to" made three sentences in a row begin with "So", and "Years later" is what keeps it true).

# Camera check
**12b, 12c and 19b came later; their cameras, and new ones for 7 and 19, come from rough stills (26 December, `src/castle_short_end.py`, `src/castle_short_yard.py`).** The numbers below are from cut b, its cameras are unchanged.
**Second check by somebody else, 26 December:** all points projected again, with the castle's crowns, cannon and flag from the code. Changed: cameras of 7, 9, 11, 14, the book, the label, the place of the bell, the boots; "cannon" taken out of 6. 5 to 12, 14 and 16 were also drawn as rough boxes and looked at; 13, 15 and 17 to 21 only as numbers.
First check, numbers only: the points that matter were projected through every new camera (5 to 21) with the sizes from the code. "Alike" is the rule of `castle-shots.md`. From 4 to 21 no two neighbours are alike, except 19 to 20 (now separated by 19b). 2 and 3 are alike too, but finished. Tight: START and the cross in 6, 8 and 16 at 64 to 66 % (the caption is counted from 66.5 %, with a margin); the lower edge of the letter box in 7 touches the caption, its lettering at 61 % does not; the label in 14 at 56 to 64 %; in 9 his cheek is 1 to 4 % from the left edge and STAYS ends at 82 %; in 11 her head is at 87 %, half under TikTok's buttons, which is fine; the wig in 16 begins at 14 %, right under the text. In 21 the seat lies under the caption, his face at 43 %.

# Render
| What | Frames to render | At 12 to 18 s a frame |
|---|---|---|
| 1 to 4 again (the single frames are not kept anywhere, only the finished film; 3 and 4 change anyway: 90 of them) | 177 | 35 to 53 min |
| 5 to 21 | 600 | 120 to 180 min |
| **All** | **777 of 1051** | **2.6 to 3.9 hours on one machine** |

The frames of 5 to 21 are counted from the move ends in this file. The same count gives 482 for cut b, where the plan said 540, so take about 10 % more to be safe. 12 to 18 s was measured on the first proof of pictures 1 to 4 (720x1280, 4 processors). Not measured: the court, and the yard with straw up to the battlements in time-lapse.

# Who builds what
## Step 0, one person, before anything else
Rough stills (small, few samples) of 7, 12b, 12c, 14, 15, 16, 19 and 19b (the three new ones also need their cameras fixed), shown silent to somebody who does not know the story: what does he need to win, why does he lose, what is the helmet for? (The three lines are recorded.)

## Step 1 and 2: three teams, no file has two owners
| Team | Pictures | Frames | Own picture file (new) | Shared file only this team may change |
|---|---|---|---|---|
| 1: straw and years | 5, 6, 7, 8, 9, 10 | 161 (32 to 48 min) | `src/castle_short_yard.py` | `src/castle_props.py`, `src/castle_base.py` |
| 2: court | 13, 14, 15, 16 | 124 (24 to 37 min) | `src/castle_short_court.py` | `src/castle_people.py` |
| 3: council and end | 11, 12, 12b, 12c, 17, 18, 19, 19b, 20, 21, and 3 and 4 again | 374 (74 to 112 min) + 90 (18 to 27 min) | `src/castle_short_end.py` | `src/castle_shots_open.py`, `src/castle_film.py` |

With two teams: 2 also takes 11 and 12, 1 takes the rest; the files keep their one owner. Step 1 is the shared files, then they are frozen; step 2 the pictures. A team that needs a change in another team's file asks its owner. Frames go to `out/castle/short` (`CASTLE_FRAMES`), never over those of the long film: both films number from 1 and `castle_film.py` tells pictures apart by number only.

## Still missing in the code (looked up on 26 December)
**Built since (26 December):** `YearTower(short=True)` with `set(cross=, label=)`; `Label`, `LabelRoll`, `finished_plate()`, `building_label()`, `binoculars()` in `castle_props.py`; `Farmer(hair=GREY_HAIR)`, mouth "beam", `castle_down()`, `fell()`, `rubble_heap()` in `castle_base.py`; `Council(front=True)` in `castle_people.py` (off by default, so 3 and 4 must ask for it). Those rows are done. Also done: `Judge.over_bench()` (his face stays where it is asked for, one hand works, the other lies on the bench), `Judge.pinch()`, `Judge.reach()` in `castle_people.py`; step, table and tower of 14 and 16 in `src/castle_short_court.py`. 13 to 16 are built with movement and sounds. 5 to 12 as well, in `src/castle_short_yard.py`, with law book, thought cloud, cobweb, notice, order, roof tile and the falling straw front; the marker castle on the short tower is grey stone like the big one.
| Missing | For | Owner, file |
|---|---|---|
| Red cross lamp at START, and the short tower (numbers only, 4 YEARS on its own plate, bell low at the left edge). `YearTower` today has a red START step but no cross, and the bell on top | 6, 8, 9, 12, 16 | 1, `castle_props.py` |
| Plate JUST FINISHED; big label BUILDING WORK (`evidence_tag()` takes one letter, 6 cm) | 15, 16; 14 | 1, `castle_props.py` |
| Her label WHEN IT'S FINISHED on the START board, and the fat roll of labels with a strip that comes off (12b); the council woman's binoculars (planned for the long film, never built) | 12b, 12c, 16; 19b | 1, `castle_props.py` |
| Grey moustache, brows and hair (`HAIR` is one fixed colour) | 19, 21 | 1, `castle_base.py` |
| **Set: castle mostly down** (heaps of stone and beams, left tower alone). `break_tower()`, `Rubble` and `Dust` exist | 19 | 1, `castle_base.py` |
| **Set: empty field with the pale patch** in the shape of the floor. Lawn, hedge and sky exist | 20, 21 | 1, `castle_base.py` |
| COUNCIL on the front of the jacket (`lettering(..., sgn=-1)` can do it, but the open collar is in the way: print below it) | 3, 11, 12 | 2, `castle_people.py` |
| Judge who bends over the bench and works with one hand while the face stays in the picture. `Judge` and `poke`/`pinch` hands exist, this pose has never been tried; in 14 he must reach a cap at 2.45 m, about 0.65 m from his shoulder if he leans out as far as (0.05, -0.10) | 13, 14, 15, 16 | 2, `castle_people.py` |
| Step for the farmer, evidence table beside the bench instead of in front | 14, 16 | 2, own picture file |
| COUNCIL band on the giant's sign (`no_sign()`) | 4 | 3, `castle_shots_open.py` |
| The film program knows only the long film: it needs a switch for word times, voice, captions, cuts (read from this file, the headings have the same form), extra text; and the cloud edge as a layer under the captions | all | 3, `castle_film.py` |
| Sounds: rumble cut off, book thump, wood knock, tin lid, flutter, gust, paper slap, roof tile, cough, "tink", plastic bonk, "plip", crow, stone crunch, wind, bird, plucked note, dull and choked bell. (There: bell, tick, whoosh, creak, straw, bale thud, stone knock, crack and rumble) | 5 to 21 | each team, with `@sound` in its own file |

Exists and can be used as it is: yard buried and open, near and wide, court with bench, table and windows, toy castle and toy bales, helmet, mallet, gavel, oak door, weeds, folded arms (`arms_folded`), old bales (`old=`), sitting farmer, council woman, judge.

## Step 3, one person
Join, captions, text, sound, -15 LUFS. Then **a new test with new readers on the real rendered video with sound**, not on descriptions; and one person listens to the voice. (So far only machines have: speech recognition wrote down all 130 words correctly, and every spoken line is the recording sample for sample, with silence at every join.)
