# Castle in a haystack: every picture
**26 December 2026.** Final picture plan: 52 pictures, 0.00 to 65.50 s, 1,965 frames at 30 a second. Times come from `scripts/castle/words.json` (the re-recorded voice). Look: `docs/castle-guide.md`. Kit: `src/castle_base.py`, `castle_people.py`, `castle_props.py`. **Changed the same day after the silent test** (the viewer did not get why the farmer loses): the ruling is one picture (28), a red cross stands against the green tick from picture 4 on, the straw is a haystack with a castle in it, and the cameras no longer repeat. Every camera below was tested as a rough box drawing (no finished picture): see "Camera check". **Pictures 1 to 4 are built and finished** (`src/castle_shots_open.py`); their entries below describe what is really on the screen, and for them the code rules. **This file is the master for the long film; the short version of about 30 s has its own master, `docs/castle-short.md`, and is made first.** `docs/img/castle-board.jpg` shows the cameras BEFORE this change; do not build from it.

## The story with the sound off
A man rams the last bale into a haystack that has battlements and a cannon; another bale shoots out beside him, and he slaps his hand over the second lit window. He leans there as if nothing were the matter, and a bale slides off the cannon onto his head. Then what he is afraid of: a council woman strolls past eating, the whole front of the haystack comes down round him, she points at the bare castle; and in the next picture she is a giant with a red cross on a sign and pushes the tower over. That is what is at stake. None of it has happened: 3 and 4 are in his head, and the story proper starts with 5. Before all that he had an armchair in a field. He builds a castle, buries it in straw up to the battlements and plants a fairground tower: red cross at the bottom, four YEARS up, and the plate on top says it STAYS. He dreams of it in a thought cloud, while the real little castle still sits on START. Then it climbs for real, the red cross goes out, the bell rings, he chokes it. The straw comes down, the woman looks up. She comes with an order with the red cross on it; he bangs the tower with the green tick down in front of it. A judge lifts the last toy bale off a toy castle, and in the same picture STAYS goes dark, the little castle falls to START and the red cross lights up again. He pushes against his own closed door. Calendar, newt, a cage that only hangs there, dust, an empty field. He nods: nobody can see it.

## Rules for all pictures
- **One move, then hold.** The number "move ends at" is the last frame that must be rendered new. After it the frame is held, with a slow push of at most 3 % made afterwards on the finished frame. Pictures 5, 31 and 49 get no push at all. A thing that falls because of the move (the little castle in 28, the tomato in 22) belongs to the move. Pictures 1, 2, 3, 4 and 52 move to their last frame. So about 1,401 frames are rendered instead of 1,965 (counted the way `castle_film.py` does it, picture 31 as one still and a blink): 4.7 to 7.0 hours on one machine at the 12 to 18 seconds a frame measured in the proof (720x1280, 4 processors).
- **Cuts** lie on the first frame of a spoken word. Two exceptions on purpose: picture 8 starts 0.16 s early in the pause (the castle needs the time) and picture 49 starts 0.23 s early in the pause, so the ground is empty before "So now nobody can see his castle".
- **Spoken captions** stay at 71 % of the height and come in groups of two or three words. A word is still never shown before it is said: a filler word (THE, IT, A, WOULD) never stands alone, it waits and comes up with the next strong word or joins the group that is already there. Picture 3, for example: BECAUSE IF, THE COUNCIL, SEES IT. The swear word is written F*CK ALL, as in the bank video. Extra text sits at 10 to 11 % of the height and only where a picture below says so.
- **First 3 seconds:** no text except the spoken captions, no paper, no clipboard. TRUE STORY is written nowhere in the film; the caption under the video says it.
- **The straw is a haystack with a castle in it, never farm scenery.** In every picture where he is hiding it (1, 2, the first quarter second of 3, 11 to 15, 18, 19, first half of 20) the straw goes up to the battlements on all sides (`yard("buried")` in `castle_base.py`), and only the silly bits stick out: stone teeth, cannon, chimney, flag. At least one of them must be seen in each of these pictures. No low wall with a whole castle above it (`"hidden"` is the old state).
- **Cameras:** no two neighbours alike. Side, height or size of the main figure must change clearly at every cut, and bare ground may fill at most a third of a picture. The list is under "Camera check".
- **Bottom of the picture:** never bare. In every yard or field picture that shows the feet something real lies close to the lens: a bale, daisies, long grass, the pitchfork, the gate. Nothing important in it.
- **Light:** the sun of picture 1 in every outdoor picture. The court and the living room are daylight rooms: cream walls, pale oak, tall windows with blue sky. No dark brown.
- **Judge:** never as a sleeve alone (it reads as Father Christmas). Face and wig are in every picture where he does something with his hands: 25, 26, 28, 42. In 36 only the wig from behind; in 34 only his gavel.
- **People:** toy people, invented faces. Nobody moves his lips: only the narrator talks. The same toy judge stands for all the courts and wears no real coat of arms; the council vest carries no real council name.
- **Cannon:** points right, up over the hedge, at empty sky. It never fires, never smokes, nobody stands in front of it. It may nod, rock on its wheels (1, 2, 3) and fall with the tower (4).
- **Cage:** always empty, always hanging. Never film him through its bars, or it looks as if he sat in it.
- **Newt:** as tall as a cat (0.42 m), bow tie, dead serious. It is first seen in picture 39 and never before. It wears the bow tie in every picture, so it is always the witness from court and never a real newt found on the farm.

## The one device: the year tower
A red fairground board, 2.6 m high and 0.8 m wide: START at the bottom (0.45), then 1, 2, 3 and 4 YEARS (at 1.9), a white top plate from 2.25 to 2.55 with STAYS and a tick, a bell above. A small castle slides up the middle.

**Two ends, two lamps.** At the top the round tick (green when lit): it stays. At START the same round lamp (radius 0.18) in red with a white cross: it can be torn down. It hangs further out than the tick, its middle 0.52 left of the middle of the board (the tick: 0.36), because the little castle on START reaches 0.35 out and would cover it. **The white cross is always an X on two slanting bars, never an upright plus:** a plus on red reads as first aid or Switzerland. The cross is new and means one thing in the whole film: first on the giant's sign in 4, then here, on the notice in 23 and on the order in 24. On the real tower never both lamps at once.

| Picture | Little castle | STAYS and tick | Red cross |
|---|---|---|---|
| 13, 14 learn it | START | dark | lit |
| 15 he dreams | START; on 4 only in the thought cloud | dark; green only in the cloud | lit |
| 18 four years pass | climbs to 4 | dark | lit, goes out at 4 |
| 19 won | 4 | green, bell | dark (at the very bottom edge) |
| 24 he shows it | 4 | green at "four" | dark |
| 28 the ruling | falls from 4 to START | goes dark | lights up |
| 29 all over again | START, which lights up red | dark | lit |

**The ruling is one action in one picture (28):** the judge, face and wig, takes the last toy bale away; STAYS goes dark; the little castle falls to START. That is exactly the judge's point: taking down the straw was part of the building work, so the build was only just finished and the four years had only just started. 26 and 27 lead up to it (he sweeps the toy straw off; the farmer gets a builder's helmet), 29 only lets it sink in.

