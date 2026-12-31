"""python3 server/test_board.py"""
import contextlib
import http.client
import io
import json
import os
import sqlite3
import tempfile
import threading
import unittest
from unittest import mock
from urllib.parse import quote

import board

ID = "wrld_6e04da1e-d7f2-45b5-96b2-68136d21bbd0"
ID2 = ID[:-1] + "1"
ID3 = ID[:-1] + "2"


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


    def test_suspect(self):
        for fine in ("more pie", "a room with a life size cat tower", "Can the lamps be warmer? pretty please!!!", "🥧🥧🥧", "ようこそ、もっと猫をおねがいします", "a class on glass",
                     "bigger bath (3.5 m)", "a clock that says 12:30", "hooooray", "e.g. a slide", "please add me to the list of people with rooms", "plan a b and c", "as so many do"):
            self.assertIsNone(board.suspect(fine, ["ass", "badword"]), fine)
        for bad, why in {"join discord.gg/abc": "advert", "cheap follow3rs at shop dot com": "advert", "free nitro here": "advert", "call +1 555 010 0199 now": "advert",
                         "aaaaaaaaaaaaaaaaaaaa": "over and over", "lol lol lol lol lol lol lol lol": "over and over", "!!?!?!?!": "no words", "MAKE EVERY ROOM MUCH BIGGER RIGHT NOW": "shouting",
                         "qwertyuiopasdfghjklzxcvbnmqwertyuiop": "not words", "you b4d w.o-r_d": "blocked", "what an ÁSS": "blocked",
                         "ｄｉｓｃｏｒｄ．ｇｇ/abc": "advert", "discord,gg/abc": "advert", "see example.dev/x": "advert", "see example.co/abc": "advert",
                         "you a s s": "blocked", "you a.s.s": "blocked", "a-s-s!": "blocked"}.items():
            self.assertEqual(board.suspect(bad, ["ass", "badword"]), why, bad)

    def test_sort(self):
        for text, want in {"bug: no floor": "no floor", "BUG no floor": "no floor", "Bug : no floor": "no floor", "!no floor": "no floor", "! no floor": "no floor",
                           "!! bug: no floor": "no floor", "bug:no floor": "no floor", "bug": "", "!!!": "", "bug:": ""}.items():
            self.assertEqual(board.sort(text), ("b", want), text)
        for text in ("bugs in the garden", "buggy to drive", "a bug: here", "no floor!", "debug: it", "bug-eyed frog", ""):
            self.assertEqual(board.sort(text), ("r", text), text)

    def test_called(self):
        asked = []

        def answer(text):
            return lambda url: asked.append(url) or text.encode()
        self.assertEqual(board.called(ID, answer('{"name": "The <b>Pie</b>\\tShop"}')), "The Pie Shop")
        self.assertEqual(asked, [board.API + ID])
        self.assertEqual(len(board.called(ID, answer('{"name": "' + "x" * 200 + '"}'))), board.NAME)
        for nothing in ("", "[]", "{}", "no"):
            self.assertIsNone(board.called(ID, answer(nothing)), nothing)
        self.assertIsNone(board.called("wrld_/../../auth", answer('{"name": "x"}')))
        self.assertEqual(len(asked), 6, "what is no id is not asked about")


