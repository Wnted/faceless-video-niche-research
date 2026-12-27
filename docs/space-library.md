# Space picture library

Made by `python src/nasa_media.py docs` from data/nasa_assets.json and src/blender_library.py. Do not edit by hand.

**How to use:** put the spec on the line it belongs to: `"clips": ["blender:saturn"]` (rules in src/clip_source.py). A line over about 4 seconds has 2 or 3 cuts, so give it 2 or 3 specs. A video always starts at the beginning of its stretch, so a 3 second cut shows only its first 3 seconds. Never pin an artist's concept in a "scene" style long-form: its background is blurred and hides the label. If nothing here shows the subject of the line, use a stock clip or a drawing. Never let one object stand for another.

**NASA's own rules** (its page Images and Media, read 23 Dec 2026): use its pictures only to show what the line is about, never in an ad, on a product or as a thumbnail. Never call them public domain: the page says they are not. Never suggest that NASA backs us or the video, and never write "according to NASA" over something an AI wrote: name the page or the paper instead.

## Our own 3D shots

Drawings made by our own code, not photos. Never call them footage.

| Spec | Shows |
|---|---|
| `blender:saturn` | Saturn with its rings seen from above, the camera slowly circling closer and back again |
| `blender:black_hole` | A black hole with a glowing orange disk of gas turning around it |
| `blender:stars` | A slow flight through a field of stars, a faint blue haze behind |
| `blender:meteors` | A meteor shower over a tree line with the Milky Way behind (drawn, not a photo) |

## NASA pictures

193 assets (39 videos, 27 artist concepts). Artist concepts get the words "Artist's concept" on screen and in the description by themselves.

### Sun (10)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:GSFC_20160426_SDO_m12224_SolarFlare` | Video, 15 s. Close view of the Sun's edge in ultraviolet light: a bright solar flare flashes on the right (landscape) | NASA/Goddard Space Flight Center/SDO |
| `nasa:GSFC_20150630_SDO_m11908_ArchingEruption` | Video, 14.5 s. The Sun's edge in ultraviolet light: a red arch of hot gas rises and breaks away (landscape) | NASA/Goddard Space Flight Center/SDO |
| `nasa:GSFC_20160624_SDO_m12292_TwistingSolarMaterial` | Video, 13.7 s. The upper right edge of the Sun in red ultraviolet light, dark material moving along the rim (landscape) | NASA/Goddard Space Flight Center/SDO |
| `nasa:GSFC_20160624_SDO_m12292_Bursts` | Video, 19.7 s. The left edge of the Sun in red ultraviolet light, small bursts of material leaping off (landscape) | NASA/Goddard Space Flight Center/SDO |
| `nasa:GSFC_20150211_SDO_m11762_5Years` | Video, 50 s. Time lapse of the whole Sun turning, in several false colours of ultraviolet light (landscape) | NASA/Goddard Space Flight Center/SDO |
| `nasa:GSFC_20140911_SDO_m11651_Flare` | Video, 13 s. The face of the Sun in golden ultraviolet light: a flare brightens in the middle (landscape) | NASA/Goddard Space Flight Center/SDO |
| `nasa:PIA03149` | The Sun in orange ultraviolet light with a huge handle-shaped arch of gas at the upper right, 1999 (square) | ESA/NASA/SOHO |
| `nasa:GSFC_20171208_Archive_e001517` | One year of the Sun in one picture: 25 ultraviolet images blended, bright active belts on both sides of the equator (square) | NASA/Goddard Space Flight Center/SDO |
| `nasa:PIA21208` | The lower part of the Sun in bronze ultraviolet light with a large dark coronal hole at the lower left (landscape) | NASA/GSFC/Solar Dynamics Observatory |
| `nasa:double-photobomb_21389400576_o` | The Sun in golden ultraviolet light, partly covered by the Moon (left) and by the blurred edge of Earth (top) (square) | NASA/Goddard Space Flight Center/SDO |