## Where things stand (metres, x right, y away from us, z up)
- `cam`, `aim` and `lens` go straight into `K.camera(cam, aim, lens)`. Height seen at distance D is D x 36 / lens. Farmer 2.1 m to the cap, middle of the face at 1.74 (sitting 1.42). Council woman: face at 1.9. For 1 to 4 `src/castle_shots_open.py` rules.
- **YARD near** = the castle as in picture 1 (front at y = 0, towers 2.4 to 2.5 up to the battlements). **YARD wide** = the same castle 1.45 times as big, so that it towers over him in the far pictures. **Buried** = straw up to the battlements all round (front of the stack at y = -0.70 near, -1.1 wide; 4.7 m across near, 6.8 m wide; the low side walls of the castle left out). **Open** = no straw. **Opening** (20) = the front falls.
- **Year tower in the yard, foot at (x, y), facing us (-y):** 13 (0.45, -2.1), farmer (-0.55, -1.9). 14, 18 and 19 (0.45, -2.0), farmer (-0.52, -1.95), in 19 (-0.42, -2.0). 15 (0.62, -2.0), farmer (-0.36, -1.98), so that his legs leave the cross free. 24 (0.10, -1.95), farmer (0.98, -2.0), council woman (-0.88, -1.8), her order at (-0.52, -2.32, 1.75), so that it covers neither the little castle nor her face.
- **GATE**: white five-bar gate at y = 0, road and hedge behind it. **FIELD**: same grass, hedge, trees and clouds as the yard, no castle.
- **COURT**: bench from y = 0 to 0.4, its edge at 2.2, the judge's face at 2.8 (leaning over the toy in 26 and 28: 3.05). In 26 and 28 the toy castle, 0.6 m wide, stands ON the bench at (-0.45, 0.15). In 28 and 29 the evidence table (top at 0.85) stands beside the bench at (0.42, -0.62), and on it the year tower at 0.75 of its size, facing the room. In the later hearing (36, 37) the table stands in front of the bench at y = -1.6 with the toy castle on it and no tower. Witness chair at (-1.1, -1.0) with the seat at 1.0. The farmer stands at y = -2.6, in 29 beside the tower at (-0.42, -0.85). **ROOM**: window wall at y = 0, sofa at y = -2.2 facing the window.
- "Left" and "right" in the pictures are the viewer's.

## Lines 1 and 2: the question
Finished, all four. Cameras, places and times of the four are in `src/castle_shots_open.py`; what stands here is read from that code and from the finished frames.

### 1. 0.00 to 1.36 (41 frames, move ends at 1.36) "Why would you build a castle,"
- **In it:** The buried castle fills the picture: straw up to the battlements, and out of it stick two stone crowns, a cannon, a brick chimney and a red flag. The farmer faces us with the last bale in his arms. Beside him, left, a lit castle window with red curtains in the last hole. A bale lies close to the lens.
- **Camera:** close, low, a little from the right, still. 4.7 m away, 0.92 m high, 9 degrees to the right, looking up 6 degrees. **Taken from the code:** `CAM1, AIM1, LENS1` in `src/castle_base.py`; picture 49 imports the same three names.
- **Move:** He heaves the bale round and rams it into the hole (0.60). The knock goes through the whole stack, the cannon nods, and on "castle" (0.79) another bale shoots out on his other side: a second lit window. He slaps his free hand on it (1.07) and stands there spread out between the two holes. Moves to the last frame.
- **Face:** strained, then a smirk because it is done, "oh" at the second hole, and at the end the grin with too many teeth, eyes on us, sweat running
- **Sound:** straw push from frame 1, boot scuff 0.30, bale thud 0.60, straw burst 0.79, softer thud 1.07, rustle 1.12
- **Needs:** built: `last_bale()`

### 2. 1.36 to 2.89 (46 frames, move ends at 2.89) "and then hide it in a haystack?"
- **In it:** Low and close, now a little from the left: the same haystack over him, the left crown with the cannon high up, a bale lying across the gun's carriage. He stands beside a pile of two bales. A bale lies close to the lens.
- **Camera:** full, low, slow push in: 5.0 m away at the start, 0.82 to 0.92 m high, 11 degrees to the left, looking up 8 degrees, lens 32
- **Move:** He drops his elbow on the two bales, very casual (1.56), looks away and whistles. Over him the bale creeps off the cannon, tips over the edge (1.84) and **lands flat on his head** (2.18): cap down over his eyes. It rolls off and lies crooked in front of him (2.42). One finger lifts the cap (2.50), his eyes go up to the cannon that now stands there bare, and back to us. Moves to the last frame.
- **Face:** smirk, whistling "oh", teeth clenched under the bale, trembling mouth, then the big grin to us
- **Sound:** soft thud 1.56, rustle 1.66, two whistled notes 1.78, hard thud 2.18, thud 2.42, rustle 2.50. Under "hide it in a" everything is soft, or speech recognition loses the word "it"
- **Needs:** built: `nobody_will_notice()`

### 3. 2.89 to 4.45 (47 frames, move ends at 4.45) "Because if the council sees it,"
- **In it:** **What he is afraid of, first half.** The corner of the haystack, the lane and the white gate behind it. He throws himself against the straw with his arms spread, as if a man could hide a castle. From the left, close enough to read her face, the tall council woman in the yellow jacket strolls past eating a sandwich. We see her from the side and the front; the word COUNCIL is only on her back, so in the finished picture nothing but the spoken caption names her.
- **Camera:** full, from a little left of the middle, still except for a small move back while the straw falls and in again after it. 4.8 m away, 1.02 m high, 7 degrees to the left, looking up 7 degrees, lens 32
- **Move:** He hits the straw (3.02), and that was one knock too many: the whole front comes down round him (3.11 to 3.65). What is left is the bare castle (tower, gable, big lit bay window) and him in front of the last bales. She stops dead, her jaw drops, the sandwich falls (3.62). She points at the castle (4.02). He looks up, looks at her, grins, and slides slowly down. Moves to the last frame.
- **Face:** farmer: clenched, eyes shut while it comes down, "oh", then the grin. Council woman: smug, "oh", open mouth, flat at the end
- **Sound:** her step on gravel 2.98, thud 3.04, straw burst 3.13, three thuds 3.34 to 3.62 that get quieter from "council" on, rustle 3.70 and 4.20
- **Needs:** built: `the_council()`

### 4. 4.45 to 5.91 (43 frames, move ends at 5.91) "they can make you tear it down."
- **In it:** **What he is afraid of, second half.** He stands in the same pose at the left, in front of his last two bales, but now the woman who pointed is as big as a house. She bends over the bare castle from behind. In her other hand, on a stick like a lollipop, a round red sign with a white cross: the exact opposite of the green tick he will want later. **From here on red cross = torn down.** The cannon stands on the left tower.
- **Camera:** very wide, low, slow push in. 5.8 m away, 0.50 m high, 20 degrees to the left, looking up 19 degrees, lens 26
- **Move:** The finger goes far back (4.80) and hits the left tower (4.98): it gives a little, chips fly, the sign lights up. Two frames still, a shiver, and she pushes it over (5.08 to 5.19). On "tear" it breaks up and comes down in blocks inside the picture, the cannon with it; the blocks reach the lawn at about 5.50. He ducks and pulls his cap down with both hands. Moves to the last frame, stones are still rolling.
- **Face:** farmer: grin, trembling mouth, "oh", eyes shut, one look out at the end. Council woman: flat, a short snarl at the hit, then cold and pleased
- **Sound:** whoosh 4.80, stone knock 4.98, stone crack 5.17, rumble 5.50
- **On screen:** a white cross on the round red sign, 1.2 m wide; no other extra text
- **Needs:** built: `the_giant()`

## Line 3: no house
### 5. 5.91 to 7.56 (50 frames, move ends at 6.75) "England, early 2000s."
- **In it:** Same field, years earlier, nothing on it. In the grass: an armchair and a standing lamp. He sits there as if he were indoors. We look up at him from the grass: daisies and long stalks close to the lens cover the bottom, blue sky is behind his head.
- **Camera:** full. 5.0 m away, 0.75 m high, 36 degrees to the left, looking up 5 degrees. `cam (-2.75, -4.05, 0.75) aim (0.15, 0, 1.2) lens 38`
- **Move:** He pulls the cord and the lamp goes on, in full sunshine.
- **Face:** content, small smile, lids .3
- **Sound:** birds, one sheep far off, lamp click at 6.70
- **On screen:** ENGLAND from 5.91, EARLY 2000s from 6.36, to 7.56, at 10 %. No spoken caption in this picture: it would say the same words twice
- **Needs:** FIELD; farmer, field furniture. Team B

### 6. 7.56 to 8.91 (40 frames, move ends at 8.35) "This farmer wants a house,"
- **In it:** The oak door of the castle (the same model as in 23) in a plain frame with a doormat, standing alone on the lawn. Seen from the side, so everybody sees there is nothing behind it.
- **Camera:** full. 4.5 m away, 0.7 m high, 33 degrees to the right, looking up 6 degrees. `cam (2.55, -3.77, 0.7) aim (0.1, 0, 1.15) lens 38`
- **Move:** The door swings open and there he stands behind it, proud, as if welcoming guests.
- **Face:** big proud smile, brows up
- **Sound:** door creak, ding-dong at 8.41 on 'house'
- **Needs:** FIELD; farmer, castle door in a plain frame. Team B

