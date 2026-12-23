# Thumbnail pictures: where they come from

One object each, transparent WebP. Drawn by `src/thumbs.py` (styles `subject` and `quiz_grid`). No NASA pictures: `src/nasa_media.py`
quotes NASA's rule that its pictures are for editorial use, not promotion. No stock photos and no AI-generated pictures.

## Our own 3D models (`tools/make_thumb_subjects.py`, Blender, built from basic shapes)

They show the thing, they are not measured copies.

- `lighthouse`, `clock` (three o'clock), `colosseum` (with the high wall standing on one side, as today), `loaf`
- `tree` (winter, spring, summer and autumn in one crown), `voyager` (white dish, instrument arm, generators, antennas)
- `zipper`, `anglerfish`, `sun`, `moons` (a grey, a yellow and a cracked white moon)
- `eye` (bloodshot), `hourglass`, `microwave` (a modern one), `plate` (empty, with fork and knife), `snake`, `cold_hand` (red palm, blue fingers
  with frost: the colours show the idea, not a real skin colour), `tap`, `helmet` (made up, no agency's helmet or badge), `prism`,
  `movie_camera`, `voyager_away` (the same model from another side)
- `eclipse`: computed in the same file, not a photo; the streamers are random
- `moon`, `moon_gone` (the same Moon breaking into squares), `earth_core` (cut open): models of `src/blender_scenes.py`
- `saturn`, `black_hole`: frames of our own shots in `assets/space`

## Emoji art

Microsoft Fluent Emoji, 3D set, MIT License, https://github.com/microsoft/fluentui-emoji (licence text: `LICENSE-fluent-emoji.txt`)

- large: `lungs`, `octopus`
- `quiz/`: `lion`, `octopus`, `elephant`, `owl`, `ringed_planet`, `rocket`, `telescope`, `satellite`, `brain`, `anatomical_heart`, `bone`, `tooth`, `mount_fuji`, `world_map`, `desert_island`, `moai`, `crown`, `crossed_swords`, `amphora`, `light_bulb`, `bicycle`, `telephone`, `camera`, `christmas_tree`, `snowman`, `wrapped_gift`, `deer`, `pizza`
- `quiz/`, in the grids of the themes added on 2026-12-23: `basketball`, `boxing_glove`, `bread`, `cheese_wedge`, `clapper_board`, `doughnut`, `dove`, `drum`, `ewe`, `guitar`, `hamburger`, `movie_camera`, `pencil`, `popcorn`, `scissors`, `scroll`, `soccer_ball`, `strawberry`, `studio_microphone`, `television`, `toothbrush`, `trophy`, `trumpet`, `umbrella`
- `quiz/`, spare pictures for the script writer (`thumb_subject`), not used yet: `airplane`, `bathtub`, `battery`, `candle`, `chocolate_bar`, `comet`, `dna`, `fire`, `hot_beverage`, `key`, `magnet`, `microbe`, `sailboat`, `skull`, `snowflake`, `spider`, `teddy_bear`, `thermometer`, `tongue`, `tornado`, `volcano`, `water_wave`
