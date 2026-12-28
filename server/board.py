#!/usr/bin/env python3
"""The board in the Commons: what people ask for, and the worlds they would like to visit.

    board.py serve               answer on 127.0.0.1 (systemd does this)
    board.py list [all]          what is open, or everything
    board.py done NUMBER...      mark as done; a done world is no longer offered
    board.py undo NUMBER...      open again
    board.py delete NUMBER...    gone for good
    board.py approve NUMBER...   show what was held back
    board.py hold on|off         whether everything waits to be approved, or only what looks like rubbish
    board.py block WORDS         hold back whatever has these words in it, from now on
    board.py unblock WORDS       and no longer
    board.py blocked             which those are
    board.py names               ask VRChat what the worlds are called that have no name yet

A world in VRChat can only fetch a page, so asking is a GET as well:

    GET /             the board
    GET /?more pie    adds a request, answers with the board
    GET /?wrld_...    adds a world; so does a link to one on vrchat.com

The answer is text. Its first line is a word for how it went (see ADDED and the others), then one line each:

    r<TAB>1 if done, else 0<TAB>what was asked       the latest ones, newest first
    w<TAB>wrld_...                                   worlds, newest first
    n<TAB>wrld_...<TAB>what it is called             after the world, if that is known

Everything that arrives is somebody else's. Nothing in it is ever run or followed, and what answers here cannot reach
the internet at all. "names", which a timer runs, asks VRChat's own address, with nothing but the id, which is
hexadecimal digits by then.

What looks like rubbish is held back: it is kept, and whoever sent it is thanked, but it is not on the board until
somebody approves it. See suspect().
"""
import http.server
import ipaddress
import json
import os
import re
import sqlite3
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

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
NAME = 60              # letters in a world's name
API = "https://api.vrchat.cloud/api/1/worlds/"

BOARD, ADDED, EMPTY, WAIT, FULL, LINK = "board", "added", "empty", "wait", "full", "link"

