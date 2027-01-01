#!/usr/bin/env python3
"""What the world is made of, version by version, for the page at https://wirenook.net/udurgh/

Call it after an upload:

    scripts/count-world.py add --pc-version 49 --quest-version 47 --bake-minutes 79 --date 2026-12-31T19:09Z --commit 60aa41b

It writes one entry to docs/numbers.json, which docs/index.html draws and a screen in the world may read. The same two
versions again replace their entry; what is not found the second time stays as it was.

  --log PATH       an Editor log of Unity's with the builds in it. May be given more than once, oldest first. Without it,
                   Editor-prev.log and Editor.log of this computer (Windows). The last build of each platform counts
  --pc-mb, --quest-mb   the size of a download as VRChat has it. A build in the log with another size is then not the one
  --commit         what was built. The rooms are counted as they are there, not as they lie in the folder. Without it, HEAD
  --date           when it was uploaded, in UTC. Without it, now

A log can hold anything. Only sizes leave it, and the names of files that are in git or that the bake made. The people's
photographs are one sum. Nothing is guessed: what is not known is null.

docs/numbers.json. An MB is 1024 * 1024 bytes, as Unity counts:

  format           1. Goes up if something below changes its meaning
  world, repository, quest_limit_mb
  versions[]       oldest first, one line each
    pc_version, quest_version, date, commit, bake_minutes
    pc, quest      what Unity says about each build:
      download_mb  what people download, compressed. Everything else is unpacked:
      unpacked_mb  all of it, and the parts that add up to it: textures_mb, meshes_mb, animations_mb, sounds_mb,
                   shaders_mb, other_assets_mb, levels_mb (the scene, with the still parts joined in it), scripts_mb,
                   dlls_mb, headers_mb
      scene_meshes_mb, scene_textures_mb   what of levels_mb is meshes and textures that the build made itself, so that they
                                  are in no file: still parts joined, baked light moved together
      light_mb, doorways_mb       of all textures, the baked light, and the pictures that doorways show from afar
      private_pictures_mb         the photographs, which are not published
      elsewhere_mb                files from outside Assets/Udurgh, and any that are in neither git nor the bake
    totals         rooms, triangles, meshes, materials, textures, megapixels, sounds, lights, scripts
  detail_of        the pc_version that the rest is about; only the newest one has it, so that the file stays small
  rooms[]          id, title, door (null: none), quest (false: left out there), triangles, meshes (separate parts, each a
                   mesh of its own), materials (its own), textures, megapixels, sounds, lights, and pc_mb and quest_mb:
                   the room's own files in each build, unpacked
  shared           materials, textures, megapixels and sounds that belong to no room
  biggest_pc[], biggest_quest[]   file (below Assets/Udurgh) and mb, biggest first
"""
import argparse
import datetime
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
OUT = REPO / "docs/numbers.json"
OURS = "Assets/Udurgh/"
BAKED = (OURS + "World/LosPetitUsagi/", OURS + "World/Windows/")  # made by the bake, so not in git
PLATFORMS = {"pc": "standalonewindows64", "quest": "android"}
BIGGEST = 20
PARTS = {  # Unity's words
    "Textures": "textures_mb", "Meshes": "meshes_mb", "Animations": "animations_mb", "Sounds": "sounds_mb",
    "Shaders": "shaders_mb", "Other Assets": "other_assets_mb", "Levels": "levels_mb", "Scripts": "scripts_mb",
    "Included DLLs": "dlls_mb", "File headers": "headers_mb", "Total User Assets": "unpacked_mb"}
SUMS = ("light_mb", "doorways_mb", "private_pictures_mb", "elsewhere_mb")
MADE = re.compile(r"\[Udurgh\] in the scene itself: meshes ([\d.]+) MB, light ([\d.]+) MB, doorways ([\d.]+) MB")  # Slim.cs says it
SIZE = r"([\d.]+) (b|bytes|kb|mb|gb)"
UNIT = {"b": 1 / 1048576, "bytes": 1 / 1048576, "kb": 1 / 1024, "mb": 1, "gb": 1024}
IMAGES, SOUNDS = (".png", ".jpg", ".jpeg"), (".ogg", ".wav", ".mp3")