### Venus (10)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:iss031e089012` | The Sun with Venus as a small black dot crossing in front of it, June 2012, seen from the space station (landscape) | NASA |
| `nasa:PIA00104` | The whole globe of Venus without its clouds, computer view made from real radar data, orange colour added (square) | NASA/JPL |
| `nasa:PIA00252` | Venus seen from above its north pole without clouds, computer view made from real radar data; the smooth patch in the middle has no data (square) | NASA/JPL |
| `nasa:PIA00103` | Three impact craters on a plain of Venus, computer view made from real radar data, orange colour added (landscape) | NASA/JPL |
| `nasa:PIA00106` | The volcano Maat Mons on Venus, computer view made from real radar data, heights exaggerated and orange colour added (landscape) | NASA/JPL |
| `nasa:PIA00246` | Raised, flat-topped domes on Venus, computer view made from real radar data, orange colour added (landscape) | NASA/JPL |
| `nasa:PIA00254` | The volcano Maat Mons on Venus seen from the front, computer view made from real radar data, heights exaggerated and orange colour added (landscape) | NASA/JPL |
| `nasa:PIA00102` | An orange plain with a volcano on the horizon of Venus, computer view made from real radar data (landscape) | NASA/JPL |
| `nasa:PIA00107` | A volcano with bright lava flows on Venus, computer view made from real radar data (landscape) | NASA/JPL |
| `nasa:PIA00200` | Lava flows running down from a volcano on Venus, computer view made from real radar data (landscape) | NASA/JPL |

### Moon (14)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:mission_1min_2160p30` | Video, 9.3 s. Computer view made from real Moon map data: the Moon as a crescent that gets thinner, a tiny Earth passes behind it (landscape) | NASA/Goddard Space Flight Center/Scientific Visualization Studio |
| `nasa:a2_flyby_1min_2160p30` | Video, 30 s. Computer view made from real Moon map data: the Moon swells to a full disc and shrinks again, as on a fly-by (landscape) | NASA/Goddard Space Flight Center/Scientific Visualization Studio |
| `nasa:GSFC_20190513_m4714_Lee_Lincoln_Scarp_Moon_Flyover` | Video, 29 s. Flight over the Moon's Taurus-Littrow valley and its low cliff, built from real orbiter pictures and heights (landscape) | NASA/Goddard Space Flight Center/Scientific Visualization Studio |
| `nasa:MAF_20250113_LunarMarsOcc` | Video, 5.4 s. The full Moon, very bright, on a black sky, filmed from New Orleans (landscape) | NASA/Michael DeMocker |
| `nasa:ART-SAW2_2022_325_1230B_SHARED_art001m1203251230B` | Video, 76 s. Real video from the Orion capsule: tiny Earth goes down behind the large Moon, part of the capsule at the left (landscape) | NASA |
| `nasa:ART-SAW4_2022_325_1305_SHARED_art001m1203251305` | Video, 110 s. Real video from the Orion capsule: a small Earth in black space under the capsule's red solar wing (landscape) | NASA |
| `nasa:art002e012216` | The Moon's surface close up, bright cratered land and dark plains, from Artemis II (landscape) | NASA |
| `nasa:art002e009057` | The whole full Moon on black, from Artemis II (landscape) | NASA |
| `nasa:art002e009288` | Crescent Earth going down behind the cratered edge of the Moon, from Artemis II (landscape) | NASA |
| `nasa:art002e009287` | The curved edge of the Moon with a small crescent Earth setting at the upper left, from Artemis II (landscape) | NASA |
| `nasa:as08-14-2383` | Earthrise from Apollo 8: a half-lit Earth above the grey edge of the Moon (square) | NASA |
| `nasa:as11-44-6553` | Earth above the horizon of the Moon, from Apollo 11 in lunar orbit (square) | NASA |
| `nasa:as17-152-23272` | A crescent Earth coming up behind the steep edge of the Moon, from Apollo 17 (square) | NASA |
| `nasa:NHQ202501130001` | A yellow full Moon over a stone bridge and the Lincoln Memorial in Washington at dusk (landscape) | NASA/Bill Ingalls |

### Mercury (8)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:GSFC_20160509_Mercury_m12235_Transit2016` | Video, 11.9 s. Mercury as a small black dot crossing in front of the orange Sun, May 2016 (landscape) | NASA/Goddard Space Flight Center/SDO |
| `nasa:PIA10398` | Almost the whole of Mercury from MESSENGER, in false colour that includes infrared; the eye would not see these colours (landscape) | NASA/Johns Hopkins University Applied Physics Laboratory/Carnegie Institution of Washington |
| `nasa:PIA03104` | Half of Mercury in black and white, put together from Mariner 10 pictures, seams visible (portrait) | NASA/JPL |
| `nasa:PIA17386` | Flat map of all of Mercury in strongly enhanced colours that show different rock types (landscape) | NASA/Johns Hopkins University Applied Physics Laboratory/Carnegie Institution of Washington |
| `nasa:PIA12998` | Mercury's cratered surface with the double-ringed Rachmaninoff basin, black and white (landscape) | NASA/Johns Hopkins University Applied Physics Laboratory/Carnegie Institution of Washington |
| `nasa:PIA19247` | The north pole region of Mercury coloured by temperature: red is hot, blue and purple crater floors stay cold (landscape) | NASA/Johns Hopkins University Applied Physics Laboratory/Carnegie Institution of Washington |
| `nasa:PIA15164` | The whole disk of Mercury in black and white, full of craters (square) | NASA/JHUAPL/Carnegie Institution of Washington |
| `nasa:PIA19410` | A crater on Mercury with cracks running away from it in all directions (landscape) | NASA/JHUAPL/Carnegie Institution of Washington |

