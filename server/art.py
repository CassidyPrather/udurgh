#!/usr/bin/env python3
"""What hangs in los petit usagi, and where. Everything that hangs is fetched from here when somebody comes near it.

    usagi art                          the places, and what hangs in each
    usagi art pieces                   everything that could hang, with numbers
    usagi art hang "Rain/photo" 12     hang piece 12 there
    usagi art hang "Commons/wall 1 a" set:oz    whatever is next in that set, another one each week
    usagi art take "Rain/photo"        nothing there, or what the room itself has there
    usagi art name 12 title "Dusk"     also by, when, set and url
    usagi art delete 12                gone for good
    usagi art key                      the part of the address that nobody is told
    usagi art turn                     write the pages again. A timer does this every night, for the sets

scripts/art.py, in the repository, adds pieces from a picture file and tells this which places there are:

    ... art add                        reads one piece as JSON
    ... art places                     reads the places as JSON: {"Rain/photo": {"page": "rain-1", "wide": 0.5, "high": 0.89}}

Nothing here answers anybody. It writes files, and Caddy hands them out: ROOT/www/KEY/PAGE.pc.txt and .quest.txt, each with
its .gz, and index.txt, which has the names of the pages that have anything on them. A page is what one room, or one wall of a big one, fetches at once. Its first line is "art 1", and then one line for each
picture, with tabs between:

    place, title, by, when, width, height, mipmaps, format, the picture in base64

The picture is as the graphics card wants it, from the bottom row up, the largest size first: BC7 on a PC and ASTC 6x6 on a Quest.
"""
import base64
import datetime
import gzip
import json
import os
import re
import secrets
import sys
import unicodedata

try:
    import fcntl
except ImportError:
    fcntl = None  # Windows, where only the tests run

ROOT = os.environ.get("ART_ROOT", "/srv/udurgh-art")
KINDS = ("pc", "quest")
FORMATS = {"BC7": (4, 4), "ASTC_6x6": (6, 6)}
FIELDS = ("title", "by", "when", "set", "url")
LARGEST = 2048
WORDS = 80
EMPTY = {"key": None, "next": 1, "places": {}, "pieces": {}, "hung": {}}


def plain(text):
    """One line, without what would break a page or show as markup."""
    text = unicodedata.normalize("NFC", str(text or ""))
    text = "".join(" " if c in "\t\r\n" else c for c in text)
    return " ".join("".join(c for c in text if c.isprintable()).split())[:WORDS]