def say(text):
    print(f"numbers: {text}")


def mb(number, unit):
    return float(number) * UNIT[unit]


def short(size):
    return round(size, 1 if size >= 10 else 3)


# What Unity wrote

def reports(path, world):
    """Every finished build of this world in a log: platform, and what its report says."""
    found, now, listing, made = [], None, False, None
    with open(path, encoding="utf-8", errors="replace") as log:
        for line in log:
            line = line.rstrip()
            if m := MADE.match(line):
                made = [float(n) for n in m.groups()]
            elif m := re.match(r"Bundle Name: (.*)", line):
                name = re.match(rf"scene-(\w+)-{re.escape(world)}-[0-9a-f-]+\.vrcw$", m[1])
                # Said before the report, and only about the next one.
                platform = next((p for p, word in PLATFORMS.items() if name and name[1] == word), None)
                now, listing = {"platform": platform, "parts": {}, "files": [], "made": made} if platform else None, False
            elif now is None:
                continue
            elif m := re.match(rf"Compressed Size:\s*{SIZE}$", line):
                now["download_mb"] = mb(*m.groups())
            elif line.startswith("Used Assets and files"):
                listing = True
            elif listing and (m := re.match(rf"\s*{SIZE}\s+[\d.]+% (.+)$", line)):
                now["files"].append((m[3], mb(m[1], m[2])))
            elif not listing and (m := re.match(rf"([A-Z][A-Za-z ]+?)\s+{SIZE}\s+[\d.]+%$", line)):
                if m[1] in PARTS:
                    now["parts"][PARTS[m[1]]] = mb(m[2], m[3])
            elif line.startswith("-----"):
                if "download_mb" in now and "unpacked_mb" in now["parts"] and now["files"]:
                    found.append(now)
                    made = None
                now = None
    return found


def digest(report, known):
    """One platform of an entry, the room sizes and the biggest files. Only files in `known` keep their names."""
    out = {"download_mb": short(report["download_mb"]), "unpacked_mb": None}
    out.update({key: short(report["parts"][key]) if key in report["parts"] else None for key in PARTS.values()})
    sums, rooms, named = dict.fromkeys(SUMS, 0), {}, []
    for path, size in report["files"]:
        if path.startswith(OURS + "Pictures/"):
            sums["private_pictures_mb"] += size
            continue
        if path not in known and not path.startswith(BAKED):
            sums["elsewhere_mb"] += size
            continue
        if path.startswith(BAKED[1]) and path.endswith(".asset"):
            sums["doorways_mb"] += size
        elif path.startswith(BAKED[0]) and (path.endswith((".exr", ".png", ".tga")) or path.endswith("/LightVolumeAtlas.asset")):
            sums["light_mb"] += size
        if path.startswith(OURS + "Rooms/"):
            id = path.split("/")[3]
            rooms[id] = rooms.get(id, 0) + size
        named.append({"file": path[len(OURS):], "mb": short(size)})
    meshes, light, doorways = report["made"] or (None, 0, 0)
    sums["light_mb"] += light
    sums["doorways_mb"] += doorways
    out.update(scene_meshes_mb=meshes, scene_textures_mb=None if meshes is None else short(light + doorways))
    out.update({key: short(size) for key, size in sums.items()})
    return out, rooms, sorted(named, key=lambda f: -f["mb"])[:BIGGEST]


def pick(platform, found, given):
    """The build that was uploaded: the last one, or the last of the size that was given."""
    mine = [r for r in found if r["platform"] == platform]
    if not mine:
        say(f"{platform}: NOT FOUND, no finished build report in the logs")
        return None
    if given is not None:
        same = [r for r in mine if abs(r["download_mb"] - given) < 0.06]
        if not same:
            say(f"{platform}: NOT FOUND, {len(mine)} in the logs but none of {given} MB")
            return None
        mine = same
    say(f"{platform}: {mine[-1]['download_mb']:g} MB to download, {mine[-1]['parts']['unpacked_mb']:g} MB unpacked"
        + (f" (the last of {len(mine)} reports)" if len(mine) > 1 else ""))
    return mine[-1]