### Earth (8)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:PIA18033` | The whole Earth with North America, the Blue Marble picture made from satellite data (square) | NASA |
| `nasa:as17-148-22727` | The whole Earth with Africa and Antarctica, the photo taken by Apollo 17 in 1972 (square) | NASA |
| `nasa:GSFC_20171208_Archive_e001587` | The night side of Earth with the city lights of the Americas, made from satellite data (square) | NASA/Goddard Space Flight Center |
| `nasa:art002e023506` | The bright day side of Earth against black space, from Artemis II (landscape) | NASA |
| `nasa:iss072e029017` | Hurricane Milton from above with its small, sharp eye (landscape) | NASA |
| `nasa:iss071e245377` | Straight down into the eye of Hurricane Beryl (landscape) | NASA |
| `nasa:iss074e0779393` | Orange sunrise behind the thin blue line of Earth's atmosphere, from the space station (landscape) | NASA/Chris Williams |
| `nasa:iss072e189824` | Florida at night from the space station, golden city lights and clouds (landscape) | NASA |

### Mars (20)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:JPL-20210816-MSLf-0001-2160` | Video, 10.6 s. Real panorama from the Curiosity rover: camera pans over dark sand and rocky hills on Mars (landscape) | NASA/JPL-Caltech/MSSS |
| `nasa:JPL-20211221-M2020f-0001-Explore_Mars_Jezero_Crater_with_NASAs_Perseverance_Rover` | Video, 5.4 s. Real panorama from the Perseverance rover in enhanced colour: rocky ground and hills of Jezero Crater; the sky looks blue here, but would look pinkish to the eye (landscape) | NASA/JPL-Caltech/ASU/MSSS |
| `nasa:JPL-20220906-Perseverance_Explores_Jezero_Crater_Delta_UHD` | Video, 12.6 s. Real panorama from the Perseverance rover: camera pans over a slope with layered rocks on Mars (landscape) | NASA/JPL-Caltech |
| `nasa:PIA00407` | The whole globe of Mars with the north polar cap and the long Valles Marineris canyon, from Viking pictures, contrast strengthened (square) | NASA/JPL/USGS |
| `nasa:PIA00003` | Most of one side of Mars with the Valles Marineris canyon across the middle, jagged edge below, from Viking pictures (square) | NASA/JPL/USGS |
| `nasa:PIA18244` | Reddish sand dunes and pale rock on Mars from orbit, enhanced colour (landscape) | NASA/JPL-Caltech/University of Arizona |
| `nasa:PIA25704` | Dark blue sand dunes on Mars from orbit, enhanced colour (landscape) | NASA/JPL-Caltech/University of Arizona |
| `nasa:PIA11181` | Red sand dunes with fine ripples near the north pole of Mars, from orbit (landscape) | NASA/JPL-Caltech/University of Arizona |
| `nasa:PIA24461` | A big Martian dune with pale rippled patches of dust or other material, from orbit in late summer, strongly enhanced colour; the blue is sand, there is no frost (landscape) | NASA/JPL-Caltech/University of Arizona |
| `nasa:PIA26517` | Dark, bean-shaped dunes on pale cracked ground in the north of Mars, from orbit in September 2022 (landscape) | NASA/JPL-Caltech/University of Arizona |
| `nasa:PIA26574` | The Perseverance rover on Mars with a tiny dust devil far behind it (landscape) | NASA/JPL-Caltech/MSSS |
| `nasa:PIA24542` | The Perseverance rover on Mars, the small Ingenuity helicopter behind it at the left (landscape) | NASA/JPL-Caltech/MSSS |
| `nasa:PIA22486` | The Curiosity rover on Mars under an orange, dusty sky during the 2018 dust storm (landscape) | NASA/JPL-Caltech/MSSS |
| `nasa:PIA19808` | The Curiosity rover on Mars seen from below (landscape) | NASA/JPL-Caltech/MSSS |
| `nasa:PIA20316` | The Curiosity rover beside a dark Martian sand dune, tall picture (portrait) | NASA/JPL-Caltech/MSSS |
| `nasa:PIA24813` | A flat-topped reddish hill under a pale sky on Mars, from the Perseverance rover (landscape) | NASA/JPL-Caltech/ASU/MSSS |
| `nasa:PIA16032` | A wide gravel plain and pale sky on Mars, from the Curiosity rover (landscape) | NASA/JPL-Caltech/MSSS |
| `nasa:PIA16099` | The layered foot of Mount Sharp on Mars, from the Curiosity rover (landscape) | NASA/JPL-Caltech/MSSS |
| `nasa:PIA19912` | Hills and buttes on the lower slope of Mount Sharp on Mars, from the Curiosity rover (landscape) | NASA/JPL-Caltech/MSSS |
| `nasa:PIA22207` | The Curiosity rover on a slope under a brown sky on Mars (landscape) | NASA/JPL-Caltech/MSSS |

