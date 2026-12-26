# Castle in a haystack, the short version: every picture
**26 December 2026, 16:00.** 24 pictures, 0.00 to 35.04 s, 1051 frames at 30 a second. **This file is the master for the short version**; `docs/castle-shots.md` is the master for the long one. Voice `assets/castle/short_c.flac`, word times `scripts/castle/words_short_c.json`, made by `scripts/castle/make_short.py`. Look: `docs/castle-guide.md`. Pictures 1 to 4 are finished in `src/castle_shots_open.py`.
Cut "b" (29.6 s) won a test with fresh readers (all four understood that he loses and why). "c" adds what they missed as spoken words: the rule is real, the clock starts at the finish, years later he has to knock it down. That gave three new pictures: 12b, 12c and 19b; 19 is longer. **Nothing from picture 5 on has been drawn or shown to anybody yet.**

## The story with the sound off
A farmer hides a castle in a haystack. He is afraid: in a thought cloud a council woman finds it, grows into a giant with a red cross on a sign and pushes it over. He swats the cloud away with a law book. The rule is on a fairground tower: red cross at the bottom, 4 YEARS up it STAYS. His letter box for OBJECTIONS is empty. The years climb, the box grows a cobweb, the bell rings, he chokes it. Down comes the straw. Much later the council woman slaps DEMOLISH on his door; he shows her the four years; she shakes her head, tears a label off a roll under his nose and sticks it on the tower at START: WHEN IT'S FINISHED. A judge sweeps toy straw off a toy castle, drops a builder's helmet on the farmer for the BUILDING WORK, and takes the last bale away: JUST FINISHED. Then the little castle falls back to START, beside her label, and the farmer watches it with his mouth open. A flat stare. Years later he has to knock it down. The council woman looks for it with binoculars. Empty field. He nods: nobody can see it.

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
- **Held pictures** get a slow push of at most 3 % afterwards, except 18 and 20, which get none. Pictures 1, 2, 3, 4, 12b, 19, 20 and 21 move to their last frame.
- **Spoken captions** at 71 %, groups as in `CAPS` of `castle_film.py` (the lines of `words_short_c.json`). Never higher: the red cross of the tower sits at 64 to 66 % in 6, 8 and 16.
- **Extra text**, only one: ENGLAND, EARLY 2000s (picture 2), white and yellow, size 74, its middle at 47 % of the width, one line at 9 % of the height. STARTS WHEN IT'S FINISHED, YEARS LATER and HE HAS TO are gone: the voice says them now, so the captions show them.
- **Every cut and every gag gets a sound within 0.1 s**, or is silent on purpose (18).
- **What has to be read** is at least 40 pixels high at 1080x1920 (capital letters). Measured with the real font (Inter Black): LAW 62, BUILDING 41, DEMOLISH 40, FINISHED 65, YEARS and STAYS 59 or more. Only words that the voice or a bigger word says anyway may be smaller: COUNCIL on her jacket, on the notice and on the order, OBJECTIONS, PLANNING (27).
- **Arms:** 0.60 m from shoulder to wrist. The still tests in `castle_props.py` stretched them to about 0.9; more looks like rubber. So the bell hangs low (next chapter) and nothing is grabbed farther away.
- **COUNCIL** stands on her in every picture: 3, 4, 11, 12, 12b, 19b.

## The one device: the year tower
As in `castle-shots.md`, but easier to read: START, then only the numbers 1, 2, 3, then **4 YEARS** as large as **STAYS**. Red cross lamp at START (radius 0.18, white X, middle 0.52 left of the middle of the board). At most one thing is lit in 6. **The bell does not hang on top (2.7 m, he would need an arm of 1.6 m to choke it in 9) but on a bracket at the left edge of the board, its middle 0.51 left of the middle of the board and 1.75 high,** beside his face. 4 YEARS does not fit on the step (0.40 x 0.32) at the size of STAYS (0.232): it gets its own plate, 0.55 wide, from the track to 0.10 past the right edge of the board, z 1.72 to 2.21, in two lines, 4 (size 0.235) over YEARS (size 0.19).

| Picture | Little castle | STAYS and tick | Red cross |
|---|---|---|---|
| 6 learn it, 7 | START (7: not in the picture) | dark | lit |
| 8 four years pass | jumps to 4, one step a year | dark | lit, goes out at 4 |
| 9 won, he thinks | 4 | green, bell | dark |
| 12 his claim, 12b her answer | 4 (12b: only the lit STAYS corner shows) | green at "four", she shakes her head | dark |
| 12c where the clock starts | not in the picture | not in the picture | dark; her label WHEN IT'S FINISHED goes on the board under START and stays there in 16 |
| 16 the ruling | falls from 4 to START | goes dark first | lights up last |

