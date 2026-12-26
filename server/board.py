#!/usr/bin/env python3
"""The board in the Commons: what people ask for, and the worlds they would like to visit.

    board.py serve               answer on 127.0.0.1 (systemd does this)
    board.py list [all]          what is open, or everything
    board.py done NUMBER...      mark as done; a done world is no longer offered
    board.py undo NUMBER...      open again
    board.py delete NUMBER...    gone for good

A world in VRChat can only fetch a page, so asking is a GET as well:

    GET /             the board
    GET /?more pie    adds a request, answers with the board
    GET /?wrld_...    adds a world; so does a link to one on vrchat.com

The answer is text. Its first line is a word for how it went (see ADDED and the others), then one line each:

    r<TAB>1 if done, else 0<TAB>what was asked       the latest ones, newest first
    w<TAB>wrld_...                                   worlds, newest first

Everything that arrives is somebody else's. Nothing in it is ever run, followed or fetched.
"""
import http.server
import ipaddress
import os
import re
import sqlite3
import sys
import time
import unicodedata
import urllib.parse

PORT = int(os.environ.get("BOARD_PORT", "8737"))
FILE = os.path.join(os.environ.get("STATE_DIRECTORY", "."), "board.sqlite")

LONGEST = 120          # letters in a request
QUERY = 2000           # bytes after the ?
SHOWN, WORLDS = 8, 24  # what the board lists
KEPT = 400             # rows of each kind, done ones included

WINDOW = 600           # seconds that an address is remembered, in memory only
MINE = 6               # things one address may add in that time
EVERYONE = 40          # and all of them together
READS = 200            # answers for one address in that time
ADDRESSES = 5000       # remembered at once

BOARD, ADDED, EMPTY, WAIT, FULL, LINK = "board", "added", "empty", "wait", "full", "link"