### Eclipses (9)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:TIME WARP TOTAL SOLAR ECLIPSE TIMELAPSE_HD` | Video, 39 s. Total solar eclipse filmed close up: the white corona around the black Moon; only the last seconds show a diamond ring (landscape) | NASA/Mike Toillion |
| `nasa:MAF_20260303_LunarEclipse-Broll` | Video, 11.4 s. The Moon during a lunar eclipse, Earth's shadow creeping over its upper edge (landscape) | NASA/Eric Bordelon |
| `nasa:AFRC2017-0233-009` | Diamond ring of the 2017 total solar eclipse on a black sky (landscape) | NASA/Carla Thomas |
| `nasa:AFRC2017-0233-005` | Total solar eclipse 2017: black Moon with the white corona around it (landscape) | NASA/Carla Thomas |
| `nasa:art002e010782` | Solar eclipse from behind the Moon: dark edge of the Moon with the Sun's glow, from Artemis II (landscape) | NASA |
| `nasa:NHQ202106100003` | Partial solar eclipse at sunrise over calm water with a lighthouse (landscape) | NASA/Aubrey Gemignani |
| `nasa:NHQ201708210202` | Partial solar eclipse with the space station crossing the Sun as a row of tiny dots, seven frames in one picture (square) | NASA/Joel Kowsky |
| `nasa:MAF_20260303_LunarEclipse_01` | The red Moon of a total lunar eclipse on a dark blue sky (landscape) | NASA/Michael DeMocker |
| `nasa:GRC-2025-C-01619` | All phases of a lunar eclipse set in a circle, 17 pictures in one, the red Moon at the bottom (square) | NASA/Sara Lowthian-Hanna |

### Aurora (7)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:iss072e159172` | Green aurora with a red upper glow along Earth's edge, over Canada, from the space station (landscape) | NASA |
| `nasa:iss072e147641` | Streaks of green and red aurora over Earth at night, from the space station (landscape) | NASA |
| `nasa:iss052e007904` | Pale green aurora sheets along Earth's edge with stars above, from the space station (landscape) | NASA |
| `nasa:iss062e140329` | A bright green aurora ribbon over clouds, parts of the space station in front (landscape) | NASA |
| `nasa:iss074e0672767` | Green aurora covering a wide stretch of Earth, red at the horizon, during a solar storm (landscape) | NASA/Jessica Meir |
| `nasa:iss074e0491096` | The Milky Way standing above a thin green aurora at Earth's edge (landscape) | NASA/Chris Williams |
| `nasa:iss044e012986` | Strong green aurora curls with a red sky above, from the space station (landscape) | NASA |

### Rocket launches (9)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:KSC-04012026-C4829` | Video, 47 s. Artemis II lifts off in slow motion, daylight, orange fire and large smoke clouds (landscape) | NASA/Brandon Hancock |
| `nasa:GX010506` | Video, 32 s. Artemis I lifts off at night in slow motion and lights up the sky (landscape) | NASA/Brandon Hancock |
| `nasa:KSC-20220519-MH-MTD01-0001-Boeing_OFT_2_Isolated_Launch_Views-DRONE_NOAUDIO-3302909` | Video, 19 s. An Atlas V rocket climbs from its coastal launch pad, filmed from a drone (landscape) | NASA/Mike Downs |
| `nasa:SLS_MAF_20260401_ArtemisIILaunch_07` | The Artemis II rocket rising on a long flame above smoke (landscape) | NASA/Michael DeMocker |
| `nasa:NHQ202211160002` | The Artemis I rocket leaving its launch pad at night (landscape) | NASA/Joel Kowsky |
| `nasa:NHQ202211160104` | A rocket's smoke trail and bright flame in the night sky with a small light at the right, Artemis I (landscape) | NASA/Keegan Barber |
| `nasa:6901000` | The Saturn V rocket of Apollo 11 lifting off in July 1969, tall picture (portrait) | NASA |
| `nasa:sts071-s-003` | Space shuttle Atlantis leaving the launch pad in white smoke, 1995 (square) | NASA |
| `nasa:sts068-s-027` | A space shuttle climbing far away into a dawn sky, thin smoke trail, 1994 (square) | NASA |