**The ruling is now two pictures:** 15 = why (last bale gone, JUST FINISHED, time to read), 16 = what follows (STAYS out, castle falls to START and her label, cross on, the farmer sees it). The plate is not repeated in 16; her label under START says the same.

## Where things stand (metres, x right, y away from us, z up)
- Yard, court and sizes as in `castle-shots.md`. Tower in the yard at (0.45, -2.0), facing us; in 7 (0.20, -1.95); 8 (0.445, -1.86) at 0.80 of its size, 0.50 higher on a straw bale; 9 (0.50, -1.96), 0.16 higher; 12 (-0.04, -1.95) at 0.86 of its size.
- Farmer: 5 (-0.42, -2.20); 6 (-0.52, -2.13); 7 (-0.20, -2.45); 8 (1.27, -2.62); 9 (0.60, -2.52); 10 from (0.28, -1.50) to (0.28, -2.42); 12 (0.77, -1.82); 17 (-0.50, -2.45); 18 (0, -3.1). Letter box: 7 (-1.02, -2.3), turned 36 degrees so that its front looks at the camera; 8 (1.755, -2.98), turned 30 degrees, 0.60 of its size.
- 5: thought cloud 1.56 m wide, middle (0.36, -2.30, 2.86).
- 11: council woman (-0.55, -0.88); notice, 0.75 wide, middle (0.215, -0.315, 1.56); pile of two old bales (0.93, -0.62), its top at 0.84. 12: council woman (-0.70, -1.90), order (-0.47, -2.27, 1.215).
- Court (13 to 16 as built, constants in `src/castle_short_court.py`): function `room()` puts deep green panels and dark oak on the court; two law books on the bench (top at 2.50) carry the toy castle, 0.54 m wide, at (-0.475, 0.02); its drawbridge turns at (-0.475, -0.082, 2.522) and carries the straw; when it is up, its underside is the plate, 0.42 x 0.21 m. Judge's face at (-0.40, 0.055, 3.37) in 13 and 15, in 14 at (0.355, -0.10, 2.87). In 14 the farmer stands at (-0.32, -0.46) on a step 0.35 m high. In 16 the tower stands at (0.14, -1.10) on two law books on the table (z 1.15) at 0.885 of its size.
- 19: farmer (0.02, 0.02), last tower at (-1.13, 0.30), sign far behind it (-2.42, 2.6). 21: he sits at (0, -1.45), seat 0.42.

## Line 1: the question
**1 to 4 are finished: do not touch their action, camera or timing** (in 2 the aim of the camera, the text and the way of the bale were changed on 26 December). What the short version adds: one line of text over 2, the cloud edge over 3 and 4, and COUNCIL on the woman in 3 and 4. Descriptions in full: `castle-shots.md`, pictures 1 to 4.

### 1. 0.00 to 1.36 (41 frames, move ends at 1.36) "Why would you build a castle,"
- **From:** `castle-shots.md` 1
- **In it:** Buried castle, lit window in the last hole, the farmer with the last bale in his arms.
- **Camera:** `CAM1, AIM1, LENS1` in `src/castle_base.py`: close, low, 9 degrees to the right
- **Move:** He rams the bale home (0.60), another shoots out beside him (0.79), he slaps his hand on the second window (1.07).
- **Face:** strained, smirk, "oh", then the grin at us with too many teeth
- **Sound:** straw push, bale thud 0.60, straw burst 0.79, thud 1.07 (in the code)
- **Needs:** `last_bale()`, finished
- **Arms:** shorter since the second draft: in the first 0.4 s both hands hold the bale nearer to his body (0.55 to 0.67 m from shoulder to wrist instead of up to 1.01), at the end he stands nearer to the new hole (0.62 to 0.69). Still too long: his left arm while he pushes the bale home (0.58 to 0.98 s, up to 0.84). `castle_shots_open.py` is shared with the long film, so its picture 1 and 3 change with it.

### 2. 1.36 to 2.89 (46 frames, move ends at 2.89) "and then hide it in a haystack?"
- **From:** `castle-shots.md` 2
- **In it:** He leans on two bales, the cannon high above him under a bale.
- **Camera:** in the code: full, low, 11 degrees to the left, slow push in; aimed so that his face stays between 45 and 80 % of the width
- **Move:** Elbow down (1.56), whistling, the bale slides off the cannon and lands on his head (2.18), knocks the cap over his eyes, bounces off to his right, over on its end like a cartwheel, never in front of his face, and lies in the grass (2.52); his flat left hand comes up beside his cheek and shoves the cap back up from the side (2.47 to 2.56), both eyes free, grin.
- **Face:** smirk, whistling "oh", clenched, grin
- **Sound:** in the code
- **On screen:** **ENGLAND, EARLY 2000s**, 1.36 to 2.89, one line at 9 %, size 74, from 10 to 84 % of the width, laid on afterwards. Tried on the finished frames: it stands in the blue sky and touches neither bale nor cannon. The one exception to "no text in the first 3 seconds": at 6 s it came too late and looked like a jump in time
- **Needs:** `nobody_will_notice()`, finished; text