class Limits(unittest.TestCase):
    def setUp(self):
        self.t = 0
        self.limiter = board.Limiter(lambda: self.t)
        self.store = board.Store(":memory:")

    def ask(self, text, who="192.0.2.1", which=None):
        return board.ask(self.store, self.limiter, who, quote(text), which)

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
        self.limiter.seen = {i: [1, 0, 0, set()] for i in range(board.ADDRESSES)}
        self.assertTrue(self.limiter.read("192.0.2.1"), "reading goes on")
        self.assertEqual(self.ask("pie"), "wait")
        self.assertEqual(len(self.limiter.seen), board.ADDRESSES)

    def test_rows(self):
        for i in range(board.KEPT):
            self.assertTrue(self.store.add("r", str(i)))
        self.assertFalse(self.store.add("r", "one more"))
        self.assertTrue(self.store.add("r", "7"), "already there")
        self.assertTrue(self.store.add("w", ID), "worlds have their own room")
        self.assertFalse(self.store.add("b", "one more"), "faults share it with the wishes")
        self.store.mark([4], board.DOING)
        self.assertFalse(self.store.add("r", "one more"), "started is not finished")
        self.store.mark([3], board.DONE)
        self.assertTrue(self.store.add("r", "one more"))
        self.store.mark([5], board.DECLINED)
        self.assertTrue(self.store.add("b", "one more"))
        self.assertEqual(len(self.store.rows("wishes", True)), board.KEPT)
        self.assertEqual(len(self.store.rows("hop", True)), 1)

    def test_rubbish_makes_room(self):
        for i in range(board.HELD + 5):
            self.assertTrue(self.store.add("r", f"join discord.gg/{i}"))
        held = [row["id"] for row in self.store.rows("wishes")]
        self.assertEqual((len(held), held[0]), (board.HELD, 6), "the oldest of it goes")
        for i in range(board.KEPT - board.HELD + 1):
            self.assertTrue(self.store.add("r", f"pie {i}"))
        rows = self.store.rows("wishes")
        self.assertEqual((len(rows), sum(row["held"] for row in rows)), (board.KEPT, board.HELD - 1))

    def test_worlds_nobody_knows_make_room(self):
        for i in range(board.KEPT):
            self.assertTrue(self.store.add("w", ID[:-3] + f"{i:03x}"))
        self.assertFalse(self.store.add("w", ID2), "not on the first day")
        self.store.db.execute("UPDATE asked SET day = date('now', '-3 day')")
        self.store.call(ID[:-3] + "000", "The Pie Shop")
        self.store.add("w", ID[:-3] + "001")
        self.assertTrue(self.store.add("w", ID2))
        left = {row["id"] for row in self.store.rows("hop")}
        self.assertEqual(({1, 2, 3} & left, len(left)), ({1, 2}, board.KEPT), "one has a name and one was asked for twice")

    def test_names_are_looked_at(self):
        self.store.block("badword")
        self.store.add("w", ID)
        self.store.add("w", ID2)
        self.store.call(ID, "Join discord.gg/abc")
        self.store.call(ID2, "B4d Word house")
        self.assertEqual((self.store.board("hop"), [row["why"] for row in self.store.rows()]), ([], ["advert", "blocked"]))

    def test_links_and_length(self):
        self.assertEqual(self.ask("https://evil.example"), "link")
        self.assertEqual(self.ask("wrld_nope"), "link")
        long = "a very long story about pie and " * 20
        self.assertEqual(self.ask(long), "added")
        self.assertEqual(self.ask(ID), "added")
        self.assertEqual(self.ask(ID), "added")
        self.assertEqual(self.store.board(), ["r\t0\t" + long[:board.LONGEST - 1].rstrip() + "…", "w\t" + ID])
        self.store.mark([2], True)
        self.assertEqual(len(self.store.board()), 1)


    def test_held(self):
        self.assertTrue(self.store.block("Bad Word"))
        self.assertEqual(self.ask("pie"), "added")
        self.assertEqual(self.ask("b4dw0rd"), "added", "nobody is told")
        self.assertEqual(self.store.board(), ["r\t0\tpie"])
        self.assertEqual([(row["held"], row["why"]) for row in self.store.rows()], [(False, None), (True, "blocked")])
        self.assertEqual(self.store.approve([2]), 1)
        self.assertEqual(len(self.store.board()), 2)
        self.assertEqual((self.store.blocked(), self.store.unblock("badword"), self.store.blocked()), (["Bad Word"], 1, []))
        self.store.hold(True)
        self.ask(ID)
        self.assertEqual(len(self.store.board()), 2, "everything waits")
        self.store.hold(False)
        self.store.approve([3])
        self.store.call(ID, "The Pie Shop")
        self.assertEqual(self.store.board()[-2:], ["w\t" + ID, f"n\t{ID}\tThe Pie Shop"])
        self.assertEqual(self.store.nameless(), [])

    def test_two_boards(self):
        for which, text, how in (("hop", "more pie", "world"), ("hop", "https://evil.example", "world"), ("hop", f"go to {ID}", "world"), ("hop", " ", "empty"),
                                 ("wishes", ID, "hop"), ("wishes", f"https://vrchat.com/home/world/{ID}/info", "hop"), ("wishes", f"!{ID}", "link"),
                                 ("wishes", f"bug: https://vrchat.com/home/world/{ID}", "link"), ("wishes", "https://evil.example", "link"),
                                 ("wishes", "bug:", "empty"), ("wishes", "!", "empty"), ("wishes", "", "empty"), (None, "!", "empty")):
            self.assertEqual(self.ask(text, which=which), how, text)
        self.assertEqual((self.store.rows(None, True), self.limiter.added), ([], []), "none of that adds anything")
        self.assertEqual([self.ask(ID, which="hop"), self.ask("pie", which="wishes"), self.ask("bug: no floor", which="wishes"), self.ask("!no door"), self.ask(ID2)],
                         ["added"] * 5)
        self.assertEqual(self.store.board("hop"), ["w\t" + ID2, "w\t" + ID])
        self.assertEqual(self.store.board("wishes"), ["b\t0\tno door", "b\t0\tno floor", "r\t0\tpie"])
        self.assertEqual(self.store.board(), ["r\t0\tno door", "r\t0\tno floor", "r\t0\tpie", "w\t" + ID2, "w\t" + ID])

    def test_old_address_says_old_words(self):
        for text in ("", "pie", "!pie", "!", ID, f"!{ID}", "https://evil.example", "wrld_nope", "more", "again", "and again", "and more", "and more still"):
            self.assertIn(self.ask(text), ("empty", "added", "link", "wait"), text)
        self.assertLessEqual({line.split("\t")[0] for line in self.store.board()}, {"r", "w", "n"})

    def test_states(self):
        for i, text in enumerate(("pie", "cake", "tea", "!no floor", ID, ID2, ID3)):
            self.ask(text, f"192.0.2.{i}")
        self.assertEqual(self.store.mark([1, 2, 5], board.DOING, "wishes"), 2, "5 is on the other board")
        self.store.mark([4], board.DONE, "wishes")
        self.store.mark([3], board.DECLINED, "wishes")
        self.assertEqual(self.store.board("wishes"), ["b\t1\tno floor", "r\t2\tcake", "r\t2\tpie"])
        self.assertEqual(self.store.mark([1, 5], board.DOING, "hop"), 1)
        self.store.call(ID, "The Pie Shop")
        self.ask(ID, "198.51.100.1")
        self.assertEqual(self.store.board("hop"), ["w\t" + ID, "c\t" + ID, f"n\t{ID}\tThe Pie Shop", f"v\t{ID}\t2", "w\t" + ID3, "w\t" + ID2])
        self.assertEqual(self.store.board()[3:], ["w\t" + ID, f"n\t{ID}\tThe Pie Shop", "w\t" + ID3, "w\t" + ID2])
        self.assertEqual((self.store.visited(), self.store.visited()), (1, 0))
        self.assertEqual(self.store.board("hop"), ["w\t" + ID3, "w\t" + ID2])
        self.assertEqual([row["state"] for row in self.store.rows(None, True)],
                         ["started", "started", "declined", "done", "visited", "wished", "wished"])
        self.assertEqual(self.store.delete([1, 6], "hop"), 1)
        self.assertEqual(self.ask(ID, "198.51.100.2"), "added", "there again")
        self.store.mark([5], board.OPEN)
        self.assertEqual(self.store.board("hop").count("w\t" + ID), 1, "both wishes for it are open now")

    def test_flood_leaves_the_chosen(self):
        self.store.add("w", ID)
        self.store.mark([1], board.DOING, "hop")
        for i in range(board.SHOWN["hop"] + 5):
            self.store.add("w", ID[:-2] + f"{i:02x}")
        shown = self.store.board("hop")
        self.assertEqual(shown[:2], ["w\t" + ID, "c\t" + ID])
        self.assertEqual(sum(line[0] == "w" for line in shown), board.SHOWN["hop"])
        self.assertEqual((len(self.store.nameless()), self.store.nameless()[0]), (board.SHOWN["hop"], ID), "and it is named first")

    def test_count(self):
        def count(number=1):
            return [row["count"] for row in self.store.rows(None, True) if row["id"] == number][0]
        for _ in range(3):
            self.assertEqual(self.ask("More pie"), "added")
        self.assertEqual(count(), 1, "one person pushing")
        self.assertEqual(self.limiter.seen["192.0.2.1"][2], 3, "and that uses up what they may add")
        self.ask("more PIE!", "192.0.2.2")
        self.ask("!more pie", "192.0.2.3")
        self.assertEqual((count(), count(2)), (2, 1), "a fault is another thing")
        self.assertEqual(self.store.board("wishes"), ["b\t0\tmore pie", "r\t0\tMore pie"])
        for _ in range(board.COUNTED + 10):
            self.store.add("r", "more pie")
        self.assertEqual(count(), board.COUNTED)
        self.store.mark([1], board.DECLINED)
        self.assertEqual(self.ask("more pie", "192.0.2.4"), "added", "nobody is told")
        self.assertEqual(self.store.board("wishes"), ["b\t0\tmore pie"], "and it stays declined")
        self.store.mark([1], board.DONE)
        self.ask("more pie", "192.0.2.5")
        self.assertEqual(self.store.board("wishes")[0], "r\t0\tmore pie", "wanted again")

    def test_held_swallows_nothing(self):
        loud = "MORE CATS IN EVERY SINGLE ROOM PLEASE"
        self.ask(loud)
        self.ask(loud.lower(), "192.0.2.2")
        self.assertEqual(self.store.board("wishes"), ["r\t0\t" + loud.lower()])
        self.ask(loud, "192.0.2.3")
        self.assertEqual([row["count"] for row in self.store.rows()], [2, 1])

    def test_mark_hides_nothing(self):
        self.store.block("ass")
        self.store.block("idiot")
        for i, text in enumerate(("bug: join discord.gg/abc", "!ass", "bug ass", "!diot", "!" * 20 + "x", "bug: " + "LOOK AT THIS " * 3, "!" * 1900 + "x")):
            self.assertIn(self.ask(text, f"192.0.2.{i}"), ("added",), text)
        self.assertEqual(self.store.board("wishes"), [])
        self.ask("bug: " + "a long story about pie and " * 20, "198.51.100.1")
        self.assertEqual(len(self.store.board("wishes")[0].split("\t")[2]) <= board.LONGEST, True)

    def test_old_files(self):
        first = ("CREATE TABLE asked (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, text TEXT NOT NULL, day TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0{})")
        rows = [(2, "r", "pie", "2026-12-25", 0), (3, "r", "cake", "2026-12-25", 1), (7, "w", ID, "2026-12-26", 0), (9, "w", ID2, "2026-12-26", 1)]
        for more in ("", ", held TEXT", ", held TEXT, name TEXT"):
            with self.subTest(more), tempfile.TemporaryDirectory() as d:
                path = os.path.join(d, "b.sqlite")
                db = sqlite3.connect(path, isolation_level=None)
                db.execute(first.format(more))
                db.executemany("INSERT INTO asked (id, kind, text, day, done) VALUES (?, ?, ?, ?, ?)", rows)
                if "name" in more:
                    db.execute("UPDATE asked SET name = 'The Pie Shop' WHERE id = 7")
                    db.execute("UPDATE asked SET held = 'advert' WHERE id = 2")
                # Several at once, while the old one still has it open.
                gate, failed = threading.Barrier(6), []

                def run():
                    try:
                        gate.wait()
                        board.Store(path).db.close()
                    except Exception as e:
                        failed.append(e)
                threads = [threading.Thread(target=run) for _ in range(6)]
                for one in threads:
                    one.start()
                for one in threads:
                    one.join()
                self.assertEqual(failed, [])
                store = board.Store(path)
                self.assertEqual(store.db.execute("SELECT id, kind, text, day, done FROM asked ORDER BY id").fetchall(), rows)
                self.assertEqual([row["count"] for row in store.rows(None, True)], [1] * 4)
                self.assertEqual(store.board(), ["r\t1\tcake", "w\t" + ID, f"n\t{ID}\tThe Pie Shop"] if "name" in more else ["r\t1\tcake", "r\t0\tpie", "w\t" + ID])
                # What the old one writes meanwhile.
                db.execute("INSERT INTO asked (kind, text, day) VALUES ('r', 'tea', '2026-12-27')")
                self.assertEqual(store.rows()[-1]["id"], 10, "numbers go on")
                self.assertEqual((store.rows()[-1]["count"], store.lacks()), (1, []))
                store.db.close()
                db.close()

    def test_half_done_is_undone(self):
        with mock.patch.object(self.store, "lacks", return_value=["more TEXT", "more TEXT"]), self.assertRaises(sqlite3.Error):
            self.store.grow()
        self.assertNotIn("more", [row[1] for row in self.store.db.execute("PRAGMA table_info(asked)")])
        self.assertTrue(self.store.add("r", "pie"))