### Astronauts on the Moon (5)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:as17-134-20435` | Apollo 17 landing site with the lander and the rover far away, the photographer's shadow in front (square) | NASA |
| `nasa:as12-47-6918` | Apollo 12 instruments on the Moon beside the long shadow of an astronaut (square) | NASA |
| `nasa:as14-64-9127` | Boot prints in the dust of the Moon, black and white, Apollo 14 (square) | NASA |
| `nasa:as17-145-22162` | Moon boulders under a low Sun with lens flare, the rover tiny in the distance, Apollo 17 (square) | NASA |
| `nasa:as17-140-21494` | The lunar rover parked beside a big rock on the Moon, Apollo 17 (landscape) | NASA |

### International Space Station (6)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:s134e010137` | The whole space station above clouds and the edge of Earth, 2011 (landscape) | NASA |
| `nasa:s134e010593` | The whole space station against blue Earth, 2011 (landscape) | NASA |
| `nasa:s134e010772` | The space station high over green land and clouds, 2011 (landscape) | NASA |
| `nasa:s134e011533` | The whole space station against black space, one wing shining gold, 2011 (landscape) | NASA |
| `nasa:s134e011413` | The space station's golden solar wings with the Sun flashing behind it, 2011 (landscape) | NASA |
| `nasa:iss056e055758` | A Soyuz spacecraft docked to the space station above clouds, 2018 (landscape) | NASA/JSC |

### Saturn and its moons (15)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:GSFC_20181217_Saturn_m12672_Rings` | **Artist concept.** Video, 11.5 s. Animation: the camera pulls back from Saturn until the whole planet and its rings are in view (landscape) | NASA/Goddard Space Flight Center |
| `nasa:GSFC_20170728_Titan_m12467_Discovery_4k` | **Artist concept.** Video, 6.2 s. Animation: a lake on Titan with hills on the shore, under a hazy yellow sky (landscape) | NASA/Goddard Space Flight Center |
| `nasa:PIA17172` | Saturn from its night side with the sun behind it and all rings glowing; Earth is a tiny dot at lower right (landscape) | NASA/JPL-Caltech/SSI |
| `nasa:PIA21046` | Whole Saturn with rings seen from above in 2016, the north pole hexagon in sunlight (landscape) | NASA/JPL-Caltech/Space Science Institute |
| `nasa:PIA11667` | Whole Saturn at equinox in 2009, with the rings seen from above and only a thin ring shadow on the planet (landscape) | NASA/JPL/Space Science Institute |
| `nasa:PIA11142` | Close view of a stretch of Saturn's rings, beige and brown bands with dark gaps (landscape) | NASA/JPL/Space Science Institute |
| `nasa:PIA21624` | Two views of Saturn's moon Titan: yellow haze in natural colour, and false colour with infrared that shows the surface (landscape) | NASA/JPL-Caltech/Space Science Institute |
| `nasa:PIA06254` | Saturn's icy moon Enceladus with cracks and craters, in false colour: the long cracks look blue (portrait) | NASA/JPL/Space Science Institute |
| `nasa:PIA12570` | Saturn's moon Mimas with the huge Herschel crater (square) | NASA/JPL-Caltech/Space Science Institute |
| `nasa:PIA08384` | Saturn's moon Iapetus: the bright side with a giant crater and the dark edge, in false colour that makes the dark material redder than it is (square) | NASA/JPL/Space Science Institute |
| `nasa:PIA07763` | Saturn's moon Rhea, almost whole and full of craters, grey (square) | NASA/JPL/Space Science Institute |
| `nasa:PIA21628` | Fine beige lines of Saturn's rings, very close up, from Cassini (landscape) | NASA/JPL-Caltech/SSI |
| `nasa:PIA21440` | **Artist concept.** Drawing of the Cassini spacecraft burning up in the top of Saturn's air (landscape) | NASA/JPL-Caltech |
| `nasa:PIA22767` | **Artist concept.** Drawing of Cassini flying between Saturn and its rings (landscape) | NASA/JPL-Caltech |
| `nasa:PIA08113` | The ground of Titan with hills and dry river channels, flattened view put together from Huygens pictures (landscape) | ESA/NASA/JPL/University of Arizona |