WORLD = re.compile(r"wrld_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
PAGE = re.compile(r"(?:https?://)?(?:www\.)?vrchat\.com/home/(?:world/|launch\?worldId=)(" + WORLD.pattern + r")(?:[/?&#]\S*)?", re.I)
LINKISH = re.compile(r"://|\bwww\.|\bwrld_|vrchat\.com", re.I)
UNREADABLE = chr(0xFFFD)
# An address without the front of one, a number to ring, money.
ADVERT = re.compile(r"\b[\w-]{2,}\s?(?:\.|\(dot\)|\bdot\b)\s?(?:com|net|org|gg|io|ru|cn|xyz|top|site|shop|info|biz|link|live|club|online|me|ly)\b"
                    r"|(?:\+|\b)\d[\d ().-]{8,}\d\b|[$€£]\s?\d{2,}|\b(?:free|cheap|buy|earn|win)\b.{0,30}\b(?:nitro|robux|crypto|bitcoin|btc|usdt|followers|viagra|casino|vrc ?\+)\b"
                    r"|\b(?:telegram|whatsapp|onlyfans|t\.me|discord(?:\.gg|\s?server))\b", re.I)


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


def bare(text):
    """What a word is however it was dressed up: no case, accents, stand-in digits, or things put between the letters."""
    text = unicodedata.normalize("NFKD", text).casefold()
    text = text.translate(str.maketrans("013457@$!", "oleastasi"))
    return "".join(c for c in text if c.isalnum())


def suspect(text, blocked=()):
    """Why somebody should look at it before it goes up, or None."""
    if ADVERT.search(text):
        return "advert"
    if not any(c.isalnum() for c in text) and len(text) > 4:
        return "no words"
    if re.search(r"(.)\1{7,}", text) or re.search(r"(.{2,12}?)\1{4,}", text):
        return "over and over"
    letters = [c for c in text if c.isalpha()]
    if len(letters) > 24 and sum(c.isupper() for c in letters) > .8 * len(letters):
        return "shouting"
    if len(text) > 30 and " " not in text and all(ord(c) < 0x2E80 for c in text):
        return "not words"
    whole, words = bare(text), {bare(w) for w in text.split()}
    for one in blocked:
        # Short ones have to be a word by themselves, or half the dictionary goes.
        if one in words or (len(one) > 4 and one in whole):
            return "blocked"
    return None


def called(place, fetch=None):
    """What VRChat calls a world, or None. place is an id that has been through world()."""
    if not WORLD.fullmatch(place):
        return None
    if fetch is None:
        def fetch(url):
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "world-board/1.0"}), timeout=8) as answer:
                return answer.read(200_000)
    try:
        name = clean(urllib.parse.quote(str(json.loads(fetch(API + place))["name"])))
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return name if len(name) <= NAME else name[:NAME - 1].rstrip() + "…"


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
        # The first boards had neither.
        have = {row[1] for row in self.db.execute("PRAGMA table_info(asked)")}
        for column in ("held TEXT", "name TEXT"):
            if column.split()[0] not in have:
                self.db.execute(f"ALTER TABLE asked ADD COLUMN {column}")
        self.db.execute("CREATE TABLE IF NOT EXISTS blocked (word TEXT PRIMARY KEY, said TEXT NOT NULL)")
        self.db.execute("CREATE TABLE IF NOT EXISTS setting (name TEXT PRIMARY KEY, value TEXT NOT NULL)")

    def why(self, kind, text):
        """Why this is to be held back, or None."""
        found = suspect(text, [w for w, in self.db.execute("SELECT word FROM blocked")]) if kind == "r" else None
        return found or ("asked to" if self.holding() else None)

    def holding(self):
        return bool(self.db.execute("SELECT 1 FROM setting WHERE name = 'hold' AND value = 'on'").fetchone())

    def hold(self, on):
        self.db.execute("INSERT OR REPLACE INTO setting VALUES ('hold', ?)", ("on" if on else "off",))

    def block(self, said):
        word = bare(said)
        if word:
            self.db.execute("INSERT OR REPLACE INTO blocked VALUES (?, ?)", (word, said))
        return bool(word)

    def unblock(self, said):
        return self.db.execute("DELETE FROM blocked WHERE word = ?", (bare(said),)).rowcount

    def blocked(self):
        return [said for said, in self.db.execute("SELECT said FROM blocked ORDER BY said")]

    def approve(self, ids):
        return sum(self.db.execute("UPDATE asked SET held = NULL WHERE id = ?", (i,)).rowcount for i in ids)

    def nameless(self):
        return [text for text, in self.db.execute("SELECT DISTINCT text FROM asked WHERE kind = 'w' AND done = 0 AND name IS NULL ORDER BY id DESC LIMIT ?", (WORLDS,))]

    def call(self, place, name):
        self.db.execute("UPDATE asked SET name = ? WHERE kind = 'w' AND text = ?", (name, place))

    def add(self, kind, text):
        """False when there is no room. What is already on the board is not added twice."""
        if self.db.execute("SELECT 1 FROM asked WHERE kind = ? AND text = ? AND done = 0", (kind, text)).fetchone():
            return True
        if self.db.execute("SELECT count(*) FROM asked WHERE kind = ?", (kind,)).fetchone()[0] >= KEPT:
            # Done things make room; open ones do not, or a flood would wash them away.
            if not self.db.execute("DELETE FROM asked WHERE id = (SELECT min(id) FROM asked WHERE kind = ? AND done = 1)", (kind,)).rowcount:
                return False
        self.db.execute("INSERT INTO asked (kind, text, day, held) VALUES (?, ?, date('now'), ?)", (kind, text, self.why(kind, text)))
        return True

    def board(self):
        said = self.db.execute("SELECT done, text FROM asked WHERE kind = 'r' AND held IS NULL ORDER BY id DESC LIMIT ?", (SHOWN,))
        lines = [f"r\t{done}\t{text}" for done, text in said]
        for text, name in self.db.execute("SELECT text, name FROM asked WHERE kind = 'w' AND done = 0 AND held IS NULL ORDER BY id DESC LIMIT ?", (WORLDS,)):
            lines.append(f"w\t{text}")
            if name:
                lines.append(f"n\t{text}\t{name}")
        return lines

    def rows(self, everything):
        return self.db.execute("SELECT id, kind, day, done, text, held, name FROM asked WHERE done = 0 OR ? ORDER BY id", (everything,)).fetchall()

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


def name_them(store, most=8):
    """Fills in the names that are missing. How many it found."""
    found = 0
    for place in store.nameless()[:most]:
        name = called(place)
        if name:
            store.call(place, name)
            found += 1
    return found


def main(argv):
    what, rest = (argv + ["help"])[0], argv[1:]
    if what == "serve":
        return Server().serve_forever()
    if what == "list" and rest in ([], ["all"]):
        rows = Store().rows(bool(rest))
        for i, kind, day, done, text, held, name in rows:
            print(f"{i:5}  {day}  {'done' if done else 'HELD' if held else 'open'}  {'world  ' if kind == 'w' else ''}{text}"
                  + (f"  {name}" if name else "") + (f"  ({held})" if held and not done else ""))
        if not rows:
            print("nothing")
        if Store().holding():
            print("everything is held back until it is approved")
        return 0
    if what == "hold" and rest in (["on"], ["off"]):
        Store().hold(rest == ["on"])
        return 0
    if what in ("block", "unblock") and rest:
        done = getattr(Store(), what)(" ".join(rest))
        print("ok" if done else "nothing to " + what)
        return 0 if done else 1
    if what == "blocked" and not rest:
        print("\n".join(Store().blocked()) or "nothing")
        return 0
    if what == "names" and not rest:
        print(name_them(Store(), WORLDS), "named")
        return 0
    if what in ("done", "undo", "delete", "approve") and rest and all(re.fullmatch(r"[0-9]{1,15}", i) for i in rest):
        ids = {int(i) for i in rest}
        store = Store()
        n = store.delete(ids) if what == "delete" else store.approve(ids) if what == "approve" else store.mark(ids, what == "done")
        print(f"{n} of {len(ids)}")
        return 0 if n == len(ids) else 1
    print(__doc__.split("\n\n")[1])
    return 0 if what in ("help", "-h", "--help") else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
