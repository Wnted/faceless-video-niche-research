# Castle in a haystack: every picture
**26 December 2026.** Final picture plan: 52 pictures, 0.00 to 65.50 s, 1,965 frames at 30 a second. Times come from `scripts/castle/words.json` (the re-recorded voice). Look: `docs/castle-guide.md`. Kit: `src/castle_b_kit.py`. Every camera below was tested as a rough box drawing (no finished picture yet): faces and jokes land in the top 60 %, left of the right 15 %. Move the camera only if that stays true. **This file is now the master** (changed by hand after a second reader; the script that first wrote it must not be run again). The box drawings: `docs/img/castle-board.jpg` (red lines = edge of the safe area, white frame = spoken caption; place of things only, not the look).

## The story with the sound off
A man shoves straw in front of a castle and freezes. A council woman walks by, he ducks. Before that he had an armchair in a field. He builds a castle, buries it in straw and plants a fairground tower: four YEARS up, and the plate on top says it STAYS. The little castle climbs, the bell rings, he chokes it. The straw comes down, the woman looks up. A judge lifts the last toy bale and puts it down: STAYS goes dark and the little castle falls back to START. Calendar, newt, a cage that only hangs there, dust, an empty field. He nods: nobody can see it.

## Rules for all pictures
- **One move, then hold.** The number "move ends at" is the last frame that must be rendered new. After it the frame is held, with a slow push of at most 3 % made afterwards on the finished frame. Pictures 5, 31 and 49 get no push at all. A thing that falls because of the move (the lamp in 28, the tomato in 22) belongs to the move. So 1,280 frames are rendered instead of 1,965: 8.9 hours at the limit of 25 seconds a frame, twice that at the 50 seconds last measured.
- **Cuts** lie on the first frame of a spoken word. Two exceptions on purpose: picture 8 starts 0.16 s early in the pause (the castle needs the time) and picture 49 starts 0.23 s early in the pause, so the ground is empty before "So now nobody can see his castle".
- **Spoken captions** stay at 71 % of the height, never before the word is said. The swear word is written F*CK ALL, as in the bank video. Extra text sits at 10 to 11 % of the height and only where a picture below says so.
- **First 3 seconds:** no text except the spoken captions, no paper, no clipboard.
- **Bottom of the picture:** never bare. In every wide yard or field picture something real lies close to the lens: a bale, daisies, long grass, the pitchfork, the gate. Nothing important in it.
- **Light:** the sun of picture 1 in every outdoor picture. The court and the living room are daylight rooms: cream walls, pale oak, tall windows with blue sky. No dark brown.
- **People:** toy people, invented faces. Nobody moves his lips: only the narrator talks. The same toy judge stands for all the courts and wears no real coat of arms; the council vest carries no real council name.
- **Cannon:** points right, up over the hedge, at empty sky. It never fires, never smokes, nobody stands in front of it.
- **Cage:** always empty, always hanging. Never film him through its bars, or it looks as if he sat in it.
- **Newt:** as tall as a cat (0.42 m), bow tie, dead serious. It is first seen in picture 39 and never before. It wears the bow tie in every picture, so it is always the witness from court and never a real newt found on the farm.

## The one device: the year tower
A red fairground board, 2.6 m high and 0.6 m wide: START at the bottom (0.45), then 1, 2, 3 and 4 YEARS (at 1.9), a white top plate from 2.25 to 2.55 with STAYS and a tick, a bell above. Without the word STAYS nobody can know with the sound off what four years win. A small castle slides up the middle. Learn it (13, 14, 15), win it (18, 19, 24), lose it (28, 29). Plate and tick are dark in 13, 14 and 18, lit in 15 (his dream), 19 and 24, and go out in 28. The ruling is one gesture: the last toy bale lands on the table, STAYS goes out, the little castle falls to START. That is exactly the judge's point: with the straw gone the build is only just finished, so the four years have only just started.

## Where things stand (metres, x right, y away from us, z up)
- `cam`, `aim` and `lens` go straight into `K.camera(cam, aim, lens)`. Height seen at distance D is D x 36 / lens. Farmer 2.1 m to the cap, middle of the face at 1.74 (sitting 1.42). Council woman: face at 1.9.
- **YARD near** = castle and wall exactly as in picture 1 (castle front at y = 0, wall at y = -0.70, four rows). **YARD wide** = the same castle 1.45 times as big, wall at y = -1.1 with five rows, so that the castle towers over him in the far pictures.
- **GATE**: white five-bar gate at y = 0, road and hedge behind it. **FIELD**: same grass, hedge, trees and clouds as the yard, no castle.
- **COURT**: bench from y = 0 to 0.4, its edge at 2.2, the judge's face at 2.8. Table in front at y = -1.6, top at 0.85. Witness chair at (-1.1, -1.0) with the seat at 1.0. The farmer stands at y = -2.6. **ROOM**: window wall at y = 0, sofa at y = -2.2 facing the window.
- "Left" and "right" in the pictures are the viewer's.

## Lines 1 and 2: the question
### 1. 0.00 to 1.36 (41 frames, move ends at 1.05) "Why would you build a castle,"
- **In it:** The first frame as `src/castle_b_still.py` makes it (its repair is still being judged; if the winner has another camera, use that one here and in 49): straw wall with turrets, flag and cannon sticking out on top, one lit window left, the farmer caught with the last bale in his arms.
- **Camera:** full, front, low. 3.8 m away, 0.95 m high, straight in front, level. `cam (-0.14, -5.72, 0.95) aim (0.19, -1.5, 1) lens 34`
- **Move:** He shoves the bale into the last hole. It is home at 1.00 and the yellow window light is gone. Then hold on his eyes.
- **Face:** caught: eyes on us, lids .16, one drop of sweat, mouth flat
- **Sound:** straw crunch from frame 1, soft thud at 1.00
- **Needs:** YARD hidden, near; farmer, castle, straw wall, cannon. Team A

### 2. 1.36 to 2.89 (46 frames, move ends at 1.95) "and then hide it in a haystack?"
- **In it:** The whole thing at once: a gold straw box, and above it two stone turrets, chimney, cannon and red flag that fool nobody. He is small in front of it.
- **Camera:** wide, front, eye height. 6.3 m away, 1.7 m high, straight in front, level. `cam (0.25, -7.9, 1.7) aim (0.3, -0.9, 2) lens 34`
- **Move:** He drops one elbow on the straw and crosses his boots, very casual.
- **Face:** smile, lids .3, eyes slide to the left
- **Sound:** boot scuff, two notes of innocent whistling
- **Needs:** YARD hidden, wide; farmer, castle, straw wall, cannon. Team A