### Comets and asteroids (8)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:GSFC_20131121_ISON_m11384_Comet` | **Artist concept.** Video, 7.5 s. Animation: a comet nucleus steams near the sun and grows a cloud and a tail (landscape) | NASA/Goddard Space Flight Center |
| `nasa:GSFC_20200226_M4795_BennuGlobal` | **Artist concept.** Video, 40 s. Computer model of asteroid Bennu turning, built from OSIRIS-REx images and laser data; not direct footage (landscape) | NASA/Goddard Space Flight Center |
| `nasa:GSFC_20210511_M13857_OREx_Imagery` | Video, 10.4 s. Real OSIRIS-REx images of asteroid Bennu in a row, growing as the spacecraft gets closer (landscape) | NASA/Goddard Space Flight Center |
| `nasa:GSFC_20210415_M13837_Flyover` | Video, 5 s. Real OSIRIS-REx image of boulders and gravel on the surface of asteroid Bennu, with a very slow move (landscape) | NASA/Goddard Space Flight Center |
| `nasa:PIA05004` | The round pitted nucleus of comet Wild 2, black and white, from Stardust in 2004 (portrait) | NASA/JPL-Caltech |
| `nasa:PIA13577` | Five real images of the nucleus of comet Hartley 2 on one picture, taken while EPOXI flew past (landscape) | NASA/JPL-Caltech/UMD |
| `nasa:NHQ202007180001` | Comet NEOWISE in the night sky in July 2020; an upright frame also shows the line of the passing International Space Station at the top (landscape) | NASA/Bill Ingalls |
| `nasa:PIA00135` | The long cratered asteroid Ida, black and white, from Galileo in 1993 (portrait) | NASA/JPL |

### Space telescopes (9)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:Webb_Telescope_Mirror_Beauty_Shot_Resource_Reel` | Video, 9.6 s. Real footage of the gold main mirror of the Webb telescope in a clean room, no people (landscape) | NASA/Goddard Space Flight Center |
| `nasa:RomansSpacecraftIntegratedPayloadAssemblyTimelapse_1080` | Video, 13.6 s. Real time-lapse: technicians in white suits around the Roman space telescope in the clean room, faces covered (landscape) | NASA/Goddard Space Flight Center |
| `nasa:GSFC_20190626_WFIRST_m13235_WideField_60` | **Artist concept.** Video, 6.3 s. Animation: the Roman space telescope (called WFIRST then) turns in space and shows its solar panels (landscape) | NASA/Goddard Space Flight Center |
| `nasa:GSFC_20190626_WFIRST_m13235_widefield_Animation` | **Artist concept.** Video, 7.5 s. Animation: light enters the Roman space telescope (called WFIRST then) and bounces off its mirrors (landscape) | NASA/Goddard Space Flight Center |
| `nasa:Evolution_of_Galaxies_H264` | **Artist concept.** Video, 5.2 s. Animation: the Webb telescope in space with open gold mirror and sunshield (landscape) | NASA/Goddard Space Flight Center |
| `nasa:GSFC_20190725_TESS_m13238_First_Year` | **Artist concept.** Video, 5 s. Animation: the planet-hunting space telescope TESS turns in space (landscape) | NASA/Goddard Space Flight Center |
| `nasa:PIA18165` | The Hubble telescope in space against the edge of the Earth, 1997 (landscape) | NASA |
| `nasa:GSFC_20171208_Archive_e002151` | The Hubble telescope close up in orbit, photographed from the shuttle Atlantis in May 2009 (landscape) | NASA |
| `nasa:GSFC_20171208_Archive_e000162` | The gold main mirror of the Webb telescope standing in a clean room; an upright frame also shows two technicians in full suits from behind (portrait) | NASA/Goddard/Chris Gunn |

### Black holes (4)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:GSFC_20181002_SMBH_m13043_Simulation` | **Artist concept.** Video, 6.6 s. Computer simulation: two supermassive black holes circle each other in a ring of glowing gas, seen from above (landscape) | NASA/Goddard Space Flight Center |
| `nasa:GSFC_20181129_FERMI_m13104_Starlight` | **Artist concept.** Video, 6 s. Animation: the glowing disk around a supermassive black hole in a galaxy's centre, with a jet shooting out (landscape) | NASA/Goddard Space Flight Center |
| `nasa:PIA16695` | **Artist concept.** Drawing of a supermassive black hole with a bright disk of gas and a jet (landscape) | NASA/JPL-Caltech |
| `nasa:PIA22085` | **Artist concept.** Drawing of a black hole beside a star, with a glowing disk and a thin purple jet of hot gas; an upright frame shows only the black hole and its disk (landscape) | NASA/JPL-Caltech |

