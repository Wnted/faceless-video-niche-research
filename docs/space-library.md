# Space picture library

Made by `python src/nasa_media.py docs` from data/nasa_assets.json and src/blender_library.py. Do not edit by hand.

**How to use:** put the spec on the line it belongs to: `"clips": ["blender:saturn"]` (rules in src/clip_source.py). A line over about 4 seconds has 2 or 3 cuts, so give it 2 or 3 specs. Never pin an artist's concept in a "scene" style long-form: its background is blurred and hides the label. If nothing here shows the subject of the line, use a stock clip or a drawing. Never let one object stand for another.

## Our own 3D shots

Drawings made by our own code, not photos. Never call them footage.

| Spec | Shows |
|---|---|
| `blender:saturn` | Saturn with its rings seen from above, the camera slowly circling closer and back again |
| `blender:black_hole` | A black hole with a glowing orange disk of gas turning around it |
| `blender:stars` | A slow flight through a field of stars, a faint blue haze behind |

## NASA pictures

None yet. Until ids are picked and checked in data/nasa_assets.json, every `nasa:` spec is refused and the line falls back to its search.
