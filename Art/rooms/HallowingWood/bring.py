"""Brings models and pictures over from a clone of the Hallowing Wood, made small enough for a room.

    uv run --no-project --python 3.11 --with bpy==5.0.1 --with pillow --with numpy \
        python Art/rooms/HallowingWood/bring.py <the clone> [models] [pictures] [notice] [credits]

Building the room does not need this, nor the clone: what it wrote is in the repository. Run it to bring more, and
add the source to SOURCES, so that CREDITS.md and the notice board in the room both say whose it is.
"""
import math
import pathlib
import re
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
ROOM = REPO / "Assets/Udurgh/Rooms/HallowingWood"
AXES = Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # as in kit.py
PROPS, TENT, BUILD, STONES = "Assets/Campsite/Props/", "Assets/CampfireTent/", "Assets/Buildings/Models/", "Assets/Boulders/Models/"
WOOD, TREES, GROUND = "Assets/Campsite/Wood/", "Assets/Campsite/Trees/", "Assets/Campsite/Ground/"
BY, ZERO, AGPL = "CC BY 4.0", "CC0 1.0", "AGPL-3.0"
PH, SF = "https://polyhaven.com/a/", "https://sketchfab.com/3d-models/"
MADE = "the Hallowing Wood"

# key: title, author, where from, licence
SOURCES = {
    "shed": ("Old Wooden Shed", "donnichols", SF + "old-wooden-shed-761c0879b18041e1a42bc10de88d2228", BY),
    "shack": ("Caretaker shack", "Yury Misiyuk", SF + "caretaker-shack-ca47bd3814be4da4b9689d0fd14ae184", BY),
    "kiosk": ("State Forest Information Kiosk", "Edward González-Tennant", SF + "state-forest-information-kiosk-343bc200cc724290bd7a1d048064dbc1", BY),
    "angular": ("Mossy Forest Rock - Photogrammetry Scan (Retopo)", "AirSickLowLander", SF + "bbaab2e90e7746dd969cecee61fcfbc1", BY),
    "mound": ("Mossy Beach Boulder Photoscan", "EFX (sixonetwo)", SF + "26d9808f1ff64dc2a7e2d27bc9ab6ffe", BY),
    "mossy": ("White mossy stone formation", "Qzmaj", SF + "9fa361cea69d4c3681e3a518661c5712", BY),
    "round": ("Forest Boulder", "Gaby4545", SF + "aa08e2291bc149198beb9ec8b4e39598", BY),
    "slab": ("Mossy Rock", "Moshe Caine", SF + "a5189f4188d34528be754bd2a2d65c2e", BY),
    "bag": ("Sleeping bag", "Tactical_Gamer", SF + "sleeping-bag-8098c046310445b6b15c0f1466509e35", BY),
    "cooler": ("Esky Cooler", "rileylane", SF + "esky-cooler-1424536a79474381b1a85f7691656b88", BY),
    "firs": ("Douglas firs", MADE + ", with needles from Fir Tree 01 by Rob Tuytel and Rico Cilliers (CC0)", PH + "fir_tree_01", AGPL),
    "tent": ("Pitchable dome tent", MADE, "", AGPL),
    "sack": ("Stuff sack", MADE, "", AGPL),
    "tapes": ("Tape labels, lettered in Caveat (SIL OFL)", MADE, "", AGPL),
    "firewood": ("Firewood", MADE + ", from Pine Bark by Dimitrios Savva, and Tree End 004 and Wood 046 by ambientCG", PH + "pine_bark", ZERO),
    "oxalis": ("Oxalis patches", MADE + ", with a leaf from Shrub Sorrel 01 by Rico Cilliers", PH + "shrub_sorrel_01", ZERO),
    "moss": ("Moss mounds and moss carpet", MADE, "", AGPL),
    "leaves": ("Forest Leaves 02", "Rob Tuytel", PH + "forest_leaves_02", ZERO),
    "mud": ("Mud Forest", "eye-candy.xyz", PH + "mud_forest", ZERO),
    "scorch": ("Burned Ground 01", "Rob Tuytel", PH + "burned_ground_01", ZERO),
    "coals": ("Lava 002", "ambientCG", "https://ambientcg.com/a/Lava002", ZERO),
    "tarpcloth": ("Fabric 023", "ambientCG", "https://ambientcg.com/a/Fabric023", ZERO),
    "fern": ("Fern 02", "Rob Tuytel, Rico Cilliers", PH + "fern_02", ZERO),
    "grass": ("Grass Medium 02", "Rico Cilliers", PH + "grass_medium_02", ZERO),
    "shrub": ("Shrub 02", "Rico Cilliers", PH + "shrub_02", ZERO),
    "rocks": ("Rock Moss Set 02", "Kless Gyzen", PH + "rock_moss_set_02", ZERO),
    "pit": ("Stone Fire Pit", "Sebastian Platen", PH + "stone_fire_pit", ZERO),
    "picnic": ("Wooden Picnic Table", "Ulan Cabanilla", PH + "wooden_picnic_table", ZERO),
    "crate": ("Wooden Crate 01", "James Ray Cock", PH + "wooden_crate_01", ZERO),
    "axe": ("Wooden Axe", "Ulan Cabanilla", PH + "wooden_axe", ZERO),
    "stool": ("Folding Wooden Stool", "Ulan Cabanilla", PH + "folding_wooden_stool", ZERO),
    "stump": ("Tree Stump 01", "Rob Tuytel", PH + "tree_stump_01", ZERO),
    "trunk": ("Dead Tree Trunk 02", "Jenelle van Heerden, Rico Cilliers", PH + "dead_tree_trunk_02", ZERO),
    "pier": ("Modular Wooden Pier", "Rico Cilliers", PH + "modular_wooden_pier", ZERO),
    "hurricane": ("Lantern 01", "Rajil Jose Macatangay", PH + "Lantern_01", ZERO),
    "lantern": ("Wooden Lantern 01", "James Ray Cock", PH + "wooden_lantern_01", ZERO),
    "bucket": ("Wooden Bucket 01", "James Ray Cock", PH + "wooden_bucket_01", ZERO),
    "spade": ("Rusted Spade 01", "Blemonade", PH + "rusted_spade_01", ZERO),
    "boombox": ("Boombox", "Thomas Paul Mouilleron", PH + "boombox", ZERO),
    "cassette": ("Cassette Player", "Oday Abuzaeed", PH + "cassette_player", ZERO),
    "pan": ("Brass Pan 01", "Rico Cilliers", PH + "brass_pan_01", ZERO),
    "duck": ("Rubber Duck Toy", "Plat251", PH + "rubber_duck_toy", ZERO),
    "ball": ("Mini-Game Variety Pack, ball", "Kay Lousberg", "https://kaylousberg.com", ZERO),
    "sailboat": ("Watercraft Kit, boat-sail-a", "Kenney", "https://kenney.nl/assets/watercraft-kit", ZERO),
}