### 3. 2.89 to 4.45 (47 frames, move ends at 3.95) "Because if the council sees it,"
- **In it:** We are behind his back. He crouches behind three rows of bales. Beyond the gate a tall woman in a yellow council vest walks along the road, eating a sandwich.
- **Camera:** medium, behind him, eye height. 5.7 m away, 2.05 m high, from behind, looking down 7 degrees. `cam (-0.15, -5.7, 2.05) aim (-0.02, 0.3, 1.27) lens 44`
- **Move:** Her head turns towards us, his cap sinks behind the straw.
- **Face:** back of the head only; officer: brows up, curious
- **Sound:** her steps on gravel, quick rustle at 3.87
- **On screen:** TRUE STORY, small, 3.10 to 4.45, at 10 % of the height
- **Needs:** GATE; farmer, officer, sandwich, gate, straw wall. Team A

### 4. 4.45 to 5.91 (43 frames, move ends at 5.65) "they can make you tear it down."
- **In it:** What he is afraid of: the same woman as big as a house, standing behind the open castle and bending over it. That she is a giant tells you it is in his head.
- **Camera:** very wide, front, very low. 10.0 m away, 0.9 m high, straight in front, looking up 14 degrees. `cam (0.1, -7.6, 0.9) aim (0, 0, 2.75) lens 30`
- **Move:** One finger flicks the left tower. It breaks off and tips out of the picture to the left (5.12 to 5.60).
- **Face:** farmer not in it; officer bored, lids .4, mouth flat
- **Sound:** riser, stone crack at 5.20, boom at 5.55
- **Needs:** YARD open, near; officer, castle, tipping tower. Team B

## Line 3: no house
### 5. 5.91 to 7.56 (50 frames, move ends at 6.75) "England, early 2000s."
- **In it:** Same field, years earlier, nothing on it. In the middle of the grass: an armchair and a standing lamp. He sits there as if he were indoors. Daisies and tall grass close to the lens fill the bottom.
- **Camera:** wide, front, high. 9.6 m away, 2.6 m high, straight in front, looking down 12 degrees. `cam (0.2, -9.4, 2.6) aim (-0.05, 0, 0.55) lens 62`
- **Move:** He pulls the cord and the lamp goes on, in full sunshine.
- **Face:** content, small smile, lids .3
- **Sound:** birds, one sheep far off, lamp click at 6.70
- **On screen:** ENGLAND from 5.91, EARLY 2000s from 6.36, to 7.56, at 10 %. No spoken caption in this picture: it would say the same words twice
- **Needs:** FIELD; farmer, field furniture. Team B

### 6. 7.56 to 8.91 (40 frames, move ends at 8.35) "This farmer wants a house,"
- **In it:** The oak door of the castle (the same model as in 23) in a plain frame with a doormat, standing alone on the lawn. No walls, no house, only meadow left and right of it.
- **Camera:** full, front, low. 6.2 m away, 1 m high, straight in front, level. `cam (0.25, -5.6, 1) aim (0, 0, 1.15) lens 40`
- **Move:** The door swings open and there he stands behind it, proud, as if welcoming guests.
- **Face:** big proud smile, brows up
- **Sound:** door creak, ding-dong at 8.41 on 'house'
- **Needs:** FIELD; farmer, castle door in a plain frame. Team B

### 7. 8.91 to 10.10 (36 frames, move ends at 9.75) "but he hasn't got permission."
- **In it:** He bends down to a letter box on a post. On its side is painted PERMISSION. It is empty.
- **Camera:** close, three-quarter, eye height. 3.1 m away, 1.65 m high, straight in front, looking down 4 degrees. `cam (0.35, -3, 1.65) aim (-0.05, 0, 1.42) lens 40`
- **Move:** He opens the lid and one moth flies out, up past his nose.
- **Face:** hope, then flat: brow drops, mouth sad at 9.63
- **Sound:** tin lid squeak, tiny flutter, one flat 'dunk'
- **On screen:** PERMISSION, painted on the box
- **Needs:** FIELD; farmer, letter box, moth. Team B

## Line 4: the castle disappears
### 8. 10.10 to 10.93 (25 frames, move ends at 10.80) "So he builds a"
- **In it:** The castle bursts up out of the lawn in lumps of turf: left tower, right tower, gable, each a beat apart. He stands in front with his arms out like a conductor.
- **Camera:** wide, front, very low. 5.9 m away, 0.5 m high, straight in front, looking up 11 degrees. `cam (0, -8.4, 0.5) aim (0, 0, 2.2) lens 32`
- **Move:** Towers and gable shoot up out of the ground (three pops, done at 10.75).
- **Face:** wide eyes, smile
- **Sound:** rumble, three stone pops at 10.20, 10.40, 10.60
- **Needs:** YARD open, wide; farmer, castle, turf lumps. Team A

