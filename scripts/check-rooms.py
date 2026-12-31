#!/usr/bin/env python3
"""Checks every room without Unity: what CI and a cloud session can know about one.

    scripts/check-rooms.py            every room
    scripts/check-rooms.py Rain       one

An error stops a merge. A warning is for whoever reviews it, or for an agent to tidy up.
The budgets are what keeps the world within 5 ms a frame; docs/DESIGN.md says why.
"""
import json
import pathlib
import re
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
ROOMS = REPO / "Assets/Udurgh/Rooms"
CORE = REPO / "Assets/Udurgh/Core/Editor"
DOOR = re.compile(r"L[12]-(0[1-9]|1[0-2])")
TRIANGLES, WARN_TRIANGLES = 250_000, 175_000  # for a PC; what is too much for Quest is left out there, see docs/DESIGN.md
HUB_TRIANGLES = 400_000  # the Commons is four halls on three floors, and nobody sees them all at once
PARTS, MATERIALS, TEXTURE, FILE = 160, 60, 2048, 20 * 1024 * 1024

errors, warnings = [], []
doorless, holes = set(), {}  # rooms with no door, and which rooms each pair of mouse holes is in
SETTINGS = "Assets/Udurgh/World/world.json"
settings = json.loads((REPO / SETTINGS).read_text(encoding="utf-8"))
away = set(settings.get("away", []))  # not in the world for now
always = set(settings.get("always", []))  # never away
lesser = set(settings.get("away_on_quest", []))  # only on a PC
alone = set()  # rooms that everybody has their own of, and nothing leads to; Doorstep.cs


def words(function):
    """The words RoomRig.cs answers to, read out of it so the two cannot drift apart."""
    text = (CORE / "RoomRig.cs").read_text(encoding="utf-8-sig")
    body = text[text.index(f"public void {function}("):]
    return set(re.findall(r'case "(\w+)":', body[:body.index("\n        }\n")]))


def image_size(path):
    data = path.read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    if data[:2] == b"\xff\xd8":
        i = 2
        while i < len(data) - 9:
            if data[i] != 0xFF:
                i += 1
                continue
            if data[i + 1] in (0xC0, 0xC1, 0xC2):
                return int.from_bytes(data[i + 7:i + 9], "big"), int.from_bytes(data[i + 5:i + 7], "big")
            i += 2 + int.from_bytes(data[i + 2:i + 4], "big") if data[i + 1] not in (0xFF, 0xD8, 0x01) else 1
    return 0, 0