# source, new file, new object, old file, old objects (a pattern), triangles, {old material: new material}
MODELS = [
    ("shed", "shed", "walls", BUILD + "07_old_wooden_shed/07_old_wooden_shed.fbx", "^Base_", 2300, {"Tex1": "hw_shed", "Tex2": "hw_shed_roof"}),
    ("shed", "shed", "roof", BUILD + "07_old_wooden_shed/07_old_wooden_shed.fbx", "^Roof_", 1100, "hw_shed_roof"),
    ("shack", "shack", "shack", BUILD + "36_caretaker_shack/36_caretaker_shack.fbx", "Box|Cylinder|Object023", None,
     {"Down": "hw_shack_wall", "material.001": "hw_shack_gable", "material": "hw_shack_gable", "Material_2143883280": "hw_shack_window", "Kozirek": "hw_shack_trim", "Shifer": "hw_shack_roof"}),
    ("kiosk", "kiosk", "kiosk", BUILD + "30_info_kiosk/30_info_kiosk.fbx", ".", None, "hw_kiosk"),
    ("angular", "boulders", "angular", STONES + "boulder_angular/boulder_angular.fbx", "LOD0", 1300, "hw_boulder_angular"),
    ("mound", "boulders", "mound", STONES + "boulder_moss_mound/boulder_moss_mound.fbx", "LOD0", 1100, "hw_boulder_mound"),
    ("mossy", "boulders", "mossy", STONES + "boulder_moss_white/boulder_moss_white.fbx", "LOD0", 1200, "hw_boulder_mossy"),
    ("round", "boulders", "round", STONES + "boulder_round/boulder_round.fbx", "LOD0", 1000, "hw_boulder_round"),
    ("slab", "boulders", "slab", STONES + "boulder_slab/boulder_slab.fbx", "LOD0", 1000, "hw_boulder_slab"),
    *[("rocks", "rocks", "rock_" + n, PROPS + "rock_moss_set_02/rock_moss_set_02.fbx", f"rock{n}_LOD0", 420, "hw_rocks") for n in ("07", "08")],
    *[("fern", "plants", "fern_" + n, PROPS + "fern_02/fern_02.fbx", f"_{n}_LOD1", None, "hw_fern") for n in "abcd"],
    *[("grass", "plants", "grass_" + n, PROPS + "grass_medium_02/grass_medium_02.fbx", f"_{n}_LOD1", None, "hw_grass") for n in "cde"],
    *[("shrub", "plants", "shrub_" + n, PROPS + "shrub_02/shrub_02.fbx", f"_{n}_LOD1", None, "hw_shrub") for n in "abc"],
    *[("oxalis", "plants", "oxalis_" + n, WOOD + "groundcover.fbx", f"oxalis_patch_{n}", None, "hw_oxalis") for n in "ac"],
    *[("moss", "plants", "moss_" + n, WOOD + "groundcover.fbx", f"moss_mound_{n}", None, "hw_moss") for n in "abc"],
    ("pit", "wood", "pit", PROPS + "stone_fire_pit/stone_fire_pit.fbx", "LOD0", 1900, "hw_pit"),
    *[("firewood", "wood", new, WOOD + "firewood.fbx", f"^{old}$", t, {"wood_bark": "hw_bark", "wood_end": "hw_wood_end", "wood_split": "hw_wood_split", "pinecone": "hw_bark"})
      for new, old, t in (("round", "log_round", 200), ("half", "log_half_a", 150), ("quarter_a", "log_quarter_0", 110), ("quarter_b", "log_quarter_1", 110),
                          ("block", "log_round", 700),
                          ("stick_a", "stick_a", None), ("stick_b", "stick_b", None), ("stick_c", "stick_c", None))],
    ("stump", "wood", "stump", PROPS + "tree_stump_01/tree_stump_01.fbx", "LOD0", 1000, "hw_stump"),
    ("trunk", "wood", "trunk", PROPS + "dead_tree_trunk_02/dead_tree_trunk_02.fbx", "LOD0", 1300, "hw_trunk"),
    ("pier", "pier", "deck", PROPS + "modular_wooden_pier/modular_wooden_pier.fbx", "section_03_LOD0", 1600, {"modular_wooden_pier_planks": "hw_pier", "*": "hw_pier_poles"}),
    ("pier", "pier", "landing", PROPS + "modular_wooden_pier/modular_wooden_pier.fbx", "section_01_LOD0", 1600, {"modular_wooden_pier_planks": "hw_pier", "*": "hw_pier_poles"}),
    ("tent", "tent", "body", TENT + "Models/tent_pitch.fbx", "^tent_body__body|^tent_door_roll__body", 3600, "hw_tent"),
    ("tent", "tent", "trim", TENT + "Models/tent_pitch.fbx", "^tent_body__webbing|^tent_door_roll__webbing", 900, "ink"),
    ("tent", "tent", "poles", TENT + "Models/tent_pitch.fbx", "^tent_pole_._", 900, {"tent_pole": "steel", "tent_alu": "steel", "tent_plastic": "ink"}),
    ("tent", "tent", "stake", TENT + "Models/tent_parts.fbx", "^tent_stake__alu", 90, "steel"),
    ("bag", "bag", "bag", "Assets/SleepingBags/Models/sleeping_bag.fbx", ".", None, {"lining": "hw_bag", "shell": "hw_bag_shell"}),
    ("picnic", "camp", "picnic", PROPS + "wooden_picnic_table/wooden_picnic_table.fbx", "LOD0", 2000, {"wooden_picnic_table_bottom": "hw_table_legs", "wooden_picnic_table_table": "hw_table_top"}),
    ("hurricane", "camp", "hurricane", "Assets/Lights/Models/light_hurricane.fbx", ".", 2600, {"Lantern_01_brass": "hw_hurricane", "Lantern_01_glass": "hw_lantern_glass"}),
    # From here on the pictures share one sheet, SHEET, in this order.
    ("crate", "camp", "crate", PROPS + "wooden_crate_01/wooden_crate_01.fbx", "LOD0", 640, "#0"),
    ("stool", "camp", "stool", PROPS + "folding_wooden_stool/folding_wooden_stool.fbx", "LOD0", 760, "#1"),
    ("axe", "camp", "axe", PROPS + "wooden_axe/wooden_axe.fbx", "LOD0", 700, "#2"),
    ("spade", "camp", "spade", TENT + "Models/kit_shovel.fbx", ".", 700, "#3"),
    ("bucket", "camp", "bucket", TENT + "Models/kit_bucket.fbx", ".", 1000, "#4"),
    ("lantern", "camp", "lantern", TENT + "Models/kit_lantern.fbx", ".", 1000, {"wooden_lantern_01": "#5", "wooden_lantern_01_glass": "hw_lantern_glass"}),
    ("cooler", "camp", "cooler", "Assets/Cooler/Models/esky_cooler.fbx", "esky_cooler", None, "#6"),
    ("cooler", "camp", "cooler_lid", "Assets/Cooler/Models/esky_cooler.fbx", "esky_lid", None, "#6"),
    ("boombox", "camp", "boombox", "Assets/Cassettes/Boombox/boombox.fbx", ".", 2000, {"boombox": "#7", "boombox_speakers": "#8"}),
    ("cassette", "camp", "cassette", "Assets/Cassettes/Model/cassette.fbx", ".", 300, "#9"),
    ("pan", "camp", "pan", "Assets/Campsite/Scans/brass_pan_01/brass_pan_01.fbx", ".", 640, "#10"),
    ("sack", "camp", "sack", "Assets/SleepingBags/Models/stuff_sack.fbx", ".", None, "#11"),
    ("duck", "camp", "duck", "Assets/LakeToys/Models/lake_duck.fbx", ".", 800, "#12"),
    ("sailboat", "camp", "sailboat", "Assets/LakeToys/Models/lake_sailboat.fbx", ".", None, "#13"),
    ("ball", "camp", "ball", "Assets/LakeToys/Models/lake_ball.fbx", ".", None, "#14"),
]
# Trees that the wood kept only as Unity's own packed meshes. The first piece of each is bark, the second needles.
FIRS = [(f"{v}_{lod}", f"Assets/Campsite/Generated/fir_{v}_LOD{lod}_merged.asset") for v, lod in (("v1", 1), ("v5", 1), ("v4", 1), ("v2", 2), ("v4", 2), ("v5", 2))]
SHEET = [  # what is on the shared sheet, and its bumps
    (PROPS + "wooden_crate_01/wooden_crate_01_diff_2k.jpg", PROPS + "wooden_crate_01/wooden_crate_01_nor_gl_2k.jpg"),
    (PROPS + "folding_wooden_stool/folding_wooden_stool_diff_2k.jpg", PROPS + "folding_wooden_stool/folding_wooden_stool_nor_gl_2k.jpg"),
    (PROPS + "wooden_axe/wooden_axe_diff_2k.jpg", PROPS + "wooden_axe/wooden_axe_nor_gl_2k.jpg"),
    (TENT + "Textures/rusted_spade_01_albedo.jpg", TENT + "Textures/rusted_spade_01_normal.jpg"),
    (PROPS + "wooden_bucket_01/wooden_bucket_01_diff_2k.jpg", PROPS + "wooden_bucket_01/wooden_bucket_01_nor_gl_2k.jpg"),
    (PROPS + "wooden_lantern_01/wooden_lantern_01_diff_2k.jpg", PROPS + "wooden_lantern_01/wooden_lantern_01_nor_gl_2k.jpg"),
    ("Assets/Cooler/Textures/cooler_albedo.png", "Assets/Cooler/Textures/cooler_normal.png"),
    ("Assets/Cassettes/Boombox/boombox_albedo.jpg", "Assets/Cassettes/Boombox/boombox_normal.png"),
    ("Assets/Cassettes/Boombox/boombox_speakers_albedo.jpg", None),
    ("Assets/Cassettes/Model/cassette_albedo.jpg", "Assets/Cassettes/Model/cassette_normal.png"),
    ("Assets/Campsite/Scans/brass_pan_01/brass_pan_01_diff_2k.jpg", "Assets/Campsite/Scans/brass_pan_01/brass_pan_01_nor_gl_2k.jpg"),
    ("Assets/SleepingBags/Textures/sack_albedo.png", "Assets/SleepingBags/Textures/sack_normal.png"),
    ("Assets/LakeToys/Models/lake_duck_albedo.png", "Assets/LakeToys/Models/lake_duck_normal.png"),
    ("Assets/LakeToys/Models/lake_sailboat_albedo.png", None),
    ("Assets/LakeToys/Models/lake_ball_albedo.png", None),
    ("tapes", None),
]
TAPES = ("09", "20", "06", "17")
# source, new name, colour, bumps, side in pixels
PICTURES = [
    ("leaves", "hw_leaves", GROUND + "forest_leaves_02_wet_2k.png", GROUND + "forest_leaves_02_nor_gl_2k.jpg", 1024),
    ("firs", "hw_fir_bark", TREES + "fir_tree_01_bark_diff_2k.png", TREES + "fir_tree_01_bark_nor_gl_2k.png", 1024),
    ("moss", "hw_moss", GROUND + "moss_carpet_wet_2k.png", GROUND + "moss_carpet_nor_gl_2k.jpg", 512),
    ("shed", "hw_shed", BUILD + "07_old_wooden_shed/Tex1_albedo.jpg", BUILD + "07_old_wooden_shed/Tex1_normal.png", 1024),
    ("shed", "hw_shed_roof", BUILD + "07_old_wooden_shed/Tex2_albedo.jpg", BUILD + "07_old_wooden_shed/Tex2_normal.png", 1024),
    *[("shack", "hw_shack_" + new, f"{BUILD}36_caretaker_shack/{old}_albedo.jpg", f"{BUILD}36_caretaker_shack/{old}_normal.png", 1024)
      for new, old in (("wall", "Down"), ("gable", "material"), ("window", "Material_2143883280"), ("trim", "Kozirek"), ("roof", "Shifer"))],
    ("kiosk", "hw_kiosk", BUILD + "30_info_kiosk/ParkSign01_albedo.jpg", BUILD + "30_info_kiosk/ParkSign01_normal.png", 1024),
    ("angular", "hw_boulder_angular", STONES + "boulder_angular/boulder_angular_0_albedo.png", STONES + "boulder_angular/boulder_angular_0_normal.png", 1024),
    ("mound", "hw_boulder_mound", STONES + "boulder_moss_mound/boulder_moss_mound_0_albedo.png", None, 1024),
    ("mossy", "hw_boulder_mossy", STONES + "boulder_moss_white/boulder_moss_white_0_albedo.png", STONES + "boulder_moss_white/boulder_moss_white_0_normal.png", 1024),
    ("round", "hw_boulder_round", STONES + "boulder_round/boulder_round_0_albedo.png", STONES + "boulder_round/boulder_round_0_normal.png", 1024),
    ("slab", "hw_boulder_slab", STONES + "boulder_slab/boulder_slab_0_albedo.png", None, 1024),
    ("rocks", "hw_rocks", PROPS + "rock_moss_set_02/rock_moss_set_02_diff_2k.jpg", PROPS + "rock_moss_set_02/rock_moss_set_02_nor_gl_2k.jpg", 1024),
    ("pit", "hw_pit", PROPS + "stone_fire_pit/stone_fire_pit_diff_2k.jpg", PROPS + "stone_fire_pit/stone_fire_pit_nor_gl_2k.jpg", 1024),
    ("firewood", "hw_bark", WOOD + "wood_bark.png", WOOD + "wood_bark_nor.png", 512),
    ("firewood", "hw_wood_end", WOOD + "wood_end.png", WOOD + "wood_end_nor.png", 512),
    ("firewood", "hw_wood_split", WOOD + "wood_split.png", WOOD + "wood_split_nor.png", 512),
    ("stump", "hw_stump", PROPS + "tree_stump_01/tree_stump_01_diff_2k.jpg", PROPS + "tree_stump_01/tree_stump_01_nor_gl_2k.jpg", 1024),
    ("trunk", "hw_trunk", PROPS + "dead_tree_trunk_02/dead_tree_trunk_02_diff_2k.jpg", PROPS + "dead_tree_trunk_02/dead_tree_trunk_02_nor_gl_2k.jpg", 1024),
    ("pier", "hw_pier", PROPS + "modular_wooden_pier/modular_wooden_pier_planks_diff_2k.jpg", PROPS + "modular_wooden_pier/modular_wooden_pier_planks_nor_gl_2k.jpg", 1024),
    ("pier", "hw_pier_poles", PROPS + "modular_wooden_pier/modular_wooden_pier_poles_diff_2k.jpg", PROPS + "modular_wooden_pier/modular_wooden_pier_poles_nor_gl_2k.jpg", 1024),
    ("tent", "hw_tent", TENT + "Textures/tent_body_albedo.jpg", TENT + "Textures/tent_body_normal.png", 1024),
    ("bag", "hw_bag", "Assets/SleepingBags/Textures/bag_albedo.png", "Assets/SleepingBags/Textures/bag_normal.png", 1024),
    ("tarpcloth", "hw_tarp", TENT + "Textures/fabric023_albedo.jpg", TENT + "Textures/fabric023_normal.jpg", 512),
    ("picnic", "hw_table_top", PROPS + "wooden_picnic_table/wooden_picnic_table_top_diff_2k.jpg", PROPS + "wooden_picnic_table/wooden_picnic_table_top_nor_gl_2k.jpg", 1024),
    ("picnic", "hw_table_legs", PROPS + "wooden_picnic_table/wooden_picnic_table_bottom_diff_2k.jpg", PROPS + "wooden_picnic_table/wooden_picnic_table_bottom_nor_gl_2k.jpg", 1024),
    ("hurricane", "hw_hurricane", "Assets/Lights/Textures/hurricane_lantern_albedo.jpg", "Assets/Lights/Textures/hurricane_lantern_normal.jpg", 1024),
    ("coals", "hw_coals", TENT + "Textures/lava002_albedo.jpg", TENT + "Textures/lava002_normal.jpg", 512),
    ("coals", "hw_coals_glow", TENT + "Textures/lava002_emission.jpg", None, 512),
]
# The same with holes in them, so PNG: source, new name, colour, side
CUT = [
    ("firs", "hw_needles_cut", TREES + "fir_albedo.png", 1024),
    ("firs", "hw_fir_far_cut", TREES + "fir_v5_imp_albedo.png", 1024),
    ("fern", "hw_fern_cut", PROPS + "fern_02/fern_02_diff_2k.png", 1024),
    ("grass", "hw_grass_cut", PROPS + "grass_medium_02/grass_medium_02_diff_2k.png", 512),
    ("shrub", "hw_shrub_cut", PROPS + "shrub_02/shrub_02_diff_2k.png", 1024),
    ("oxalis", "hw_oxalis_cut", WOOD + "oxalis_leaf.png", 256),
    ("scorch", "hw_scorch_cut", TENT + "Textures/scorch_albedo.png", 1024),
    ("mud", "hw_mud_cut", GROUND + "mud_forest_wet_2k.png", 1024),
]
CHANGED = {
    "shed": "front opened for our door, its own door taken off, walls and roof cut from 16,000 to 3,400 triangles, one third larger",
    "shack": "loose plank and speck left out, a dark board put behind its open loft", "kiosk": "notices replaced, one fifth larger",
    "firs": "unpacked from Unity's format; crossed cards for the far ones", "bag": "shell tinted", "cooler": "on the shared sheet",
    "mud": "cut to a ragged strip, for paths", "tent": "door left rolled up, floor made again, recoloured with the wood's own orange",
    "tapes": "four put on the shared sheet", "coals": "none",
}

