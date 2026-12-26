# Castle in a haystack, the short version: every picture
**26 December 2026.** 21 pictures, 0.00 to 29.61 s, 888 frames at 30 a second. **This file is the master for the short version**; `docs/castle-shots.md` is the master for the long one. Voice `assets/castle/short_b.flac`, word times `scripts/castle/words_short_b.json`, both cut from the finished recording by `scripts/castle/make_short.py` (nothing spoken anew). Look: `docs/castle-guide.md`. Pictures 1 to 4 are finished in `src/castle_shots_open.py`.
Cut "b" won a test with fresh readers (all four understood that he loses and why); their open points are worked in here, see "What the test asked for". **Nothing from picture 5 on has been drawn or shown to anybody yet.**

## The story with the sound off
A farmer hides a castle in a haystack. He is afraid: in a thought cloud a council woman finds it, grows into a giant with a red cross on a sign and pushes it over. He swats the cloud away with a law book. The rule is on a fairground tower: red cross at the bottom, 4 YEARS up it STAYS. His letter box for OBJECTIONS is empty. The years climb, the box grows a cobweb, the bell rings, he chokes it. Down comes the straw. Much later the council woman slaps DEMOLISH on his door; he shows her the four years; she shakes her head. A judge sweeps toy straw off a toy castle, gives the farmer a builder's helmet for the BUILDING WORK, and takes the last bale away: JUST FINISHED. Then the little castle falls back to START, because the four years start when it's finished. A flat stare. Years later he has to knock it down himself. Empty field. He nods: nobody can see it.

## Truth: what this cut may never say
The film tells a true story, so a cut or a picture may leave things out but may not turn them round. What happened: the first June deadline passed, he then argued bats and newts, got a suspended sentence with a new deadline a year later, and only then took it down.
- **No picture and no text may suggest that he obeyed the first deadline, or that he tore it down soon after the ruling.** Picture 19 says YEARS LATER from its first frame and must keep it.
- Pictures 3 and 4 never happened: the council learned of the castle after the straw was down. So the cloud edge round them is not decoration and may not be dropped.
- The notice did not come on the day the straw fell. The dates do not even agree: search summaries give May 2006, July 2006 and 2004 for the bales, and 16 February or March 2007 for the notice; the pages themselves could not be opened from here (hosts blocked). So picture 11 shows old straw and grown grass, but **no month and no year is written anywhere** until somebody has opened a source.
- The rule was real, only his count was wrong. Hence the law book in 5. It was the rule then: search summaries of section 115 of the Levelling-up and Regeneration Act 2023 (legislation.gov.uk, page not opened) say England has had ten years since 25 April 2024 (buildings finished before that day keep the four). Hence ENGLAND, EARLY 2000s so early, and one line in the caption under the video.
- A planning inspector gave the reason about the straw first and the High Court agreed. One judge stands for both: a fair shortening.
- Left out: the family who lived there (three pairs of wellingtons in 11 hint at it), bats, newts, the suspended sentence, the patio. No newt in this version.
- The new gags are ours and only stand for something: OBJECTIONS box, helmet, plate, fairground tower. (In law the four years ran out against the council's own action, not against letters from neighbours; the box only pictures the narrator's word "objecting".)

## Rules for all pictures
All rules of `castle-shots.md` hold (one move and then hold; straw up to the battlements while he hides it; sun of picture 1; judge never as a sleeve alone; nobody moves his lips; cannon never fires; nothing important in the right 15 % or below 80 %). What is different or new:
- **Cuts** lie on the first frame of a spoken word, but for 19, which starts in the pause 0.23 s before "So now", so that YEARS LATER can be read (1.49 s). A cut is the frame in which the word begins (nearest frame), so the caption comes in the same or the next frame, and the old caption goes with the old picture (`_edge()` in `castle_film.py`; before, eight cuts of this version would have shown the old words for one frame on the new picture).
- **Held pictures** get a slow push of at most 3 % afterwards, except 18 and 20, which stand still. Pictures 1, 2, 3, 4 and 21 move to their last frame.
- **Spoken captions** at 71 %, groups as in `CAPS` of `castle_film.py` (lines 1, 2, 5, 7, 9, 10, 11 up to F*CK ALL, 17, 18). Never higher: the red cross of the tower sits at 64 to 66 % in 6, 8 and 16.
- **Extra text**, only these: ENGLAND, EARLY 2000s (picture 2), STARTS WHEN IT'S FINISHED (16), YEARS LATER / HE HAS TO (19). White and yellow, size 84, one line at 9 % of the height (STARTS WHEN IT'S FINISHED is 1,063 pixels wide at 84 and the program makes it 70 to fit 900: measured, still clear); in 19 two lines at 10 and 15.5 %. Lower than 11 % it would cover the falling bale in 2 and the wig in 16.
- **Every cut and every gag gets a sound within 0.1 s**, or is silent on purpose (18).
- **What has to be read** is at least 40 pixels high at 1080x1920 (capital letters). Measured with the real font (Inter Black): LAW 62, BUILDING 41, DEMOLISH 40, FINISHED 65, YEARS and STAYS 59 or more. Only words that the voice or a bigger word says anyway may be smaller: COUNCIL on her jacket, on the notice and on the order, OBJECTIONS, PLANNING (27).
- **Arms:** 0.60 m from shoulder to wrist. The still tests in `castle_props.py` stretched them to about 0.9; more looks like rubber. So the bell hangs low (next chapter) and nothing is grabbed farther away.
- **COUNCIL** stands on her from her first picture: 3, 4, 11, 12.

