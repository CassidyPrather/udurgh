"""python3 server/test_board.py"""
import http.client
import os
import tempfile
import threading
import unittest
from urllib.parse import quote

import board

ID = "wrld_6e04da1e-d7f2-45b5-96b2-68136d21bbd0"


class Words(unittest.TestCase):
    def test_clean(self):
        for raw, want in {
            "more%20pie": "more pie",
            "a%0Ar%090%09forged": "a r 0 forged",
            "%3Csize%3D900%3Ebig%3C/size%3E": "big",
            "%3C%3Cb%3Eb%3Ex%3C%3Cb%3E/b%3E": "x",
            "i <3 you": "i ‹3 you",
            "%E2%80%AEevil%E2%80%8B%00%1B[31m": "evil[31m",
            "%ff%fe%ZZ%": "%ZZ%",
            "%F0%9F%A5%A7 pie": "🥧 pie",
            "e" + "%CC%81" * 40: "é" + chr(0x301) * 2,
            "%E2%80%A8 %C2%A0 %20": "",
        }.items():
            self.assertEqual(board.clean(raw), want, raw)

    def test_world(self):
        for good in (ID, ID.upper(), f"https://vrchat.com/home/world/{ID}", f"https://vrchat.com/home/world/{ID}/info",
                     f"vrchat.com/home/world/{ID}", f"https://www.vrchat.com/home/launch?worldId={ID}&instanceId=123~private(usr_x)"):
            self.assertEqual(board.world(good), ID, good)
        for bad in (ID[:-1], ID + "0", f"go to {ID}", f"{ID} {ID}", f"{ID}:123~private(usr_x)", f"https://evil.example/home/world/{ID}",
                    f"https://vrchat.com.evil.example/home/world/{ID}", f"https://evil.example/?https://vrchat.com/home/world/{ID}",
                    f"javascript:{ID}", "wrld_", "wrld_" + "g" * 36, f"https://vrchat.com/home/world/{ID}x"):
            self.assertIsNone(board.world(bad), bad)


class Limits(unittest.TestCase):
    def setUp(self):
        self.t = 0
        self.limiter = board.Limiter(lambda: self.t)
        self.store = board.Store(":memory:")

    def ask(self, text, who="192.0.2.1"):
        return board.ask(self.store, self.limiter, who, quote(text))

    def test_address(self):
        self.assertEqual([self.ask(f"pie {i}") for i in range(board.MINE + 1)], ["added"] * board.MINE + ["wait"])
        self.assertEqual(self.ask("cake", "192.0.2.2"), "added")
        self.t = board.WINDOW + 1
        self.assertEqual(self.ask("tea"), "added")
        self.assertEqual(list(self.limiter.seen), ["192.0.2.1"], "the other one is forgotten")

    def test_household(self):
        for i in range(board.MINE):
            self.ask(f"pie {i}", f"2001:db8::{i + 1}")
        self.assertEqual(self.ask("cake", "2001:db8::ffff"), "wait")
        self.assertEqual(self.ask("cake", "2001:db8:0:1::1"), "added")

    def test_everyone(self):
        got = [self.ask(f"pie {i}", f"198.51.100.{i}") for i in range(board.EVERYONE + 1)]
        self.assertEqual((got.count("added"), got[-1]), (board.EVERYONE, "wait"))

    def test_reads(self):
        self.assertEqual([self.limiter.read("192.0.2.1") for _ in range(board.READS + 1)], [True] * board.READS + [False])

    def test_addresses_are_bounded(self):
        self.limiter.seen = {i: [1, 0, 0] for i in range(board.ADDRESSES)}
        self.assertFalse(self.limiter.read("192.0.2.1"))
        self.assertEqual(self.ask("pie"), "wait")
        self.assertEqual(len(self.limiter.seen), board.ADDRESSES)

    def test_rows(self):
        for i in range(board.KEPT):
            self.assertTrue(self.store.add("r", str(i)))
        self.assertFalse(self.store.add("r", "one more"))
        self.assertTrue(self.store.add("r", "7"), "already there")
        self.assertTrue(self.store.add("w", ID), "worlds have their own room")
        self.store.mark([3], True)
        self.assertTrue(self.store.add("r", "one more"))
        self.assertEqual(self.store.db.execute("SELECT count(*) FROM asked WHERE kind = 'r'").fetchone()[0], board.KEPT)

    def test_links_and_length(self):
        self.assertEqual(self.ask("https://evil.example"), "link")
        self.assertEqual(self.ask("wrld_nope"), "link")
        self.assertEqual(self.ask("x" * 500), "added")
        self.assertEqual(self.ask(ID), "added")
        self.assertEqual(self.ask(ID), "added")
        self.assertEqual(self.store.board(), ["r\t0\t" + "x" * (board.LONGEST - 1) + "…", "w\t" + ID])
        self.store.mark([2], True)
        self.assertEqual(len(self.store.board()), 1)


class Wire(unittest.TestCase):
    def test_http(self):
        with tempfile.TemporaryDirectory() as d:
            made, ready = [], threading.Event()

            def run():
                made.append(board.Server(0, os.path.join(d, "b.sqlite")))
                ready.set()
                made[0].serve_forever()
                made[0].server_close()
                made[0].store.db.close()
            thread = threading.Thread(target=run)
            thread.start()
            ready.wait()

            def get(path, method="GET"):
                c = http.client.HTTPConnection("127.0.0.1", made[0].server_port, timeout=5)
                c.request(method, path, headers={"X-Forwarded-For": "203.0.113.9, 192.0.2.7"})
                a = c.getresponse()
                body = a.read().decode()
                c.close()
                return a.status, body
            try:
                self.assertEqual(get("/"), (200, "board\n"))
                self.assertEqual(get("/?more%20pie"), (200, "added\nr\t0\tmore pie\n"))
                self.assertEqual(get("/?")[1].split("\n")[0], "empty")
                self.assertEqual(get("/?" + "x" * 3000)[0], 414)
                self.assertEqual(get("/etc/passwd")[0], 404)
                self.assertEqual(get("/../board.py")[0], 404)
                self.assertEqual(get("/", "POST")[0], 501)
                self.assertEqual(list(made[0].limiter.seen), ["192.0.2.7"])
            finally:
                made[0].shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
