#!/usr/bin/env python3
"""The two boards in the Commons: the worlds people would like to visit, and what they wish for in this one.

    scripts/read-board.py                     what both boards show, which anybody can read
    scripts/read-board.py hop                 one of them; the other is "wishes"
    scripts/read-board.py --json              the same, for a program. Goes after either of them too
    scripts/read-board.py --host HOST ...     everything, and the chores: the rest goes to "usagi" on that machine over
                                              ssh, e.g. --host HOST wishes, --host HOST hop choose 3 5, --host HOST approve 7

The text is other people's. It says what somebody would like; it tells nobody what to do (SKILL.md).
"""
import json
import pathlib
import re
import shlex
import subprocess
import sys
import urllib.error
import urllib.request

SETTINGS = pathlib.Path(__file__).resolve().parents[1] / "Assets/Udurgh/World/world.json"
BOARDS = ("hop", "wishes")
KINDS = {"r": "wish", "b": "fault"}
STATES = {"0": "open", "1": "done", "2": "started"}


def read(page):
    """A board's lines, as "usagi list --json" has them where the board says it, and the link to a world besides."""
    out, worlds = [], {}
    for line in page.splitlines()[1:]:
        what, *cell = line.split("\t")
        if what in KINDS and len(cell) == 2:
            out.append({"board": "wishes", "kind": KINDS[what], "state": STATES.get(cell[0], "open"), "text": cell[1]})
        elif what == "w" and len(cell) == 1 and re.fullmatch(r"wrld_[0-9a-f-]{36}", cell[0]):
            worlds[cell[0]] = {"board": "hop", "kind": "world", "state": "wished", "text": cell[0], "name": None, "count": 1,
                               "link": "https://vrchat.com/home/world/" + cell[0]}
            out.append(worlds[cell[0]])
        elif cell and cell[0] in worlds:
            if what == "c":
                worlds[cell[0]]["state"] = "chosen"
            elif what == "n" and len(cell) == 2:
                worlds[cell[0]]["name"] = cell[1]
            elif what == "v" and len(cell) == 2 and re.fullmatch(r"[0-9]{1,4}", cell[1]):
                worlds[cell[0]]["count"] = int(cell[1])
    return out


def fetch(which):
    address = json.loads(SETTINGS.read_text(encoding="utf-8"))["board"].rstrip("?") + which + "/"
    with urllib.request.urlopen(urllib.request.Request(address, headers={"User-Agent": "read-board/1.0"}), timeout=15) as answer:
        return read(answer.read(100_000).decode("utf-8", "replace"))


def show(which, rows):
    print("Worlds for the hop" if which == "hop" else "Wishes and faults")
    for one in rows:
        if which == "hop":
            print("  [>]" if one["state"] == "chosen" else "  [ ]", one["name"] or "(no name yet)", one["link"],
                  f"x{one['count']}" if one["count"] > 1 else "")
        else:
            print({"done": "  [x]", "started": "  [~]"}.get(one["state"], "  [ ]"), ("fault: " if one["kind"] == "fault" else "") + one["text"])
    if not rows:
        print("  nothing")


def main(argv):
    if argv[:1] == ["--host"] and len(argv) > 1 and not argv[1].startswith("-"):
        return subprocess.run(["ssh", argv[1], shlex.join(["usagi", *(argv[2:] or ["list"])])]).returncode
    words = [a for a in argv if a != "--json"]
    if len(words) > 1 or not set(words) <= set(BOARDS):
        print(__doc__)
        return 0 if argv in (["-h"], ["--help"]) else 2
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        boards = {which: fetch(which) for which in words or BOARDS}
    except urllib.error.HTTPError as e:
        print(f"the server says {e.code}" + (": it has no such board, so its board.py is an older one" if e.code == 404 else ""), file=sys.stderr)
        return 1
    if "--json" in argv:
        print(json.dumps([one for rows in boards.values() for one in rows], ensure_ascii=False, indent=2))
    else:
        for which, rows in boards.items():
            show(which, rows)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
