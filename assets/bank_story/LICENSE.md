# assets/bank_story licences

| File | What | Source | Licence |
|---|---|---|---|
| people.npz, people.json, tex/*.png | five grown-up figures: body mesh, face sliders, skeleton, skins, hair, eyes, teeth, clothes, shoes | MakeHuman core and system assets: github.com/makehumancommunity/makehuman and /mpfb2 | CC0 1.0 (LICENSE.md, "assets", and LICENSE.ASSETS.md in both repos) |
| voice.flac | the narrator | made here with Kokoro-82M (voice am_michael, his own pitch), src/bank_voice.py | model Apache 2.0, output is ours |
| music.mp3 | "Patron Saint of Heists" by Bryan Teoh, FreePD, unchanged | raw.githubusercontent.com/0lhi/FreePD, commit cf011c70, Scoring/ (freepd.com itself is closed) | CC0 1.0 (licence file of that copy); the file says itself: "This piece was composed and dedicated to the Public Domain in 2020." Credit is optional |

`tools/bank_cook.py` makes the figures from clones of those repos. A few textures and clothes meshes were read from the 2017 copy
github.com/makehuman-js/makehuman-data. Those are the same files of the MakeHuman team. The copy still carries the old AGPL notice in its json;
the team released its assets again as CC0 1.0 in September 2020. No asset made by other users (often CC-BY) is in here.
The faces are mixed with sliders. They show nobody: not the man of the story, not anybody of the bank.
Hair, stubble and skin detail are made in code (`src/bank_looks.py`). The three suits (tex/suit_*.png) are recoloured copies of the CC0 male_elegantsuit01 texture.
The emblem on the shirt in the MakeHuman texture is painted over.

Props, rooms and sound effects are made in code (`src/bank_kit.py`, `src/bank_props.py`, `src/bank_finish.py`, `src/absurd_sfx.py`): our own work.
Fonts: Inter, Crimson Text, Caveat, all SIL OFL 1.1 (licence texts in assets/fonts where a file came with one; Inter: github.com/rsms/inter).
Rendering: Blender as the Python module `bpy` (GPL). The licence covers the program, not the pictures it draws.
