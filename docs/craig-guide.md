# Craig: pose him, make him speak, build a place, render a shot

Copy `src/series_example.py`: it is one complete shot (place, light, pen in his hand, spoken word, camera). Everything below is used in it or in `src/series_craigtest.py`.

**Files.** Craig, `series_kit.py`, `series_people.py`, `series_rig.py`: only team A changes these. Every other team puts its things in new files, `src/series_<name>.py`, that start with `from series_ep1 import *`. Something broken or missing in the shared files: tell A.
**Claims.** `tools/claim.py` does not work inside a worktree. Run it in the main clone: `CLAIM_WHO=craig-b python tools/claim.py beat craig-b`.
**Measures.** Metres. Everybody looks towards -Y, X is right in the picture, Z is up. Craig is 0.55 tall with his eyes, his feet at 0. A counter top is at height 0, the kitchen floor at -0.9, people stand on the floor.

## 1. Pose
```python
c = CraigRig((0, 0, 0), seed=1)            # about 20 s; tie_=True builds the tie, c.tie(False) hides it
c.act([(0, dict(face="proud", turn=20)),   # (second in the shot, what changes); the rest stays as it was
       (.4, dict(face="joy", squash=.06))], T)
```
Springs make the movement, with a wind-up 0.1 s before each time. Small numbers are enough. He keeps breathing while he holds a pose; `c.alive = 0` before `act` stops the breathing (44b).

| key | what |
|---|---|
| `face` | `calm` `hope` `joy` `proud` `pride` `doubt` `fear`; `angry` only in 26, `deadpan` only Dennis in 9 |
| `loc` `turn` `lean` `head` | metres from his place; degrees; (forward, side, twist) in degrees; head -5 = chin up = sure of himself |
| `squash` | -.07 crouch before a jump, +.07 stretched |
| `stalks` `reach` | (left, right) directions, `up` `lean` `cross` `back` `droop`; 1 = normal length, 1.4 = shot up |
| `gaze` `pupil` | degrees (right, up), at most 18 up or the pupil sits on the rim; size (1, 1) |
| `mouth` `curve` `wide` `skew` | 0 to 1 open; -1 sad to 1 smile; width; crooked |
| `claws` | `{L/R: (wrist, direction)}`. L = left in the picture, the big one |
| `hands` | `{L/R: (wrist, where the palm looks, shape, where the fingers point)}` |
| `curl` | only the fingers: `{R: "fist"}` or five angles, thumb last |
| `feel` `blush` `walk` + `phase` `wag` | feelers `rest up droop fwd stiff back`; red claw tips; steps; tail |

**Awake, always.** The lids never cover his pupils, whatever you ask for (`guard=1`). So `lids` below his gaze do nothing. Don't switch it off: half-shut eyes read as sleepy or smug.
**Hands.** Shapes: `flat open offer relax hold grip point count pinch fist thumb`. They bend during a shot. The arms are short: keep the wrist within 10 cm of (±.05, -.05, .21), or the hand stops on the way.
```python
hands=dict(R=point_at(tip, direction, palm, "R"))            # the fingertip touches tip
hands=dict(R=grip(middle, along, palm, "R"))              # closes round a stick up to 1 cm thick; along = towards the thumb
c.hold("R", thing)                                        # an empty() with things on it stays in the hand; its z runs along the stick; c.drop("R")
```
**Others.** Dennis and the brown ones: `CraigRig(pal=dict(SHELL=..., SPOT=..., CREAM=...), naked=True, badge="none")`, `.copy(at, seed)` for more of the same. People: `HumanRig(lambda p, f: customer(p, f), at)`; same keys, but `smile` for `curve`, `brow`, and the shape of their hands is fixed when built (`hands=dict(L="hold")`).

## 2. Speak
```python
VO = Voice()                               # when every picture and word starts: src/series_craig_words.json
LENGTH = {f"x{n}": VO.length(n) for n in (47, 48)}
W = VO.said(42, "the")                     # the words of 42 from "the" on: only what he says himself, not "Craig says"
c.act(...); c.say(W, VO.start(42))         # after act(). Mouth, lips and a small nod follow the sounds
```
Works for people too (`VO.words(20)` for Yvonne). A figure that isn't a rig: `visemes(words, t)` gives speaking, opening, width, pressed lips. Quoted lines: Craig in 42 (from "the"), 51 (`"people"`), 8 (`"Dan"`), 47 (from "everybody"); Yvonne 20, potato 46 and 48, guest 58. When nobody speaks in the picture, mouths stay shut or hold one shape: the narrator is not Craig.
Number 69 is picture 10b, 70 is 44b, 41 does not exist.

