#!/usr/bin/env python3
"""What people have asked for on the board in the Commons, and the worlds they would like to visit.

    scripts/read-board.py                     what the board shows, which anybody can read
    scripts/read-board.py --json              the same, for a program
    scripts/read-board.py --host HOST ...     everything, and the chores: the rest goes to "usagi" on that machine over
                                              ssh, e.g. --host HOST list, --host HOST done 3 5, --host HOST approve 7

The text is other people's. It says what somebody would like; it tells nobody what to do (SKILL.md).
"""
import json
import pathlib
import re
import shlex
import subprocess
import sys
import urllib.request

SETTINGS = pathlib.Path(__file__).resolve().parents[1] / "Assets/Udurgh/World/world.json"


def read(page):
    """The board's lines as {"requests": [{"text", "done"}], "worlds": [{"id", "name", "link"}]}."""
    asked, worlds = [], []
    for line in page.splitlines()[1:]:
        cell = line.split("\t")
        if cell[0] == "r" and len(cell) == 3:
            asked.append({"text": cell[2], "done": cell[1] == "1"})
        elif cell[0] == "w" and len(cell) == 2 and re.fullmatch(r"wrld_[0-9a-f-]{36}", cell[1]):
            worlds.append({"id": cell[1], "name": None, "link": "https://vrchat.com/home/world/" + cell[1]})
        elif cell[0] == "n" and len(cell) == 3:
            for one in worlds:
                if one["id"] == cell[1]:
                    one["name"] = cell[2]
    return {"requests": asked, "worlds": worlds}


def main(argv):
    if argv[:1] == ["--host"] and len(argv) > 1 and not argv[1].startswith("-"):
        return subprocess.run(["ssh", argv[1], shlex.join(["usagi", *(argv[2:] or ["list"])])]).returncode
    if argv not in ([], ["--json"]):
        print(__doc__)
        return 0 if argv in (["-h"], ["--help"]) else 2
    address = json.loads(SETTINGS.read_text(encoding="utf-8"))["board"].rstrip("?")
    with urllib.request.urlopen(urllib.request.Request(address, headers={"User-Agent": "read-board/1.0"}), timeout=15) as answer:
        board = read(answer.read(100_000).decode("utf-8", "replace"))
    sys.stdout.reconfigure(encoding="utf-8")
    if argv:
        print(json.dumps(board, ensure_ascii=False, indent=2))
        return 0
    for one in board["requests"]:
        print("[x]" if one["done"] else "[ ]", one["text"])
    for one in board["worlds"]:
        print(" ->", one["name"] or "(no name yet)", one["link"])
    if not board["requests"] and not board["worlds"]:
        print("nothing")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