# What is in the repository

class Blob:
    """A file of a commit, with as much of a Path as check-rooms.py asks for."""
    def __init__(self, data):
        self.data = data

    def read_bytes(self):
        return self.data


class Commit:
    def __init__(self, name):
        self.sha = git("rev-parse", "--verify", name + "^{commit}").strip()
        self.files = {}
        for line in filter(None, git("ls-tree", "-r", "-z", self.sha, "--", OURS).split("\0")):
            about, path = line.split("\t", 1)
            self.files[path] = about.split()[2]
        self.pipe = subprocess.Popen(["git", "cat-file", "--batch"], cwd=REPO, stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def read(self, path):
        self.pipe.stdin.write(self.files[path].encode() + b"\n")
        self.pipe.stdin.flush()
        data = self.pipe.stdout.read(int(self.pipe.stdout.readline().split()[2]))
        self.pipe.stdout.read(1)
        return Blob(data)

    def json(self, path):
        return json.loads(self.read(path).data.decode("utf-8-sig"))

    def close(self):
        self.pipe.stdin.close()
        self.pipe.wait()


def git(*words):
    return subprocess.run(["git", *words], cwd=REPO, check=True, capture_output=True).stdout.decode("utf-8")


def checker():
    """check-rooms.py, which already knows how to measure a picture."""
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("check_rooms", REPO / "scripts/check-rooms.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def media(commit, folder, size_of):
    paths = [p for p in commit.files if p.startswith(folder)]
    pictures = [p for p in paths if p.lower().endswith(IMAGES)]
    pixels = 0
    for path in pictures:
        w, h = size_of(commit.read(path))
        if not w * h:
            say(f"{path}: cannot tell its size; counted as a texture of no pixels")
        pixels += w * h
    return {"textures": len(pictures), "megapixels": round(pixels / 1e6, 1),
            "sounds": sum(p.lower().endswith(SOUNDS) for p in paths)}


def count(commit):
    """The rooms that are in the world, what they share, and the totals."""
    size_of = checker().image_size
    world = commit.json(OURS + "World/world.json")
    away, lesser, rooms = world.get("away", []), world.get("away_on_quest", []), []
    for id in sorted({p.split("/")[3] for p in commit.files if p.startswith(OURS + "Rooms/") and p.count("/") > 3}):
        folder = f"{OURS}Rooms/{id}/"
        about = commit.json(folder + "room.json") if folder + "room.json" in commit.files else None
        rig_file = f"{folder}Generated/{id}.rig.json"
        if id in away or rig_file not in commit.files or not (about or id in ("Commons", world.get("centre"))):
            continue  # an empty room to copy, or last season's
        rig = commit.json(rig_file)
        title = about["title"] if about else "The commons" if id == "Commons" else \
            " ".join(re.findall(r"[A-Z][a-z]*|\d+", id)) + ", in the commons"
        rooms.append({"id": id, "title": title, "door": (about or {}).get("door") or None, "quest": id not in lesser,
                      "triangles": rig.get("triangles"), "meshes": len(rig["nodes"]), "materials": len(rig["materials"]),
                      **media(commit, folder, size_of), "lights": len(rig.get("lights", []))})
    shared = {"materials": sum(p.startswith(OURS + "Shared/Materials/") and p.endswith(".mat") for p in commit.files),
              **media(commit, OURS + "Shared/", size_of)}
    code = [p for p in commit.files if p.startswith(OURS) and p.endswith(".cs") and "/Editor/" not in p and "/Rules/" not in p]
    total = {"rooms": sum(r["id"] != world.get("centre") for r in rooms)}
    for key in ("triangles", "meshes", "materials", "textures", "megapixels", "sounds", "lights"):
        values = [r[key] for r in rooms] + [shared.get(key, 0)]
        total[key] = None if None in values else round(sum(values), 1)
    total["scripts"] = len(code)
    return world, rooms, shared, total


# The file

def write(data):
    """JSON with one version, room or file to a line, so that a change reads as one."""
    def lines(rows):
        return "[\n" + ",\n".join("  " + json.dumps(r, ensure_ascii=False) for r in rows) + "\n]" if rows else "[]"
    body = ",\n".join(f"{json.dumps(k)}: " + (lines(v) if isinstance(v, list) else json.dumps(v, ensure_ascii=False))
                      for k, v in data.items())
    OUT.write_text("{\n" + body + "\n}\n", encoding="utf-8", newline="\n")


def when(text):
    try:
        at = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a time like 2026-12-31T19:09Z")
    at = at.replace(tzinfo=at.tzinfo or datetime.timezone.utc)
    return at.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def add(a):
    data = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    versions = data.get("versions", [])
    key = (a.pc_version, a.quest_version)
    old = next((v for v in versions if (v["pc_version"], v["quest_version"]) == key), {})
    newest = all((v["pc_version"], v["quest_version"]) <= key for v in versions)
    had = data if old and newest else {}

    commit = Commit(a.commit or old.get("commit") or "HEAD")
    world, rooms, shared, totals = count(commit)
    commit.close()
    say(f"{totals['rooms']} rooms, {totals['triangles']:,} triangles, as they are in {commit.sha[:7]}")

    logs = a.log
    if not logs:
        folder = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "Unity/Editor"
        logs = [p for p in (folder / "Editor-prev.log", folder / "Editor.log") if os.environ.get("LOCALAPPDATA") and p.exists()]
    found = [r for path in logs for r in reports(path, world["name"].replace(" ", "").lower())]

    entry = {"pc_version": a.pc_version, "quest_version": a.quest_version,
             "date": a.date or old.get("date") or when(datetime.datetime.now(datetime.timezone.utc).isoformat()),
             "commit": commit.sha[:7],
             "bake_minutes": a.bake_minutes if a.bake_minutes is not None else old.get("bake_minutes")}
    biggest = {}
    for platform, given in (("pc", a.pc_mb), ("quest", a.quest_mb)):
        report = pick(platform, found, given)
        if report:
            entry[platform], sizes, biggest[platform] = digest(report, commit.files)
        else:
            entry[platform] = dict(old.get(platform) or dict.fromkeys(("download_mb", *reversed(PARTS.values()), *SUMS)))
            sizes = {r["id"]: r.get(platform + "_mb") for r in had.get("rooms", [])}
            biggest[platform] = had.get("biggest_" + platform, [])
            if old.get(platform):
                say(f"{platform}: kept what the entry already had")
            if given is not None:
                entry[platform]["download_mb"] = given
        for room in rooms:
            size = sizes.get(room["id"])
            room[platform + "_mb"] = None if size is None else short(size)
    entry["totals"] = totals

    versions = sorted([v for v in versions if v is not old] + [entry], key=lambda v: (v["pc_version"], v["quest_version"]))
    out = {"format": 1, "world": world["name"], "repository": "https://github.com/CassidyPrather/udurgh", "quest_limit_mb": 100,
           "versions": versions}
    if newest:
        out.update(detail_of=a.pc_version, rooms=sorted(rooms, key=lambda r: -(r["triangles"] or 0)), shared=shared,
                   biggest_pc=biggest["pc"], biggest_quest=biggest["quest"])
    else:
        out.update({k: v for k, v in data.items() if k not in out})
    write(out)
    say(f"{'replaced' if old else 'added'} PC {key[0]} / Quest {key[1]}; {len(versions)} in {OUT.relative_to(REPO).as_posix()}, "
        f"{OUT.stat().st_size / 1024:.0f} KB")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    adding = parser.add_subparsers(dest="do", required=True).add_parser("add", help="add or replace one version")
    adding.add_argument("--pc-version", type=int, required=True)
    adding.add_argument("--quest-version", type=int, required=True)
    adding.add_argument("--log", action="append", type=pathlib.Path)
    adding.add_argument("--pc-mb", type=float)
    adding.add_argument("--quest-mb", type=float)
    adding.add_argument("--bake-minutes", type=int)
    adding.add_argument("--date", type=when)
    adding.add_argument("--commit")
    add(parser.parse_args())


if __name__ == "__main__":
    main()