### 3. 2.89 to 4.45 (47 frames, move ends at 4.45) "Because if the council sees it,"
- **From:** `castle-shots.md` 3
- **In it:** He throws himself before the haystack, arms spread; the council woman strolls past eating.
- **Camera:** in the code: full, 7 degrees to the left
- **Move:** The whole front comes down (3.11 to 3.65), the sandwich falls (3.62), she points (4.02), he grins.
- **Face:** in the code
- **Sound:** in the code, plus one soft "whoomp" as the cloud opens (2.89)
- **On screen:** **a thought cloud's edge all round the picture:** white puffs, soft, laid on afterwards by `castle_film.py` (`cloud()`). It opens out of the farmer's head in 4 frames and starts at 91 % of its size: at 70 % the first frame was almost white. Then 3 to 6 % wide at top and bottom and almost nothing at the sides; it breathes a little and runs on into 4 without a jump. **Built**
- **Needs:** `the_council()`; COUNCIL across the front of her jacket (only with `--film short`). **Built**
- **Arms:** nearer since the second draft: farmer at most 0.62 m, council woman 0.62 (before 0.71 and 0.69).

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
- **Camera:** 3.6 m away, 3.72 m high, 33 degrees to the left, looking down 46 degrees. `cam (-1.62, -4.20, 3.72) aim (-0.355, -2.12, 1.215) lens 37`, two bales on the lawn below, so that no empty grass is left
- **Move:** He throws the lid open on "objecting" (8.38 to 8.59). It is empty. One moth (3 times its size in the long film) flies up out of it (8.69 to 9.21) and flutters on slowly to the end of the picture.
- **Face:** worried brow, one look in, eyes after the moth, then a slow delighted smile into the camera, which is there on "stay" (9.36)
- **Sound:** tin lid squeak 8.38, clank 8.59, tiny flutter, one happy "tick" at 9.36
- **On screen:** OBJECTIONS on the box
- **Needs:** Built in `src/castle_short_yard.py`, `picture_7()`, `LetterBox(inside=True)`. The tower stands at (0.20, -1.95) here, or STAYS is cut off

## Line 4: four years, then down with it
### 8. 9.88 to 10.72 (26 frames, move ends at 10.72) "About four years,"
- **From:** new (the time-lapse of 18 in `castle-shots.md`, but on him instead of in the yard; two readers of the first draft took 6, 8 and 9 for the same picture)
- **In it:** Low in the grass, looking up. His face in the middle, 44 % of the width, the tower close behind his shoulder at the left with its numbers beside his cheek, the letter box at the right edge. This time the tower stands on the other side of him than in 6.
- **Camera:** 2.4 m away, 0.70 m high, looking up 17 degrees. `cam (1.25, -5.02, 0.70) aim (1.24, -2.4, 1.52) lens 33`. He stands at (1.27, -2.62), the tower at (0.445, -1.86) at 0.80 of its size, 0.50 m up on a straw bale (so the lit 1 stays above the caption), the letter box at (1.755, -2.98) at 0.60 (so the whole word OBJECTIONS is in the picture)
- **Move:** Four years fall on his head, one every 5 to 6 frames, each with one jolt of the camera and another light and sky: 10.00 white winter, snow on cap, brows, moustache and shoulders, icicles, flakes; 10.17 yellow heat, he is red as a lobster and sweats; 10.37 pink spring, a bird's nest on his cap with a robin in it; 10.53 violet evening, a cobweb with a spider from the tip of his nose to the letter box. The little castle jumps one step up with each, the step lights up, the red cross goes out at 4. Weeds grow before the lens, the straw pales.
- **Face:** the same frozen grin in every frame, eyes on us. That is the joke
- **Sound:** a rising click for every step and with it: soft heap of snow, sizzle, two robin notes, one plucked thread
- **On screen:** as painted. STAYS stays dark until 9
- **Needs:** Built in `src/castle_short_yard.py`, `picture_8()`; `YearsOnHim`, `Mood` (sky, skylight and sun of the whole picture), `snow_on()` in `castle_props.py`