### Supernovae and neutron stars (6)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:GSFC_20190110_AT2018COW_m12855_4k` | **Artist concept.** Video, 16 s. Animation: one idea for the 2018 blast nicknamed the Cow, a bright ball of debris with two jets (landscape) | NASA/Goddard Space Flight Center |
| `nasa:GSFC_20181010_FERMI_m13058_Pulsar4K` | **Artist concept.** Video, 14.5 s. Animation: a pulsar, a spinning neutron star, sweeps two thin beams around (landscape) | NASA/Goddard Space Flight Center |
| `nasa:PIA17838` | The exploded star Cassiopeia A in X-rays, blue, green and red clouds (square) | NASA/JPL-Caltech/CXC/SAO |
| `nasa:PIA13119` | Infrared sky field full of stars and dust; the red ring at the left is Tycho's supernova remnant (square) | NASA/JPL-Caltech/UCLA |
| `nasa:PIA14884` | Puppis A, the red dusty remains of an exploded star, in infrared (portrait) | NASA/JPL-Caltech/UCLA |
| `nasa:PIA26274` | **Artist concept.** Drawing of a magnetar, a neutron star with green magnetic field lines, throwing out material (landscape) | NASA/JPL-Caltech |

### Galaxies (6)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:ARC-20190417-AAV3194-SOFIA-HeHMolecule-NarratedAnimation-NASAWeb` | **Artist concept.** Video, 7 s. Animation: a flight past many small galaxies; a big spiral galaxy slides into view only after 5 seconds (landscape) | NASA/Ames Research Center |
| `nasa:PIA15416` | The Andromeda galaxy in ultraviolet, blue-white rings of hot young stars (landscape) | NASA/JPL-Caltech |
| `nasa:PIA26276` | The Andromeda galaxy in infrared, red dust rings around a blue centre (landscape) | NASA/JPL-Caltech |
| `nasa:PIA15226` | The Sombrero galaxy from the side, bright centre and dark dust lane, from Hubble (landscape) | NASA/STScI/AURA |
| `nasa:PIA11796` | The spiral galaxy Messier 101 from above, in infrared from Spitzer (square) | NASA/JPL-Caltech/STScI |
| `nasa:PIA13316` | The Antennae, two galaxies running into each other, from Chandra, Hubble and Spitzer (portrait) | NASA/CXC/SAO/JPL-Caltech/STScI |

### Planets around other stars (2)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:GSFC_20190627_TESS_m13223_L98-59D_Full_Rotation` | **Artist concept.** Video, 29 s. Animation: how the exoplanet L 98-59 d might look, an orange cloudy world turning; square file, so the globe is cut at the edges (square) | NASA/Goddard Space Flight Center |
| `nasa:PIA21422` | **Artist concept.** Drawing of the seven planets of the star TRAPPIST-1 in a row; how they really look is not known (landscape) | NASA/JPL-Caltech |

### Jupiter and its moons (12)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:PIA04866` | Jupiter a bit more than half lit, with cloud bands and the Great Red Spot; a mosaic of Cassini images (portrait) | NASA/JPL/Space Science Institute |
| `nasa:PIA01384` | Jupiter's Great Red Spot and the swirling clouds beside it, close up, from Voyager 1 (landscape) | NASA/JPL |
| `nasa:PIA02873` | Whole Jupiter with the small dark shadow of its moon Europa; four Cassini images laid on a globe (landscape) | NASA/JPL/University of Arizona |
| `nasa:PIA21771` | **Artist concept.** Drawing of the Juno spacecraft over Jupiter; the south pole itself shows best in an upright frame (portrait) | NASA/JPL-Caltech |
| `nasa:PIA01081` | Jupiter's volcanic moon Io, yellow and spotted, with a blue plume from an active volcano at the edge; the colours include infrared (portrait) | NASA/JPL/University of Arizona |
| `nasa:PIA19048` | Jupiter's icy moon Europa with long red-brown cracks, natural colour, from Galileo images (landscape) | NASA/JPL-Caltech/SETI Institute |
| `nasa:PIA24681` | Jupiter's largest moon Ganymede in black and white, craters and bright streaks, from Juno in 2021 (portrait) | NASA/JPL-Caltech/SwRI/MSSS |
| `nasa:PIA00080` | Jupiter's moon Callisto covered in bright craters, a mosaic of Voyager images with straight cut edges on one side (square) | NASA/JPL |
| `nasa:PIA03451` | A thin crescent of Jupiter, from Cassini (portrait) | NASA/JPL/University of Arizona |
| `nasa:ARC-1989-AC89-0146-2` | **Artist concept.** Painting of the Galileo probe falling into Jupiter in steps: heat shield, parachute, the probe below it (landscape) | NASA/ARC |
| `nasa:ARC-1995-ACD95-0126` | **Artist concept.** Painting of the Galileo probe hanging under its parachute above the clouds of Jupiter (landscape) | NASA/ARC/Don Davis |
| `nasa:ARC-1989-AC89-0146-1` | **Artist concept.** Painting of the Galileo probe burning through the top of Jupiter's air as a streak of light (landscape) | NASA/ARC |