class Command(unittest.TestCase):
    def setUp(self):
        self.store = board.Store(":memory:")
        for kind, text in (("w", ID), ("w", ID2), ("r", "pie"), ("b", "no floor"), ("r", "buy cheap robux")):
            self.store.add(kind, text)
        self.store.call(ID, "The Pie Shop")

    def usagi(self, line):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), mock.patch.object(board, "Store", lambda: self.store):
            code = board.main(line.split())
        return code, out.getvalue()

    def test_lists(self):
        self.assertEqual([line.split()[0] for line in self.usagi("hop")[1].splitlines()], ["1", "2"])
        self.assertEqual([line.split()[0] for line in self.usagi("wishes")[1].splitlines()], ["3", "4", "5"])
        self.assertEqual(self.usagi("list"), self.usagi("list all"))
        self.assertIn("HELD      buy cheap robux  (open, held back: advert)", self.usagi("wishes")[1])
        self.assertIn("fault  no floor", self.usagi("wishes")[1])

    def test_moves(self):
        self.assertEqual(self.usagi("hop choose 1 3"), (1, "1 of 2\n"))
        self.assertEqual(self.usagi("hop choose 1 2"), (0, "2 of 2\n"))
        self.assertEqual(self.usagi("hop undo 2"), (0, "1 of 1\n"))
        self.assertEqual(self.usagi("hop clear"), (0, "1 visited\n"))
        self.assertEqual(self.usagi("wishes start 3 5"), (0, "2 of 2\n5 is held back, so nobody sees it until it is approved\n"))
        self.assertEqual(self.usagi("wishes decline 5"), (0, "1 of 1\n"))
        self.assertEqual(self.usagi("wishes done 1"), (1, "0 of 1\n"))
        self.assertEqual(self.usagi("done 2 4"), (0, "2 of 2\n"))
        self.assertEqual([one["state"] for one in json.loads(self.usagi("list all --json")[1])], ["visited", "visited", "started", "done", "declined"])
        self.assertEqual(self.usagi("undo 1 4"), (0, "2 of 2\n"))
        self.assertEqual(self.usagi("wishes delete 1 4"), (1, "1 of 2\n"))
        self.assertEqual(self.usagi("delete 1 5"), (0, "2 of 2\n"))
        self.assertEqual([one["id"] for one in json.loads(self.usagi("list all --json")[1])], [2, 3])

    def test_json(self):
        self.assertEqual(json.loads(self.usagi("hop --json")[1])[0], {
            "id": 1, "board": "hop", "kind": "world", "state": "wished", "text": ID, "name": "The Pie Shop", "count": 1,
            "day": self.store.rows()[0]["day"], "held": False, "why": None})
        self.assertEqual([(one["kind"], one["held"], one["why"]) for one in json.loads(self.usagi("wishes --json")[1])],
                         [("wish", False, None), ("fault", False, None), ("wish", True, "advert")])
        self.store.hold(True)
        self.store.delete([1, 2, 3, 4, 5])
        self.assertEqual(self.usagi("list --json"), (0, "[]\n"), "nothing but JSON")

    def test_nonsense(self):
        for line in ("hop start 1", "wishes choose 3", "wishes clear", "hop clear 1", "hop choose", "hop choose x", "hop choose -1", "hop serve", "hop all 3", "clear", "choose 1", "hop --json all"):
            code, out = self.usagi(line)
            self.assertEqual((code, "board.py hop" in out), (2, True), line)
        self.assertEqual({one["state"] for one in self.store.rows(None, True)}, {"wished", "open"})


    def test_ranges(self):
        self.assertEqual(self.usagi("list")[0], 0)
        many = len(self.store.rows(None, True))
        self.assertIn(f"{many} of ", self.usagi("delete 1-500")[1])
        self.assertEqual(self.store.rows(None, True), [])