# The needles are photographed dark, and the room is lit by dusk.
LIGHTER = {"hw_needles_cut": (1.6, 1.8, 1.5), "hw_fir_far_cut": (1.4, 1.5, 1.4)}

# How far apart corners may be and still be one: scans have cracks along the edges of their pictures.
WELD = {"trunk": .005, "stump": .005, "rocks": .005, "pit": .004, "crate": .002, "bucket": .0015, "pier": .003}


def packed(text, key):
    """One list out of a Unity mesh saved with compression."""
    found = re.search(r"^    " + key + r":\n((?:      .*\n)+)", text, re.M)
    d = dict(re.findall(r"^      (m_\w+): ?(.*)$", found.group(1), re.M))
    n, bits = int(d["m_NumItems"]), int(d["m_BitSize"])
    raw = np.unpackbits(np.frombuffer(bytes.fromhex(d["m_Data"]), np.uint8), bitorder="little")[:n * bits].reshape(n, bits).astype(np.uint64)
    v = (raw * (1 << np.arange(bits, dtype=np.uint64))).sum(1)
    return v / ((1 << bits) - 1) * float(d["m_Range"]) + float(d["m_Start"]) if "m_Range" in d else v.astype(int)


def fir(path):
    text = path.read_text(encoding="utf-8")
    at, uv, tri, tint = (packed(text, k) for k in ("m_Vertices", "m_UV", "m_Triangles", "m_FloatColors"))
    at, uv, tint = at.reshape(-1, 3), uv[:len(at) // 3 * 2].reshape(-1, 2), tint.reshape(-1, 4)
    faces, slots = [], []
    for k, (first, count) in enumerate(re.findall(r"firstByte: (\d+)\n    indexCount: (\d+)", text)):
        some = tri[int(first) // 4:int(first) // 4 + int(count)].reshape(-1, 3) + (int(re.findall(r"baseVertex: (\d+)", text)[k]))
        faces += [tuple(int(i) for i in f[::-1]) for f in some]
        slots += [k] * len(some)
    me = bpy.data.meshes.new("fir")
    me.from_pydata([AXES.to_3x3() @ Vector(v) for v in at], [], faces)
    me.uv_layers.new(name="UVMap")
    me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for i, c in enumerate(tint):
        me.color_attributes["Col"].data[i].color = (*c[:3], 1)
    for l in me.loops:
        me.uv_layers["UVMap"].data[l.index].uv = uv[l.vertex_index]
    for p, k in zip(me.polygons, slots):
        p.material_index = k
    return me


def repeats(b):
    """Pieces that lie where a bigger one does already, and crumbs."""
    left, pieces = set(b.faces), []
    while left:
        piece, stack = [], [left.pop()]
        while stack:
            f = stack.pop()
            piece.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g in left:
                        left.discard(g)
                        stack.append(g)
        co = np.array([v.co for f in piece for v in f.verts])
        pieces.append((sum(f.calc_area() for f in piece), np.concatenate([co.min(0), co.max(0)]), piece))
    kept = []
    for area, box, piece in sorted(pieces, key=lambda p: -p[0]):
        if area < .02 or any(np.abs(box - other).max() < .06 for other in kept):
            yield piece
        else:
            kept.append(box)


def material(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def models(wood):
    files = {}
    for source, out, name, old, pattern, triangles, mats in MODELS:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=str(wood / old))
        bpy.context.view_layer.update()
        new = [o for o in bpy.data.objects if o not in before]
        b = bmesh.new()
        uv = b.loops.layers.uv.new("UVMap")
        slots = []
        for ob in new:
            if ob.type != "MESH" or not re.search(pattern, ob.name) or not ob.data.uv_layers:
                continue
            me, flip = ob.data, ob.matrix_world.to_3x3().determinant() < 0
            layer = me.uv_layers[0].data
            verts = [b.verts.new(ob.matrix_world @ v.co) for v in me.vertices]
            for p in me.polygons:
                was = re.sub(r"\.\d{3}$", "", me.materials[p.material_index].name) if me.materials else ""
                now = mats if isinstance(mats, str) else mats.get(was) or mats.get(me.materials[p.material_index].name) or mats["*"]
                cell = None
                if now.startswith("#"):
                    cell, now = int(now[1:]), "hw_kit"
                if now not in slots:
                    slots.append(now)
                order = list(p.loop_indices)[::-1 if flip else 1]
                try:
                    f = b.faces.new([verts[me.loops[l].vertex_index] for l in order])
                except ValueError:
                    continue
                f.material_index = slots.index(now)
                f.smooth = True
                for l, k in zip(f.loops, order):
                    u, v = layer[k].uv
                    if cell is not None:
                        u, v = min(.998, max(.002, u)), min(.998, max(.002, v))
                        u, v = (cell % 4 + u) / 4, (3 - cell // 4 + v) / 4
                    l[uv].uv = (u, v)
        assert b.faces, (old, pattern)
        cards = now in ("hw_fern", "hw_grass", "hw_shrub", "hw_oxalis")
        if not cards:
            bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=WELD.get(source, 1e-5 if name == "cassette" else 2e-4))
        if name == "roof":
            # The sheets have an upper and a lower side in all but the same place. One does, drawn from both.
            b.normal_update()
            bmesh.ops.delete(b, geom=[f for f in b.faces if f.normal.z < .05], context="FACES")
            bmesh.ops.delete(b, geom=[f for piece in repeats(b) for f in piece], context="FACES")
        if b.calc_volume(signed=True) < 0 and out in ("boulders", "rocks"):
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context="VERTS")
        bmesh.ops.triangulate(b, faces=b.faces[:])
        me = bpy.data.meshes.new(name)
        b.to_mesh(me)
        was = len(b.faces)
        b.free()
        for s in slots:
            me.materials.append(material(s))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        if triangles and was > triangles:
            bpy.context.view_layer.objects.active = ob
            m = ob.modifiers.new("fewer", "DECIMATE")
            m.ratio = triangles / was
            bpy.ops.object.modifier_apply(modifier=m.name)
        co = np.array([v.co for v in ob.data.vertices])
        print(f"[bring] {out}/{name}: {was} to {len(ob.data.polygons)} triangles, {slots}, "
              f"from {np.round(co.min(0), 2).tolist()} to {np.round(co.max(0), 2).tolist()}")
        for o in new:
            bpy.data.objects.remove(o)
        ob.name = name
        files.setdefault(out, []).append(ob)
    for name, old in FIRS:
        me = fir(wood / old)
        for s in ("hw_fir_bark", "hw_needles"):
            me.materials.append(material(s))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        print(f"[bring] firs/{name}: {len(me.polygons)} triangles")
        files.setdefault("firs", []).append(ob)
    (HERE / "models").mkdir(exist_ok=True)
    for out, obs in files.items():
        for o in bpy.data.objects:
            o.select_set(o in obs)
        bpy.ops.export_scene.gltf(filepath=str(HERE / "models" / (out + ".glb")), use_selection=True, export_materials="EXPORT",
                                  export_normals=False, export_tangents=False, export_animations=False, export_vertex_color="ACTIVE" if out == "firs" else "NONE",
                                  export_image_format="NONE")


def picture(path, side):
    im = Image.open(path).convert("RGB")
    return im.resize((side, side), Image.LANCZOS) if im.size != (side, side) else im


def pictures(wood):
    out = ROOM / "Textures"
    out.mkdir(parents=True, exist_ok=True)
    for source, name, colour, bumps, side in PICTURES:
        (blank if name == "hw_kiosk" else lambda im: im)(picture(wood / colour, side)).save(out / (name + ("" if name.endswith("_glow") else "_c") + ".jpg"), quality=88)
        if bumps:
            picture(wood / bumps, side).save(out / (name + "_n.jpg"), quality=86)
    for source, name, colour, side in CUT:
        im = Image.open(wood / colour).convert("RGBA")
        if name == "hw_mud_cut":
            im = ragged(im.resize((side, side), Image.LANCZOS))
        else:
            # Colour bleeds out under the holes, or the edges go black further off.
            a = np.asarray(im).astype(float)
            solid = a[..., 3] > 128
            mean = a[solid][:, :3].mean(0) if solid.any() else np.zeros(3)
            spread = im.convert("RGB")
            base = np.asarray(im.convert("RGB")).astype(float) * solid[..., None]
            weight = solid.astype(float)
            fill, w = base.copy(), weight.copy()
            for _ in range(24):
                for axis in (0, 1):
                    fill = fill + np.roll(fill, 1, axis) + np.roll(fill, -1, axis)
                    w = w + np.roll(w, 1, axis) + np.roll(w, -1, axis)
                fill, w = fill / max(1, w.max()), w / max(1, w.max())
            flood = np.where(w[..., None] > 1e-9, fill / np.maximum(w[..., None], 1e-9), mean)
            rgb = np.where(solid[..., None], a[..., :3], flood)
            im = Image.fromarray(np.dstack([rgb * LIGHTER.get(name, 1), a[..., 3]]).clip(0, 255).astype(np.uint8), "RGBA").resize((side, side), Image.LANCZOS)
        im.save(out / (name + ".png"), optimize=True)
    sheet, relief = Image.new("RGB", (2048, 2048)), Image.new("RGB", (1024, 1024), (128, 128, 255))
    for i, (colour, bumps) in enumerate(SHEET):
        x, y = i % 4, i // 4
        if colour == "tapes":
            for k, n in enumerate(TAPES):
                strip = Image.open(wood / f"Assets/Cassettes/Labels/tape_strip_{n}.png").convert("RGB").resize((512, 128), Image.LANCZOS)
                sheet.paste(strip, (x * 512, y * 512 + k * 128))
            continue
        sheet.paste(picture(wood / colour, 512), (x * 512, y * 512))
        if bumps:
            relief.paste(picture(wood / bumps, 256), (x * 256, y * 256))
    sheet.save(out / "hw_kit_big.jpg", quality=90)
    relief.save(out / "hw_kit_big_n.jpg", quality=88)


def blank(im):
    """The kiosk's own list of thanks, which is another world's, painted out as bare board. Ours hangs there."""
    im.paste(im.crop((820, 40, 1000, 260)).resize((286, 292)), (6, 724))
    return im


def ragged(im):
    """Mud that breaks up towards both sides, and repeats along its length."""
    n = im.size[0]
    rng = np.random.default_rng(5)
    y, x = np.mgrid[0:n, 0:n] / n
    edge = np.zeros((n, n))
    for octave, weight in ((2, .5), (5, .3), (11, .22), (26, .16), (60, .12)):
        grid = rng.random((octave, octave + 1))
        gy, gx = y * octave, x * octave
        iy, ix = np.floor(gy).astype(int), np.floor(gx).astype(int)
        fy, fx = gy - iy, gx - ix
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        g = lambda a, b: grid[a % octave, np.minimum(b, octave)]
        edge += weight * ((g(iy, ix) * (1 - fx) + g(iy, ix + 1) * fx) * (1 - fy) + (g(iy + 1, ix) * (1 - fx) + g(iy + 1, ix + 1) * fx) * fy - .5)
    inside = 1 - np.abs(x - .5) * 2
    a = ((inside - .30 + edge * .62) * 5 + .5).clip(0, 1)
    im = im.convert("RGB")
    im.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    return im


def notice(wood):
    """What CC BY asks for: whose work it is, where people can read it. Drawn 4 by 5, then pressed into a square."""
    k = 2
    font = lambda weight, size: ImageFont.truetype(str(wood / f"Assets/Lights/Fonts/NationalPark-{weight}.ttf"), size * k)
    w, h = 1024 * k, 1280 * k
    paper = np.full((h, w, 3), (233, 224, 198), float) + np.random.default_rng(2).normal(0, 2.2, (h, w, 1))
    im = Image.fromarray(paper.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    green, brown = "#234534", "#4a3726"

    def line(text, x, y, weight, size, colour, anchor):
        while font(weight, size).getlength(text) > (1024 - 130) * k:
            size -= 1
        d.text((x * k, y * k), text, font=font(weight, size), fill=colour, anchor=anchor)

    d.rounded_rectangle((26 * k, 26 * k, w - 26 * k, h - 26 * k), 26 * k, outline=green, width=7 * k)
    line("Thank you", 512, 100, "Bold", 84, green, "mm")
    line("These things in the wood are by", 512, 168, "Medium", 34, brown, "mm")
    for i, (title, author, *_) in enumerate(s for s in SOURCES.values() if s[3] == BY):
        line(title, 66, 242 + i * 88, "SemiBold", 41, green, "lm")
        line(author, 66, 280 + i * 88, "Medium", 33, brown, "lm")
    d.line((66 * k, 1112 * k, w - 66 * k, 1112 * k), fill=green, width=4 * k)
    for i, text in enumerate(("All CC BY 4.0, and changed for this place.", "creativecommons.org/licenses/by/4.0", "Links to each are in this world's CREDITS.")):
        line(text, 512, 1145 + i * 38, "Medium", 31, brown, "mm")
    im.resize((2048, 2048), Image.LANCZOS).save(ROOM / "Textures/hw_notice_big_x.jpg", quality=88)


SOUNDS = [
    "## Sounds, CC0 1.0",
    "",
    "Cut from Freesound recordings for the Hallowing Wood, and only renamed here.",
    "",
    "| Here | In the Hallowing Wood | Recording | By | Source |",
    "| --- | --- | --- | --- | --- |",
    "| Audio/loop_night.ogg | Assets/Ambience/Audio/bed_night.ogg | Strong Wind Through Spruce With Birds | Sotiris_Laskaris | https://freesound.org/people/Sotiris_Laskaris/sounds/679753/ |",
    "| Audio/loop_frogs.ogg | Assets/Ambience/Audio/frogs.ogg | Pacific Tree Frogs in Secluded Pond, Petrolia, CA | CVLTIV8R | https://freesound.org/people/CVLTIV8R/sounds/852657/ |",
    "| Audio/loop_lake.ogg | Assets/Ambience/Audio/lake.ogg | Small Waves Lapping on Lake Ontario Close Perspective | robotjay | https://freesound.org/people/robotjay/sounds/518467/ |",
    "",
]


def credits():
    rows = {}
    for source, out, name, old, *_ in MODELS:
        rows.setdefault(source, ([], []))
        rows[source][0].append(f"models/{out}.glb: {name}")
        rows[source][1].append(old)
    for name, old in FIRS:
        rows.setdefault("firs", ([], []))
        rows["firs"][0].append(f"models/firs.glb: {name}")
        rows["firs"][1].append(old)
    for source, name, colour, bumps, side in PICTURES:
        rows.setdefault(source, ([], []))
        tail = ("" if name.endswith("_glow") else "_c") + ".jpg"
        rows[source][0].append(f"Textures/{name}{tail}")
        rows[source][1].append(colour)
        if bumps:
            rows[source][0].append(f"Textures/{name}_n.jpg")
            rows[source][1].append(bumps)
    for source, name, colour, side in CUT:
        rows.setdefault(source, ([], []))
        rows[source][0].append(f"Textures/{name}.png")
        rows[source][1].append(colour)
    seen = []
    for source, out, name, old, pattern, t, mats in MODELS:
        cells = [mats] if isinstance(mats, str) else list(mats.values())
        for c in cells:
            if c.startswith("#") and c not in seen:
                seen.append(c)
                rows[source][0].append("Textures/hw_kit_big.jpg")
                rows[source][1].extend(p for p in SHEET[int(c[1:])] if p)
    rows["tapes"] = (["Textures/hw_kit_big.jpg"], [f"Assets/Cassettes/Labels/tape_strip_{n}.png" for n in TAPES])
    once = lambda items: "<br>".join(dict.fromkeys(items))
    text = ["# What is in the Hallowing Wood, and whose it is", "",
            "The room is a piece of the VRChat world Hallowing Wood by Cor, AGPL-3.0, whose files are used here with",
            "the licences they came with. Models were joined, cut down and given new material names; pictures were made smaller,",
            "and those of small things put on one sheet. The last column says what else was changed. "
            "[bring.py](../../../../Art/rooms/HallowingWood/bring.py) did it and wrote",
            "this table; add things there, not here. models/ is in Art/rooms/HallowingWood/. Notices are lettered in National",
            "Park (SIL Open Font License 1.1). Nothing here is from RED_SIM, Benjamin Kirk or KIRI Engine.", ""]
    for licence, title in ((BY, "CC BY 4.0: the names are on the notice board in the room, too"), (ZERO, "CC0 1.0"), (AGPL, "AGPL-3.0, like the rest of this repository")):
        text += [f"## {title}", "", "| Here | In the Hallowing Wood | Title | By | Source | Licence | Changed |", "| --- | --- | --- | --- | --- | --- | --- |"]
        for key, (name, author, url, lic) in SOURCES.items():
            if lic == licence:
                ours, theirs = rows[key]
                text.append(f"| {once(ours)} | {once(theirs)} | {name} | {author} | {url or 'made for it'} | {lic} | {CHANGED.get(key, 'fewer triangles, smaller pictures' if any(m[0] == key and m[5] for m in MODELS) else 'smaller pictures')} |")
        text.append("")
    text += SOUNDS
    (ROOM / "CREDITS.md").write_text("\n".join(text), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    wood, what = pathlib.Path(sys.argv[1]), sys.argv[2:] or ["models", "pictures", "notice", "credits"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if "models" in what:
        models(wood)
    if "pictures" in what:
        pictures(wood)
    if "notice" in what:
        notice(wood)
    if "credits" in what:
        credits()