## The one device: the year tower
As in `castle-shots.md`, but easier to read: START, then only the numbers 1, 2, 3, then **4 YEARS** as large as **STAYS**. Red cross lamp at START (radius 0.18, white X, middle 0.52 left of the middle of the board). At most one thing is lit in 6. **The bell does not hang on top (2.7 m, he would need an arm of 1.6 m to choke it in 9) but on a bracket at the left edge of the board, its middle 0.51 left of the middle of the board and 1.75 high,** beside his face. 4 YEARS does not fit on the step (0.40 x 0.32) at the size of STAYS (0.232): it gets its own plate, 0.55 wide, from the track to 0.10 past the right edge of the board, z 1.72 to 2.21, in two lines, 4 (size 0.235) over YEARS (size 0.19).

| Picture | Little castle | STAYS and tick | Red cross |
|---|---|---|---|
| 6 learn it, 7 | START (7: not in the picture) | dark | lit |
| 8 four years pass | climbs to 4 | dark | lit, goes out at 4 |
| 9 won, he thinks | 4 | green, bell | dark |
| 12 his claim | 4 | green at "four", she shakes her head | dark |
| 16 the ruling | falls from 4 to START | goes dark first | lights up last |

**The ruling is now two pictures:** 15 = why (last bale gone, JUST FINISHED, time to read), 16 = what follows (STAYS out, castle falls, cross on, STARTS WHEN IT'S FINISHED). In 16 the plate and the bale are still in the picture, so cause and effect stay together.

## Where things stand (metres, x right, y away from us, z up)
- Yard, court and sizes as in `castle-shots.md`. Tower in the yard at (0.45, -2.0), facing us; in 12 at (0.10, -1.95).
- Farmer: 5 (-0.45, -2.2); 6 and 8 (-0.52, -1.95); 7 (-0.62, -1.80); 9 (-0.52, -1.95), the same as in 6 and 8, so that his head leaves the bell free; 10 (0.35, -1.55); 12 (0.98, -2.0); 17 (0, -2.0); 18 (0, -3.1). Letter box: 7 (-1.02, -2.3), turned 45 degrees so that its front looks at the camera; 8 (-1.05, -2.15), front to us.
- 5: thought cloud 1.5 m wide, middle (0.30, -2.0, 3.05); the book, 0.56 wide and 0.68 high, ends at (0.34, -2.5, 1.85).
- 11: council woman (0.98, -0.85); notice, 0.75 wide, middle (0.05, -0.15, 1.55), top at 1.91; pile of two old bales (-0.68, -0.55), its top at 0.84, the wellingtons on it. 12: council woman (-0.88, -1.8), order (-0.52, -2.32, 1.75); it hides the low bell, which is only heard there.
- Court: toy castle 0.6 m wide ON the bench at (-0.45, 0.15); plate on its front at z 2.44, 0.42 x 0.21 m. Judge's face at (-0.45, 0.10), z 3.05 in 13, 3.02 in 15, 2.98 in 16; in 14 at (0.05, -0.10), z 3.10. In 14 the farmer stands at (0, -0.55) on a step 0.35 m high, face at 2.09, label from 1.53 to 1.79 (below his chin). In 16 the evidence table (top at 0.85) stands at (0.42, -0.62), the tower on it at 0.75 of its size.
- 19: farmer (-0.35, -0.9), last tower at (-1.13, 0.30), sign (0.75, -1.5). 21: he sits at (0, -1.45), seat 0.42.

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
- **On screen:** **a thought cloud's edge all round the picture:** white, scalloped, soft, laid on afterwards. It opens out of the farmer's head in 5 frames and starts at two thirds of its size, never smaller, or the first frame is a white flash. Then 3 to 6 % wide at top and bottom and almost nothing at the sides, because her face is close to the left edge. Tried on the finished frames: covers no face and no caption
- **Needs:** `the_council()`; **new: COUNCIL in dark letters 0.30 m wide across the front of her jacket** (today it stands only on her back, and we see her front), so this picture is rendered again

### 4. 4.45 to 5.91 (43 frames, move ends at 5.91) "they can make you tear it down."
- **From:** `castle-shots.md` 4
- **In it:** The same woman as big as a house bends over the bare castle, red sign with white cross in her other hand.
- **Camera:** in the code: very wide, low, 20 degrees to the left, slow push in
- **Move:** Finger back (4.80), hit (4.98), push (5.08), the tower breaks up on "tear" (5.19).
- **Face:** in the code
- **Sound:** in the code
- **On screen:** the cloud edge stays, without a jump from 3 to 4
- **Needs:** `the_giant()`; **new: a white band with COUNCIL on the sign under the cross** (her chest is hidden behind the tower), rendered again

## Line 3: the rule, and what is real
### 5. 5.91 to 7.18 (38 frames, move ends at 6.95) "He thinks there's a rule:"
- **From:** `castle-shots.md` 13+4
- **In it:** The buried haystack castle again, whole, straw up to the battlements, both windows covered, nobody in the lane. So nothing has happened. The farmer stands left of the middle. A fat white thought cloud hangs over him, joined to his cap by two small puffs, and in it, small, moves the end of picture 4: the giant, the red cross sign, the falling tower. In his hand a ridiculously big, thick red book with PLANNING LAW on its cover in cream letters: LAW as wide as the cover, PLANNING smaller above it.
- **Camera:** 5.2 m away, 1.15 m high, 17 degrees to the right, looking up 7 degrees. `cam (1.55, -6.9, 1.15) aim (0.05, -2, 1.78) lens 35`
- **Move:** One swat. He swings the law book through the cloud (6.45 to 6.60, on "rule") and it bursts into wisps (gone at 6.90). The swing ends with the book beside his face, cover to us. Hold. Until it bursts, the cloud covers the cannon and the chimney; the two stone crowns show under it.
- **Face:** scared for the first quarter second, then relief, then sly: one brow up, lids .35, eyes on us
- **Sound:** the rumble of picture 4 cut off as if a door shut, whoosh 6.45, soft puff 6.60, book thump 6.72
- **On screen:** PLANNING LAW on the book, both words 0.50 m wide: LAW 0.15 m high (62 pixels), PLANNING 0.07 (27). At 0.05 for both, as planned before, nobody could read it on a phone. No other text: ENGLAND, EARLY 2000s has moved to picture 2
- **Needs:** YARD buried, near; farmer, law book, thought cloud with moving content (the frames 5.20 to 5.80 of picture 4 as a picture on a card, not a second giant). Team 1
- **Why:** The book is the picture's answer to "He thinks": the rule was real, only his sum was wrong

### 6. 7.18 to 8.30 (34 frames, move ends at 8.05) "four years without anyone"
- **From:** `castle-shots.md` 13+14
- **In it:** The year tower, planted in the lawn before the haystack, with his face beside it. Simpler than in the long film: START, the bare numbers 1, 2, 3, then 4 YEARS in letters as big as STAYS on the top plate. The little castle sits on START and beside it burns the round red cross that everybody has just seen in the giant's hand. Nothing else is lit. Chimney, flag and the right stone crown look out of the straw behind (of the cannon at most the muzzle shows, top left).
- **Camera:** 4.1 m away, 1.3 m high, 26 degrees to the left, looking down 3 degrees. `cam (-1.75, -5.6, 1.3) aim (0.04, -1.95, 1.1) lens 35`
- **Move:** His finger runs up the left edge of the board, from the red cross past 1, 2, 3 to 4 (7.60, on "years"), and on tiptoe it just reaches the lower edge of the STAYS plate under the tick (7.95). Hold there.
- **Face:** whispering "oh", then a small sure smile; eyes follow the finger
- **Sound:** four rising ticks, one soft wood knock at 7.95
- **On screen:** START, 1, 2, 3, 4 YEARS, STAYS, painted on the tower; white cross on the red lamp
- **Needs:** YARD buried, near; farmer, year tower (short version, with the red cross lamp). Team 1

### 7. 8.30 to 9.75 (43 frames, move ends at 9.15) "objecting, and it can stay."
- **From:** new (letter box and moth are those of 7 in `castle-shots.md`)
- **In it:** Seen from above, so that we look INTO it: a red letter box on a post, OBJECTIONS painted on its front. He stands behind it and to the right, bent over it. Farther back at the right the upper half of the tower: 4 YEARS and STAYS, dark.
- **Camera:** 3.7 m away, 2.75 m high, 40 degrees to the left, looking down 20 degrees. `cam (-2.45, -4.75, 2.75) aim (-0.2, -2.05, 1.46) lens 35`
- **Move:** He throws the lid open on "objecting" (8.30 to 8.50). It is empty: a bare black bottom. One moth flies out past his nose (8.60 to 9.10). Hold.
- **Face:** worried brow, one look in, then a slow delighted smile, which is there on "stay" (9.23)
- **Sound:** tin lid squeak 8.30, clank 8.50, tiny flutter, one happy "tick" at 9.23
- **On screen:** OBJECTIONS on the box
- **Needs:** YARD buried, near; farmer, `LetterBox(words="OBJECTIONS")`, `Moth`, year tower behind. Team 1

## Line 4: four years, then down with it
### 8. 9.75 to 10.59 (26 frames, move ends at 10.50) "About four years,"
- **From:** `castle-shots.md` 18
- **In it:** Tower, farmer and letter box side by side in time-lapse: box left, he in the middle with folded arms, tower right. The straw turns pale, long grass grows up round his boots and the post, and a cobweb closes the slot of the letter box: nobody has ever written.
- **Camera:** 5.1 m away, 0.55 m high, 24 degrees to the right, looking up 8 degrees. `cam (1.95, -6.6, 0.55) aim (-0.12, -1.95, 1.25) lens 36`
- **Move:** The little castle climbs START, 1, 2, 3, 4, one step on each click, and arrives on "years" (10.27 to 10.45). Each step lights up green; the red cross goes out as it reaches 4. One long shadow sweeps once over the lawn. No flickering days and nights.
- **Face:** frozen smile, nothing of him moves but his shadow
- **Sound:** four rising clicks, wind
- **On screen:** as painted. STAYS stays dark until 9
- **Needs:** YARD buried, near; farmer, year tower, letter box, cobweb, weeds. Team 1

### 9. 10.59 to 11.37 (23 frames, move ends at 10.95) "not a word,"
- **From:** `castle-shots.md` 19
- **In it:** Closer and from below, his face, the low bell and the upper half of the tower side by side; behind them the edge of the haystack with chimney, flag and one stone crown, and blue sky. Little castle on 4.
- **Camera:** 3.3 m away, 1.3 m high, 23 degrees to the left, looking up 9 degrees. `cam (-1.15, -4.95, 1.3) aim (0.1, -1.97, 1.84) lens 31`
- **Move:** The bell rings, STAYS and the tick light up bright green (10.65). On "word" (10.84) his hand is clamped over the bell. Hold.
- **Face:** eyes wide to us, lids .1, "oh"
- **Sound:** DING at 10.65, choked at 10.84, then silence
- **On screen:** STAYS, lit
- **Needs:** YARD buried, near; farmer, year tower. Team 1

### 10. 11.37 to 12.73 (41 frames, move ends at 12.55) "so down come the bales."
- **From:** `castle-shots.md` 20
- **In it:** We lie in the grass under the haystack. He stands right of the middle, half turned to us, so that his face shows. Behind the straw that comes down the castle stands bare: tower, gable, big lit window, cannon.
- **Camera:** 5.1 m away, 0.4 m high, straight in front, looking up 12 degrees. `cam (-0.3, -6, 0.4) aim (-0.25, -1, 1.45) lens 30` (camera of the long film's picture 20)
- **Move:** Whistling, he tugs one bottom bale out (11.55), and the whole front comes over towards us as whole bales (11.80 to 12.45) and stops just before the lens. He is left standing in it.
- **Face:** whistling, then a small round "oh" at 11.95
- **Sound:** straw creak 11.55, straw burst 11.80, six soft thuds, gust
- **Needs:** YARD buried, near, with a front that falls (`Avalanche` and `haystack(loose=...)` from picture 3, moved to the base); farmer. Team 1

## Line 5: too late
### 11. 12.73 to 13.72 (30 frames, move ends at 13.35) "They want it gone."
- **From:** `castle-shots.md` 23
- **In it:** **Not the same day.** Left of the oak castle door two of the fallen bales, piled up, grey and sunken, with long grass grown round and through them up to the upper one; on top of them three pairs of green wellingtons, big, middle and small: people live here. (On the ground both would lie at 80 to 90 % of the height, under TikTok's own text, and the jump in time would be lost.) The council woman stands at the right edge with her back half to us, COUNCIL across her shoulders.
- **Camera:** 4.3 m away, 2.0 m high, 16 degrees to the right, looking down 12 degrees. `cam (1.15, -4.1, 2.0) aim (0, -0.1, 1.1) lens 34` (wider and lower than 23, so that the old bales are in it)
- **Move:** She slaps a red notice on the door on "gone" (13.19). The whole castle shivers once and one roof tile drops.
- **Face:** not in it
- **Sound:** her step on gravel at 12.73, paper slap 13.19, roof tile "tock" 13.40
- **On screen:** on the notice, from top to bottom: COUNCIL small, the round red mark with the white cross, DEMOLISH 0.64 m wide (`notice(w=.75)`, 40 pixels high)
- **Needs:** YARD open, near; council woman, oak door, notice with cross and COUNCIL, old bales (`old=1`), weeds, wellingtons. Team 3

### 12. 13.72 to 15.79 (62 frames, move ends at 15.65) "He says too late, it's been four years."
- **From:** `castle-shots.md` 24
- **In it:** Two against each other before the bare castle: she left, he right. She holds out the order, white paper with COUNCIL and the big red cross, at the height of her face. Between them a gap.
- **Camera:** 5.6 m away, 0.75 m high, 15 degrees to the left, looking up 6 degrees. `cam (-1.15, -7.2, 0.75) aim (0.26, -1.8, 1.35) lens 37` (camera of 24)
- **Move:** He bangs the tower down into the gap on "late" (14.27): castle on 4, steps green, red cross dark. On "four" (14.92) the bell rings (heard; it hangs behind her order) and STAYS lights up. **She slowly shakes her head, twice (15.15 to 15.60), and the order does not sink.** So the green light is his claim and not a verdict.
- **Face:** farmer: smug, lids .45, and at 15.50 the smile gets a crack. Council woman: flat, lids half shut, never looks at STAYS
- **Sound:** wood thump 14.27, DING 14.92, one dry cough 15.45
- **On screen:** COUNCIL and red cross on the order; STAYS on the tower
- **Needs:** YARD open, near; farmer, council woman, clipboard with the order, year tower. Team 3

## Line 6: the ruling
### 13. 15.79 to 17.66 (56 frames, move ends at 17.25) "But a judge says taking down the straw"
- **From:** `castle-shots.md` 25+26
- **In it:** Bright courtroom, tall windows, blue sky. The judge, long white wig, long nose, red robe, leans over the bench: face and wig fill the upper half. Under his nose stands a toy of the castle, its front hidden behind a little wall of toy bales.
- **Camera:** 2.9 m away, 2.75 m high, 27 degrees to the left, looking down 5 degrees. `cam (-1.75, -2.5, 2.75) aim (-0.42, 0.1, 2.5) lens 46` (camera of the long film's picture 26)
- **Move:** He leans in (to 16.40), and with the back of his hand sweeps the toy straw off on "taking down" (16.61 to 17.18). Four little bales tumble over the edge; one last bale stays, leaning on the toy door.
- **Face:** lids .5, brows up, very exact
- **Sound:** wood creak 15.85, one cough in the room, straw rustle 16.61, four soft taps
- **Needs:** COURT; judge, toy castle, five toy bales. Team 2

### 14. 17.66 to 18.73 (32 frames, move ends at 18.20) "was part of the build."
- **From:** `castle-shots.md` 27, new action
- **In it:** Both faces in one picture: the farmer on a low step in front of the bench, facing us, above and behind him the judge leaning over. The farmer holds one of the fallen toy bales (1.4 times its size) up at his chest, and on it hangs a buff label, bigger than the bale: BUILDING WORK.
- **Camera:** 3.9 m away, 1.85 m high, 22 degrees to the right, looking up 1 degree. `cam (1.45, -4.1, 1.85) aim (0, -0.5, 1.95) lens 43`
- **Move:** The judge's own hand comes down and sets a yellow builder's helmet on the farmer's cap on "part" (17.83 to 18.05). Bale in his hands, label on the bale, helmet on his head: moving straw was building.
- **Face:** judge: satisfied, lids .4. Farmer: flat; at the bump his eyes go up to the helmet
- **Sound:** plastic "bonk" 18.05
- **On screen:** BUILDING WORK on the label, two lines, 0.46 x 0.26 m, a quarter of the width of the picture, BUILDING 41 pixels high. (At 0.26 m wide it was 23 pixels and lay over his chin, for one second: nobody would have read the one word that explains the helmet.)
- **Needs:** COURT; judge, farmer, helmet, toy bale, big label, step. Team 2
- **Why:** The readers took a helmet that fell from nowhere for a random gag. Now the judge does it and the label says why. **If a rough still does not explain itself to somebody new, drop the picture and give its second to 15**

### 15. 18.73 to 20.18 (43 frames, move ends at 19.30) "So it's only just finished,"
- **From:** `castle-shots.md` 28, first half
- **In it:** Close: the toy castle on the edge of the bench, the last toy bale leaning on its door, right above it the judge's face.
- **Camera:** 3.0 m away, 2.55 m high, 10 degrees to the left, level. `cam (-0.95, -2.9, 2.55) aim (-0.44, 0.02, 2.54) lens 60`
- **Move:** Two fingers take the last bale away on "only" (18.85 to 19.15). Where it was hangs a white plate, as wide as the whole front of the toy: JUST FINISHED. **Then nothing moves for almost a second (19.30 to 20.18): time to read.** No tower in this picture.
- **Face:** judge: lids .4, mouth flat, looks at the plate
- **Sound:** tiny "plip" of straw 19.00, soft tap of the plate 19.18
- **On screen:** JUST FINISHED, two lines, black on white, 0.42 m wide, 42 % of the width of the picture
- **Needs:** COURT; judge, toy castle, toy bale, plate. Team 2

### 16. 20.18 to 22.16 (60 frames, move ends at 21.60) "and the four years have only just started."
- **From:** `castle-shots.md` 28, second half, and 29
- **In it:** Wider, the same bench a moment later: left the judge, the bale still between two fingers, the toy castle with its white plate; right, on the evidence table and so at the same height, the year tower: castle on 4, steps green, STAYS lit, red cross dark. The other bales lie on the floor.
- **Camera:** 5.0 m away, 1.95 m high, 4 degrees to the left, looking down 3 degrees. `cam (-0.3, -5, 1.95) aim (0.06, 0, 1.72) lens 40`
- **Move:** Only now the tower gives way: STAYS goes dark (20.28), the little castle falls 4, 3, 2, 1 to START on "four years" (20.41 to 20.93), each step going dark as it passes, and the red cross lights up beside it (20.96). On "started" (21.48) the word START lights up red. Hold.
- **Face:** judge: looks from the bale to the tower only when the castle has landed, one brow up
- **Sound:** lamp "tink" 20.28, four falling clicks, thud 20.93, one dull bell 21.48
- **On screen:** **STARTS WHEN IT'S FINISHED**, 20.96 to 22.16, one line at 9 %, size 70, white and yellow. This is the missing link of the whole film: the four years count from when the building is finished. It may stand nowhere else and nothing else may move while it is there but the START lamp
- **Needs:** COURT; judge, toy castle, plate, toy bale, year tower on the evidence table. Team 2

## Lines 7 to 9: worth nothing, and the plan
### 17. 22.16 to 23.48 (39 frames, move ends at 23.15) "So all that hiding is worth"
- **From:** `castle-shots.md` 30
- **In it:** From above: the bare castle, before it all the fallen straw, he in it to his knees. The red notice on the door behind him.
- **Camera:** 7.5 m away, 5.2 m high, 22 degrees to the left, looking down 33 degrees. `cam (-2.4, -7.8, 5.2) aim (0, -2, 1.15) lens 38` (camera of the long film's picture 30)
- **Move:** The armful of straw he has flung up is in the air from the first frame and comes down on his cap (22.30 to 22.90).
- **Face:** sad, mouth flat
- **Sound:** straw rustle, a crow at 23.00
- **Needs:** YARD open, wide; farmer, castle, loose bales, notice. Team 3

### 18. 23.48 to 24.46 (30 frames, move ends at 24.35) "exactly fuck all,"
- **From:** `castle-shots.md` 31
- **In it:** His face fills the picture. One straw on his nose. Blue sky.
- **Camera:** 1.5 m away, 1.78 m high, straight in front, looking down 8 degrees. `cam (0, -4.6, 1.78) aim (0, -3.1, 1.56) lens 50` (camera of the long film's picture 31)
- **Move:** Nothing. One slow blink (24.18 to 24.33). Up to the blink it is one single frame, copied.
- **Face:** completely flat, lids .25, eyes on us
- **Sound:** silence, the blink a soft "tik"
- **Needs:** YARD open, near; farmer. Team 3

### 19. 24.46 to 25.95 (44 frames, move ends at 25.80) "So now nobody can see"
- **From:** `castle-shots.md` 46
- **In it:** Years later. The farmer, moustache and brows grey now, in the yellow helmet, with a big wooden mallet. Gable and right tower are heaps of stone, only the left tower stands. In the grass beside him the round red sign with the white cross on its stick. A heap of stones close to the lens.
- **Camera:** 7.6 m away, 0.7 m high, 17 degrees to the right, looking up 8 degrees. `cam (1.9, -7.4, 0.7) aim (-0.35, -0.2, 1.75) lens 36` (camera of the long film's picture 46)
- **Move:** He taps the tower (24.90, "now"), shoulders up, and it tips over to the left into round puffs of dust (25.00 to 25.70).
- **Face:** eyes shut tight
- **Sound:** "tok" 24.90, stone crunch 25.05, boom 25.45
- **On screen:** **YEARS LATER** (white, at 10 %) and under it **HE HAS TO** (yellow, at 15.5 %), 24.46 to 25.95, both from the first frame. The voice never says that he lost and had to; this line does, and it keeps the truth: not at once, and not of his own free will
- **Needs:** YARD coming down; farmer with grey hair, helmet, mallet, sign, tipping tower, dust. Team 3

### 20. 25.95 to 27.04 (33 frames, move ends at 26.80) "his castle."
- **From:** `castle-shots.md` 49
- **In it:** The very first view again, same light, same hedge, same clouds: no haystack, no castle, no farmer. Grass and a paler patch in the shape of the castle's floor. Empty on the word "his", so that "castle" is said over nothing.
- **Camera:** **exactly the camera of picture 1, from the code**: `CAM1, AIM1, LENS1` in `src/castle_base.py`, imported, never typed over
- **Move:** Three straws blow across the empty lawn. Nothing else.
- **Face:** nobody
- **Sound:** the boom of 19 cut off, wind, one bird
- **Needs:** FIELD; pale patch. Team 3

### 21. 27.04 to 29.61 (77 frames, move ends at 29.61) "Which, to be fair, was the plan."
- **From:** `castle-shots.md` 51+52, without the newt
- **In it:** In the middle of the pale patch he sits on one straw bale, grey moustache, green cap, empty field all round him.
- **Camera:** 4.1 m away, 1.2 m high, 17 degrees to the left, level. `cam (-1.15, -5.3, 1.2) aim (0.05, -1.4, 1.18) lens 40`
- **Move:** He turns his head to us on "fair" (27.55 to 27.85), nods once on "plan" (28.12 to 28.45), holds, then takes a second bale from beside him and pushes it into the lens (28.85 to 29.50) until there is only straw. The last frame is straw from edge to edge: the join to picture 1.
- **Face:** calm, one brow up, a small satisfied smile
- **Sound:** one plucked note 27.55, dry nod "tok" 28.30, straw push 28.85
- **Needs:** FIELD; farmer with grey hair (sitting), two bales, pale patch. Team 3

## Under the video
Why would you hide a castle in a haystack? True story from England: he lived in it with his family. The four-year rule was real back then; today it is ten. #truestory #castle #england #3danimation
(TRUE STORY stands here and not in the film. **"Today it is ten" only goes in once somebody has opened the law's page.**)

# What the test asked for
| Nr | Wanted | Where |
|---|---|---|
| 1 | say that the clock runs from the finish | **text in 16; not spoken** |
| 2 | the rule was real | law book in 5, caption; **the voice still says "He thinks there's a rule"** |
| 3 | say the outcome | **text in 19; not spoken** |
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

**Three lines worth recording.** 1 to 3 were wanted as spoken words and the recording does not have them. Tried: cutting "He thinks" off, so that the line starts at "there's a rule". The two words run into each other (the quietest point is -41 dB, the limit for a clean cut in `make_short.py` is -50), so it was not done. With the same machine voice (`castle.json`: am_michael, speed 1.25) these would do it better than any text; the film would then be about 34 s (guess):
1. "There was a rule: four years without anyone objecting, and it could stay." instead of "He thinks there's a rule ..."
2. "But the four years only start when the building's finished. And a judge says taking down the straw was part of the build." instead of "But a judge says ..."
3. "So he has to knock it down." before "So now nobody can see his castle.", under the picture that says YEARS LATER.
If they are recorded, `words_short_b.json` changes and with it every time from picture 5 on: **decide before anything is rendered.**

# Camera check
**Second check by somebody else, 26 December:** all points projected again, with the castle's crowns, cannon and flag from the code. Changed: cameras of 7, 9, 11, 14, the book, the label, the place of the bell, the boots; "cannon" taken out of 6. 5 to 12, 14 and 16 were also drawn as rough boxes and looked at; 13, 15 and 17 to 21 only as numbers.
First check, numbers only: the points that matter were projected through every new camera (5 to 21) with the sizes from the code. "Alike" is the rule of `castle-shots.md`. From 4 to 21 no two neighbours are alike, except 19 to 20, on purpose: 20 has nobody in it and must be the camera of picture 1. 2 and 3 are alike too, but finished. Tight: START and the cross in 6, 8 and 16 at 64 to 66 % (the caption is counted from 66.5 %, with a margin); the lower edge of the letter box in 7 touches the caption, its lettering at 61 % does not; the label in 14 at 56 to 64 %; in 9 his cheek is 1 to 4 % from the left edge and STAYS ends at 82 %; in 11 her head is at 87 %, half under TikTok's buttons, which is fine; the wig in 16 begins at 14 %, right under the text. In 21 the seat lies under the caption, his face at 43 %.

# Render
| What | Frames to render | At 12 to 18 s a frame |
|---|---|---|
| 1 to 4 again (the single frames are not kept anywhere, only the finished film; 3 and 4 change anyway: 90 of them) | 177 | 35 to 53 min |
| 5 to 21 | 540 | 108 to 162 min |
| **All** | **717 of 888** | **2.4 to 3.6 hours on one machine** |

12 to 18 s was measured on the first proof of pictures 1 to 4 (720x1280, 4 processors). Not measured: the court, and the yard with straw up to the battlements in time-lapse.

# Who builds what
## Step 0, one person, before anything else
Rough stills (small, few samples) of 7, 14, 15, 16 and 19, shown silent to somebody who does not know the story: what does he need to win, why does he lose, what is the helmet for? And the decision about the three lines.

## Step 1 and 2: three teams, no file has two owners
| Team | Pictures | Frames | Own picture file (new) | Shared file only this team may change |
|---|---|---|---|---|
| 1: straw and years | 5, 6, 7, 8, 9, 10 | 157 (31 to 47 min) | `src/castle_short_yard.py` | `src/castle_props.py`, `src/castle_base.py` |
| 2: court | 13, 14, 15, 16 | 124 (25 to 37 min) | `src/castle_short_court.py` | `src/castle_people.py` |
| 3: council and end | 11, 12, 17, 18, 19, 20, 21, and 3 and 4 again | 259 (52 to 78 min) + 90 (18 to 27 min) | `src/castle_short_end.py` | `src/castle_shots_open.py`, `src/castle_film.py` |

With two teams: 2 also takes 11 and 12, 1 takes the rest; the files keep their one owner. Step 1 is the shared files, then they are frozen; step 2 the pictures. A team that needs a change in another team's file asks its owner. Frames go to `out/castle/short` (`CASTLE_FRAMES`), never over those of the long film: both films number from 1 and `castle_film.py` tells pictures apart by number only.

## Still missing in the code (looked up on 26 December)
| Missing | For | Owner, file |
|---|---|---|
| Red cross lamp at START, and the short tower (numbers only, 4 YEARS on its own plate, bell low at the left edge). `YearTower` today has a red START step but no cross, and the bell on top | 6, 8, 9, 12, 16 | 1, `castle_props.py` |
| Law book PLANNING LAW; thought cloud with puffs, a card for moving pictures inside and a way to burst | 5 | 1, `castle_props.py` |
| Cobweb for the letter box. The box and its lettering exist (`LetterBox(words=...)`), the moth too (`castle_people.Moth`) | 8 | 1, `castle_props.py` |
| Notice and clipboard order with COUNCIL and the cross (`castle_props.notice()` has only words); plate JUST FINISHED; big label BUILDING WORK (`evidence_tag()` takes one letter, 6 cm); three pairs of wellingtons as things that stand alone; one roof tile that drops | 11, 12; 15, 16; 14; 11 | 1, `castle_props.py` |
| Front of the haystack that falls towards us, for the tug in 10: `Avalanche` must move from `castle_shots_open.py` to the base, or be imported | 10 | 1, `castle_base.py` |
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
Join, captions, text, sound, -15 LUFS. Then **a new test with new readers on the real rendered video with sound**, not on descriptions; and one person listens to the voice. (So far only machines have: speech recognition wrote down all 112 words correctly, and every spoken line is the recording sample for sample, with silence at every join.)