class Tests(unittest.TestCase):
    def test_commands(self):
        # Windows does not delete a file that is open, and each command leaves closing it to Python.
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d, mock.patch.object(board.Store.__init__, "__defaults__", (os.path.join(d, "b.sqlite"),)):
            def run(*words):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    code = board.main(["tests", *words])
                return code, out.getvalue().strip()
            self.assertEqual(run("add", "the", "wormhole <b>in", "VR"), (0, "1"))
            self.assertIn("works 0, does not 0  the wormhole in VR", run()[1])
            self.assertEqual(run("done", "1"), (0, "1 of 1"))
            self.assertEqual(run(), (0, ""))
            self.assertIn("done", run("all")[1])
            self.assertEqual(run("undo", "1", "2"), (1, "1 of 2"))
            self.assertEqual(run("delete", "1"), (0, "1 of 1"))
            self.assertEqual(run("nonsense")[0], 2)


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

            def get(path, method="GET", **more):
                c = http.client.HTTPConnection("127.0.0.1", made[0].server_port, timeout=5)
                c.request(method, path, headers={"X-Forwarded-For": "203.0.113.9, 192.0.2.7", **more})
                a = c.getresponse()
                body = a.read().decode()
                c.close()
                return a.status, body
            try:
                self.assertEqual(get("/"), (200, "board\n"))
                self.assertEqual(get("/?more%20pie", **{"Sec-Fetch-Mode": "no-cors"}), (200, "board\n"), "a picture on a page asks for nothing")
                self.assertEqual(get("/?more%20pie"), (200, "added\nr\t0\tmore pie\n"))
                self.assertEqual(get("/?")[1].split("\n")[0], "empty")
                self.assertEqual(get("/?" + "x" * 3000)[0], 414)
                self.assertEqual(get("/hop/"), (200, "board\n"))
                self.assertEqual([get(p)[1].split("\n")[0] for p in ("/hop/?", "/wishes/?", "/wishes/?%20")], ["empty"] * 3)
                self.assertEqual(get("/hop/?pie"), (200, "world\n"))
                self.assertEqual(get("/hop/?https://vrchat.com/home/launch?worldId=" + ID), (200, f"added\nw\t{ID}\n"))
                self.assertEqual(get("/wishes/?" + ID), (200, "hop\nr\t0\tmore pie\n"))
                self.assertEqual(get("/wishes/?bug:%20no%20floor"), (200, "added\nb\t0\tno floor\nr\t0\tmore pie\n"))
                self.assertEqual(get("/"), (200, f"board\nr\t0\tno floor\nr\t0\tmore pie\nw\t{ID}\n"))
                self.assertEqual(get("/tests/"), (200, "board\n"))
                self.assertEqual(get("/tests/?1y"), (200, "empty\n"))
                with contextlib.closing(sqlite3.connect(os.path.join(d, "b.sqlite"))) as db, db:
                    db.execute("INSERT INTO test (text, day) VALUES ('the wormhole', '2026-12-31')")
                self.assertEqual(get("/tests/?1y"), (200, "added\nt\t1\t1\t0\tthe wormhole\n"))
                self.assertEqual(get("/tests/?1n"), (200, "added\nt\t1\t1\t0\tthe wormhole\n"), "one address, one answer")
                self.assertEqual([get("/tests/?" + q)[1].split("\n")[0] for q in ("", "1", "x", "1y2", "9n")], ["empty"] * 5)
                self.assertEqual([get(p)[0] for p in ("/hop", "/hop/x", "/wishes/../hop/", "/Hop/")], [404] * 4)
                self.assertEqual(get("/etc/passwd")[0], 404)
                self.assertEqual(get("/../board.py")[0], 404)
                self.assertEqual(get("/", "POST")[0], 501)
                self.assertEqual(list(made[0].limiter.seen), ["192.0.2.7"])
            finally:
                made[0].shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