def check(folder, taken, parts, spots, palette):
    id = folder.name
    entry = folder / "room.json"
    if entry.exists():
        try:
            room = json.loads(entry.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            return errors.append(f"{id}: room.json is not valid JSON ({e})")
        for key in ("title", "by", "about"):
            if not room.get(key):
                errors.append(f"{id}: room.json has no \"{key}\"")
        door = room.get("door", "")
        if room.get("private"):
            alone.add(id)
            if door:
                errors.append(f"{id}: a private room is nobody's neighbour; it cannot have a door")
        elif not door:
            doorless.add(id)
        elif not DOOR.fullmatch(door):
            errors.append(f"{id}: door {door!r} should be L1-01 to L1-12 or L2-01 to L2-12")
        elif id in away:
            door = ""  # somebody else can have it meanwhile
        elif door in taken:
            errors.append(f"{id}: door {door} is already {taken[door]}'s; free ones are in docs/ROOMS.md")
        taken[door or id] = id
    if not re.fullmatch(r"_?[A-Z][A-Za-z0-9]*", id):
        errors.append(f"{id}: a room's name is one word, letters and digits, starting with a capital")
    rig_file = folder / "Generated" / f"{id}.rig.json"
    if not rig_file.exists():
        return errors.append(f"{id}: not built; run scripts/room.sh {id} and commit Generated/")
    if not (folder / "Generated" / f"{id}.fbx").exists():
        errors.append(f"{id}: Generated/{id}.fbx is missing")
    if not (REPO / "Art/rooms" / f"{id}.py").exists():
        errors.append(f"{id}: Art/rooms/{id}.py is missing, so nobody can rebuild it")
    rig = json.loads(rig_file.read_text(encoding="utf-8"))
    n, tris = len(rig["nodes"]), rig.get("triangles", 0)
    if tris > (most := HUB_TRIANGLES if id == "Commons" else TRIANGLES):
        errors.append(f"{id}: {tris:,} triangles; the most is {most:,}")
    elif tris > WARN_TRIANGLES:
        warnings.append(f"{id}: {tris:,} triangles; most rooms do with {WARN_TRIANGLES:,}")
    if n > PARTS:
        warnings.append(f"{id}: {n} parts; join what never moves (fewer than {PARTS})")
    if len(rig["materials"]) > MATERIALS:
        warnings.append(f"{id}: {len(rig['materials'])} materials of its own; share more (fewer than {MATERIALS})")
    for m in rig["materials"]:
        if m in palette or (REPO / f"Assets/Udurgh/Shared/Materials/{m}.mat").exists():
            errors.append(f"{id}: there is a shared material called {m!r} too, and Unity would use that; give this one another name")
    for node in rig["nodes"]:
        if "hole" in node and not id.startswith("_"):
            holes.setdefault(node["hole"]["way"], []).append(id)
        for word, value in node.items():
            if isinstance(value, dict) and word not in parts:
                errors.append(f"{id}: {node['name']}: nothing here is called {word!r}; docs/RIG.md has the words")
        for m in node["mats"]:
            if m not in rig["materials"] and m not in palette and not (REPO / f"Assets/Udurgh/Shared/Materials/{m}.mat").exists():
                errors.append(f"{id}: {node['name']} is made of {m!r}, which is neither the room's nor in palette.json")
    for spot in rig["spots"]:
        if spot["kind"] not in spots:
            errors.append(f"{id}: there is no spot called {spot['kind']!r}; docs/RIG.md has them")
    if not rig.get("air", {}).get("bounds"):
        errors.append(f"{id}: r.air(bounds=(middle, size)) is missing; whoever steps outside of it is put out of the room")
    if not any(s["kind"] == "spawn" for s in rig["spots"]) and entry.exists():
        errors.append(f"{id}: nowhere to arrive; the room needs r.spawn()")


def main():
    only = sys.argv[1:]
    parts, spots = words("Dress"), words("Spot")
    palette = json.loads((REPO / "Assets/Udurgh/Shared/palette.json").read_text(encoding="utf-8"))
    taken, folders = {}, sorted(p for p in ROOMS.iterdir() if p.is_dir())
    for folder in folders:
        before = len(errors), len(warnings)
        check(folder, taken, parts, spots, palette)
        if only and folder.name not in only:
            del errors[before[0]:], warnings[before[1]:]
    for id in sorted(away):
        if not (ROOMS / id / "room.json").exists():
            errors.append(f"{SETTINGS}: {id!r} is away, and no room with a room.json is called that")
    for id in sorted(always & away):
        errors.append(f"{SETTINGS}: {id!r} is always in the world, and cannot be away")
    for id in sorted(always):
        if not (ROOMS / id / "room.json").exists():
            errors.append(f"{SETTINGS}: {id!r} is always in the world, and no room with a room.json is called that")
    for id in sorted(lesser):
        if id == "Commons" or id in alone or not (ROOMS / id / "room.json").exists():
            errors.append(f"{SETTINGS}: {id!r} cannot be away on Quest; no room that people visit is called that")
    if len(alone) > 1:
        errors.append(f"{', '.join(sorted(alone))}: there can be one private room")
    for way, ends in holes.items():
        if len(ends) != 2 and (not only or set(ends) & set(only)):
            errors.append(f"{ends[0]}: mouse holes come in pairs, and there are {len(ends)} called {way!r}")
    reached = {e for ends in holes.values() if len(ends) == 2 and not away & set(ends) for e in ends} | {"DevRoom"}  # the lift goes there: DevRoom.cs
    for id in sorted(doorless - away - reached):
        if not only or id in only:
            errors.append(f"{id}: room.json has no \"door\", and no mouse hole goes there" + (" while others are away" if away else ""))
    if not only:
        tracked = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z", "--", "Assets", "Inbox", "Art"],
                                 capture_output=True, cwd=REPO, check=True).stdout.decode("utf-8").split("\0")
        for name in filter(None, tracked):
            path = REPO / name
            if not path.is_file():
                continue
            if path.stat().st_size > FILE:
                errors.append(f"{name}: {path.stat().st_size / 1e6:.0f} MB; the most is {FILE // 1024 // 1024} MiB")
            if name.startswith("Assets/Udurgh/") and path.suffix.lower() in (".png", ".jpg", ".jpeg"):
                w, h = image_size(path)
                if max(w, h) > TEXTURE:
                    warnings.append(f"{name}: {w}x{h}; {TEXTURE} is plenty")
    for w in warnings:
        print(f"check-rooms: warning: {w}")
    for e in errors:
        print(f"check-rooms: {e}", file=sys.stderr)
    if not errors:
        print(f"check-rooms: ok ({len(taken)} rooms{f', {len(away)} of them away' if away else ''})")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