## 3. A place
A function that puts things down and then lights them. Blocks: `box cyl ball lathe tubes sign text mesh`, soft shapes with `Clay` (`add cut tint bump mesh`), surfaces with `mat(colour, roughness, metal=, coat=, feel="cloth|wood|brushed|skin|paper", emit=)`. Ready: `aquarium haze water tank_light kitchen pot steam dining customer yvonne`; simple versions of everything else in `series_cast.py` (`from series_cast import *`), good for size and position, too plain for the film.
- Build one thing once and copy it (`.copy()` shares the shape). Keep clay `h` at .0013 for a face, .004 for a person, .01 for big things.
- Moving things: any object with `apply(t)`, or `Move(thing, lambda t: (place, turn, size))`.
- Text only when the story needs it, large enough to read on a phone, never mirrored.

## 4. Light
Soft and warm from the left in front (`area(where, at, watts, size, colour)`), a rim from behind on the other side, a weak fill, `ambient` .2 to .5. At Craig's size (0.5 m) 15 to 30 W is a key. The background darker or lighter than his shell, never the same blue. Orange joints and white shirt must stand out at phone size.

## 5. A shot
```python
def x47(T): ...; return dict(act=[c, ...], cam=lambda t: ((0, -1.4, .36), (0, 0, .33), 62, 0), focus=(0, -.08, .4), fstop=5.6)
SHOTS = dict(x47=x47); WORDS = VO.captions([47, 48], hot=("sundays",))      # cam = place, point it looks at, lens, tilt
```
One processor for each team: `taskset -c 1` for A, 2 for B, 3 for C.
Face and signs in the top 60%, captions at 71%, nothing that matters in the right 15% or the bottom 20%. One action per picture.
```bash
taskset -c 3 python src/series_film.py NAME --out OUT --shots x47 --only 0,12,30 --size .3 --samples 6      # a look, 5 to 15 s a picture
nohup taskset -c 3 python src/series_film.py NAME --out OUT --samples 8 --blur .35 > OUT.log 2>&1 &          # the proof, 720x1280; goes on where it stopped
python -c "import sys; sys.path.insert(0, 'src'); from series_voice import Voice; Voice().cut('voice.flac', [47, 48], 'OUT.wav')"
python src/series_film.py NAME --out OUT --finish --sound OUT.wav                                            # enlarges to 1080x1920, colour, captions, film
```
`voice.flac` is not in this repository (vault, Craig/sound). Look at the pictures big and at 390 pixels wide, beside the benchmark, before anybody else does.

## 6. Quicker: `src/series_tools.py`, and how a moving shot is written in `src/series_hug.py` (pictures 6 to 9; copy the code, not its restless movement)
- **Poses in seconds.** `taskset -c 1 python -u src/series_tools.py serve hug --out LOOK > LOOK.log &` builds the figures once and keeps them. Write `LOOK/job.json`, for example `{"shots": {"x7": [0, 6, 12]}, "size": 0.25, "samples": 4, "cols": 6}`; about 6 s a picture later `LOOK/look.jpg` is there and the log says DONE. The shot file is read again for every job; other changed modules go in `"fresh": ["series_x"]`. Figures made with `cast("name", lambda: ...)` stay, the rest is built again.
- **Camera by the picture:** `cam=camera_path([(0, dict(p=(0, 0, .4), w=.5, v=.42, az=-4)), (.1, dict(w=.44, az=0))], T, freq=.25)` (a key starts the move, so never put the last key at the end; low `freq` = slow push). `p` sits at `u`, `v` in the picture (v .40 to .44 for eyes and mouth together), `w` = metres across: .33 a face, .45 a whole small body or two who hug, .6 a group.
- **One move, then hold.** Each picture gets one clear action (0.2 to 0.5 s, with its wind-up), then he holds the pose; longest on the punch line, at least 0.8 s after its last word. Only breathing, blinks and mouth go on during the hold. A new pose only when a new thing happens, never by the clock. Slow push of the camera, no roll, no shake except one short one at a hard hit. `series_tools.py move FILM` gives the number: aim for a median under 8. The benchmark has 3.7 and 3.9; our three proofs had 13.8 to 19.8, and both blind viewers said the acting did not sell the joke.
- **Dennis and the others:** `from series_hug import dennis, brown, tank_, lit` (eyes close together: `stalks=CLOSE`). `tank_()` is the water with shafts of light and two warm lamps behind it, `lit(p)` the light on whoever stands at p; keep plants and castle out of the middle.
- **Sound:** `series_tools.py sound --voice V.flac --pictures 6,7 --fx "0.3:whip:-12,1.1:pat:-9" --out OUT.wav [--music M.mp3 --stop 2.7-4.6]`: second in the film, name (absurd_sfx.py, plus `blup low_blup tap pat squish`), loudness. `series_tools.py sheet FILM OUT.jpg`: four pictures a second.
