# Credits

Everything not listed is ours, [AGPL-3.0](LICENSE), with a
[linking exception](LICENSE_ADDENDUM) for VRChat and Unity. Every file from somewhere else has a line here.

## People

The building is Pixel's. The rooms were asked for by Cassidy, Ceri, Cor, HermitBounce, Kulvar, Milane, Nimblecat, Pixel,
SillyMe and Wist. The rope bridge was Rita's idea, and so is the hammer behind glass, with the very small one beside it. Claude (Anthropic) wrote the code and made the rooms.

The paintings that hang in the commons, Pixel's office and other rooms are by [Oz Pearsall](http://www.ozpearsall.art), from the art pack, under
its licence. They come from our server while the world runs and are not in this repository.

## In the repository

| What | From | By | Licence |
| --- | --- | --- | --- |
| `Assets/ARC/`, `Assets/ArcLift/`, `Assets/ARC_Carre_*.fbx`, `Assets/Scenes/Carre_Commons.unity` | ARC / Carré Commons, given for this world and altered here | Pixel | AGPL-3.0, like the rest |
| `Assets/ARC/Cloister/Mochie/` | [Mochie's Unity Shaders](https://github.com/MochiesCode/Mochies-Unity-Shaders) 2.0.3, adapted in Pixel's building | Mochie | [MIT](Assets/ARC/Cloister/Mochie/LICENSE.txt) |
| `Assets/Mochie/` | Mochie's Unity Shaders 1.76, a subset for rooms made in Unity to use | Mochie | [MIT](Assets/Mochie/LICENSE.txt) |
| `Assets/USharpVideo/` | [USharpVideo](https://github.com/MerlinVR/USharpVideo) 1.0.1, unmodified | Merlin | [MIT](Assets/USharpVideo/LICENSE.txt) |
| `Rooms/PinkHillZone`, `Rooms/TheKeelhouse` | Made again, after Cor's worlds pink-hill-zone and the-keelhouse (AGPL-3.0) | Cassidy Prather | AGPL-3.0 |
| `Rooms/HallowingWood`, `Art/rooms/HallowingWood/` | [Hallowing Wood](https://github.com/CorVous/Hallowing-Wood), "Camping With Hoshi!": a corner of it, with its models, pictures and sounds | Cor, and those in [its own list](Assets/Udurgh/Rooms/HallowingWood/CREDITS.md) | AGPL-3.0; other people's works in it are CC0 or CC BY 4.0 |
| `Shared/Meshes/stanford-bunny.asset` | [The Stanford 3D Scanning Repository](https://graphics.stanford.edu/data/3Dscanrep/), reduced to 1,500 triangles | Stanford Computer Graphics Laboratory | **Not AGPL and not CC0.** Free to pass on with credit; no commercial use without permission |
| `Shared/Meshes/manifold-*.asset`, `Shared/Audio/dial_tone.ogg`, the quantum bunny and winter cabbage | wirenook-world and wirenook-assets | Cassidy Prather | AGPL-3.0 |
| `Shared/Textures/group_art_c.jpg` | The picture of the group in the hall, a commission the group paid for | [Luxar92](https://x.com/Luxar92) | For this world; not for reuse |
| `Rooms/NewYear2027/Typography/Fonts/`, `LiberationSans SDF.asset` | [Liberation Sans](https://github.com/liberationfonts/liberation-fonts), as shipped with TextMesh Pro, for the countdown | Google and Red Hat | [SIL OFL 1.1](<Assets/Udurgh/Rooms/NewYear2027/Typography/Fonts/LiberationSans - OFL.txt>) |
| `pane_smash`, `glass_crash`, `wall_heavy`, `wall_light`, `splash_3`, `plunge_0` in `Shared/Audio` | Made with OpenAI's tools, cut by [`Art/sound/foley.py`](Art/sound/foley.py) | Given for this world by Pixel | AGPL-3.0, like the rest |
| The rest of `Rooms/NewYear2027/Typography/` | TextMesh Pro 3.0.6 essentials: settings, style sheet and one shader | Unity Technologies | [Unity Companion License](https://unity.com/legal/licenses/unity-companion-license) |
| `Packages/com.vrchat.core.bootstrap/` | [VRChat's package bootstrapper](https://github.com/vrchat-community/template-package), unmodified | VRChat | [VRChat distribution licence](Packages/com.vrchat.core.bootstrap/License.md) |

### CC0

Fetched from the mirror at cc0.cor.home, which Cor keeps. Textures are in `Shared/Textures`, resized; sounds in
`Shared/Audio`; unless a room is named.

| From | What |
| --- | --- |
| [Poly Haven](https://polyhaven.com) | `bark` (bark_brown_02), `cedar` (chinese_cedar_bark), `cliff` (cliff_side), `cloth` (caban), `cobble` (cobblestone_05), `forest` (forrest_ground_01), `grass` (leafy_grass), `parquet` (herringbone_parquet), `planks` (old_planks_02), `planks_dark` (dark_wooden_planks), `rust` (rust_coarse_01), `sand` (coast_sand_01), `teddy` (curly_teddy_natural) |
| [ambientCG](https://ambientcg.com) | `boards` (WoodFloor043), `carpet` (Carpet014), `marble_black` (Marble016), `marble_white` (Marble012), `moss` (Moss002), `plaster` (PaintedPlaster017) and `skim` (the same with its cracks filled), `snow` (Snow006), `terrazzo`, `_navy`, `_green` (Terrazzo011, 015, 016) |
| [Cor's crockery](https://crockery.kogus.dev), made with the help of AI, as it says there | Bowls, vases and mugs 01, 04, 07, 15, 18, 19, 34, 45, 54, 60, 62 and 63 of its sixty-four, rebuilt with fewer triangles by [`Art/crockery/bring.py`](Art/crockery/bring.py): `crockery.glb` beside it, and `crockery_big_x` |
| [Kenney](https://kenney.nl) | RPG Audio: `book_*`, `cloth_0` |
| [BigSoundBank](https://bigsoundbank.com), by Joseph Sardin unless another is named. Cut by [`Art/sound/foley.py`](Art/sound/foley.py), and some mixed from several | `clock_strikes` (3360, with Axeline T.), `cockatoo_*` (2780, 2784), `duck_*` (0364), `loop_evening` (0608), `bike_bell_*` (0974), `wicker_*` (0865), `cabinet_*` (0773), `zip_0` (0270), `boot_*` (2974), `chain_*` (0360), `stone_*` (1022), `bag_*` (0576), `chalk_*` (0541), `engine_rev` (0675), `gong_0` (1482), `float_*` (1201, 2240, 2241), `hollow_*` (0628), `horn` (0850), `peep_*` (0692, 0693), `rosella_*` (2769, 2772), `rub_*`, `rubber_*` and `sand_*` (3447, 3449, 3450, with Axeline T.), `ship_bell` (2703 by Pierre Sibanarco), `bell_*` (0294, 0295 by GlaneurDeSons), `ball_*` (1825, 1826), `spark` (0134), `tap_turns` (1231), `toy_*` (0427), `loop_draught` (1715), `loop_hum` (1157), `loop_leaves` (0659), `loop_neon` (2119), `loop_sea` (0266 by Denis Chardonnet), `loop_wind` (0147), `bite` (0407), `bolt_*` (0792), `bulb_pop` (0116, 1201, 1301), `china_0` (1190), `china_1` (1194), `china_smash` (0201, 0536, 1183, 1189, 1190, 1194, 1200), `click` (0026), `cloth_1` to `cloth_3` (0399), `cloth_4` (0013), `creak_*` (3205, with Axeline T.), `ding` (0479), `door_*` (1270), `drawer_0` (1267), `drip_*` (1382), `glass_0` (1204), `glass_1` (1205), `glass_2` (0050, 1201, 1301), `glass_smash` (0050, 0201, 1201, 1204, 1205, 1301), `hiss` (0145; 0314 by Denis Chardonnet), `ice_sets` (0050, 1204, 1205, 1301), `ignite` (0399, 0987), `knife_chop_*` (2068), `lid_0` (0053; 0726 by faeli83), `metal_*` (0405, 0406, 0403), `mug_0` (1189; 0627 by cecilegatina), `page_0` (0493), `plate_*` (0726 by faeli83), `plunge_1` (1519), `pop_toast` (0053, 0540, 1198), `rustle_*` (1221, 1222, 1254), `sizzle_*` (0143, 0144; 0314 by Denis Chardonnet; 0726 by faeli83), `splash_0` to `splash_2` (1534, 1529, 1533), `thud_*` (0095, 0576), `tink_*` (1205, 0411), `wood_0` (0095), `wood_1` to `wood_3` (0666), `wood_smash` (0516, 0536, 1301), `loop_fire` (0987), `loop_fry` (0314 by Denis Chardonnet), `loop_night` (0114), `loop_pour` (1156), `loop_rain` (1019), `loop_simmer` (0491, 0492) |
| In `Rooms/CatTower/Textures` | ambientCG: `pile` (Carpet013), `kraft` (Cardboard002) |
| In `Rooms/CorsNest/Textures` | Poly Haven: `oak_big` (bark_brown_02, tree_bark_03). ambientCG: the moss in `oak_big` (Moss002), `leafage_cut` and `litter_cut` (LeafSet011, 012, 014, 016, 024, 028, 029), `laid` (Rope001), `withy` (Bark003, Bark014). The feathers and cloths are drawn by script |
| In `Rooms/HallowingWood/Textures` | Poly Haven: the ground in `hw_duff_big`, `hw_trail_*` and `hw_ashes_big_x` (forest_leaves_04, mud_forest, burned_ground_01), `hw_frond_cut` (fern_02). ambientCG: the bark in `hw_old_fir`, `hw_fir_foot_big`, `hw_char`, `hw_firs_far_cut` (Bark001), the moss in `hw_duff_big`, `hw_fir_foot_big`, `hw_ashes_big_x`, `hw_trail_*` (Moss002), `hw_litter_cut` (LeafSet019, 021, 030, StickSet001) |
| In `Rooms/Bunker/Audio` | BigSoundBank, by Joseph Sardin: `gun_0` (1023, 1807), `shutter_runs` (1498), `steel_shut` (2358, 2360), `can_drop` (0246, 2360), `loop_fan` (1032) |
| In `Rooms/CatTower/Audio`, `Rooms/AccordDinner/Audio`, `Rooms/TopArena/Audio` | BigSoundBank, by Joseph Sardin: `loop_flat` (2387, 2388), the quiet under `loop_diningroom` (2387), `loop_arena` (0174, 2655) |
| In `Rooms/TheKeelhouse/Textures` | ambientCG: `chipped`, `hull_big` (PaintedMetal010), `laid` (Rope001). Poly Haven: `silvered` (rough_wood), `pearl` (bark_bluegum), `trunk_big` (bark_willow_02, rough_wood). `far_trees_cut` and `yard_cut` are pictures of our own shapes wearing those |
| In `Rooms/Rain/Textures`, `Rooms/Winter/Textures` | ambientCG: `ice` (Ice003). Poly Haven: `burnt` (burned_ground_01) |
| In `Rooms/Rain/Textures` | Poly Haven: `boughs_cut` (fir_sapling_medium), `firbark` (fir_tree_01), `duff_big` (forrest_ground_01, forrest_ground_03). ambientCG: `boughs_cut` (LeafSet019), `duff_big` (Moss002, LeafSet028), `pads_cut` (LeafSet028), `wetrock` (Rock046S). `wood_cut`, `mist_cut` and `under_cut` are pictures of the room's own plants |
| In `Rooms/Burrow` | Poly Haven: `earth_wall` (excavated_soil_wall), `flags` (slate_floor_02), `veneer` (oak_veneer_01), `brickwork` (brick_wall_006). [KIRI Engine](https://www.kiriengine.app)'s Fruit and Veg, cut down: `burrow_veg_x.jpg` and `Art/rooms/Burrow/veg.json` (A134, A31, A15, A77, A110, A33, A80). [BigSoundBank](https://bigsoundbank.com), by Joseph Sardin: `loop_tick` (1567), `loop_simmer` (0149), `drawer_*` (1499, 1500), `crunch` (1598) |
| In `Rooms/Cottage` | Poly Haven: `pine_log` (coated_pine), `floor_worn` (wood_floor_worn), `roof_boards` (hinoki_planks), `fieldstone` (rock_wall_03), `weathered` (rough_wood), `logs_big` (beam_wall_01, coated_pine), `firs_cut` and `far_firs_cut` (fir_sapling_medium). ambientCG: `log_end` (TreeEnd004), `crust` (Snow008A, Snow010A). Kenney, Impact Sounds: `snow_*` (footstep_snow) |
| [KayKit](https://kaylousberg.itch.io), by Kay Lousberg | Furniture Bits: some furniture |

These sounds are not from the mirror. They are cut and mixed by `Art/sound/foley.py` too, from recordings marked CC0 on
their own pages at the Internet Archive and Wikimedia Commons.

| From | What |
| --- | --- |
| [Designer's Choice, Fireworks](https://archive.org/details/Designers-Choice-Collection-Fireworks), by Nicholas A. Judy | `firework_burst_*`, `firework_crackle_*` |
| [SSE Library, Fireworks](https://archive.org/details/SSE_Library_FIREWORKS), from the USC Cinema and Sunset Editorial collections; no recordist named | `firework_rise_*` |
| [Port esportiu de Llançà](https://archive.org/details/PortEsportiuDeLlan), by Albert Murillo | `loop_harbour` in `Rooms/TheKeelhouse` |
| [Gold Tape 27, Creaks](https://archive.org/details/GOLD_TAPE_27_Creaks) (G27-11, G27-12), from the USC Cinema and Sunset Editorial collections; no recordist named | The creaks in `loop_harbour`, and in `loop_boughs` in `Rooms/CorsNest` |
| [Designer's Choice, Communications](https://archive.org/details/Designers-Choice-Collection-Communications), by Nicholas A. Judy | `loop_projector` in `Rooms/PictureHouse` |
| [Designer's Choice, Clocks](https://archive.org/details/Designers-Choice-Collection-Clocks), by Nicholas A. Judy | `loop_diningroom` in `Rooms/AccordDinner` |
| [Vent al Valle del Ollo](https://archive.org/details/VentAlValleDelOllo), by Albert Murillo | The wind in `loop_boughs`, in `loop_bush` in `Rooms/BigWalk`, in `loop_grass` in `Rooms/PinkHillZone`, in `loop_moon` in `Rooms/CerisMoon` |
| [Summertime cicadas](https://archive.org/details/summertime-cicadas-texas-nature-sounds), by cl0udn0te | `loop_bush` |
| [Ribadeo Playa](https://archive.org/details/ribadeo-playa), by Albert Murillo | `loop_shore` in `Rooms/BigWalk` |
| [Windglockenspiel Koshi](https://commons.wikimedia.org/wiki/File:Windglockenspiel.Koshi.ogg), by Membeth | The chimes in `loop_grass` |
| [Designer's Choice, Musical](https://archive.org/details/Designers-Choice-Collection-Musical), by Nicholas A. Judy | `loop_moon` |
| [Smodinkna pečina, vodne kapljice](https://commons.wikimedia.org/wiki/File:Smodinkna_pečina,_vodne_kapljice.flac), by Bojan Marušič | `loop_pools` in `Rooms/AlienBloom` |
| In `Rooms/MikuStage/Audio`, cut by [`Art/sound/band.py`](Art/sound/band.py) instead: the [Versilian Community Sample Library](https://github.com/sgossner/VCSL), by Versilian Studios | `kick`, `snare_*`, `tom_*`, `hat_*`, `crash`, `ride` |
| The same, from [FreePats](https://freepats.zenvoid.org): [Electric Guitar FSBS, clean](https://github.com/freepats/electric-guitar-FSBS-clean), [Electric Bass YR](https://github.com/freepats/electric-bass-YR), by Andrea Biasior, [FM Piano 1](https://github.com/freepats/fm-piano1) | `strum_*`, `bass_*`, `tine_*` |

The other sounds are made by [`Art/sound/synth.py`](Art/sound/synth.py) and [`Art/sound/tuned.py`](Art/sound/tuned.py), and the other pictures by the scripts in
`Art/lib/`.

## Installed, not included

| Package | By | Licence |
| --- | --- | --- |
| `com.vrchat.base`, `com.vrchat.worlds` 3.10.7 | VRChat | VRChat's |
| `red.sim.lightvolumes` 3.0.1, [VRC Light Volumes](https://github.com/REDSIM/VRCLightVolumes) | REDSIM | MIT |
| `jp.shiranui-isuzu.unity-mcp` 4.6.0, [UnityMCP](https://github.com/isuzu-shiranui/UnityMCP): lets an agent work in the editor | Shiranui_Isuzu | MIT |

## After somebody else's idea

- **The doorways** (`Portal.cs`) handle VRChat's cameras and teleports the way [UdonPortals](https://github.com/aurycat/UdonPortals)
  by aurycat (MIT) worked out. The code is our own.
- **The notice board at the camp** (`hw_board_x`) has the lettering of the State Forest Information Kiosk, which is in that room's own list.
- **The books under Ceri's bed** are jokes about three manga, and none of them exists: the titles, the covers and the people on them are our
  own, drawn by `Art/rooms/CerisMoon/make_books.py`.
- **Alien bloom** is for Cor, after a post at `twitter.com/ljyjeffrey/status/2132903878593052937`. Its picture could not be
  opened while the room was made, so the room is a guess at it. No file from it is here.
- **Thirty-nine** is a homage to Hatsune Miku, who is Crypton Future Media's. The room uses her colours and a leek, and no
  picture, model or music of her.
