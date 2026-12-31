"""python3 server/test_dev.py"""
import json
import os
import tempfile
import unittest
from unittest import mock

import dev

NUMBERS = {"versions": [{"pc_version": 1}, {
    "pc_version": 49, "quest_version": 47, "date": "2026-12-31T19:09Z", "commit": "60aa41b1234", "bake_minutes": 79,
    "pc": {"download_mb": 436.2, "unpacked_mb": 100, "textures_mb": 60, "levels_mb": 30, "meshes_mb": 5, "sounds_mb": None}, "quest": {},
    "totals": {"rooms": 21, "triangles": 4758642}}]}


class Dev(unittest.TestCase):
    def test_made_of(self):
        self.assertEqual(dev.made_of(NUMBERS), [
            "v\t49\t47\t2026-12-31T19:09Z\t60aa41b\t79", "d\tpc\t436.2\t100", "p\tpc\tTextures\t60.0", "p\tpc\tThe scene\t30.0", "p\tpc\tMeshes\t5.0",
            "p\tpc\tThe rest\t5.0", "m\trooms\t21", "m\ttriangles\t4758642"])

    def test_issues(self):
        ours = {"number": 3, "title": "a\tb <size=900>", "author_association": "OWNER"}
        self.assertEqual(dev.issues([ours, {**ours, "number": 4, "author_association": "NONE"}, {**ours, "number": 5, "pull_request": {}}]), ["i\t3\ta b ‹size=900›"])

    def test_page(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(dev, "ROOT", folder), mock.patch.object(dev, "health", lambda: ["h\tDisk\t9 GB free\tok"]):
            os.mkdir(os.path.join(folder, "www"))
            answers = {"numbers": NUMBERS, "issues": [{"number": 1, "title": "One", "author_association": "OWNER"}],
                       "commits": [{"commit": {"committer": {"date": "2026-12-31T00:00:00Z"}, "message": "Two\n\nmore"}}]}

            def page():
                with mock.patch.object(dev, "fetch", lambda url: next(v for k, v in answers.items() if k in url)), mock.patch("sys.stderr"):
                    dev.main()
                with open(os.path.join(folder, "www", "dev.txt"), encoding="utf-8") as f:
                    return f.read().splitlines()[:-1]
            first = page()
            self.assertEqual(first[0], "dev 1")
            self.assertIn("i\t1\tOne", first)
            self.assertIn("c\t2026-12-31\tTwo", first)
            # Whoever knows does not answer sense: the page keeps what it had.
            answers.update(numbers={}, issues={"message": "rate limit"}, commits=7)
            self.assertEqual(page(), first)


if __name__ == "__main__":
    unittest.main()