### 7. 8.91 to 10.10 (36 frames, move ends at 9.75) "but he hasn't got permission."
- **In it:** He bends down to a letter box on a post, box left, face right. On its side is painted PERMISSION. It is empty.
- **Camera:** close. 3.1 m away, 1.3 m high, 21 degrees to the left, level. `cam (-1.2, -2.9, 1.3) aim (-0.1, 0, 1.45) lens 35`
- **Move:** He opens the lid and one moth flies out, up past his nose.
- **Face:** hope, then flat: brow drops, mouth sad at 9.63
- **Sound:** tin lid squeak, tiny flutter, one flat 'dunk'
- **On screen:** PERMISSION, painted on the box
- **Needs:** FIELD; farmer, letter box, moth. Team B

## Line 4: the castle disappears
### 8. 10.10 to 10.93 (25 frames, move ends at 10.80) "So he builds a"
- **In it:** The castle bursts up out of the lawn in lumps of turf: left tower, right tower, gable, each a beat apart. He stands in front with his arms out like a conductor. A lump of turf lies close to the lens.
- **Camera:** wide. 7.5 m away, 0.35 m high, 12 degrees to the left, looking up 14 degrees. `cam (-1.5, -7.4, 0.35) aim (0, -0.3, 2.15) lens 32`
- **Move:** Towers and gable shoot up out of the ground (three pops, done at 10.75).
- **Face:** wide eyes, smile
- **Sound:** rumble, three stone pops at 10.20, 10.40, 10.60
- **Needs:** YARD open, wide; farmer, castle, turf lumps. Team A