### 9. 10.72 to 11.50 (23 frames, move ends at 11.13) "not a word,"
- **From:** `castle-shots.md` 19
- **In it:** Face and bell, nothing else. His face half the width; left of it, in front of everything, the bell, 1.6 times as large as in 6 on its own bracket; over his cap the plate with tick and STAYS. The rest of the board is hidden behind him.
- **Camera:** 2.2 m away, 1.52 m high, looking up 5 degrees, 16 cm nearer during the move. `cam (0.38, -4.68, 1.52) aim (0.38, -2.4, 1.74) lens 33`. Farmer (0.60, -2.52), hook of the bell (0.045, -2.70, 1.79)
- **Move:** The bell swings out wide, STAYS and the tick light up (10.78). His head and eyes fly round to it, his fist shuts on it (10.97), brass shows above and below; he turns back to us and at 11.12 the other hand lays a finger on his lips. Hold.
- **Face:** grin, then eyes wide, brows up, "oh"
- **Sound:** DING at 10.78, choked at 10.97, then silence
- **On screen:** STAYS, lit
- **Needs:** Built in `src/castle_short_yard.py`, `picture_9()`, `YearTower(bell=(x, y, z, size))`

### 10. 11.50 to 12.86 (41 frames, move ends at 12.86) "so down come the bales."
- **From:** `castle-shots.md` 20
- **In it:** Close to the haystack, he at the right with both hands on a bale at the height of his chest. At the end he stands before the whole bare castle: towers, gable, lit window, cannon, flag.
- **Camera:** starts 3 m away and draws back to 3.8 m while the straw falls (11.88 to 12.42). `cam (0.10, -4.55, 1.36) aim (0, -1.2, 1.44)` to `cam (0.06, -6.20, 1.02) aim (0.02, -1, 1.80) lens 33`
- **Move:** One jerk (11.56), nothing; the second (11.67 to 11.80) tears the bale out of the middle, he staggers back, lets go, and it sails past his belly on the left and lands in front of his boots. The whole front comes over on both sides of him (11.90 to about 12.5), hands on his cheeks. No bale flies or lies nearer than 1 m to his left or right, so none hides his face. Then the proud beat: one boot on his bale (12.54), fists on his hips, chest out.
- **Face:** whistling, clenched teeth at the tug, "oh" with wide eyes, at the end beaming
- **Sound:** straw creaks 11.54 and 11.67, straw burst 11.90, five soft thuds, gust, boot on the bale 12.55
- **Needs:** Built in `src/castle_short_yard.py`, `picture_10()`, class `Topple` there (`lane`: the way it leaves free); `haystack(loose=...)` in `castle_base.py`

## Line 5: too late
### 11. 12.86 to 13.85 (30 frames, move ends at 13.85) "They want it gone."
- **From:** `castle-shots.md` 23, mirrored
- **In it:** **Not the same day.** Weeds taller than a man have grown up the oak castle door, at the right two of the fallen bales, piled up, grey and sunken, grass through them. The council woman stands at the left, turned three quarters to us, COUNCIL across her chest.
- **Camera:** 2.7 to 2.4 m from her, 1.62 m high, comes 32 cm nearer. `cam (0.06, -3.62, 1.62) aim (-0.08, -0.1, 1.46) lens 34`. She at (-0.55, -0.88), notice at (0.215, -0.315, 1.56), bales (0.93, -0.62)
- **Move:** Her right arm sweeps the weeds aside (12.86 to 13.06), her left hand slaps the notice on the door on "gone" (13.31), in the middle of the picture. The castle shivers once, her head turns to the lens (13.42), one brow goes up. One roof tile hops off the gable and lands on the old bales at the right (13.62).
- **Face:** bored, then one corner of the mouth and one brow up, straight at us
- **Sound:** weeds rustle 12.87, paper slap 13.31, roof tile "tock" 13.62
- **On screen:** on the notice, from top to bottom: COUNCIL, the round red mark with the white cross, DEMOLISH. **No date**
- **Needs:** Built in `src/castle_short_yard.py`, `picture_11()`, `demolish_notice()`, `weeds()` and `roof_tile()` in `castle_props.py`

### 12. 13.85 to 15.94 (62 frames, move ends at 15.94) "He says too late, it's been four years."
- **From:** `castle-shots.md` 24
- **In it:** Two against each other before the bare castle: she left, he right. She holds the order before her chest, white paper with COUNCIL and the big red cross, so that her whole face is free above it. The tower stands between them at 0.86 of its size, all four numbers and YEARS free of his cap. Two of the fallen bales lie near the lens.
- **Camera:** 4.1 m away, 1.02 m high, 6 degrees to the left, looking up 3 degrees. `cam (-0.30, -6.02, 1.02) aim (0.10, -1.9, 1.24) lens 40`
- **Move:** He bangs the tower down into the gap on "late" (14.39): castle on 4, steps green, red cross dark. Her eyes go to us for a moment (14.70 to 15.00). On "four" (15.04) the bell rings (heard; it hangs behind the clip of her order) and STAYS lights up. **She slowly shakes her head, twice (15.28 to 15.74), and the order does not sink.** So the green light is his claim and not a verdict.
- **Face:** farmer: smug, lids .45, and at 15.64 the smile gets a crack. Council woman: flat, lids half shut, never looks at STAYS
- **Sound:** wood thump 14.39, DING 15.04, one dry cough 15.59
- **On screen:** COUNCIL and red cross on the order; STAYS on the tower
- **Needs:** Built in `src/castle_short_yard.py`, `picture_12()`, `council_order()` in `castle_props.py`, 1.17 times its size

