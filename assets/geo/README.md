# Map shapes

`world.json.gz` holds simplified coasts, countries, lakes, the date line and four finer boxes. `src/map_scenes.py` draws from it.

- Source: Natural Earth, version 5.1.2, the geojson files of the official repository: https://github.com/nvkelso/natural-earth-vector/tree/v5.1.2/geojson
- Licence: public domain. The repository's LICENSE.md, read on 2026-12-23, says "Everything here is public domain", that no permission is
  needed and that crediting the authors is unnecessary. The terms page on naturalearthdata.com could not be opened from the build machine
  (host blocked), so this note rests on the repository's own licence file. Short credit if wanted: "Made with Natural Earth."
- Built by `python assets/geo/build.py <folder with the geojson files>`: Pillow and numpy only at render time, no network.
- Left out on purpose: Sandy Island (19.22 S, 159.93 E), which does not exist but is still a 6-point shape under New Caledonia in 5.1.2.
- Borders are Natural Earth's de facto ones. Map scenes show physical and historical subjects only, no disputed borders.
- Areas: the test compares countries with published land areas (3 % limit). Countries that miss it, for example Saudi Arabia, Libya,
  Ethiopia, France (which includes its overseas parts here) and South Africa (outline around Lesotho), may not be used in a size scene.

| file | sha256 |
|---|---|
| ne_50m_admin_0_countries | 3e458fc036ad0a66411f2c1e6cac49c5d7bfb81cb1123bc513b22511a2b7fdeb |
| ne_50m_lakes | d350b75978b26fe839b797c2c529b2fb8f47fb3983c03f4964e36d5df9378a52 |
| ne_10m_admin_1_states_provinces | 22d0e3ad85eb3e27f17cabf8ba2d50e554fbc27a87796ff891d958185da62fb5 |
| ne_10m_geographic_lines | e0d96b65c4f08856096550db5e4507d2822f05fe1cc07aadb16ad5ccb3a948e7 |
| ne_10m_lakes | 2d036f53dedec578001c5c30c2959ee7d4eebc1306900fa4367c49929ec8f2d9 |
| ne_10m_land | 1ac90796408bc6ad6911d69448485d3c4dbf2190370080368a09976e1c9f7416 |
| ne_10m_minor_islands | 8c933ca7a4760256bdc46408355706e39764b0fa01c160c28888b90b4faec29f |