### Uranus and Neptune (6)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:PIA18182` | Uranus as a smooth pale blue ball, from Voyager 2 in 1986 (square) | NASA/JPL-Caltech |
| `nasa:PIA01490` | Uranus's moon Miranda, grey with ridges and grooves, from Voyager 2 in 1986 (portrait) | NASA/JPL/USGS |
| `nasa:PIA01492` | Neptune with the Great Dark Spot and white clouds, from Voyager 2 in 1989; the deep blue is exaggerated, the real planet is a much paler blue (landscape) | NASA/JPL |
| `nasa:PIA00317` | The lit part of Neptune's largest moon Triton: pinkish ice cap with dark streaks, from Voyager 2 in 1989; the colours include ultraviolet (landscape) | NASA/JPL/USGS |
| `nasa:PIA00340` | **Artist concept.** Neptune beside its moon Triton, a montage of Voyager 2 pictures (square) | NASA/JPL/USGS |
| `nasa:PIA01536` | Neptune's moon Triton half lit, from Voyager 2 (portrait) | NASA/JPL |

### Pluto and Charon (4)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:PIA19952` | Whole Pluto in enhanced colour with the pale heart-shaped plain, from New Horizons (square) | NASA/Johns Hopkins University Applied Physics Laboratory/Southwest Research Institute |
| `nasa:PIA19857` | Whole Pluto in close to true colour with its pale heart, from New Horizons (landscape) | NASA/Johns Hopkins University Applied Physics Laboratory/Southwest Research Institute |
| `nasa:PIA19948` | Icy mountains and a flat plain on Pluto at sunset, with layers of haze over the horizon (landscape) | NASA/Johns Hopkins University Applied Physics Laboratory/Southwest Research Institute |
| `nasa:PIA19968` | Pluto's largest moon Charon in enhanced colour, grey with a reddish north pole (square) | NASA/Johns Hopkins University Applied Physics Laboratory/Southwest Research Institute |

### Voyager (4)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:PIA04495` | **Artist concept.** Drawing of a Voyager spacecraft with its white dish, against the stars (landscape) | NASA/JPL |
| `nasa:PIA22835` | **Artist concept.** Drawing of Voyager 1 and Voyager 2 outside the bubble the sun makes, the heliosphere (landscape) | NASA/JPL-Caltech |
| `nasa:PIA21746` | Launch of Voyager 1 on a Titan/Centaur rocket, 5 September 1977 (portrait) | NASA/JPL-Caltech/KSC |
| `nasa:PIA23645` | Pale Blue Dot: Earth as a tiny speck in a ray of sunlight, from Voyager 1 in 1990; soft, enlarged from 666 pixels (landscape) | NASA/JPL-Caltech |

### Nebulae (5)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:PIA01322` | The Orion nebula in glowing green, orange and red, from Spitzer and Hubble (square) | NASA/JPL-Caltech/STScI |
| `nasa:PIA15817` | The Helix nebula, the glowing shell of a dying star that looks like an eye, in infrared and ultraviolet (square) | NASA/JPL-Caltech |
| `nasa:PIA23121` | The red butterfly-shaped nebula W40, where stars are born, in infrared from Spitzer (landscape) | NASA/JPL-Caltech |
| `nasa:PIA23647` | The Tarantula nebula, magenta and green clouds of dust and gas, in infrared from Spitzer (landscape) | NASA/JPL-Caltech |
| `nasa:PIA13014` | The Soul nebula, green and red clouds around a star cluster, in infrared from WISE (landscape) | NASA/JPL-Caltech/UCLA |

### Stars and the Milky Way (3)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:PIA20468` | Trumpler 14, a cluster of bright blue-white stars in our galaxy, from Hubble (square) | NASA/STScI |
| `nasa:PIA13121` | The Pleiades star cluster wrapped in dust, in infrared from WISE (landscape) | NASA/JPL-Caltech/UCLA |
| `nasa:PIA13932` | The crowded centre of our Milky Way, stars and glowing dust, in infrared from Spitzer (landscape) | NASA/JPL-Caltech |

### Vacuum chamber (1)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:jsc2022e045240` | People in orange pressure suits behind the round window of a vacuum chamber at Johnson, a suit test in June 2017 (landscape) | NASA / Radislav Sinyak |

### Spacewalks (2)

| Spec | Shows | Credit |
|---|---|---|
| `nasa:s84-27017` | Astronaut Bruce McCandless flying free with the big jetpack above the Earth, February 1984 (square) | NASA |
| `nasa:S84-27031` | A tiny astronaut (Bruce McCandless) alone in the black above the Earth, without a line, February 1984 (square) | NASA |