## Line 5b: when the clock starts
### 12b. 15.94 to 17.19 (38 frames, move ends at 17.19) "But the four years only"
- **From:** new, changed after the test of cut c (26 December): the first version showed the tower for the third time, and three of four readers named a moment around it as the place to swipe away
- **In it:** Two faces, close: the council woman left, COUNCIL on her jacket, the farmer right, still smug. Between them she holds a flat, wide reel of label tape: thick brown core, white tape with a red line along both edges. Of the tower only the lit STAYS corner shows behind them.
- **Camera:** 3.3 m away, 1.60 m high, 38 degrees to the right, looking down 5 degrees. `cam W(.030, -3.3, 1.60) aim W(.030, 0, 1.335) lens 45.5 fstop 2` (W = the turned axes in the code). She (-0.40, -2.95), he 0.35 right of the middle, tower as in 12. A soft lamp beside the camera lights his face
- **Move:** On "But" she already pulls. The tape comes off the round side of the reel, right through under his nose (to 16.60), and she tears it off (16.89, on "only"): the hand jerks up, the piece with its toothed end drops and swings from her two fingers, a short tongue stays on the reel. Its print is on her side: we do not read it yet. His eyes follow it, and the smile goes.
- **Face:** she: flat, one brow up. He: smug, then "oh" at 16.89
- **Sound:** long sticky rip, sharp tear 16.89
- **On screen:** nothing to read
- **Needs:** **Built** (26 December, `src/castle_short_end.py`).
- **Why:** An action with a question in it (what does it say?) instead of the board again; 12c answers

### 12c. 17.19 to 18.78 (47 frames, move ends at 18.62) "start when the building's finished."
- **From:** new, changed after the first draft (half a face, a huge pale hand and the reel in front)
- **In it:** The foot of the tower: 3, 2, 1, the dark START board. Left of it the farmer on hands and knees, his whole face just above the grass, at the height of the label, 3 to 44 % of the width. One bale in the grass in front, and a second close to the lens that fills the lowest fifth instead of empty grass.
- **Camera:** 3.4 m away, 5 degrees to the right, 0.62 m high. `cam (X + .32, Y - 3.44, .62) aim (X - .050, Y - .04, .465) lens 42`, X, Y = the tower; label from 49 to 83 % of the width
- **Move:** Her flat hand comes in from the right and slaps a white label right under START (17.72, on "building's"): **WHEN IT'S FINISHED**. The tower shivers, he blinks. The palm strokes it smooth to the right and is gone (18.10). He reads it (to 18.02); at 18.10 head and eyes snap to the lens, and his jaw drops (18.16 to 18.32) and goes on sinking a little to 18.62.
- **Face:** smug, a blink at the slap, reading with a frown, then wide eyes, brows up, mouth open
- **Sound:** paper slap 17.72, one squeak of the palm 17.80, a small pop of the eyes 18.12
- **On screen:** START, and on her label WHEN IT'S FINISHED, capitals about 43 pixels high
- **Needs:** **Built** (26 December, `src/castle_short_end.py`).
- **Why:** The missing link of the whole film: the four years count from the finish. Said, written on the tower, and now it also hits somebody

## Line 6: the ruling
### 13. 18.78 to 20.76 (60 frames, move ends at 20.50) "And a judge says taking down the straw"
- **From:** `castle-shots.md` 25+26, new wall, new sweep
- **In it:** The court of 13 to 16 is dark now: deep green panels with a gold line in dark oak, a dark oak bench, a warm lamp behind the judge that draws the edge of his wig. The judge, long white wig, long nose, red robe, leans over the bench: face and wig fill the upper half. Under his nose, on two fat law books, stands a toy of the castle; its drawbridge is down on two chains, and on it five toy bales are stacked in front of the castle. The caption lies over the spines of the books, the bench itself fills less than the lowest fifth.
- **Camera:** 2.75 m away, 2.98 m high, 20 degrees to the left. `cam (-1.35, -2.45, 2.98) aim (-0.40, 0.1, 2.875) lens 50`
- **Move:** He looks at us (to 19.02), lowers his eyes to the toy while he leans in (to 19.30), and brings his LEFT hand down on the right of the toy, elbow low outside it. On "taking down" one wipe from right to left (19.58 to 19.90), palm first. Every bale leaves in the frame in which the palm touches it (19.72 to 19.80), and four of them fly at us, tumbling, with loose stalks. The hand goes back out of the way (20.0 to 20.4); one last bale stays at the left end of the drawbridge, his hand never got there.
- **Face:** lids .44, brows up, very exact; his eyes go along with the hand
- **Sound:** wood creak 18.85, one cough in the room 19.06, straw rustle 19.71, whoosh 19.80, four soft taps on the floor 20.44 to 20.66
- **Needs:** COURT; judge, toy castle, five toy bales, two law books. Team 2