### 9. 10.93 to 12.16 (37 frames, move ends at 11.55) "four-bedroom castle,"
- **In it:** From above, so close that the house runs out of the picture at the sides: the roof comes off like the lid of a box. Under it four rooms, each with nothing but one bed (one bed copied four times, four strong colours). He lies in the near left one in his cap, blanket up to his chin.
- **Camera:** wide. 4.8 m away, 4.9 m high, 4 degrees to the right, looking down 63 degrees. `cam (0.05, -1.55, 4.9) aim (-0.12, 0.62, 0.6) lens 41`
- **Move:** The roof lifts up and off to the left.
- **Face:** caught in bed: eyes on us, lids .16 (his standing figure laid flat, only head and boots show)
- **Sound:** cork pop, then four quick ticks, one for each bed
- **Needs:** ROOMS (doll's house); farmer, castle, four rooms. Team A

### 10. 12.16 to 12.95 (23 frames, move ends at 12.60) "with a cannon,"
- **In it:** On top of the left tower, seen from below against blue sky: a real cannon used as a clothes line. Three big striped socks already hang on the barrel, which points at empty sky to the right. He leans out over the battlements.
- **Camera:** medium. 3.6 m away, 2.75 m high, 16 degrees to the left, looking up 11 degrees. `cam (-1.95, -3.4, 2.75) aim (-0.98, 0, 3.42) lens 36`
- **Move:** He lets go of the third sock on 'cannon' (12.37) and it drips. The socks hang from the first frame: there is no time to hang one up.
- **Face:** busy, tongue-in-cheek smile, lids .3
- **Sound:** wet slap, two drips. No bang, ever
- **Needs:** YARD open, near; farmer, cannon, castle, socks. Team A

### 11. 12.95 to 14.10 (35 frames, move ends at 14.00) "and stacks straw bales"
- **In it:** Bales rain from the sky and bury the castle, layer on layer, round all sides. He stands left with his arms up, waving them in like a man parking aeroplanes. Two bales lie close to the lens.
- **Camera:** wide. 7.7 m away, 4.4 m high, 29 degrees to the right, looking down 22 degrees. `cam (3, -7.4, 4.4) aim (-0.45, -1.2, 1.5) lens 36`
- **Move:** Four layers land, one on each beat, at 13.07, 13.43, 13.72 and 13.95. The fourth stops right under the battlements. Each layer is ONE object that drops and squashes a little, no single bales and no simulation.
- **Face:** grimace, eyes up
- **Sound:** four straw thuds, each a little higher
- **Needs:** YARD buried, wide; farmer, castle, straw. Team A

### 12. 14.10 to 15.39 (39 frames, move ends at 15.10) "until nobody can see it."
- **In it:** The view from the lane, over the white gate that fills the bottom: green field, hedge, and one enormous haystack with a corner turned to us. Stone teeth, a cannon, a chimney and a flag stick out of the top. Nobody would call it subtle. This is the picture that teaches "there is a castle in this haystack" for 13 to 19.
- **Camera:** very wide. 13.3 m away, 1.5 m high, 23 degrees to the left, looking up 3 degrees. `cam (-5.4, -12.2, 1.5) aim (-0.1, 0, 2.2) lens 33`
- **Move:** His arm comes up from behind the straw and pulls the flag down. At 14.93 it springs back up by itself.
- **Face:** only cap and arm
- **Sound:** squeaky pulley down, 'boing' at 14.93
- **Needs:** YARD buried, wide; farmer, castle, straw, gate. Team A

## Line 5: the rule
### 13. 15.39 to 16.66 (38 frames, move ends at 16.15) "He thinks there's a rule:"
- **In it:** He plants a fairground tower on the lawn in front of the haystack: a red board with START at the bottom, the steps 1, 2, 3 and 4 YEARS above, a top plate STAYS with a tick (dark) and a bell. At START the round red cross from picture 4 is lit. A small castle sits on START, beside the cross. Behind them straw to the battlements with stone teeth, cannon and flag on top: a castle in hiding, not a farm.
- **Camera:** full. 5.2 m away, 0.6 m high, 17 degrees to the right, looking up 5 degrees. `cam (1.52, -6.87, 0.6) aim (0, -1.9, 1.05) lens 37`
- **Move:** One stamp with his boot sets the board into the ground at 16.08.
- **Face:** sly smile, one brow up, lids .35
- **Sound:** wood knock, small bell shiver
- **On screen:** START, 1, 2, 3, 4 YEARS, STAYS, painted on the board; white cross on the red lamp
- **Needs:** YARD buried, near; farmer, year tower, straw. Team A

### 14. 16.66 to 18.33 (50 frames, move ends at 17.85) "four years without anyone objecting,"
- **In it:** Nearer, the whole tower from the red cross to STAYS with his face beside it, so everybody learns how it works: down here they tear it down, four steps up it stays.
- **Camera:** medium. 3.8 m away, 1.65 m high, 25 degrees to the left, looking down 10 degrees. `cam (-1.48, -5.3, 1.65) aim (0.1, -1.9, 1.02) lens 33`
- **Move:** His finger starts at the red cross, runs up past 1, 2, 3, 4 to STAYS and ends on his lips at 17.78: ssh. The little castle does not move yet, the cross stays lit.
- **Face:** whispering 'oh' mouth, eyes left and right
- **Sound:** four rising ticks, 'ssh'
- **Needs:** YARD buried, near; farmer, year tower, straw. Team A

### 15. 18.33 to 19.18 (25 frames, move ends at 18.80) "and it can stay."
- **In it:** His daydream, and it must look like one. He hugs the real tower with his eyes shut. The real tower is unchanged: little castle on START, red cross lit, STAYS dark. Above his head, joined to it by two small puffs, hangs a fat white thought cloud, and only INSIDE the cloud sits a little castle on the top step under a glowing green STAYS with the tick.
- **Camera:** full. 5.6 m away, 1 m high, 15 degrees to the right, looking up 2 degrees. `cam (1.45, -7.4, 1) aim (0, -2, 1.2) lens 34`
- **Move:** He squeezes the board, and on "stay" (18.71) the sign inside the cloud lights up green. Nothing on the real tower lights up. The cloud is there from the first frame.
- **Face:** eyes shut (lids 1), blissful smile
- **Sound:** wood creak, one soft dreamy harp note at 18.71. No bell: the bell belongs to the real win in 19
- **On screen:** STAYS with the tick, green, only in the thought cloud, about 40 % of the picture wide; the real plate stays grey
- **Needs:** YARD buried, near; farmer, year tower, thought cloud, straw. Team A

## Line 6: lovely view
### 16. 19.18 to 20.44 (38 frames, move ends at 19.80) "His family moves in."
- **In it:** Bright living room inside the castle: one cream wall and a red sofa, nothing else. We look out from the window side. Mother, a boy with binoculars in his hands, the farmer between them.
- **Camera:** full. 4.2 m away, 1.05 m high, from the window side, looking back, level. `cam (0.75, 1.9, 1.05) aim (0, -2.2, 1.05) lens 31`
- **Move:** All three drop onto the sofa together and bounce once.
- **Face:** three proud smiles, all eyes on us (on the window)
- **Sound:** sofa 'poff'
- **Needs:** ROOM; farmer, mother, boy, binoculars, living room. Team B

### 17. 20.44 to 21.49 (32 frames, move ends at 20.80) "Lovely view."
- **In it:** From behind the sofa: three heads in a row (the boy stands on the seat) and the big window with its curtains shut. Behind them it is packed solid with straw, right up to the glass.
- **Camera:** medium. 5.8 m away, 2.1 m high, from behind them, looking down 6 degrees. `cam (0.05, -5.8, 2.1) aim (0, 0, 1.45) lens 44`
- **Move:** The curtains sweep open (20.60 to 20.80), so the straw is there exactly on 'view' (20.79). Nothing else moves. Hold.
- **Face:** no faces: only three heads that do not move
- **Sound:** curtain rings, then nothing at all
- **Needs:** ROOM; farmer, mother, boy, living room. Team B

## Line 7: down come the bales
### 18. 21.49 to 22.34 (25 frames, move ends at 22.05) "About four years,"
- **In it:** The year tower in front of the haystack in time-lapse: one long shadow sweeps across the lawn, the straw goes from yellow to pale, long grass stands round his boots. Battlements, cannon and flag still look out of the top. No flickering days and nights: four in half a second would strobe.
- **Camera:** full. 4.9 m away, 0.5 m high, 30 degrees to the left, looking up 6 degrees. `cam (-2.4, -6.14, 0.5) aim (0.05, -1.9, 1.03) lens 38`
- **Move:** The little castle climbs START, 1, 2, 3, 4 and arrives on "years" (22.01). The steps light up green behind it. The red cross at START stays lit until 4 is reached and goes out in that frame. Then hold: STAYS and the bell come in 19.
- **Face:** he stands frozen with folded arms and a smile, only his shadow moves
- **Sound:** four rising clicks
- **Needs:** YARD buried, near; farmer, year tower, straw. Team A

### 19. 22.34 to 23.11 (23 frames, move ends at 22.65) "not a word,"
- **In it:** Closer and from below, his face beside the upper half of the tower, blue sky and stone teeth behind it. The bell rings: this time it is real, the little castle is on 4, plate and tick light up green. But the bell is loud, and nobody may hear it.
- **Camera:** medium. 3.3 m away, 1.3 m high, 25 degrees to the right, looking up 11 degrees. `cam (1.65, -4.92, 1.3) aim (0.24, -1.95, 1.92) lens 36`
- **Move:** The bell rings at 22.42, and on 'word' (22.59) his hand is clamped over it. Hold.
- **Face:** eyes wide to us, lids .1, whispering 'oh' mouth
- **Sound:** DING, choked off at 22.59, then silence
- **On screen:** STAYS lit, painted on the top plate
- **Needs:** YARD buried, near; farmer, year tower, straw. Team A

### 20. 23.11 to 24.45 (41 frames, move ends at 24.30) "so down come the bales."
- **In it:** We lie in the grass under the haystack. He tugs one bottom bale out, whistling, and the entire front of it comes over towards us.
- **Camera:** wide. 5.1 m away, 0.4 m high, straight in front, looking up 12 degrees. `cam (-0.3, -6, 0.4) aim (-0.25, -1, 1.45) lens 30`
- **Move:** The front topples as about 20 whole bales, moved by hand-set curves (no simulation), and stops just before the lens (23.35 to 24.20). Behind it the castle stands bare. Some loose straws float.
- **Face:** smile, then 'oh' at 23.6
- **Sound:** straw creak, six soft thuds, gust
- **Needs:** YARD opening, wide; farmer, straw wall, falling bales, castle. Team A

## Line 8: the council looks up
### 21. 24.45 to 25.48 (30 frames, move ends at 24.95) "And that's how the council"
- **In it:** From above, the opposite of 20: the castle bare in full sun, now for real (in 3 it was only his fear), both towers, beams, chimney, cannon, flag. Bales lie all over the lawn and fill the bottom. He stands small in the middle of it.
- **Camera:** wide. 8.9 m away, 3.9 m high, 21 degrees to the left, looking down 15 degrees. `cam (-3, -8.6, 3.9) aim (0.05, -0.6, 1.62) lens 36`
- **Move:** He throws both arms wide: ta-da.
- **Face:** widest smile, brows up
- **Sound:** small fanfare, two notes
- **Needs:** YARD open, wide; farmer, castle, cannon, loose bales. Team A

### 22. 25.48 to 26.82 (41 frames, move ends at 26.25) "learns it has a castle."
- **In it:** The council woman at the gate, seen from just below, sandwich halfway to her open mouth, frozen. Blue sky behind her head. This is picture 3 coming true, so it must not play the same gag: she neither points nor drops the sandwich here.
- **Camera:** close. 2.9 m away, 1.25 m high, 17 degrees to the left, looking up 10 degrees. `cam (-0.85, -2.22, 1.25) aim (0, 0.55, 1.76) lens 42`
- **Move:** Only her eyes travel up, up, up. On 'castle' (26.05) only a slice of tomato slides out of the sandwich. Hold.
- **Face:** council woman: eyes huge, mouth 'oh'
- **Sound:** music stops at 25.75, 'plop' at 26.15
- **Needs:** GATE; council woman, sandwich, gate. Team A

## Line 9: too late
### 23. 26.82 to 27.80 (29 frames, move ends at 27.40) "They want it gone."
- **In it:** The oak castle door past her yellow shoulder, which stays at the right edge so that the notice is free.
- **Camera:** medium. 4.0 m away, 2.1 m high, 15 degrees to the right, looking down 9 degrees. `cam (1.15, -3.9, 2.1) aim (0.12, -0.1, 1.45) lens 40`
- **Move:** She slaps a red notice on the door on 'gone' (27.27). The whole castle shivers once.
- **Face:** not in it; council woman seen from behind
- **Sound:** paper slap, one roof tile falls: 'tock'
- **On screen:** a round red lamp-like mark with a white cross, under it DEMOLISH, printed on the notice, the word 0.5 m wide
- **Needs:** YARD open, near; council woman, castle, castle door, notice. Team C

### 24. 27.80 to 29.87 (62 frames, move ends at 29.10) "He says too late, it's been four years."
- **In it:** Two against each other in front of the bare castle: she left, he right. She comes to act: in her outstretched hand a clipboard, on it the same order as on the door, white paper with the big red cross, held out to him at the height of her face. Between them there is a gap.
- **Camera:** full. 5.6 m away, 0.75 m high, 15 degrees to the left, looking up 6 degrees. `cam (-1.15, -7.2, 0.75) aim (0.26, -1.8, 1.35) lens 37`
- **Move:** He bangs the year tower down into the gap on "late" (28.35), right beside her order, so that both can be seen: little castle on 4, all steps green, red cross dark. On "four" (29.00) bell, plate and tick light up. Green tick against red cross, side by side.
- **Face:** farmer: smug smile, lids .45. Council woman looks from the tower to him, the order does not sink
- **Sound:** wood thump, DING at 29.00
- **On screen:** red cross on the order; STAYS on the tower
- **Needs:** YARD open, wide; farmer, council woman, clipboard with order, year tower, castle, notice. Team C

## Line 10: the ruling
### 25. 29.87 to 30.69 (25 frames, move ends at 30.45) "But a judge says"
- **In it:** Bright courtroom, tall windows, blue sky outside. The bench is pale oak and far too high. The judge with long white wig, long nose and red robe peers down over the edge like an owl, gavel in his hand. This is his first picture: face and wig big, so that nobody takes the red robe for Father Christmas.
- **Camera:** medium. 4.3 m away, 1.2 m high, 16 degrees to the right, looking up 19 degrees. `cam (1.2, -3.6, 1.2) aim (0.05, 0.3, 2.62) lens 48`
- **Move:** The judge leans forward over the edge.
- **Face:** judge: lids .4, brows down, mouth flat
- **Sound:** wood creak, one cough in the room
- **Needs:** COURT; judge, gavel, courtroom. Team B

### 26. 30.69 to 31.74 (31 frames, move ends at 31.65) "taking down the straw"
- **In it:** On the edge of the bench, right under his long nose: a toy of the castle, its front hidden behind a little wall of toy bales. His face and wig fill the upper half.
- **Camera:** close. 2.9 m away, 2.75 m high, 27 degrees to the left, looking down 5 degrees. `cam (-1.75, -2.5, 2.75) aim (-0.42, 0.1, 2.5) lens 46`
- **Move:** With the back of his hand he sweeps the toy straw off the front (31.04 to 31.60); four little bales tumble over the edge of the bench. One last bottom bale stays leaning on the door, like the one the farmer tugged out in 20.
- **Face:** judge: lids .5, brows up, very exact
- **Sound:** tiny straw rustle, four soft taps
- **Needs:** COURT; judge, toy castle, toy bales, courtroom. Team B

### 27. 31.74 to 32.81 (32 frames, move ends at 32.15) "was part of the build."
- **In it:** The farmer seen from up on the bench, the bright court behind him. One of the toy bales has landed in his hands; he holds it up in front of his chest (z 1.42), above the caption and never down at his belly, where TikTok's text covers it. He does not follow yet.
- **Camera:** close. 2.5 m away, 2.45 m high, from the bench side, looking back, looking down 25 degrees. `cam (0.35, -0.45, 2.45) aim (0.02, -2.7, 1.4) lens 38`
- **Move:** A yellow builder's helmet drops from above the picture (no hand) onto his cap on "part" (31.92). Bale in his hands, helmet on his head: moving straw was building.
- **Face:** flat; at the hit the eyes go up to the helmet
- **Sound:** plastic 'bonk'
- **Needs:** COURT; farmer, builder's helmet, toy bale, courtroom. Team B

### 28. 32.81 to 34.27 (44 frames, move ends at 34.05) "So it's only just finished,"
- **In it:** **The ruling, cause and effect in one picture.** On the left, up on the bench, the judge: face, long wig, and under his chin the toy castle with the LAST toy bale at its door. On the right, on the evidence table beside the bench and so at the same height, the year tower: little castle on 4, all steps green, STAYS lit, red cross dark. The other three toy bales from 26 lie on the floor in front of the bench.
- **Camera:** medium. 4.6 m away, 1.95 m high, 6 degrees to the left, looking down 5 degrees. `cam (-0.36, -4.6, 1.95) aim (0.12, 0, 1.54) lens 40`
- **Move:** One action from left to right. The judge pulls at the last bottom bale (from 33.09), the same tug as the farmer's in 20, and on "just" (33.39) it comes away between two fingers, towards the tower: he holds it at (-0.04, -0.32, 2.4), between the toy castle and the tower, so that cause and effect lie next to each other. One frame later (33.42), never earlier, STAYS and the tick go out, and the little castle lets go and falls 4, 3, 2, 1 to START (33.42 to 33.95), each step going dark as it passes. It lands beside the round red cross, and the cross lights up (33.97). Hold.
- **Face:** judge: lids .4, mouth flat, looks at the bale and never at the tower
- **Sound:** tiny 'plip' of straw at 33.39, lamp 'tink' off at 33.42, four falling clicks, thud at 33.95
- **On screen:** nothing written over it. STAYS goes dark at 33.42; the red cross at START lights up at 33.97
- **Needs:** COURT; judge, toy castle, one toy bale, year tower on the evidence table, courtroom. Team B

### 29. 34.27 to 36.25 (60 frames, move ends at 35.85) "and the four years have only just started."
- **In it:** Same tower, same place, from the other side and from below: the four dark steps rise over him like a wall. At the bottom the little castle on START beside the lit red cross. The farmer in his helmet stands left of it, arms hanging, no hand in front of the cross.
- **Camera:** medium. 3.1 m away, 1 m high, 31 degrees to the right, looking up 12 degrees. `cam (1.6, -3.3, 1) aim (0.02, -0.7, 1.62) lens 34`
- **Move:** His eyes climb the four dark steps, 1, 2, 3, 4, one after another (35.14 to 35.50). On "started" (35.57) START lights up red and his eyes drop to it: all four again, from the bottom. Hold to the end.
- **Face:** smile stays, eyes up the steps and down again, then the mouth goes sad at 35.75
- **Sound:** four slow ticks going up, one dull bell at 35.57
- **On screen:** START, painted, lights up red at 35.57; the cross beside it is still lit from 28
- **Needs:** COURT; farmer, builder's helmet, year tower on the evidence table, courtroom. Team B

## Line 11: worth nothing
### 30. 36.25 to 37.57 (39 frames, move ends at 37.20) "So all that hiding is worth"
- **In it:** From above: the bare castle, and in front of it all the fallen straw (existing heaps and loose bales pushed together, no new lake). He stands in it to his knees.
- **Camera:** wide. 7.5 m away, 5.2 m high, 22 degrees to the left, looking down 33 degrees. `cam (-2.4, -7.8, 5.2) aim (0, -2, 1.15) lens 38`
- **Move:** He flings one armful of straw into the air and it comes down on his cap.
- **Face:** sad, mouth flat
- **Sound:** straw rustle, a crow
- **Needs:** YARD open, wide; farmer, castle, loose bales. Team A

### 31. 37.57 to 38.76 (36 frames, move ends at 38.55) "exactly fuck all,"
- **In it:** His face fills the picture. Blue sky behind.
- **Camera:** very close. 1.5 m away, 1.78 m high, straight in front, looking down 8 degrees. `cam (0, -4.6, 1.78) aim (0, -3.1, 1.56) lens 50`
- **Move:** Nothing moves. One slow blink at 38.45. Up to the blink it is one single frame, copied. The music is gone.
- **Face:** completely flat, lids .25, eyes on us
- **Sound:** silence, the blink is a soft 'tik'
- **Needs:** YARD open, near; farmer. Team A

### 32. 38.76 to 40.11 (40 frames, move ends at 39.95) "and he still won't budge."
- **In it:** The bare castle, the oak door shut, the red DEMOLISH notice still on it. Nobody else in the picture. The farmer has planted his back against his own closed door and pushes, as if somebody were about to take it from him.
- **Camera:** full. 4.0 m away, 0.7 m high, 32 degrees to the left, looking up 6 degrees. `cam (-2.17, -4.04, 0.7) aim (-0.05, -0.65, 1.15) lens 38`
- **Move:** He pushes with all his weight; his boots slide and plough two furrows in the lawn. The door, the castle and his face do not move a millimetre.
- **Face:** red, lids .45, mouth flat, eyes on us
- **Sound:** boot squeak in three tugs, one creak of the door
- **Needs:** YARD open, near; farmer, castle, castle door, notice. Team C

## Line 12: June
### 33. 40.11 to 41.36 (38 frames, move ends at 41.20) "Years later a court gives him"
- **In it:** Years later, from the other side: same door, he still has his back against it, arms folded now. The notice of 23 is gone from here on (33 to 35), so the door is free for the calendar. Nobody else.
- **Camera:** medium. 3.1 m away, 1.75 m high, 34 degrees to the right, looking down 6 degrees. `cam (1.75, -3.3, 1.75) aim (0.02, -0.7, 1.42) lens 40`
- **Move:** Ivy grows over the door frame, his arms and his cap in one second (ready-made shoots that are uncovered along their length; the castle walls stay clean). The last shoot curls round the button of his cap.
- **Face:** unchanged, lids .45; one blink at the end
- **Sound:** leaf rustle that rises and stops dead
- **Needs:** YARD open, near; farmer, castle, castle door, ivy. Team C

### 34. 41.36 to 42.20 (25 frames, move ends at 41.80) "until June."
- **In it:** The ivy-covered door fills the picture.
- **Camera:** close. 2.4 m away, 1.8 m high, 5 degrees to the left, looking down 6 degrees. `cam (-0.35, -2.5, 1.8) aim (-0.12, -0.1, 1.55) lens 40`
- **Move:** A calendar page slaps onto it and the head of the judge's gavel (the one from 25) knocks it fast on "June" (41.69): a red ring round one day. Only the gavel comes in from the right, no arm and no red sleeve.
- **Face:** not in it
- **Sound:** paper slap, gavel 'tok'
- **On screen:** JUNE, printed 0.5 m wide, day 24 ringed (court date 24 June 2015)
- **Needs:** YARD open, near; gavel, calendar, castle door, ivy. Team C

### 35. 42.20 to 43.42 (37 frames, move ends at 42.95) "June goes by."
- **In it:** From the left and low, the castle whole and healthy behind him, the door with the calendar at the right. He waters the ivy: it is the next thing to hide behind. A bale close to the lens.
- **Camera:** full. 5.5 m away, 0.9 m high, 33 degrees to the left, looking up 7 degrees. `cam (-3.2, -5.3, 0.9) aim (-0.25, -0.7, 1.6) lens 38`
- **Move:** Wind tears JUNE off and it flies out past the lens. Under it: JULY.
- **Face:** whistling 'oh', eyes follow the page, body does not
- **Sound:** gust, paper flutter, trickle of water
- **On screen:** JUNE, then JULY, printed
- **Needs:** YARD open, near; farmer, calendar, castle, castle door, ivy, watering can. Team C

## Line 13: bats and newts
### 36. 43.42 to 44.40 (29 frames, move ends at 44.30) "Then he tells a judge"
- **In it:** Court again, past the big white wig at the left edge: far below stands the farmer, one finger already in the air. There is something under his cap.
- **Camera:** wide, over the judge's shoulder. 5.7 m away, 4.1 m high, from the bench side, looking back, looking down 30 degrees. `cam (0.75, 2.3, 4.1) aim (0, -2.6, 1.2) lens 39`
- **Move:** On 'judge' (44.12) his cap hops by itself, once. He pretends nothing happened. (Picture 38 shows why.)
- **Face:** very serious, brows down
- **Sound:** chair creak, a small 'pf' under the cap
- **Needs:** COURT; farmer, judge, courtroom. Team B

### 37. 44.40 to 45.58 (35 frames, move ends at 45.10) "he can't knock it down,"
- **In it:** He throws himself over the toy castle and holds it like a mother hen.
- **Camera:** medium. 3.2 m away, 1.25 m high, from the bench side, looking back, 26 degrees off to the left, level. `cam (-1.45, 0.9, 1.25) aim (-0.05, -2, 1.25) lens 42`
- **Move:** He wraps both arms round the toy and pulls it to his chest.
- **Face:** brows worried, mouth sad, eyes up to the judge
- **Sound:** thump, toy stones rattle
- **Needs:** COURT; farmer, toy castle, courtroom. Team B

### 38. 45.58 to 46.86 (39 frames, move ends at 46.65) "because of protected bats"
- **In it:** His face from the side. From the peak of his cap hangs a small bat, upside down, asleep, wrapped in its wings.
- **Camera:** very close, from the side. 2.1 m away, 1.6 m high, from the bench side, looking back, 59 degrees off to the right, level. `cam (1.75, -1.35, 1.6) aim (0, -2.42, 1.64) lens 39`
- **Move:** The bat opens one yellow eye on 'bats' (46.51).
- **Face:** farmer squints at the bat, cross-eyed, mouth flat
- **Sound:** soft snore, 'squeak' at 46.51
- **Needs:** COURT; farmer, bat, courtroom. Team B

### 39. 46.86 to 47.92 (32 frames, move ends at 47.45) "and newts. So the"
- **In it:** The witness chair from below, huge and carved, as if a king sat in it. In it, bolt upright, hands folded, in a tiny bow tie: a newt.
- **Camera:** medium. 2.0 m away, 0.95 m high, 28 degrees to the left, looking up 8 degrees. `cam (-2, -2.75, 0.95) aim (-1.08, -1, 1.22) lens 46`
- **Move:** It clears its throat and straightens the bow tie. Hold.
- **Face:** newt: dead serious
- **Sound:** tiny 'ahem' (no word)
- **Needs:** COURT; newt, witness chair, courtroom. Team B

## Line 14: behind a newt
### 40. 47.92 to 49.15 (36 frames, move ends at 48.35) "castle is now hiding"
- **In it:** On a bale in front of the castle stands the newt with its arms spread, big in the foreground, the whole castle behind it. The farmer squats behind the newt and thinks nobody sees him.
- **Camera:** medium. 3.5 m away, 0.75 m high, 24 degrees to the right, level. `cam (1.35, -6.4, 0.75) aim (-0.05, -3.2, 0.93) lens 34`
- **Move:** The newt throws its arms out: stop.
- **Face:** newt: brave. Farmer: only eyes and cap, worried
- **Sound:** heroic drum hit, very small
- **Needs:** YARD open, near; newt, farmer, castle, one bale. Team C

### 41. 49.15 to 50.18 (31 frames, move ends at 49.62) "behind a newt."
- **In it:** Over the newt's small shoulders: the council woman's face comes down into the picture until they are nose to nose.
- **Camera:** close. 2.9 m away, 1.15 m high, from behind the newt, looking down 15 degrees. `cam (0.3, -1.6, 1.15) aim (0, -4.4, 0.42) lens 38`
- **Move:** She bends down and stops at 49.57. Nobody blinks.
- **Face:** council woman: brows high, mouth flat
- **Sound:** coat rustle, cricket
- **Needs:** GATE; newt, council woman, one bale, gate. Team C

## Line 15: the sentence
### 42. 50.18 to 51.62 (44 frames, move ends at 51.30) "The judge doesn't buy it."
- **In it:** The bench and the witness chair in one picture: judge high up, newt low down, staring at each other.
- **Camera:** wide. 5.0 m away, 1.5 m high, 24 degrees to the right, level. `cam (1.7, -4.9, 1.5) aim (-0.36, -0.3, 1.5) lens 38`
- **Move:** The gavel comes down on 'buy' (50.96). The newt shoots half a metre into the air (its own height; less is not seen on a phone) and lands sitting.
- **Face:** judge: lids .5, mouth flat. Newt: eyes wide
- **Sound:** gavel knock, 'boing', small plop
- **Needs:** COURT; judge, gavel, newt, witness chair, courtroom. Team B

### 43. 51.62 to 52.87 (37 frames, move ends at 52.60) "Three months in prison,"
- **In it:** Back in the sunny yard, from the left and from below. An EMPTY prison cage hangs from a rope that leaves the top of the picture: a sentence that is, quite literally, suspended. He stands outside, under it. A bale close to the lens hides his boots.
- **Camera:** wide. 5.5 m away, 0.5 m high, 30 degrees to the left, looking up 18 degrees. `cam (-2.6, -7.5, 0.5) aim (0.05, -3, 2.15) lens 36`
- **Move:** The cage comes down on its rope and stops with a jerk a head above his cap on 'prison' (52.29), then swings a little.
- **Face:** looks up, brows worried, mouth 'oh'
- **Sound:** rope creak, iron clank at 52.29
- **On screen:** SUSPENDED SENTENCE, 51.62 to 54.59, yellow on black, at 11 % of the height, the size of the spoken captions
- **Needs:** YARD open, wide; farmer, cage, castle. Team C

### 44. 52.87 to 54.59 (52 frames, move ends at 54.20) "unless it's gone by next June."
- **In it:** Closer and from the other side: his face right, the underside of the empty cage at the top edge. We never look at him through the bars.
- **Camera:** close. 2.9 m away, 1.75 m high, 24 degrees to the right, looking down 4 degrees. `cam (1.15, -5.7, 1.75) aim (-0.03, -3.1, 1.55) lens 39`
- **Move:** A calendar page drops into the picture on a string left of his face on "June" (54.07), the 6th ringed.
- **Face:** eyes to the cage, then to the page; swallows
- **Sound:** creak, 'zip' and paper snap at 54.07
- **On screen:** SUSPENDED SENTENCE stays. JUNE printed on the page
- **Needs:** YARD open, near; farmer, cage, calendar, castle. Team C

## Line 16: mostly down
### 45. 54.59 to 56.02 (43 frames, move ends at 55.40) "Three days before the deadline"
- **In it:** The page on a post at the left, one tower behind it: June, the 6th ringed in red, the 1st and 2nd struck out with one pencil line each (a line, no cross: the cross means torn down). He stands right of it in the builder's helmet with a big wooden mallet on his shoulder.
- **Camera:** medium. 4.0 m away, 1 m high, 14 degrees to the left, looking up 6 degrees. `cam (-1, -5.9, 1) aim (-0.05, -2, 1.45) lens 35`
- **Move:** He strikes out the 3rd with one line (55.20).
- **Face:** resigned, mouth sad, lids .35
- **Sound:** pencil scratch, clock tick x3
- **On screen:** JUNE and 3 DAYS LEFT, printed on the page
- **Needs:** YARD coming down; farmer, builder's helmet, mallet, calendar, half castle. Team C

### 46. 56.02 to 57.11 (32 frames, move ends at 57.00) "it's mostly down,"
- **In it:** The castle half gone: gable and right tower are heaps, one tower stands, and he is right beside it. A heap of stones close to the lens fills the bottom.
- **Camera:** wide. 7.6 m away, 0.7 m high, 17 degrees to the right, looking up 8 degrees. `cam (1.9, -7.4, 0.7) aim (-0.35, -0.2, 1.75) lens 36`
- **Move:** He taps the last tower with the mallet and it tips over to the left into round puffs of dust (56.22 to 56.90).
- **Face:** eyes shut tight, shoulders up
- **Sound:** 'tok', stone crunch, boom at 56.60
- **Needs:** YARD coming down; farmer, builder's helmet, mallet, half castle, tipping tower, dust. Team C

### 47. 57.11 to 59.31 (66 frames, move ends at 58.00) "but the council asks for another month."
- **In it:** White dust from edge to edge. Out of it steps the council woman, powdered white from head to toe. Only her glasses are clean.
- **Camera:** medium. 2.9 m away, 1.35 m high, 15 degrees to the left, looking up 7 degrees. `cam (-0.75, -4.3, 1.35) aim (0, -1.5, 1.72) lens 40`
- **Move:** She raises one finger on 'asks' (57.78). Then hold; the text arrives on 'another' (58.26).
- **Face:** council woman: polite small smile, lids .3
- **Sound:** small cough, one step, soft ding at 58.26
- **On screen:** 1 MORE MONTH?, 58.26 to 59.31, at 11 % (the question mark matters: the council asked, we do not say it got it)
- **Needs:** YARD coming down; council woman, dust. Team C

### 48. 59.31 to 60.35 (31 frames, move ends at 59.90) "There's still a patio."
- **In it:** The dust opens. No castle anywhere: only a neat stone patio with one garden chair, and the newt stretched out in it, bow tie and sunglasses on.
- **Camera:** medium. 3.6 m away, 2.6 m high, 27 degrees to the right, looking down 38 degrees. `cam (1.3, -2.9, 2.6) aim (-0.02, -0.35, 0.36) lens 56`
- **Move:** The dust drifts aside (59.31 to 59.85) and is gone on 'patio' (59.83). The newt does not stir.
- **Face:** newt: relaxed
- **Sound:** soft whoosh, birds come back, ice in a glass
- **Needs:** FIELD; newt, patio, garden chair, dust. Team C

## Lines 17 and 18: the plan
### 49. 60.35 to 61.84 (45 frames, move ends at 61.70) "So now nobody can see"
- **In it:** The first frame without haystack, castle or farmer: same light, same hedge, same clouds. Nothing but grass, a paler patch where it stood, and a few straws. Empty from its first frame, a quarter second before 'So now'.
- **Camera:** **EXACTLY the camera of picture 1, taken from the code** (`CAM1, AIM1, LENS1` in `src/castle_base.py`, imported, never typed over). If picture 1 changes, this one changes with it.
- **Move:** Three straws blow across the empty lawn. Nothing else. Let it be empty.
- **Face:** nobody
- **Sound:** wind, one bird, no music
- **Needs:** FIELD; pale patch. Team C

### 50. 61.84 to 62.92 (33 frames, move ends at 62.40) "his castle."
- **In it:** The council woman at the gate looks for the castle through the boy's binoculars. There is nothing, and that is the point.
- **Camera:** medium. 4.3 m away, 1.45 m high, 24 degrees to the left, looking up 4 degrees. `cam (-1.7, -3.4, 1.45) aim (0.03, 0.5, 1.72) lens 44`
- **Move:** She lowers the binoculars on 'castle' (62.02) and smiles. No clipboard, no tick: one move.
- **Face:** council woman: deeply satisfied, small smile
- **Sound:** soft ding at 62.30
- **Needs:** GATE; council woman, gate, binoculars. Team C

### 51. 62.92 to 64.01 (32 frames, move ends at 63.65) "Which, to be fair, was the"
- **In it:** Where the castle stood, seen from the side: one straw bale. On it sit the farmer and, beside him, the newt in its bow tie.
- **Camera:** full. 3.6 m away, 0.8 m high, 31 degrees to the right, looking up 4 degrees. `cam (1.95, -4.5, 0.8) aim (0.1, -1.4, 1.05) lens 40`
- **Move:** Both turn their heads to us at the same moment, on 'fair' (63.43).
- **Face:** farmer: calm, lids .35
- **Sound:** one plucked note
- **Needs:** FIELD; farmer, newt, one bale. Team C

### 52. 64.01 to 65.50 (45 frames, move ends at 65.50) "plan."
- **In it:** His face, the newt's head just over his shoulder.
- **Camera:** close. 2.5 m away, 1.5 m high, straight in front, looking down 5 degrees. `cam (0.05, -3.9, 1.5) aim (0.1, -1.4, 1.28) lens 44`
- **Move:** He nods once (64.10 to 64.45), holds, then takes a second bale from below the picture and pushes it into the lens (64.80 to 65.40). The only picture with two moves: the second one is the join to picture 1. The last frame is straw from edge to edge, and picture 1 starts with him holding a bale, which he rams home at 0.60.
- **Face:** smug smile, one brow up
- **Sound:** one dry nod 'tok', then the straw push that picture 1 begins with
- **Needs:** FIELD; farmer, newt, one bale. Team C

# What has to be built
"New" = not in `castle_b_kit.py` today.

## Sets
| Set | Pictures | What |
|---|---|---|
| YARD buried | near 1, 2, 3 (the front comes down), 13, 14, 15, 18, 19; wide 11, 12, 20 | in `castle_base.py`; 11 needs it in four layers, 20 with a front that falls |
| YARD open, near | 4, 10, 23, 31, 32, 33, 34, 35, 40, 44 | exists |
| YARD open, wide | 8, 21, 24, 30, 43 | the same parts, 1.45 times as big |
| YARD coming down | 45, 46, 47 | new: heaps of stone and beams, one tower left |
| FIELD | 5, 6, 7, 48, 49, 51, 52 | exists (ground, grass, countryside, sky) |
| GATE | 22, 41, 50 | gate, lane and hedge exist since picture 3 (`castle_people.gate()`, `lane()` in `castle_shots_open.py`); also seen in 3 and 12 |
| COURT | 25, 26, 27, 28, 29, 36, 37, 38, 39, 42 | one room; the table has two places (see "Where things stand") |
| ROOM | 16, 17 | new: a window wall, a plain wall and a sofa |
| Doll's house | 9 | new: a box with a cross wall and one bed copied four times, inside the battlements |

## People and animals
| Who | Pictures | Notes |
|---|---|---|
| Farmer | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 24, 27, 29, 30, 31, 32, 33, 35, 36, 37, 38, 40, 43, 44, 45, 46, 51, 52 | exists; sitting pose exists (`castle_people.Farmer`); new: mouths "proud" and "smug" |
| Council woman | 3, 4, 22, 23, 24, 41, 47, 50 | exists: tall, thin, yellow vest over navy, round glasses, bun. Giant in 4 |
| Judge | 25, 26, 28, 36, 42 | long white wig, red robe, long nose, half-shut eyes. New in 26 and 28: leaning over the bench with one hand at the toy castle. The sleeve without a judge is not used any more |
| Mother, boy | 16, 17 | new: invented faces, seen for 2.3 seconds only |
| Newt | 39, 40, 41, 42, 48, 51, 52 | new |
| Bat | 38 | new |

## Props
| Prop | Pictures |
|---|---|
| Straw up to the battlements, cannon, flag | 1, 2, 11, 12, 13, 14, 15, 18, 19, 20 (3: until the front falls; 4, 10, 21: cannon without straw) |
| Year tower with little castle, lamps, plate STAYS, bell; **new: the round red cross lamp at START** | 13, 14, 15, 18, 19, 24, 28, 29 |
| Red cross sign on a stick (exists, `no_sign()` in `castle_shots_open.py`); **new:** thought cloud with a little lit STAYS; clipboard with the order (red cross) | 4; 15; 24 |
| Toy castle (0.6 m on the bench, 0.7 m on the table) | 26, 28; 37 |
| Toy bales | 26 (five), 27 (one in his hands), 28 (the last one) |
| Tower that breaks off and tips (exists: `break_tower()`, `Rubble`) | 4, 46 |
| Oak door | 6 (alone in a frame), 23, 32, 33, 34, 35 |
| Calendar (JUNE, JULY, pencil lines, ring) | 34, 35, 44, 45 |
| Builder's helmet | 27, 29, 45, 46 |
| Boy's binoculars | 16, 50 |
| Dust puffs | 46, 47, 48 |
| Single bales and heaps (exist) | 21, 30, 40, 41, 51, 52 |
| Turf lumps, socks, falling bales, sandwich | 8; 10; 20; 3, 22 |
| Armchair with lamp, letter box with moth | 5; 7 |
| Witness chair, gavel | 39, 42; 25, 34, 42 |
| Notice, ivy, watering can, cage on a rope, mallet | 23, 24, 32; 33, 34, 35; 35; 43, 44; 45, 46 |
| Half castle, patio with garden chair, pale patch in the grass | 45, 46; 48; 49 |

# Who builds what
## Step 1, once for everybody (three files, one owner each, then frozen)
1. **Team A, `src/castle_base.py`:** the clock (word times from `words.json`, easing, blending of poses and faces), the list of pictures, one render command for all teams (picture number in, frames out, held frames copied), the yard in all states and both sizes, field, gate, oak door, the tower that tips.
2. **Team B, `src/castle_people.py`:** a general toy person made from the farmer, sitting pose, the two new mouths, ready-made mouths kept in memory (today every change of face builds the mouth again), council woman, judge, mother, boy.
3. **Team C, `src/castle_props.py`:** year tower (with the new red cross lamp), newt, calendar, helmet, toy castle and toy bale, binoculars, dust.

Before step 2, one still of each new person and prop next to the farmer goes to a viewer who did not build it. Another check in step 1: compare farmer, council woman and judge with press photos of the real case; if one of them looks alike, change hair, beard or glasses.

## Step 2, the pictures
| Team | Pictures | Count | New frames | Own file | Builds alone |
|---|---|---|---|---|---|
| Opening, finished | 1, 2, 3, 4 | 4 | 177 | `src/castle_shots_open.py` | sign, lane, falling front, giant: all there |
| A: straw | 8, 9, 10, 11, 12, 13, 14, 15, 18, 19, 20, 21, 22, 30, 31 | 15 | 335 | `src/castle_shots_a.py` | doll's house, turf lumps, socks, thought cloud, falling bales. Few props, but the hardest movement (8, 11, 20) |
| B: rooms | 5, 6, 7, 16, 17, 25, 26, 27, 28, 29, 36, 37, 38, 39, 42 | 15 | 394 | `src/castle_shots_b.py` | court, living room, field furniture, letter box, witness chair, gavel, bat. Fewest pictures, most sets |
| C: council | 23, 24, 32, 33, 34, 35, 40, 41, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52 | 18 | 495 | `src/castle_shots_c.py` | notice, clipboard with order, ivy, watering can, cage, mallet, half castle, patio, pale patch. Many pictures, sets mostly exist |

- A team writes only in its own file and its own folder `out/castle/a`, `b` or `c`. If something in the three common files must change, the owner changes it, nobody else.
- Captions, extra text, sound and the final cut are one separate job (`src/castle_finish.py`) after step 2, by whoever is free first.
- **Moving proof before step 2:** pictures 1 to 4 (done and judged finished on 26 December), and the new ruling before the court is built: 13, 14, 15, 18, 19, 24, 26, 27, 28, 29 as rough moving pictures after the finished picture 4, with only the tower, the straw and the judge's face finished. Show them silent to somebody who does not know the story and ask three things: what does he win after four years, what happens if he does not, and WHY did he lose? The first test failed only on the last question.

# Camera check
Every camera drawn as a box picture with the real sizes from the code (tower, bales, castle, heads), 26 December. "Alike" = less than 20 degrees apart in side AND less than 12 degrees in tilt AND main face less than 1.5 times bigger or smaller. "Flat" = less than 12 degrees off straight in front and tilted at most 12.

| What was wrong before | Pictures | Now |
|---|---|---|
| Runs of flat front views | 1, 2 | 1 from the right, 2 from the left (code) |
| | 5, 6, 7, 8 | left low, right low, left close, left from the ground |
| | 20, 21, 22 | front from the ground, left from above, left close from below |
| | 31, 32 | front very close, left low |
| | 34, 35 | front close, left low |
| | 39, 40 | left from below, right low |
| | 46, 47 | right low, left close |
| | 51, 52 | right low, front close |
| Flat, but alone | 10, 13, 24, 43 | left from below, right low, left low, left from below |
| A third or more bare ground | 5 (58 %), 9 (60 %), 11 (34 %), 48 (68 %), 49 (34 %) | 29, 32, 31, 29 and 24 % |

Result (from picture 4 on; 1 to 3 were rebuilt after this check): no two neighbours alike, no picture above a third bare ground. Measured from the code of the finished opening: 1 to 2 changes side by 20 degrees, 3 to 4 changes tilt by 12 and his face from 13 to 10 % of the height, but **2 to 3 is alike by this rule** (4 degrees, 1 degree, same size); what makes that cut clear is the content, the lane, the woman and him in the middle with his arms out. The straight views that are left on purpose stand alone or beside the opposite side of the room: 16, 17, 28, 31, 34, 49, 52. Faces, bale, tick and cross lie in the top two thirds and left of the right 15 %; the START step and the red cross touch the upper edge of the caption zone in 13, 14, 15, 18, 28 and 29 (the middle of the cross at 62 to 65 %), so the caption in these six must not be higher than 71 %. In 24 the cross is dark and half under the caption, which is fine. Checked a second time by somebody else with the cross lamp drawn: 15, 18, 26, 27 and 28 look lower now, because in 18 the caption lay on the cross, in 15 his leg did, and in 27 the toy bale lay under TikTok's own text.

# Still open
- Sizes were tested with boxes, not with finished figures. Tightest: the newt in 40 and 41 stands just above the caption, the judge's face in 28 is an eighth of the picture high, and in 37 his arms cover half of the toy castle.
- **The new ruling has not been shown to anybody.** Reading only the pictures, a second checker got: he hides it for four years, wins, a judge takes the straw away, he loses everything and starts again. What is still weak: that taking the straw down WAS building work hangs on the helmet in 27 alone; without it one thinks the judge simply does not like the hiding. So 27 must not be dropped. If the silent test fails on this, put the same yellow helmet on the toy castle in 28 as well and take it off with the last bale.
- The red cross lamp, the thought cloud and the clipboard are not in the code yet (the cross sign is, since picture 4). The old test views 13 to 29 in `castle_props.py` show the plan before this change.
- **Render time:** 12 to 18 s a frame was measured on pictures 1 to 4. Not measured: the straw up to the battlements and the court. Three teams share the same 4 processors.