def weight(wide, high, mips, form):
    """How many bytes a picture with all its smaller copies takes."""
    across, down = FORMATS[form]
    return sum(((max(1, wide >> m) + across - 1) // across) * ((max(1, high >> m) + down - 1) // down) * 16 for m in range(mips))


def checked(one):
    """A picture as it came in, or an error that says what is wrong with it."""
    wide, high, mips, form = int(one["width"]), int(one["height"]), int(one["mips"]), one["format"]
    if form not in FORMATS or not 4 <= wide <= LARGEST or not 4 <= high <= LARGEST or not 1 <= mips <= 12:
        raise ValueError("not a picture this can show")
    data = one["data"]
    if len(base64.b64decode(data, validate=True)) != weight(wide, high, mips, form):
        raise ValueError("the picture is not as long as it says")
    return {"width": wide, "height": high, "mips": mips, "format": form}, data


class Gallery:
    """The list is one JSON file. Whoever changes it holds the lock until the pages are written."""

    def __init__(self, root=ROOT):
        self.root, self.store, self.www = root, os.path.join(root, "store"), os.path.join(root, "www")
        os.makedirs(self.store, mode=0o700, exist_ok=True)
        os.makedirs(os.path.join(self.store, "pieces"), exist_ok=True)
        os.makedirs(self.www, mode=0o755, exist_ok=True)
        self.lock = open(os.path.join(self.store, "lock"), "w")
        if fcntl:
            fcntl.flock(self.lock, fcntl.LOCK_EX)
        path = os.path.join(self.store, "list.json")
        self.all = json.loads(json.dumps(EMPTY))
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                self.all.update(json.load(f))
        if not self.all["key"]:
            self.all["key"] = secrets.token_hex(12)
            self.save()

    def close(self):
        self.lock.close()

    def write(self, path, data):
        with open(path + ".new", "wb") as f:
            f.write(data)
        os.replace(path + ".new", path)

    def save(self):
        self.write(os.path.join(self.store, "list.json"), json.dumps(self.all, indent=1).encode())

    def piece(self, number, kind):
        return os.path.join(self.store, "pieces", f"{int(number)}.{kind}")

    def add(self, came):
        number = str(self.all["next"])
        about = {field: plain(came.get(field)) for field in FIELDS}
        for kind in KINDS:
            about[kind], data = checked(came[kind])
            self.write(self.piece(number, kind), data.encode())
        self.all["next"] += 1
        self.all["pieces"][number] = about
        self.save()
        return number

    def places(self, came):
        """The world says which there are. What hung in one that is gone is remembered, in case it comes back."""
        self.all["places"] = {plain(name): {"page": one["page"], "wide": float(one["wide"]), "high": float(one["high"])}
                              for name, one in came.items() if re.fullmatch(r"[a-z0-9-]{1,40}", one["page"])}
        self.save()

    def hangs(self, week=None):
        """The number of the piece in each place. A set goes round: each week every place has the next of it."""
        if week is None:
            week = datetime.datetime.now(datetime.timezone.utc).toordinal() // 7
        there, sets = {}, {}
        for place in sorted(self.all["places"]):
            what = self.all["hung"].get(place)
            if what and what.startswith("set:"):
                sets.setdefault(what[4:], []).append(place)
            elif what in self.all["pieces"]:
                there[place] = what
        for name, places in sets.items():
            taken = set(there.values())
            of = [n for n in sorted(self.all["pieces"], key=int) if self.all["pieces"][n]["set"] == name and n not in taken]
            # What is upright goes where there is height for it.
            for upright in (True, False):
                here = [p for p in places if (self.all["places"][p]["high"] > self.all["places"][p]["wide"]) == upright]
                fit = [n for n in of if (self.all["pieces"][n]["pc"]["height"] > self.all["pieces"][n]["pc"]["width"]) == upright]
                for i, place in enumerate(here[:len(fit)]):
                    there[place] = fit[(week * len(here) + i) % len(fit)]
        return there

    @staticmethod
    def same(path, text):
        if not os.path.exists(path):
            return False
        with open(path, "rb") as f:
            return f.read() == text

    def turn(self, week=None):
        """Writes every page. Returns how many changed."""
        there, changed = self.hangs(week), 0
        folder = os.path.join(self.www, self.all["key"])
        os.makedirs(folder, mode=0o755, exist_ok=True)
        pages = {}
        for place in sorted(self.all["places"]):
            pages.setdefault(self.all["places"][place]["page"], []).append(place)
        keep, full = {os.path.join(folder, "index.txt")}, []
        for page, places in pages.items():
            for kind in KINDS:
                lines = ["art 1"]
                for place in places:
                    if place in there:
                        about = self.all["pieces"][there[place]]
                        size = about[kind]
                        with open(self.piece(there[place], kind)) as f:
                            data = f.read()
                        lines.append("\t".join([place, about["title"], about["by"], about["when"], str(size["width"]), str(size["height"]),
                                                str(size["mips"]), size["format"], data]))
                text, path = ("\n".join(lines) + "\n").encode(), os.path.join(folder, f"{page}.{kind}.txt")
                keep |= {path, path + ".gz"}
                if len(lines) > 1 and page not in full:
                    full.append(page)
                if self.same(path, text):
                    continue
                self.write(path + ".gz", gzip.compress(text, 6, mtime=0))
                self.write(path, text)
                changed += 1
        # The world asks for this first, so that nobody waits for pages with nothing on them.
        self.write(os.path.join(folder, "index.txt"), "\n".join(["art 1", *full, ""]).encode())
        for name in os.listdir(folder):
            if os.path.join(folder, name) not in keep:
                os.remove(os.path.join(folder, name))
        return changed


def main(argv):
    what, rest = (argv + ["list"])[0], argv[1:]
    if what in ("help", "-h", "--help"):
        print(__doc__)
        return 0
    os.umask(0o022)
    here = Gallery()
    all_ = here.all
    if what == "list" and rest in ([], ["--json"]):
        there = here.hangs()
        if rest:
            print(json.dumps({"places": all_["places"], "hung": all_["hung"], "now": there}, indent=1))
            return 0
        for place, one in sorted(all_["places"].items()):
            n = there.get(place)
            print(f"{place:32} {one['wide']:.2f} x {one['high']:.2f} m  " + (f"{n:>4}  {all_['pieces'][n]['title'] or all_['pieces'][n]['when'] or '-'}" if n else "   -")
                  + (f"  ({all_['hung'][place]})" if all_["hung"].get(place, "").startswith("set:") else ""))
        return 0
    if what == "pieces" and rest in ([], ["--json"]):
        if rest:
            print(json.dumps(all_["pieces"], indent=1))
            return 0
        for n, one in sorted(all_["pieces"].items(), key=lambda p: int(p[0])):
            print(f"{n:>5}  {one['pc']['width']}x{one['pc']['height']}  {one['title'] or '-'}" + "".join(f"  {k}: {one[k]}" for k in FIELDS[1:] if one[k]))
        return 0
    if what == "key" and not rest:
        print(all_["key"])
        return 0
    if what == "add" and not rest:
        print(here.add(json.load(sys.stdin)))
        return 0
    if what == "places" and not rest:
        here.places(json.load(sys.stdin))
        print(len(all_["places"]), "places")
    elif what == "hang" and len(rest) == 2:
        place, piece = rest
        if place not in all_["places"]:
            print(f"there is no place called {place}")
            return 1
        if piece not in all_["pieces"] and not (piece.startswith("set:") and any(p["set"] == piece[4:] for p in all_["pieces"].values())):
            print(f"there is no {piece}")
            return 1
        all_["hung"][place] = piece
    elif what == "take" and len(rest) == 1:
        if all_["hung"].pop(rest[0], None) is None:
            print("nothing hung there")
            return 1
    elif what == "name" and len(rest) == 3 and rest[0] in all_["pieces"] and rest[1] in FIELDS:
        all_["pieces"][rest[0]][rest[1]] = plain(rest[2])
    elif what == "delete" and rest and all(n in all_["pieces"] for n in rest):
        for n in rest:
            del all_["pieces"][n]
            all_["hung"] = {place: piece for place, piece in all_["hung"].items() if piece != n}
            for kind in KINDS:
                os.remove(here.piece(n, kind))
    elif what != "turn" or rest:
        print(__doc__.split("\n\n")[1])
        return 2
    here.save()
    print(here.turn(), "pages written")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