### 14. 20.76 to 21.88 (33 frames, move ends at 21.82) "was part of the build."
- **From:** `castle-shots.md` 27, new action
- **In it:** Both faces in one picture: left the farmer, cut at his waist by the straw that was brought into court, right and higher the judge leaning out over the bench, nothing in front of his face. The farmer holds a bale of straw right under his chin (0.60 x 0.31 m), and tied to its twine hangs a buff label: BUILDING WORK. No toy castle here.
- **Camera:** 3.2 m away, 1.92 m high, 7 degrees to the right. `cam (0.36, -3.62, 1.92) aim (-0.055, -0.4, 1.815) lens 44` (farmer at (-0.32, -0.46) on a step 0.35 m high that nobody sees, judge's face at (0.355, -0.10, 2.87))
- **Move:** The judge holds a yellow builder's helmet over the farmer's cap by the ridge on top and opens his fingers (21.12). It hits hard (21.23), his knees give, and it slides over his eyes (21.27 to 21.36). Then one finger comes up (from 21.42) and pushes it off his eyes again (21.60 to 21.72). The bale stays where it is, so the label can be read from the first frame to the last. (The helmet is a size too big; the cap is hidden as soon as the rim is below it.)
- **Face:** judge: satisfied, lids .4, stays with his hand in the air. Farmer: flat; at the bump his eyes go up, then nothing but moustache under the helmet, then the same flat face again
- **Sound:** whoosh 21.13, plastic "bonk" 21.23, plastic over hair 21.28 and 21.60, a small bonk 21.71
- **On screen:** BUILDING WORK on the label, two lines, above the caption
- **Needs:** COURT; judge, farmer, helmet, armful of straw with label, three old bales. Team 2
- **Why:** The readers took a helmet that fell from nowhere for a random gag. Now the judge does it and the label says why.

### 15. 21.88 to 23.40 (46 frames, move ends at 23.32) "So it's only just finished,"
- **From:** `castle-shots.md` 28, first half
- **In it:** Closer than 13 and from the other side: the toy castle on the two law books, the last toy bale on its drawbridge, right above it the judge's face, mouth visible. Three loose straws lie on the battlements.
- **Camera:** 2.4 m away, 3.0 m high, 18 degrees to the right. `cam (0.30, -2.25, 3.00) aim (-0.455, 0.02, 2.905) lens 51`
- **Move:** Thumb and one finger of his RIGHT hand take the last bale off the drawbridge by its corner on "only" (22.06 to 22.56). Without the weight the drawbridge snaps up against the castle on the word "just" (22.42 to 22.50), its two chains run into the towers, and its underside is a white plate: JUST FINISHED. He draws breath (22.68), blows the last straws off the roof (22.90, they fly past us), then lifts his eyes to us (23.10 to 23.22) and waits. No tower in this picture.
- **Face:** judge: looks down at the toy, brows up and round mouth when he blows, then flat, straight at us, one brow a little up
- **Sound:** tiny "plip" of straw 22.10, plate claps against the stone with a rattle of chain 22.50, one short puff 22.88
- **On screen:** JUST FINISHED, two lines, black on white, 0.42 m wide, 43 % of the width of the picture, just above the caption
- **Needs:** COURT; judge, toy castle with drawbridge and plate, toy bale, two law books. Team 2

### 16. 23.40 to 25.35 (58 frames, move ends at 25.10) "and the four years have only just started."
- **From:** `castle-shots.md` 28, second half, and 29; new: the farmer instead of the judge
- **In it:** The year tower on the two law books on a dark table, 30 % nearer than before, in front of the dark wall: castle on 4, steps green, STAYS lit, red cross dark, her label WHEN IT'S FINISHED under START. No toy castle and no JUST FINISHED plate, 15 has just shown them, and no judge. From the left the farmer, still in the helmet, looks round the edge of the board: his face is 40 % of the width of the picture.
- **Camera:** 3.6 m away, level, goes down 0.73 m together with the little castle. `lens 55.6, cam (0.07, -4.7, 2.465) at 23.52 to (-0.01, -4.7, 1.74) at 24.46` (tower at (0.14, -1.10), z 1.15, 0.885 of its size; at this distance it is taller than the picture, so STAYS leaves at the top once it is dark). In this picture only, the cross lamp hangs 0.34 m farther forward, in front of his chest, and the bell 0.19 m higher, above his helmet.
- **Move:** STAYS goes dark (23.49). The little castle falls year by year and stops with a jolt of the whole board at 3 (23.72), 2 (23.94) and 1 (24.16), each step going dark as it passes, and slams on START (24.40): hard shake, board and camera. The red cross lights up (24.42), on "started" the word START (24.70); his mouth falls open and the helmet slips over one eye (24.74 to 24.94). Hold.
- **Face:** farmer: his eyes and his head follow the castle down, sweat from 2 on, brows higher and higher, then mouth open
- **Sound:** lamp "tink" 23.49, a click and a dull knock on each year, thud 24.40, lamp 24.42, one dull bell 24.70, helmet 24.93
- **On screen:** on the tower START, and under it her label WHEN IT'S FINISHED from 12c; no extra text
- **Needs:** COURT; farmer, helmet, year tower, table, two law books, one bale under his boots. Team 2

## Lines 7 to 9: worth nothing, and the plan
### 17. 25.35 to 26.67 (40 frames, move ends at 26.34) "So all that hiding is worth"
- **From:** `castle-shots.md` 30
- **In it:** From above: the bare castle, before it all the fallen straw, he in it to his knees, left of the middle in front of the lit window. Right above him on the door the same red notice as in 11 (1.2 times as large, middle 1.62 m up): COUNCIL, cross and DEMOLISH are free of his cap in every frame.
- **Camera:** 5 m away, 3.95 m high, 22 degrees to the left, looking down 32 degrees. `cam (-1.95, -6.55, 3.95) aim (-.06, -1.75, 1.27) lens 57` (nearer since the second draft: his face is 38 % of the width). He stands at (-.50, -2.45)
- **Move:** The armful of straw he has flung up hangs over his head from the first frame, his arms are still up; it comes down round him and on his cap, is off the notice by 25.70 and down by 25.95; four stalks stay on the cap, and his arms sink.
- **Face:** sad, mouth flat
- **Sound:** straw rustle, a crow at 26.19
- **Needs:** **Built** (26 December, `src/castle_short_end.py`).

### 18. 26.67 to 27.93 (38 frames, move ends at 27.90) "exactly fuck all,"
- **From:** `castle-shots.md` 31
- **In it:** His face fills the picture, from the peak of the cap to the braces. One straw across his nose.
- **Camera:** 1.5 m away, 1.70 m high, straight in front, looking down 8 degrees. `cam (0, -4.62, 1.70) aim (0, -3.1, 1.50) lens 50`; the mouth ends above the caption
- **Move:** Nothing at all until "all". There his left eyelid (in the picture) twitches twice (27.42 to 27.54), then one slow blink (27.54 to 27.80), and with it the straw tips over, slides off his nose and drops (27.60 to 27.90).
- **Face:** completely flat, lids .25, eyes on us
- **Sound:** silence, a tiny "tik" for the lid 27.42, one for the blink 27.62, a breath of straw 27.74
- **Needs:** **Built** (26 December, `src/castle_short_end.py`).

### 19. 27.93 to 30.13 (66 frames, move ends at 30.13) "Years later, he has to knock it down."
- **From:** `castle-shots.md` 46
- **In it:** Years later. The farmer, moustache, brows and hair grey now, in the yellow helmet, with a big wooden mallet. Only the left tower stands. The rest of the big castle is a heap behind him: its timber gable leaning in the stones, its red flag stuck in the top, and in the grass in front the cannon, nose down. Far behind the tower the round red sign with the white cross: it comes into view when the tower has gone.
- **Camera:** 5.25 m away, 0.86 m high, 20 degrees to the right, looking up 7 degrees. `cam (1.42, -5.05, .86) aim (-.41, 0, 1.50) lens 50`. He stands at (.02, .02) and fills more than half of the height; sign at (-2.42, 2.6)
- **Move:** Tired, the mallet hangs at the foot of the tower. He winds up behind his left shoulder (28.30 to 28.90, "he has"), one full swing below his chin (28.98 to 29.15), hit on "knock": chips fly, cracks open right through the tower, it leans over towards us and to the left (29.20 to 29.42), breaks into five big pieces and comes down past him on "down" (pieces land 29.73 to 29.93, big in the front left). He pulls the mallet back in front of his legs, his mouth falls open, his eyes follow the stones down, and at 30.00 he looks at us, tired. Dust only low on the ground and behind; face and mallet stay free.
- **Face:** tired; teeth in the swing; eyes shut at the hit; "oh"; tired at us
- **Sound:** wood creak 28.55, swing 28.99, mallet and stone 29.15, crunch 29.22, first piece 29.73, boom 29.86
- **On screen:** nothing extra: the caption says YEARS LATER from the first frame
- **Needs:** **Built** (26 December, `src/castle_short_end.py`: `tower_pieces()`, `gable()`).

### 19b. 30.13 to 31.39 (38 frames, move ends at 31.30) "So now nobody can see"
- **From:** `castle-shots.md` 50, without the gate
- **In it:** Close: the council woman, COUNCIL on her jacket, with big binoculars at her eyes, turned half towards us. Behind her only lawn, hedge and sky.
- **Camera:** 2.3 m away, 1.30 m high, 16 degrees to the right, looking up 3 degrees. `cam (.63, -2.21, 1.30) aim (0, -.05, 1.395) lens 43.5`; she stands at (0, 0), COUNCIL under the lowered binoculars at 62 % of the height
- **Move:** She sweeps quickly from left to right (30.18 to 30.66), stops, lowers the binoculars (30.74 to 30.96) and looks at us; on "can see" (31.06) one brow goes up. Lowered earlier than planned: with 31.21 she would have looked at us for a sixth of a second only.
- **Face:** mouth a small "oh", then one brow up; her face in the light
- **Sound:** the boom of 19 cut off, wind, tiny squeak of the binoculars
- **Needs:** **Built** (26 December, `src/castle_short_end.py`).

### 20. 31.39 to 32.47 (32 frames, move ends at 32.47) "his castle."
- **From:** `castle-shots.md` 49, camera and action new
- **In it:** The same place, light and hedge as in picture 1: no haystack, no castle, no farmer. The pale floor plan of the castle goes from edge to edge of the picture at 45 to 62 % of the height, above the caption. In the grass in front lie his mallet and his yellow helmet: he is done.
- **Camera:** from the side of picture 1, but closer and looking down on the floor: `CAM20, AIM20, LENS20` = `(.55, -4.55, 1.50), (.04, -1.30, .36), 25.5` in `src/castle_short_end.py`; sky only in the top fifth
- **Move:** A white hen, 0.72 m high (1.28 times the size she was built in), is walking into the castle from the first frame, over the edge where the front was; she stops (32.04), turns her head to us (32.06 to 32.16) and blinks (32.24 to 32.33). Two straws blow past.
- **Face:** the hen
- **Sound:** wind, two clucks 31.50 and 32.08
- **Needs:** **Built** (26 December, `src/castle_short_end.py`: `Hen`). The patch (towers, house, doorstep and side walls of the castle) lies 1.3 m nearer to us than the castle stood. The same patch in 21

### 21. 32.47 to 35.04 (77 frames, move ends at 35.04) "Which, to be fair, was the plan."
- **From:** `castle-shots.md` 51+52, without the newt
- **In it:** On the pale patch he sits on one straw bale, grey moustache, green cap, hands on his knees, cut just below the knees; empty field all round him.
- **Camera:** 2.7 m away, 1.24 m high, 17 degrees to the left. `cam (-.78, -3.98, 1.24) aim (.02, -1.45, 1.150) lens 50`; the lens follows the bale, so the straw is sharp to the last frame
- **Move:** He turns his head to us on "fair" (32.98 to 33.28); on "plan" (33.55) the small smile opens into a warm one, brows up, and he nods. Then he reaches to a stack at his side, just outside the picture (33.94; his face stays left of 85 %), pulls the top bale across in front of his chest by its near edge (34.14 to 34.34) and throws it into the lens (34.38 to 34.65). Straw from edge to edge until 34.90. **From 34.80 on it is the yard of picture 1 behind the straw: the bale flies on from the lens and lands in the arms of the young farmer, in the last frame one frame before the place where it lies in the first frame of picture 1.** So the film runs round without a join.
- **Face:** calm, a small satisfied smile, then a big warm one
- **Sound:** one plucked note 32.98, dry nod "tok" 33.70, straw 34.06, shove 34.40, straw 34.92, thud 35.00
- **Needs:** **Built** (26 December, `src/castle_short_end.py`; `_landing()` uses `last_bale()` of `src/castle_shots_open.py`).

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

**8 samples a frame instead of 10** (26 December, `_quality()` in `castle_film.py`, short film only; 18 and 20 keep 11 because only part of them is drawn). One frame at 720x1280, 2 threads, nothing else running: with 10 samples 27.6 to 36.2 s (nine pictures measured), with 8 samples 1 = 28.4, 11 = 28.2, 12 = 26.6 s. Side by side at twice the size no difference to see; the flicker test on 13 gives 0.101 against 0.098 of 255.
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

## The final render on many machines
`.github/workflows/castle-short.yml` (free machines of GitHub, started by hand only, from main or this branch): inputs `pictures` ("all" or "1,2,12c"), `draft` (yes = few samples), `parts` (20). `python3 src/castle_film.py render --film short --part 3/20` draws one share. Result: artifact `castle-short` with mp4 and contact sheet. The same files lie in a private draft release for review (cloud sessions may not reach the store of the artifacts): `gh release download castle-short-RUN`, then delete the draft.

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