### 9. 10.93 to 12.16 (37 frames, move ends at 11.55) "four-bedroom castle,"
- **In it:** From above: the roof comes off like the lid of a box. Under it four rooms, each with nothing but one bed (one bed copied four times, four strong colours). He lies in the near left one in his cap, blanket up to his chin.
- **Camera:** wide, straight down at 60 degrees. 6.7 m away, 6.6 m high, straight in front, looking down 59 degrees. `cam (0.2, -2.9, 6.6) aim (0.05, 0.75, 0.6) lens 38`
- **Move:** The roof lifts up and off to the left.
- **Face:** caught in bed: eyes on us, lids .16 (his standing figure laid flat, only head and boots show)
- **Sound:** cork pop, then four quick ticks, one for each bed
- **Needs:** ROOMS (doll's house); farmer, castle, four rooms. Team A

### 10. 12.16 to 12.95 (23 frames, move ends at 12.60) "with a cannon,"
- **In it:** On top of the left tower: a real cannon used as a clothes line. Three big striped socks already hang on the barrel, which points at empty sky to the right.
- **Camera:** medium, front, level with the tower top. 3.9 m away, 3.55 m high, straight in front, looking down 4 degrees. `cam (-0.55, -3.6, 3.55) aim (-0.55, 0, 3.3) lens 38`
- **Move:** He lets go of the third sock on 'cannon' (12.37) and it drips. The socks hang from the first frame: there is no time to hang one up.
- **Face:** busy, tongue-in-cheek smile, lids .3
- **Sound:** wet slap, two drips. No bang, ever
- **Needs:** YARD open, near; farmer, cannon, castle, socks. Team A

### 11. 12.95 to 14.10 (35 frames, move ends at 14.00) "and stacks straw bales"
- **In it:** Bales rain from the sky and stack themselves in front of the castle, row on row. He stands left with his arms up, waving them in like a man parking aeroplanes.
- **Camera:** wide, three-quarter right, high. 8.1 m away, 4.9 m high, 29 degrees to the right, looking down 25 degrees. `cam (3.7, -7.9, 4.9) aim (-0.25, -0.8, 1.15) lens 34`
- **Move:** Four rows land, one on each beat, at 13.07, 13.43, 13.72 and 13.95. Each row is ONE object that drops and squashes a little, no single bales and no simulation.
- **Face:** grimace, eyes up
- **Sound:** four straw thuds, each a little higher
- **Needs:** YARD hidden, wide; farmer, castle, straw wall. Team A

### 12. 14.10 to 15.39 (39 frames, move ends at 15.10) "until nobody can see it."
- **In it:** The view from the road: green field, hedge, and one enormous haystack with a flag on it. Nobody would call it subtle.
- **Camera:** very wide, three-quarter left, high over the gate. 14.0 m away, 4 m high, 21 degrees to the left, looking down 9 degrees. `cam (-4.6, -12.5, 4) aim (0.25, 0, 1.9) lens 44`
- **Move:** His arm comes up from behind the straw and pulls the flag down. At 14.93 it springs back up by itself.
- **Face:** only cap and arm
- **Sound:** squeaky pulley down, 'boing' at 14.93
- **Needs:** YARD hidden, wide; farmer, castle, straw wall, gate. Team A

## Line 5: the rule
### 13. 15.39 to 16.66 (38 frames, move ends at 16.15) "He thinks there's a rule:"
- **In it:** He plants a fairground tower on the lawn: a red board with START at the bottom, the steps 1, 2, 3 and 4 YEARS above, a top plate STAYS with a tick (both still dark) and a bell. A small castle sits on START.
- **Camera:** full, front, low. 4.9 m away, 0.9 m high, straight in front, level. `cam (-0.15, -6.6, 0.9) aim (0, -1.8, 1.15) lens 36`
- **Move:** One stamp with his boot sets the board into the ground at 16.08.
- **Face:** sly smile, one brow up, lids .35
- **Sound:** wood knock, small bell shiver
- **On screen:** START, 1, 2, 3, 4 YEARS, STAYS, painted on the board
- **Needs:** YARD hidden, near; farmer, year tower, straw wall. Team A

### 14. 16.66 to 18.33 (50 frames, move ends at 17.85) "four years without anyone objecting,"
- **In it:** Close on the tower with his face beside it, so everybody learns how it works: up four steps and you win.
- **Camera:** close, three-quarter left, eye height. 3.2 m away, 1.75 m high, 24 degrees to the left, looking down 9 degrees. `cam (-1.4, -5, 1.75) aim (0.05, -1.8, 1.22) lens 38`
- **Move:** His finger runs up past 1, 2, 3, 4 and ends on his lips at 17.78: ssh. The little castle does not move yet.
- **Face:** whispering 'oh' mouth, eyes left and right
- **Sound:** four rising ticks, 'ssh'
- **Needs:** YARD hidden, near; farmer, year tower, straw wall. Team A

### 15. 18.33 to 19.18 (25 frames, move ends at 18.80) "and it can stay."
- **In it:** Close on the top of the tower. He hugs it with his cheek pressed flat against the board, like a man with a teddy bear. Beside his face the top plate: STAYS, with the green tick.
- **Camera:** close, three-quarter left, eye height. 2.7 m away, 1.85 m high, 24 degrees to the left, level. `cam (-1, -4.35, 1.85) aim (0.1, -1.8, 1.95) lens 44`
- **Move:** He squeezes, and on 'stay' (18.71) the plate and the tick light up green. This is what he wants to win.
- **Face:** eyes shut (lids 1), blissful smile
- **Sound:** wood creak, soft bell ding at 18.71
- **On screen:** STAYS, painted on the top plate
- **Needs:** YARD hidden, near; farmer, year tower, straw wall. Team A

## Line 6: lovely view
### 16. 19.18 to 20.44 (38 frames, move ends at 19.80) "His family moves in."
- **In it:** Bright living room inside the castle: one cream wall and a red sofa, nothing else. We look out from the window side. Mother, a boy with binoculars in his hands, the farmer between them.
- **Camera:** full, front, eye height. 4.3 m away, 1.45 m high, from the window side, looking back, looking down 6 degrees. `cam (0.1, 2.2, 1.45) aim (0, -2.2, 1) lens 34`
- **Move:** All three drop onto the sofa together and bounce once.
- **Face:** three proud smiles, all eyes on us (on the window)
- **Sound:** sofa 'poff'
- **Needs:** ROOM; farmer, mother, boy, binoculars, living room. Team B

### 17. 20.44 to 21.49 (32 frames, move ends at 20.80) "Lovely view."
- **In it:** From behind the sofa: three heads in a row (the boy stands on the seat) and the big window with its curtains shut. Behind them it is packed solid with straw, right up to the glass.
- **Camera:** medium, from behind them, eye height. 5.8 m away, 2.1 m high, from behind, looking down 6 degrees. `cam (0.05, -5.8, 2.1) aim (0, 0, 1.45) lens 44`
- **Move:** The curtains sweep open (20.60 to 20.80), so the straw is there exactly on 'view' (20.79). Nothing else moves. Hold.
- **Face:** no faces: only three heads that do not move
- **Sound:** curtain rings, then nothing at all
- **Needs:** ROOM; farmer, mother, boy, living room. Team B

## Line 7: down come the bales
### 18. 21.49 to 22.34 (25 frames, move ends at 22.05) "About four years,"
- **In it:** The year tower by the straw wall in time-lapse: one long shadow sweeps across the lawn, the straw goes from yellow to pale (`old` in `bale_wall`). No flickering days and nights: four in half a second would strobe.
- **Camera:** full, three-quarter left, low. 5.2 m away, 0.8 m high, 20 degrees to the left, looking up 5 degrees. `cam (-1.7, -6.4, 0.8) aim (0, -1.8, 1.2) lens 36`
- **Move:** The little castle climbs START, 1, 2, 3, 4 and arrives on 'years' (22.01). The steps light up green behind it. Then hold: the bell comes in 19.
- **Face:** he stands frozen with folded arms and a smile, only his shadow moves
- **Sound:** four rising clicks
- **Needs:** YARD hidden, near; farmer, year tower, straw wall. Team A

### 19. 22.34 to 23.11 (23 frames, move ends at 22.65) "not a word,"
- **In it:** Closer, his face beside the top of the tower. The bell rings: he has won, plate and tick light up green. But the bell is loud, and nobody may hear it.
- **Camera:** close, three-quarter right, eye height. 3.0 m away, 2 m high, 14 degrees to the right, level. `cam (0.75, -4.7, 2) aim (0.08, -1.8, 1.95) lens 41`
- **Move:** The bell rings at 22.42, and on 'word' (22.59) his hand is clamped over it. Hold.
- **Face:** eyes wide to us, lids .1, whispering 'oh' mouth
- **Sound:** DING, choked off at 22.59, then silence
- **On screen:** STAYS lit, painted on the top plate
- **Needs:** YARD hidden, near; farmer, year tower, straw wall. Team A

### 20. 23.11 to 24.45 (41 frames, move ends at 24.30) "so down come the bales."
- **In it:** We lie in the grass under the wall. He tugs one bottom bale out, whistling, and the entire wall comes over towards us.
- **Camera:** wide, front, on the ground. 5.4 m away, 0.4 m high, straight in front, looking up 12 degrees. `cam (0, -6, 0.4) aim (-0.05, -1, 1.45) lens 30`
- **Move:** The wall topples as about 20 whole bales, moved by hand-set curves (no simulation), and stops just before the lens (23.35 to 24.20). Some loose straws float.
- **Face:** smile, then 'oh' at 23.6
- **Sound:** straw creak, six soft thuds, gust
- **Needs:** YARD opening, wide; farmer, straw wall, falling bales, castle. Team A

## Line 8: the council looks up
### 21. 24.45 to 25.48 (30 frames, move ends at 24.95) "And that's how the council"
- **In it:** The castle bare in full sun for the first time since the straw went up: both towers, beams, chimney, cannon, flag. Bales lie all over the lawn.
- **Camera:** wide, three-quarter right, low. 6.1 m away, 0.7 m high, 10 degrees to the right, looking up 9 degrees. `cam (1.5, -8.6, 0.7) aim (0, 0, 2.15) lens 33`
- **Move:** He throws both arms wide: ta-da.
- **Face:** widest smile, brows up
- **Sound:** small fanfare, two notes
- **Needs:** YARD open, wide; farmer, castle, cannon, loose bales. Team A

### 22. 25.48 to 26.82 (41 frames, move ends at 26.25) "learns it has a castle."
- **In it:** The council woman at the gate, sandwich halfway to her open mouth, frozen.
- **Camera:** close, front, eye height. 3.1 m away, 1.9 m high, straight in front, looking down 4 degrees. `cam (0.1, -2.6, 1.9) aim (0, 0.5, 1.68) lens 42`
- **Move:** Only her eyes travel up, up, up. On 'castle' (26.05) a slice of tomato slides out of the sandwich. Hold.
- **Face:** officer: eyes huge, mouth 'oh'
- **Sound:** music stops at 25.75, 'plop' at 26.15
- **Needs:** GATE; officer, sandwich, gate. Team A

## Line 9: too late
### 23. 26.82 to 27.80 (29 frames, move ends at 27.40) "They want it gone."
- **In it:** The oak castle door over her yellow shoulder.
- **Camera:** medium, over her shoulder, eye height. 3.7 m away, 2.15 m high, 13 degrees to the right, looking down 11 degrees. `cam (0.75, -3.7, 2.15) aim (-0.05, -0.1, 1.42) lens 42`
- **Move:** She slaps a red notice on the door on 'gone' (27.27). The whole castle shivers once.
- **Face:** not in it; officer seen from behind
- **Sound:** paper slap, one roof tile falls: 'tock'
- **On screen:** DEMOLISH, printed on the notice, the word 0.5 m wide
- **Needs:** YARD open, near; officer, castle, castle door, notice. Team C

### 24. 27.80 to 29.87 (62 frames, move ends at 29.10) "He says too late, it's been four years."
- **In it:** Two against each other on the lawn: she left with folded arms, he right. Between them there is a gap.
- **Camera:** full, front, eye height. 5.4 m away, 1.35 m high, straight in front, level. `cam (0.12, -7, 1.35) aim (0.12, -1.7, 1.15) lens 36`
- **Move:** He bangs the year tower down into the gap on 'late' (28.35), little castle on 4, all steps green. On 'four' (29.00) bell, plate and tick light up.
- **Face:** farmer: smug smile, lids .45. Officer looks from the tower to him
- **Sound:** wood thump, DING at 29.00
- **Needs:** YARD open, wide; farmer, officer, year tower, castle, notice. Team C

## Line 10: the ruling
### 25. 29.87 to 30.69 (25 frames, move ends at 30.45) "But a judge says"
- **In it:** Bright courtroom, tall windows, blue sky outside. The bench is pale oak and far too high, the judge in white wig and red robe peers down over the edge like an owl.
- **Camera:** medium, front, very low. 4.4 m away, 1.25 m high, straight in front, looking up 17 degrees. `cam (0.25, -3.9, 1.25) aim (0.05, 0.3, 2.5) lens 50`
- **Move:** The judge leans forward over the edge.
- **Face:** judge: lids .4, brows down, mouth flat
- **Sound:** wood creak, one cough in the room
- **Needs:** COURT; judge, courtroom. Team B

### 26. 30.69 to 31.74 (31 frames, move ends at 31.65) "taking down the straw"
- **In it:** On the table in front of the bench: a toy of his castle with one last toy bale leaning on its door.
- **Camera:** close, three-quarter left, table height. 2.4 m away, 1.45 m high, 33 degrees to the left, looking down 8 degrees. `cam (-1.3, -3.6, 1.45) aim (0, -1.6, 1.1) lens 46`
- **Move:** A big hand in a red sleeve comes down, takes the little bale between two fingers and lifts it (31.04 to 31.60).
- **Face:** not in it
- **Sound:** tiny straw rustle, 'plip' as it lets go
- **Needs:** COURT; judge's arm, toy castle, toy bale, courtroom. Team B

### 27. 31.74 to 32.81 (32 frames, move ends at 32.15) "was part of the build."
- **In it:** The farmer's face, the bright court behind him. He does not follow yet.
- **Camera:** close, front, eye height. 2.5 m away, 1.95 m high, from the bench side, looking back, looking down 8 degrees. `cam (0, -0.2, 1.95) aim (0, -2.7, 1.62) lens 40`
- **Move:** A yellow builder's helmet drops onto his cap on 'part' (31.92) and he is officially a builder: moving straw was building.
- **Face:** flat; at the hit the eyes go up to the helmet
- **Sound:** plastic 'bonk'
- **Needs:** COURT; farmer, builder's helmet, courtroom. Team B

### 28. 32.81 to 34.27 (44 frames, move ends at 33.55) "So it's only just finished,"
- **In it:** Table from above. Behind it stands the year tower, still all green, STAYS lit. Cause and effect are in ONE picture.
- **Camera:** medium, three-quarter right, high. 3.6 m away, 2.9 m high, 26 degrees to the right, looking down 25 degrees. `cam (1.45, -4.6, 2.9) aim (-0.12, -1.4, 1.2) lens 34`
- **Move:** The hand puts the last toy bale down on the table on 'just' (33.39). At that very knock STAYS and the tick go out. Nothing else happens: the eye must be on the plate.
- **Face:** not in it
- **Sound:** knock at 33.39, lamp 'tink' off
- **On screen:** STAYS goes dark, painted on the top plate
- **Needs:** COURT; judge's arm, toy castle, toy bale, year tower, courtroom. Team B

### 29. 34.27 to 36.25 (60 frames, move ends at 35.85) "and the four years have only just started."
- **In it:** The year tower big on the right, he on the left beside it in his helmet.
- **Camera:** full, front, eye height. 4.3 m away, 1.45 m high, from the bench side, looking back, looking down 4 degrees. `cam (0.05, 1.7, 1.45) aim (0.05, -2.5, 1.12) lens 38`
- **Move:** The little castle trembles on 4, lets go on 'only' (35.14) and falls 4, 3, 2, 1 to START, where it lands on 'started' (35.57). Every step goes dark as it passes; START lights up red. Hold to the end.
- **Face:** smile stays, eyes follow the fall down, then the mouth goes sad at 35.75
- **Sound:** squeak, four falling clicks, thud, bell drops half a tone
- **On screen:** START, painted, lights up red at 35.57
- **Needs:** COURT; farmer, builder's helmet, year tower, courtroom. Team B

## Line 11: worth nothing
### 30. 36.25 to 37.57 (39 frames, move ends at 37.20) "So all that hiding is worth"
- **In it:** From above: the bare castle, and in front of it all the fallen straw (existing heaps and loose bales pushed together, no new lake). He stands in it to his knees.
- **Camera:** wide, three-quarter right, high. 6.7 m away, 5.2 m high, 16 degrees to the right, looking down 30 degrees. `cam (2, -9, 5.2) aim (0, -1.9, 0.9) lens 42`
- **Move:** He flings one armful of straw into the air and it comes down on his cap.
- **Face:** sad, mouth flat
- **Sound:** straw rustle, a crow
- **Needs:** YARD open, wide; farmer, castle, loose bales. Team A

### 31. 37.57 to 38.76 (36 frames, move ends at 38.55) "exactly fuck all,"
- **In it:** His face fills the picture. Blue sky behind.
- **Camera:** very close, front, eye height. 1.5 m away, 1.78 m high, straight in front, looking down 8 degrees. `cam (0, -4.6, 1.78) aim (0, -3.1, 1.56) lens 50`
- **Move:** Nothing moves. One slow blink at 38.45. Up to the blink it is one single frame, copied. The music is gone.
- **Face:** completely flat, lids .25, eyes on us
- **Sound:** silence, the blink is a soft 'tik'
- **Needs:** YARD open, near; farmer. Team A

### 32. 38.76 to 40.11 (40 frames, move ends at 39.95) "and he still won't budge."
- **In it:** He sits on the castle doorstep with folded arms. The council woman pushes him with both hands from the left and gets nowhere.
- **Camera:** full, front, low. 5.3 m away, 0.9 m high, straight in front, level. `cam (-0.2, -6.1, 0.9) aim (-0.18, -0.8, 1.05) lens 46`
- **Move:** Her shoes slide backwards through the grass; he does not move a millimetre.
- **Face:** farmer: lids .45, mouth flat, eyes on us. Officer: grimace
- **Sound:** shoe squeak in three tugs
- **Needs:** YARD open, near; farmer, officer, castle, castle door. Team C

## Line 12: June
### 33. 40.11 to 41.36 (38 frames, move ends at 41.20) "Years later a court gives him"
- **In it:** Years later: same doorstep, same folded arms. Nobody else.
- **Camera:** medium, three-quarter right, eye height. 3.6 m away, 1.6 m high, 27 degrees to the right, looking down 5 degrees. `cam (1.7, -4, 1.6) aim (0.05, -0.7, 1.28) lens 38`
- **Move:** Ivy grows over the door frame, his arms and his cap in one second (ready-made shoots that are uncovered along their length; the castle walls stay clean). The last shoot curls round the button of his cap.
- **Face:** unchanged, lids .45; one blink at the end
- **Sound:** leaf rustle that rises and stops dead
- **Needs:** YARD open, near; farmer, castle, castle door, ivy. Team C

### 34. 41.36 to 42.20 (25 frames, move ends at 41.80) "until June."
- **In it:** The ivy-covered door fills the picture.
- **Camera:** close, straight on, eye height. 2.4 m away, 1.8 m high, straight in front, looking down 6 degrees. `cam (-0.35, -2.5, 1.8) aim (-0.12, -0.1, 1.55) lens 40`
- **Move:** A calendar page is slapped onto it by the red sleeve on 'June' (41.69): a red ring round one day.
- **Face:** not in it
- **Sound:** paper slap, one tack: 'tok'
- **On screen:** JUNE, printed 0.5 m wide, day 24 ringed (court date 24 June 2015)
- **Needs:** YARD open, near; judge's arm, calendar, castle door, ivy. Team C

### 35. 42.20 to 43.42 (37 frames, move ends at 42.95) "June goes by."
- **In it:** The door with the calendar in the middle. He waters the ivy: it is the next thing to hide behind. Castle whole and healthy.
- **Camera:** wide, front, eye height. 7.1 m away, 1.6 m high, straight in front, level. `cam (0.4, -7.2, 1.6) aim (-0.05, -0.5, 1.45) lens 40`
- **Move:** Wind tears JUNE off and it flies out past the lens to the left. Under it: JULY.
- **Face:** whistling 'oh', eyes follow the page, body does not
- **Sound:** gust, paper flutter, trickle of water
- **On screen:** JUNE, then JULY, printed
- **Needs:** YARD open, near; farmer, calendar, castle, castle door, ivy, watering can. Team C

## Line 13: bats and newts
### 36. 43.42 to 44.40 (29 frames, move ends at 44.30) "Then he tells a judge"
- **In it:** Court again, from behind the big white wig: far below stands the farmer, one finger already in the air. There is something under his cap.
- **Camera:** wide, over the judge's shoulder, very high. 5.6 m away, 4.1 m high, from the bench side, looking back, looking down 30 degrees. `cam (0.75, 2.3, 4.1) aim (0, -2.6, 1.2) lens 39`
- **Move:** On 'judge' (44.12) his cap hops by itself, once. He pretends nothing happened. (Picture 38 shows why.)
- **Face:** very serious, brows down
- **Sound:** chair creak, a small 'pf' under the cap
- **Needs:** COURT; farmer, judge, courtroom. Team B

### 37. 44.40 to 45.58 (35 frames, move ends at 45.10) "he can't knock it down,"
- **In it:** He throws himself over the toy castle and holds it like a mother hen.
- **Camera:** medium, three-quarter right, table height. 3.4 m away, 1.45 m high, from the bench side, looking back, level. `cam (1.35, 1.1, 1.45) aim (0, -2, 1.22) lens 42`
- **Move:** He wraps both arms round the toy and pulls it to his chest.
- **Face:** brows worried, mouth sad, eyes up to the judge
- **Sound:** thump, toy stones rattle
- **Needs:** COURT; farmer, toy castle, courtroom. Team B

### 38. 45.58 to 46.86 (39 frames, move ends at 46.65) "because of protected bats"
- **In it:** His face from the side. From the peak of his cap hangs a small bat, upside down, asleep, wrapped in its wings.
- **Camera:** very close, side, eye height. 2.3 m away, 1.85 m high, from the bench side, looking back, looking down 6 degrees. `cam (-1.9, -1, 1.85) aim (0, -2.45, 1.6) lens 52`
- **Move:** The bat opens one yellow eye on 'bats' (46.51).
- **Face:** farmer squints at the bat, cross-eyed, mouth flat
- **Sound:** soft snore, 'squeak' at 46.51
- **Needs:** COURT; farmer, bat, courtroom. Team B

### 39. 46.86 to 47.92 (32 frames, move ends at 47.45) "and newts. So the"
- **In it:** The witness chair, huge and carved. In it, bolt upright, hands folded, in a tiny bow tie: a newt.
- **Camera:** medium, front, chair height. 2.2 m away, 1.4 m high, straight in front, looking down 7 degrees. `cam (-0.9, -3.2, 1.4) aim (-1.08, -1, 1.14) lens 46`
- **Move:** It clears its throat and straightens the bow tie. Hold.
- **Face:** newt: dead serious
- **Sound:** tiny 'ahem' (no word)
- **Needs:** COURT; newt, witness chair, courtroom. Team B

## Line 14: behind a newt
### 40. 47.92 to 49.15 (36 frames, move ends at 48.35) "castle is now hiding"
- **In it:** On a bale in front of the castle stands the newt with its arms spread, big in the foreground, the whole castle behind it. The farmer squats behind the newt and thinks nobody sees him.
- **Camera:** wide, front, low. 2.1 m away, 0.95 m high, straight in front, level. `cam (0.05, -6.6, 0.95) aim (0.1, -1, 0.86) lens 34`
- **Move:** The newt throws its arms out: stop.
- **Face:** newt: brave. Farmer: only eyes and cap, worried
- **Sound:** heroic drum hit, very small
- **Needs:** YARD open, near; newt, farmer, castle, one bale. Team C

### 41. 49.15 to 50.18 (31 frames, move ends at 49.62) "behind a newt."
- **In it:** Over the newt's small shoulders: the council woman's face comes down into the picture until they are nose to nose.
- **Camera:** close, from behind the newt, bale height. 2.5 m away, 1.25 m high, from behind, looking down 10 degrees. `cam (0.35, -1.9, 1.25) aim (0, -4.4, 0.8) lens 40`
- **Move:** She bends down and stops at 49.57. Nobody blinks.
- **Face:** officer: brows high, mouth flat
- **Sound:** coat rustle, cricket
- **Needs:** GATE; newt, officer, one bale, gate. Team C

## Line 15: the sentence
### 42. 50.18 to 51.62 (44 frames, move ends at 51.30) "The judge doesn't buy it."
- **In it:** The bench and the witness chair in one picture: judge high up, newt low down, staring at each other.
- **Camera:** wide, three-quarter right, low. 5.1 m away, 1.5 m high, 26 degrees to the right, level. `cam (1.7, -4.9, 1.5) aim (-0.5, -0.3, 1.35) lens 40`
- **Move:** The gavel comes down on 'buy' (50.96). The newt shoots half a metre into the air (its own height; less is not seen on a phone) and lands sitting.
- **Face:** judge: lids .5, mouth flat. Newt: eyes wide
- **Sound:** gavel knock, 'boing', small plop
- **Needs:** COURT; judge, gavel, newt, witness chair, courtroom. Team B

### 43. 51.62 to 52.87 (37 frames, move ends at 52.60) "Three months in prison,"
- **In it:** Back in the sunny yard. An EMPTY prison cage hangs from a rope that leaves the top of the picture: a sentence that is, quite literally, suspended. He stands outside, under it.
- **Camera:** wide, front, very low. 7.1 m away, 0.75 m high, straight in front, looking up 12 degrees. `cam (0.55, -9.6, 0.75) aim (0.05, -3, 2.1) lens 36`
- **Move:** The cage comes down on its rope and stops with a jerk a head above his cap on 'prison' (52.29), then swings a little.
- **Face:** looks up, brows worried, mouth 'oh'
- **Sound:** rope creak, iron clank at 52.29
- **On screen:** SUSPENDED SENTENCE, 51.62 to 54.59, yellow on black, at 11 % of the height, the size of the spoken captions
- **Needs:** YARD open, wide; farmer, cage, castle. Team C

### 44. 52.87 to 54.59 (52 frames, move ends at 54.20) "unless it's gone by next June."
- **In it:** Closer: his face left, the underside of the empty cage at the top edge. We never look at him through the bars.
- **Camera:** close, three-quarter left, eye height. 2.7 m away, 1.75 m high, 21 degrees to the left, level. `cam (-0.9, -5.7, 1.75) aim (0.12, -3.1, 1.58) lens 40`
- **Move:** A calendar page drops into the picture on a string beside his face on 'June' (54.07), the 6th ringed.
- **Face:** eyes to the cage, then to the page; swallows
- **Sound:** creak, 'zip' and paper snap at 54.07
- **On screen:** SUSPENDED SENTENCE stays. JUNE printed on the page
- **Needs:** YARD open, near; farmer, cage, calendar, castle. Team C

## Line 16: mostly down
### 45. 54.59 to 56.02 (43 frames, move ends at 55.40) "Three days before the deadline"
- **In it:** The page on a post: June, the 6th ringed in red, the 1st and 2nd crossed out. He stands beside it in the builder's helmet with a big wooden mallet on his shoulder.
- **Camera:** medium, three-quarter left, low. 4.4 m away, 1.1 m high, 27 degrees to the left, level. `cam (-1.9, -5.8, 1.1) aim (0, -2, 1.32) lens 38`
- **Move:** He crosses out the 3rd (55.20).
- **Face:** resigned, mouth sad, lids .35
- **Sound:** pencil scratch, clock tick x3
- **On screen:** JUNE and 3 DAYS LEFT, printed on the page
- **Needs:** YARD coming down; farmer, builder's helmet, mallet, calendar, half castle. Team C

### 46. 56.02 to 57.11 (32 frames, move ends at 57.00) "it's mostly down,"
- **In it:** The castle half gone: gable and right tower are heaps, one tower stands.
- **Camera:** very wide, front, low. 11.0 m away, 1.2 m high, straight in front, level. `cam (0.7, -10.6, 1.2) aim (-0.1, 0, 1.75) lens 36`
- **Move:** He taps the last tower with the mallet and it tips over to the left into round puffs of dust (56.22 to 56.90).
- **Face:** eyes shut tight, shoulders up
- **Sound:** 'tok', stone crunch, boom at 56.60
- **Needs:** YARD coming down; farmer, builder's helmet, mallet, half castle, tipping tower, dust. Team C

### 47. 57.11 to 59.31 (66 frames, move ends at 58.00) "but the council asks for another month."
- **In it:** White dust. Out of it steps the council woman, powdered white from head to toe. Only her glasses are clean.
- **Camera:** medium, front, eye height. 3.3 m away, 1.85 m high, straight in front, looking down 5 degrees. `cam (0.15, -5, 1.85) aim (0, -1.5, 1.55) lens 40`
- **Move:** She raises one finger on 'asks' (57.78). Then hold; the text arrives on 'another' (58.26).
- **Face:** officer: polite small smile, lids .3
- **Sound:** small cough, one step, soft ding at 58.26
- **On screen:** 1 MORE MONTH?, 58.26 to 59.31, at 11 % (the question mark matters: the council asked, we do not say it got it)
- **Needs:** YARD coming down; officer, dust. Team C

### 48. 59.31 to 60.35 (31 frames, move ends at 59.90) "There's still a patio."
- **In it:** The dust opens. No castle anywhere: only a neat stone patio with one garden chair, and the newt stretched out in it, bow tie and sunglasses on.
- **Camera:** wide, three-quarter right, high. 5.0 m away, 3.7 m high, 14 degrees to the right, looking down 41 degrees. `cam (1, -4.7, 3.7) aim (0, -0.65, 0.1) lens 46`
- **Move:** The dust drifts aside (59.31 to 59.85) and is gone on 'patio' (59.83). The newt does not stir.
- **Face:** newt: relaxed
- **Sound:** soft whoosh, birds come back, ice in a glass
- **Needs:** FIELD; newt, patio, garden chair, dust. Team C

## Lines 17 and 18: the plan
### 49. 60.35 to 61.84 (45 frames, move ends at 61.70) "So now nobody can see"
- **In it:** The first frame without the castle: same light, same hedge, same clouds. Nothing but grass, a paler patch where it stood, and a few straws. Empty from its first frame, a quarter second before 'So now'.
- **Camera:** wide, front, low (the EXACT camera of picture 1). 3.7 m away, 0.95 m high, straight in front, level. `cam (-0.14, -5.72, 0.95) aim (0.19, -1.5, 1) lens 34`
- **Move:** Three straws blow across the empty lawn. Nothing else. Let it be empty.
- **Face:** nobody
- **Sound:** wind, one bird, no music
- **Needs:** FIELD; pale patch. Team C

### 50. 61.84 to 62.92 (33 frames, move ends at 62.40) "his castle."
- **In it:** The council woman at the gate looks for the castle through the boy's binoculars. There is nothing, and that is the point.
- **Camera:** medium, three-quarter left, eye height. 4.7 m away, 1.75 m high, 13 degrees to the left, level. `cam (-1, -4.2, 1.75) aim (0.05, 0.4, 1.55) lens 46`
- **Move:** She lowers the binoculars on 'castle' (62.02) and smiles. No clipboard, no tick: one move.
- **Face:** officer: deeply satisfied, small smile
- **Sound:** soft ding at 62.30
- **Needs:** GATE; officer, gate, binoculars. Team C

### 51. 62.92 to 64.01 (32 frames, move ends at 63.65) "Which, to be fair, was the"
- **In it:** Where the castle stood: one straw bale. On it sit the farmer and, beside him, the newt in its bow tie.
- **Camera:** full, front, low. 4.5 m away, 1.05 m high, straight in front, level. `cam (-0.05, -5.9, 1.05) aim (0, -1.4, 0.98) lens 36`
- **Move:** Both turn their heads to us at the same moment, on 'fair' (63.43).
- **Face:** farmer: calm, lids .35
- **Sound:** one plucked note
- **Needs:** FIELD; farmer, newt, one bale. Team C

### 52. 64.01 to 65.50 (45 frames, move ends at 65.50) "plan."
- **In it:** His face, the newt's head just over his shoulder.
- **Camera:** close, front, eye height. 2.5 m away, 1.5 m high, straight in front, looking down 5 degrees. `cam (-0.05, -3.9, 1.5) aim (0.04, -1.4, 1.28) lens 46`
- **Move:** He nods once (64.10 to 64.45), holds, then takes a second bale from below the picture and pushes it into the lens (64.80 to 65.40). The only picture with two moves: the second one is the join to picture 1. The last frame is straw from edge to edge, and picture 1 starts with a bale being pushed.
- **Face:** smug smile, one brow up
- **Sound:** one dry nod 'tok', then the straw crunch that picture 1 begins with
- **Needs:** FIELD; farmer, newt, one bale. Team C

# What has to be built
"New" = not in `castle_b_kit.py` today.

## Sets
| Set | Pictures | What |
|---|---|---|
| YARD near, hidden or open | 1, 4, 10, 13, 14, 15, 18, 19, 23, 31, 32, 33, 34, 35, 40, 44 | exists; add the open state and the oak door |
| YARD wide, hidden, opening or open | 2, 8, 11, 12, 20, 21, 24, 30, 43 | the same parts, 1.45 times as big |
| YARD coming down | 45, 46, 47 | new: heaps of stone and beams, one tower left |
| FIELD | 5, 6, 7, 48, 49, 51, 52 | exists (ground, grass, countryside, sky) |
| GATE | 3, 22, 41, 50 | new: gate, road, hedge behind; also seen in 12 |
| COURT | 25, 26, 27, 28, 29, 36, 37, 38, 39, 42 | new, one room |
| ROOM | 16, 17 | new: a window wall, a plain wall and a sofa |
| Doll's house | 9 | new: a box with a cross wall and one bed copied four times, inside the battlements |

## People and animals
| Who | Pictures | Notes |
|---|---|---|
| Farmer | 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 24, 27, 29, 30, 31, 32, 33, 35, 36, 37, 38, 40, 43, 44, 45, 46, 51, 52 | exists; new: sitting pose, mouths "proud" and "smug" |
| Council woman | 3, 4, 22, 23, 24, 32, 41, 47, 50 | new: tall, thin, yellow vest over navy, round glasses, bun. Giant in 4 |
| Judge | 25, 36, 42 | new: white wig, red robe, long nose, half-shut eyes. His sleeve and hand alone: 26, 28, 34 |
| Mother, boy | 16, 17 | new: invented faces, seen for 2.3 seconds only |
| Newt | 39, 40, 41, 42, 48, 51, 52 | new |
| Bat | 38 | new |

## Props
| Prop | Pictures |
|---|---|
| Straw wall, cannon, flag (exist) | 1, 2, 3, 10, 11, 12, 13, 14, 15, 18, 19, 20, 21 |
| Year tower with little castle, lamps, plate STAYS, bell | 13, 14, 15, 18, 19, 24, 28, 29 |
| Toy castle (the real one, scaled to 0.7 m) and toy bale | 26, 28, 37 |
| Tower that breaks off and tips | 4, 46 |
| Oak door | 6 (alone in a frame), 23, 32, 33, 34, 35 |
| Calendar (JUNE, JULY, crosses, ring) | 34, 35, 44, 45 |
| Builder's helmet | 27, 29, 45, 46 |
| Boy's binoculars | 16, 50 |
| Dust puffs | 46, 47, 48 |
| Single bales and heaps (exist) | 21, 30, 40, 41, 51, 52 |
| Turf lumps, socks, falling bales, sandwich | 8; 10; 20; 3, 22 |
| Armchair with lamp, letter box with moth | 5; 7 |
| Witness chair, gavel | 39, 42; 42 |
| Notice, ivy, watering can, cage on a rope, mallet | 23, 24; 33, 34, 35; 35; 43, 44; 45, 46 |
| Half castle, patio with garden chair, pale patch in the grass | 45, 46; 48; 49 |

# Who builds what
## Step 1, once for everybody (three files, one owner each, then frozen)
1. **Team A, `src/castle_base.py`:** the clock (word times from `words.json`, easing, blending of poses and faces), the list of pictures, one render command for all teams (picture number in, frames out, held frames copied), the yard in all states and both sizes, field, gate, oak door, the tower that tips.
2. **Team B, `src/castle_people.py`:** a general toy person made from the farmer, sitting pose, the two new mouths, ready-made mouths kept in memory (today every change of face builds the mouth again), council woman, judge, sleeve and hand, mother, boy.
3. **Team C, `src/castle_props.py`:** year tower, newt, calendar, helmet, toy castle and toy bale, binoculars, dust.

Before step 2, one still of each new person and prop next to the farmer goes to a viewer who did not build it. Another check in step 1: compare farmer, council woman and judge with press photos of the real case; if one of them looks alike, change hair, beard or glasses.

## Step 2, the pictures
| Team | Pictures | Count | New frames | Own file | Builds alone |
|---|---|---|---|---|---|
| A: straw | 1, 2, 3, 8, 9, 10, 11, 12, 13, 14, 15, 18, 19, 20, 21, 22, 30, 31 | 18 | 403 | `src/castle_shots_a.py` | doll's house, turf lumps, socks, falling bales, sandwich. Few props, but the hardest movement (8, 11, 20) |
| B: rooms | 4, 5, 6, 7, 16, 17, 25, 26, 27, 28, 29, 36, 37, 38, 39, 42 | 16 | 398 | `src/castle_shots_b.py` | court, living room, field furniture, letter box, witness chair, gavel, bat. Fewest pictures, most sets |
| C: council | 23, 24, 32, 33, 34, 35, 40, 41, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52 | 18 | 479 | `src/castle_shots_c.py` | notice, ivy, watering can, cage, mallet, half castle, patio, pale patch. Many pictures, sets mostly exist |

- A team writes only in its own file and its own folder `out/castle/a`, `b` or `c`. If something in the three common files must change, the owner changes it, nobody else.
- Captions, extra text, sound and the final cut are one separate job (`src/castle_finish.py`) after step 2, by whoever is free first.
- **Moving proof before step 2:** pictures 1 to 4 finished (they decide if people stay), and the whole rule as rough grey moving boxes with only the tower painted: 13, 14, 15, 18, 19, 24 to 29. Show those silent to somebody who does not know the story and ask: what does he win after four years, and what did the judge take away? 28 and 29 alone prove nothing, because the tower is explained earlier.

# Still open
- Sizes were tested with boxes, not with finished figures. Tightest: the newt in 40 and 41 stands just above the caption, and the little castle in 28 is small on a phone.
- **Render time:** the only timing on disk (`castle_b/timing.log`) is 50 s for a 720x1280 frame, twice the limit in the guide. Measure again with the final settings before step 2; three teams also share the same 4 processors.
- The ruling runs over four quick pictures (26 to 29). If the silent test fails, drop 27 and give its second to 28.
- Picture 32 (she pushes him) is invented slapstick. If it feels like a claim about the real council, let her push the closed door instead.