WORLD = re.compile(r"wrld_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
PAGE = re.compile(r"(?:https?://)?(?:www\.)?vrchat\.com/home/(?:world/|launch\?worldId=)(" + WORLD.pattern + r")(?:[/?&#]\S*)?", re.I)
LINKISH = re.compile(r"://|\bwww\.|\bwrld_|vrchat\.com", re.I)
UNREADABLE = chr(0xFFFD)


def clean(raw):
    """One line of plain text out of whatever was in the address."""
    text = unicodedata.normalize("NFC", urllib.parse.unquote(raw, errors="replace"))
    # Separators become spaces. Control, format, surrogate, private and unassigned characters go.
    text = "".join(" " if c in "\t\r\n" or unicodedata.category(c)[0] == "Z" else c for c in text)
    text = "".join(c for c in text if unicodedata.category(c)[0] != "C" and c != UNREADABLE)
    while (less := re.sub(r"<[^<>]*>", "", text)) != text:
        text = less
    text = text.replace("<", "‹").replace(">", "›")
    out, marks = [], 0
    for c in text:
        marks = marks + 1 if unicodedata.category(c)[0] == "M" else 0
        if marks <= 2:
            out.append(c)
    return " ".join("".join(out).split())


def world(text):
    """The id, if the text is one or is a link to one, and nothing else."""
    if WORLD.fullmatch(text.lower()):
        return text.lower()
    link = PAGE.fullmatch(text)
    return link.group(1).lower() if link else None


class Limiter:
    """Counts what each address did in the last while. Forgets it after that, and never writes it down."""

    def __init__(self, now=time.monotonic):
        self.now, self.seen, self.added = now, {}, []

    @staticmethod
    def who(address):
        try:
            ip = ipaddress.ip_address(address)
        except ValueError:
            return "?"
        # A household has a whole /64.
        return str(ip) if ip.version == 4 else str(ipaddress.ip_network((ip, 64), False))

    def entry(self, address):
        old, who = self.now() - WINDOW, self.who(address)
        self.added = [t for t in self.added if t > old]
        self.seen = {k: v for k, v in self.seen.items() if v[0] > old}
        if who not in self.seen:
            if len(self.seen) >= ADDRESSES:
                return None
            self.seen[who] = [self.now(), 0, 0]  # since when, answers, things added
        return self.seen[who]

    def read(self, address):
        one = self.entry(address)
        if one is None or one[1] >= READS:
            return False
        one[1] += 1
        return True

    def may_add(self, address):
        one = self.entry(address)
        return one is not None and one[2] < MINE and len(self.added) < EVERYONE

    def did_add(self, address):
        self.entry(address)[2] += 1
        self.added.append(self.now())


class Store:
    def __init__(self, path=FILE):
        self.db = sqlite3.connect(path, timeout=5, isolation_level=None)
        self.db.execute("CREATE TABLE IF NOT EXISTS asked (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL,"
                        " text TEXT NOT NULL, day TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0)")

    def add(self, kind, text):
        """False when there is no room. What is already on the board is not added twice."""
        if self.db.execute("SELECT 1 FROM asked WHERE kind = ? AND text = ? AND done = 0", (kind, text)).fetchone():
            return True
        if self.db.execute("SELECT count(*) FROM asked WHERE kind = ?", (kind,)).fetchone()[0] >= KEPT:
            # Done things make room; open ones do not, or a flood would wash them away.
            if not self.db.execute("DELETE FROM asked WHERE id = (SELECT min(id) FROM asked WHERE kind = ? AND done = 1)", (kind,)).rowcount:
                return False
        self.db.execute("INSERT INTO asked (kind, text, day) VALUES (?, ?, date('now'))", (kind, text))
        return True

    def board(self):
        said = self.db.execute("SELECT done, text FROM asked WHERE kind = 'r' ORDER BY id DESC LIMIT ?", (SHOWN,))
        worlds = self.db.execute("SELECT text FROM asked WHERE kind = 'w' AND done = 0 ORDER BY id DESC LIMIT ?", (WORLDS,))
        return [f"r\t{done}\t{text}" for done, text in said] + [f"w\t{text}" for text, in worlds]

    def rows(self, everything):
        return self.db.execute("SELECT id, kind, day, done, text FROM asked WHERE done = 0 OR ? ORDER BY id", (everything,)).fetchall()

    def mark(self, ids, done):
        return sum(self.db.execute("UPDATE asked SET done = ? WHERE id = ?", (done, i)).rowcount for i in ids)

    def delete(self, ids):
        return sum(self.db.execute("DELETE FROM asked WHERE id = ?", (i,)).rowcount for i in ids)


def ask(store, limiter, address, raw):
    text = clean(raw)
    if not text:
        return EMPTY
    place = world(text)
    if place is None and LINKISH.search(text):
        return LINK
    if not limiter.may_add(address):
        return WAIT
    if place is None and len(text) > LONGEST:
        text = text[:LONGEST - 1].rstrip() + "…"
    if not store.add("w" if place else "r", place or text):
        return FULL
    limiter.did_add(address)
    return ADDED


class Handler(http.server.BaseHTTPRequestHandler):
    timeout = 5
    server_version, sys_version = "board", ""

    def do_GET(self):
        path, asked, query = self.path.partition("?")
        if path != "/":
            return self.say(404, "nothing here")
        # Only Caddy can reach this port, and it puts the caller's address last.
        address = self.headers.get("X-Forwarded-For", "").split(",")[-1].strip()
        limiter, store = self.server.limiter, self.server.store
        if not limiter.read(address):
            return self.say(429, WAIT)
        if len(query) > QUERY:
            return self.say(414, "too long")
        try:
            how = ask(store, limiter, address, query) if asked else BOARD
            lines = store.board()
        except sqlite3.Error as e:
            print("storage:", e, file=sys.stderr)
            return self.say(503, "not now")
        self.say(200, "\n".join([how, *lines]))

    def say(self, code, text):
        body = (text + "\n").encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        """Addresses and requests stay out of the journal."""


class Server(http.server.HTTPServer):
    """One at a time: every answer takes a moment, and nobody but Caddy is on the other end."""
    request_queue_size = 64

    def __init__(self, port=PORT, path=FILE):
        self.store, self.limiter = Store(path), Limiter()
        super().__init__(("127.0.0.1", port), Handler)

    def handle_error(self, request, client_address):
        print("dropped a request:", type(sys.exc_info()[1]).__name__, file=sys.stderr)


def main(argv):
    what, rest = (argv + ["help"])[0], argv[1:]
    if what == "serve":
        return Server().serve_forever()
    if what == "list" and rest in ([], ["all"]):
        rows = Store().rows(bool(rest))
        for i, kind, day, done, text in rows:
            print(f"{i:5}  {day}  {'done' if done else 'open'}  {'world  ' if kind == 'w' else ''}{text}")
        if not rows:
            print("nothing")
        return 0
    if what in ("done", "undo", "delete") and rest and all(re.fullmatch(r"[0-9]{1,15}", i) for i in rest):
        ids = {int(i) for i in rest}
        n = Store().delete(ids) if what == "delete" else Store().mark(ids, what == "done")
        print(f"{n} of {len(ids)}")
        return 0 if n == len(ids) else 1
    print(__doc__.split("\n\n")[1])
    return 0 if what in ("help", "-h", "--help") else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
