"""python3 server/test_art.py"""
import base64
import contextlib
import gzip
import io
import json
import os
import tempfile
import unittest
from unittest import mock

import art


def picture(form="BC7", wide=8, high=8, mips=4):
    return {"width": wide, "height": high, "mips": mips, "format": form, "data": base64.b64encode(bytes(art.weight(wide, high, mips, form))).decode()}


def piece(title="Dusk", **more):
    return {"title": title, "by": "Somebody", "when": "2024", "pc": picture(), "quest": picture("ASTC_6x6"), **more}


PLACES = {"Rain/photo": {"page": "rain", "wide": .5, "high": .89}, "Hall/a": {"page": "hall", "wide": 1, "high": 1}, "Hall/b": {"page": "hall", "wide": 1, "high": 1}, "Hall/tall": {"page": "hall", "wide": 1, "high": 2}}


class Art(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.here = art.Gallery(self.folder.name)
        self.here.places(PLACES)

    def tearDown(self):
        self.here.close()
        self.folder.cleanup()

    def page(self, name, kind="pc"):
        with open(os.path.join(self.folder.name, "www", self.here.all["key"], f"{name}.{kind}.txt")) as f:
            return f.read()

    def test_weight(self):
        # 8, 4, 2 and 1 across: four blocks, then one each.
        self.assertEqual(art.weight(8, 8, 4, "BC7"), 7 * 16)
        self.assertEqual(art.weight(13, 6, 1, "ASTC_6x6"), 3 * 16)

    def test_page(self):
        n = self.here.add(piece())
        self.here.all["hung"]["Rain/photo"] = n
        self.assertEqual(self.here.turn(), 4)
        head, line = self.page("rain", "quest").splitlines()
        self.assertEqual(head, "art 1")
        self.assertEqual(line.split("\t"), ["Rain/photo", "Dusk", "Somebody", "2024", "8", "8", "4", "ASTC_6x6", picture("ASTC_6x6")["data"]])
        self.assertEqual(self.page("hall"), "art 1\n")
        with gzip.open(os.path.join(self.folder.name, "www", self.here.all["key"], "rain.pc.txt.gz"), "rt") as f:
            self.assertEqual(f.read(), self.page("rain"))
        self.assertEqual(self.here.turn(), 0)
        with open(os.path.join(self.folder.name, "www", self.here.all["key"], "index.txt")) as f:
            self.assertEqual(f.read(), "art 1\nrain\n")

    def test_bad(self):
        short = picture()
        short["data"] = short["data"][:-8]
        for bad in (short, {**picture(), "format": "PNG"}, {**picture(), "width": 9000}, {**picture(), "data": "<b>"}):
            with self.assertRaises(ValueError):
                self.here.add(piece(pc=bad))
        self.assertEqual(self.here.all["pieces"], {})

    def test_words(self):
        n = self.here.add(piece("a\tb\nc" + "d" * 200))
        self.assertEqual(self.here.all["pieces"][n]["title"][:6], "a b cd")
        self.assertEqual(len(self.here.all["pieces"][n]["title"]), art.WORDS)

    def test_set(self):
        of = [self.here.add(piece(str(i), set="oz")) for i in range(5)]
        for place in ("Hall/a", "Hall/b"):
            self.here.all["hung"][place] = "set:oz"
        seen = set()
        for week in range(5):
            there = self.here.hangs(week)
            self.assertEqual(len(set(there.values())), 2)
            seen |= set(there.values())
        self.assertEqual(seen, set(of))
        # What hangs somewhere by itself is not in the round.
        self.here.all["hung"]["Rain/photo"] = of[0]
        self.assertTrue(all(list(self.here.hangs(w).values()).count(of[0]) == 1 for w in range(5)))

    def test_upright(self):
        for i in range(3):
            self.here.add(piece(str(i), set="oz", pc=picture(high=16)))
        wide = self.here.add(piece("wide", set="oz"))
        for place in PLACES:
            self.here.all["hung"][place] = "set:oz"
        for week in range(4):
            there = self.here.hangs(week)
            self.assertEqual(there["Hall/a"], wide)
            self.assertNotEqual(there["Hall/tall"], wide)
            self.assertNotIn("Hall/b", there)

    def test_small_set(self):
        self.here.add(piece(set="oz"))
        for place in ("Hall/a", "Hall/b"):
            self.here.all["hung"][place] = "set:oz"
        self.assertEqual(self.here.hangs(3), {"Hall/a": "1"})

    def test_gone(self):
        self.here.turn()
        self.here.places({"Rain/photo": PLACES["Rain/photo"], "X/y": {"page": "../x", "wide": 1, "high": 1}})
        self.here.turn()
        folder = os.path.join(self.folder.name, "www", self.here.all["key"])
        self.assertEqual(sorted(os.listdir(folder)), ["index.txt", "rain.pc.txt", "rain.pc.txt.gz", "rain.quest.txt", "rain.quest.txt.gz"])


class Commands(unittest.TestCase):
    def test_all(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(art.Gallery.__init__, "__defaults__", (folder,)):
            def run(*words, sent=""):
                out = io.StringIO()
                with contextlib.redirect_stdout(out), mock.patch("sys.stdin", io.StringIO(sent)):
                    code = art.main(list(words))
                return code, out.getvalue()
            self.assertEqual(run("places", sent=json.dumps(PLACES))[0], 0)
            self.assertEqual(run("add", sent=json.dumps(piece()))[1], "1\n")
            self.assertEqual(run("hang", "Rain/photo", "1")[0], 0)
            self.assertEqual(run("hang", "Rain/other", "1")[0], 1)
            self.assertEqual(run("hang", "Rain/photo", "set:oz")[0], 1)
            self.assertIn("Dusk", run()[1])
            self.assertEqual(run("name", "1", "title", "Dawn")[0], 0)
            self.assertIn("Dawn", run("pieces")[1])
            self.assertEqual(run("delete", "1")[0], 0)
            self.assertNotIn("Dawn", run()[1])
            self.assertEqual(run("take", "Rain/photo")[0], 1)
            self.assertEqual(run("nonsense")[0], 2)
            self.assertRegex(run("key")[1], "^[0-9a-f]{24}\n$")


if __name__ == "__main__":
    unittest.main()
