#!/usr/bin/env python3
"""What the dev room shows besides the list of things to test. A timer runs this every ten minutes, and Caddy hands out what it
writes, ROOT/www/dev.txt. "dev 1", and then a line for each thing, with tabs between:

    v  PC version  Quest version  when it was uploaded  commit  minutes that its light took
    d  pc or quest  megabytes to download  megabytes unpacked
    p  pc or quest  what  megabytes            what is in that, the largest first
    m  what  how many                          triangles, meshes, textures and so on
    i  number  title                           what is open on GitHub, newest first
    c  day  what                               the latest changes
    h  what  how it is  ok or bad              this server
    t  seconds since 1970                      when this was written

Everybody can read that, so it says nothing about what else this computer does. An issue is only shown if somebody who works on the
world wrote it: anyone at all can open one.
"""
import json
import os
import shutil
import sys
import time
import urllib.request

ROOT = os.environ.get("ART_ROOT", "/srv/udurgh-art")
REPO = os.environ.get("REPO", "https://api.github.com/repos/CassidyPrather/udurgh")
NUMBERS = os.environ.get("NUMBERS", "https://wirenook.net/udurgh/numbers.json")
OURS = ("OWNER", "MEMBER", "COLLABORATOR")
PARTS = (("textures_mb", "Textures"), ("levels_mb", "The scene"), ("meshes_mb", "Meshes"), ("sounds_mb", "Sounds"))
MANY = ("rooms", "triangles", "meshes", "materials", "textures", "sounds", "lights", "scripts")


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "world-board/1.0"})
    with urllib.request.urlopen(request, timeout=15) as answer:
        return json.loads(answer.read(4_000_000))


def plain(text, most=90):
    text = "".join(c if c.isprintable() else " " for c in str(text)).replace("<", "‹").replace(">", "›")
    text = " ".join(text.split())
    return text if len(text) <= most else text[:most - 1].rstrip() + "…"


def made_of(numbers):
    """What scripts/count-world.py wrote down about the newest version."""
    now = numbers["versions"][-1]
    lines = [f"v\t{now['pc_version']}\t{now['quest_version']}\t{plain(now.get('date') or '')}\t{plain(now.get('commit') or '')[:7]}\t{now.get('bake_minutes') or ''}"]
    for kind in ("pc", "quest"):
        of = now.get(kind) or {}
        if not of.get("download_mb"):
            continue
        whole = of.get("unpacked_mb") or 0
        lines.append(f"d\t{kind}\t{of['download_mb']}\t{whole}")
        # What a build makes itself is in no file, and Unity counts it as the scene.
        meshes, textures = of.get("scene_meshes_mb") or 0, of.get("scene_textures_mb") or 0
        made = {"textures_mb": textures, "meshes_mb": meshes, "levels_mb": -textures - meshes}
        parts = [(max(0, (of.get(key) or 0) + made.get(key, 0)), name) for key, name in PARTS]
        parts.append((max(0, whole - sum(p[0] for p in parts)), "The rest"))
        lines += [f"p\t{kind}\t{name}\t{size:.1f}" for size, name in parts if size > 0]
    lines += [f"m\t{name}\t{now['totals'][name]}" for name in MANY if now.get("totals", {}).get(name)]
    return lines


def issues(all_):
    ours = [i for i in all_ if "pull_request" not in i and i.get("author_association") in OURS]
    return [f"i\t{int(i['number'])}\t{plain(i['title'])}" for i in ours[:14]]


def changes(all_):
    return [f"c\t{c['commit']['committer']['date'][:10]}\t{plain(c['commit']['message'].splitlines()[0])}" for c in all_[:14]]


def health(board=None):
    """Whether what the world needs of this computer is there."""
    def say(what, how, ok):
        return f"h\t{what}\t{how}\t{'ok' if ok else 'bad'}"
    lines = []
    start = time.monotonic()
    try:
        with urllib.request.urlopen(board or f"http://127.0.0.1:{os.environ.get('BOARD_PORT', '8737')}/tests/", timeout=5) as answer:
            answer.read()
        lines.append(say("Boards", f"{(time.monotonic() - start) * 1000:.0f} ms", True))
    except OSError:
        lines.append(say("Boards", "no answer", False))
    folder = os.path.join(ROOT, "www")
    pages = sum(name.endswith(".pc.txt") for _, _, names in os.walk(folder) for name in names)
    lines.append(say("Pictures", f"{pages} pages", pages > 0))
    disk = shutil.disk_usage(ROOT)
    lines.append(say("Disk", f"{disk.free / 1e9:.0f} GB free", disk.free > 3e9))
    try:
        with open("/proc/meminfo") as f:
            memory = {line.split(":")[0]: int(line.split()[1]) for line in f}
        left = memory["MemAvailable"] / memory["MemTotal"]
        lines.append(say("Memory", f"{left:.0%} free", left > .1))
        load = os.getloadavg()[1] / (os.cpu_count() or 1)
        lines.append(say("Load", f"{load:.0%}", load < 1.5))
        with open("/proc/uptime") as f:
            lines.append(say("Up for", f"{float(f.read().split()[0]) / 86400:.0f} days", True))
    except (OSError, AttributeError):
        pass  # not Linux
    return lines


def kept(path, letters):
    """What the page had of these, for when whoever knows does not answer."""
    try:
        with open(path, encoding="utf-8") as f:
            return [line.rstrip("\n") for line in f if line[0] in letters and line[1:2] == "\t"]
    except OSError:
        return []


def main():
    path = os.path.join(ROOT, "www", "dev.txt")
    lines = ["dev 1"]
    for url, read, letters in ((NUMBERS, made_of, "vdpm"), (REPO + "/issues?state=open&per_page=50", issues, "i"), (REPO + "/commits?per_page=14", changes, "c")):
        try:
            lines += read(fetch(url))
        except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as e:
            print(f"{url}: {type(e).__name__}", file=sys.stderr)
            lines += kept(path, letters)
    lines += health()
    # The clock of this computer: the room says how old the page is.
    lines.append(f"t\t{int(time.time())}")
    with open(path + ".new", "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(path + ".new", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
