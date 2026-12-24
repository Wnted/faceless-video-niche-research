# assets/audio licences

Every file in this folder is synthesised by `src/sfx.py` (numpy only, no samples, no third-party recordings).
They are our own work and released as **CC0 1.0** (public domain dedication). Regenerate with `python src/sfx.py`.

| File | What | Source | Licence |
|---|---|---|---|
| impact.wav | opening hit at t=0 (pitch-drop sub + noise crack + air) | src/sfx.py `impact()` | CC0, own synthesis |
| whoosh.wav | transition swish (swept band-pass noise) | src/sfx.py `whoosh()` | CC0, own synthesis |
| pop1-4.wav | option / emoji pop, 4 pitches (A-D) | src/sfx.py `pop()` | CC0, own synthesis |
| tick.wav, tick_hi.wav | countdown wood-block tick (normal / last second) | src/sfx.py `tick()` | CC0, own synthesis |
| correct.wav | reveal bell arpeggio + shimmer | src/sfx.py `correct()` | CC0, own synthesis |
| stamp.wav | stamp thud (spare) | src/sfx.py `stamp()` | CC0, own synthesis |
| heartbeat.wav | genius countdown heartbeat | src/sfx.py `heartbeat()` | CC0, own synthesis |
| riser.wav | short noise riser (spare) | src/sfx.py `riser()` | CC0, own synthesis |
| (no file, made in memory) | cartoon sounds of the fast simulated Shorts: moo, bark, yelp, gull cry, crowd, gasp, cowbell, boing, snap, crack, splat, slides, rocket, balloon pops, squeak, propeller, gust, boom, steps, spring, fanfare, splash | src/sim_sounds.py | CC0, own synthesis, no samples |

Music beds (`focus`, `bounce`, `drift`) are not stored: `sfx.music()` renders them at runtime from code
(kick / clap / hats / bass / pad / arp, 112-124 BPM). Same licence: CC0, own synthesis.

## Absurd 3D stories (src/absurd_sfx.py)

Nothing is stored: the effects and the plucked tune are synthesised at render time by `src/absurd_sfx.py` (numpy only, no samples, no
recordings). Our own work, **CC0 1.0**. `python src/absurd_sfx.py out/` writes them all as wav files.

| Effect | What |
|---|---|
| cluck, squawk, rooster, meow, bark, moo, quack | animals from a buzz with two formants |
| boing, rise, fall, thud, splash, slurp, bubbles, creak | movement and food |
| switch, register, bell, coins, powerdown, typing, drill, horn | things |
| snore, steps, shiver, quack_horn | people and the sad ending |
| whip, slam, splat, zip_up, squeak, tapestop | the fast stories (camera swing, hit, soup, jump, gulp, music that stops) |
| bed | the quiet plucked tune under the voice |

Why no Kenney / freesound / YouTube Audio Library files: those hosts were blocked from the build sandbox on
19 December 2026. Any downloaded file added later must get a row here with its source URL and licence
(CC0 only for SFX; YouTube Audio Library "no attribution required" for music).
