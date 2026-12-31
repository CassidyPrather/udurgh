#!/usr/bin/env python3
"""The two boards in the Commons. "hop" has the worlds people would like to visit, and which of them are next.
"wishes" has what they would like in this one, and what is broken in it.

    board.py serve               answer on 127.0.0.1 (systemd does this)
    board.py hop [all]           the worlds that wait, or all of them
    board.py hop choose NUMBER...    for the next hop. "visited", "undo" and "delete" go the same way
    board.py hop clear           the hop is over: whatever was chosen has been visited, and is no longer offered
    board.py wishes [all]        what is open or started, or everything
    board.py wishes start NUMBER...  "done", "decline", "undo" and "delete" go the same way. Nobody sees a declined one
    board.py list [all]          both boards. --json after any list has it for a program
    board.py done NUMBER...      on whichever board it is; so do the next three
    board.py undo NUMBER...      open again
    board.py delete NUMBER...    gone for good. 12-40 is all of those, here and everywhere else
    board.py approve NUMBER...   show what was held back
    board.py hold on|off         whether everything waits to be approved, or only what looks like rubbish
    board.py block WORDS         hold back whatever has these words in it, from now on
    board.py unblock WORDS       and no longer
    board.py blocked             which those are
    board.py tests [all]         what wants testing, and what people found
    board.py tests add WORDS     one more. "done", "undo" and "delete" take numbers
    board.py names               ask VRChat what the worlds are called that have no name yet

A world in VRChat can only fetch a page, so asking is a GET as well:

    GET /hop/                     the worlds
    GET /hop/?wrld_...            adds one; so does a link to one on vrchat.com
    GET /wishes/                  the wishes
    GET /wishes/?more pie         adds one
    GET /wishes/?bug: no floor    adds a fault. So do "bug no floor" and "!no floor"
    GET /tests/                   what wants testing, in the dev room
    GET /tests/?12y               it works, says somebody. 12n: it does not
    GET / and /?...               both boards at once, for copies of the world from when there was one

The answer is text. Its first line is a word for how it went (see ADDED and the others), then one line each:

    r<TAB>0 open, 1 done, 2 started<TAB>the wish     the latest ones, newest first
    b<TAB>the same<TAB>the fault                     among them. /wishes/ only: / has faults as r
    w<TAB>wrld_...                                   worlds: the chosen ones, then the others, newest first
    c<TAB>wrld_...                                   after the world, if it is chosen. /hop/ only
    n<TAB>wrld_...<TAB>what it is called             after the world, if that is known
    v<TAB>wrld_...<TAB>how many asked for it         after the world, if more than one did. /hop/ only
    t<TAB>its number<TAB>works<TAB>does not<TAB>what to test    /tests/ only: how many said either, newest first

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
SHOWN = {"hop": 24, "wishes": 8, "tests": 9}  # what each board lists
KEPT = 400             # rows of each board, done ones included
HELD = 80              # of those, held back at once: rubbish makes room for rubbish
COUNTED = 99           # people who asked for the same, at most

WINDOW = 600           # seconds that an address is remembered, in memory only
MINE = 6               # things one address may add in that time
EVERYONE = 40          # and all of them together
READS = 200            # answers for one address in that time
ADDRESSES = 5000       # remembered at once
NAME = 60              # letters in a world's name
API = "https://api.vrchat.cloud/api/1/worlds/"

BOARD, ADDED, EMPTY, WAIT, FULL, LINK = "board", "added", "empty", "wait", "full", "link"
# Only a world goes on "hop", and none goes on "wishes". The old address says neither.
NO_WORLD, A_WORLD = "world", "hop"

# In the file: a letter for the kind, and in "done" a number for the state. 0 and 1 are as old as the file.
KINDS = {"w": "world", "r": "wish", "b": "fault"}
BOARDS = {"hop": "w", "wishes": "rb", None: "wrb"}
OPEN, DONE, DOING, DECLINED = 0, 1, 2, 3
STATES = {"hop": ("wished", "visited", "chosen"), "wishes": ("open", "done", "started", "declined")}
MOVES = {"hop": {"choose": DOING, "visited": DONE, "undo": OPEN},
         "wishes": {"start": DOING, "done": DONE, "decline": DECLINED, "undo": OPEN},
         None: {"done": DONE, "undo": OPEN}}

FAULT = re.compile(r"(?:(?:bug(?:\s*:|\s|$)|!)\s*)+", re.I)

FOUND = re.compile(r"([0-9]{1,6})([yn])")

WORLD = re.compile(r"wrld_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
PAGE = re.compile(r"(?:https?://)?(?:www\.)?vrchat\.com/home/(?:world/|launch\?worldId=)(" + WORLD.pattern + r")(?:[/?&#]\S*)?", re.I)
LINKISH = re.compile(r"://|\bwww\.|\bwrld_|vrchat\.com", re.I)
UNREADABLE = chr(0xFFFD)
# An address without the front of one, a number to ring, money.
ADVERT = re.compile(r"\b[\w-]{2,}\s?(?:\.|\(dot\)|\bdot\b)\s?(?:com|net|org|gg|io|ru|cn|xyz|top|site|shop|info|biz|link|live|club|online|me|ly|store|space|website|dev|app|tv)\b"
                    r"|\b[\w-]{2,}\.(?:co|cc|to|eu|de|uk|us|gl|be|la|ws|so|vip|pro|fun|icu|page|chat|world)\b|\bdiscord\W{0,3}gg\b"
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


def sort(text):
    """Its kind, and the text without the mark that makes a wish a fault."""
    mark = FAULT.match(text)
    return ("b", text[mark.end():]) if mark else ("r", text)


def short(text):
    return text if len(text) <= LONGEST else text[:LONGEST - 1].rstrip() + "…"


def same(text):
    """Two that differ in capitals or in how they end are one wish."""
    return text.casefold().rstrip(" .!?") or text


def bare(text):
    """What a word is however it was dressed up: no case, accents, stand-in digits, or things put between the letters."""
    text = unicodedata.normalize("NFKD", text).casefold()
    text = text.translate(str.maketrans("013457@$!", "oleastasi"))
    return "".join(c for c in text if c.isalnum())


def suspect(text, blocked=()):
    """Why somebody should look at it before it goes up, or None."""
    # The wide letters that Japanese keyboards have, and the other ways to draw the same ones.
    if ADVERT.search(text) or ADVERT.search(unicodedata.normalize("NFKC", text)):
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
    whole, words = bare(text), [bare(w.strip("!?")) for w in re.split(r"[\s/|,;:._-]+", text)]
    # Letters that stand by themselves are a word that somebody took apart.
    words += "".join(w if len(w) == 1 else " " for w in words).split() + [bare(w) for w in text.split()]
    for one in blocked:
        # Short ones have to be a word by themselves, or half the dictionary goes.
        if one in words or one + "s" in words or (len(one) > 4 and one in whole):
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
        """What there is about it, or None if no more can be remembered."""
        old, who = self.now() - WINDOW, self.who(address)
        self.added = [t for t in self.added if t > old]
        self.seen = {k: v for k, v in self.seen.items() if v[0] > old}
        if who not in self.seen:
            if len(self.seen) >= ADDRESSES:
                return None
            self.seen[who] = [self.now(), 0, 0, set()]  # since when, answers, things added, their numbers
        return self.seen[who]

    def read(self, address):
        one = self.entry(address)
        if one is None:
            return True  # with so many about, whoever only wants to read still can
        if one[1] >= READS:
            return False
        one[1] += 1
        return True

    def may_add(self, address):
        one = self.entry(address)
        return one is not None and one[2] < MINE and len(self.added) < EVERYONE

    def had(self, address):
        return self.entry(address)[3]

    def did_add(self, address, number):
        one = self.entry(address)
        one[2] += 1
        one[3].add(number)
        self.added.append(self.now())


class Store:
    def __init__(self, path=FILE):
        self.db = sqlite3.connect(path, timeout=5, isolation_level=None)
        self.db.execute("CREATE TABLE IF NOT EXISTS asked (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL,"
                        " text TEXT NOT NULL, day TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0)")
        if self.lacks():
            self.grow()
        self.db.execute("CREATE TABLE IF NOT EXISTS test (id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT NOT NULL, day TEXT NOT NULL,"
                        " done INTEGER NOT NULL DEFAULT 0, works INTEGER NOT NULL DEFAULT 0, fails INTEGER NOT NULL DEFAULT 0)")
        self.db.execute("CREATE TABLE IF NOT EXISTS blocked (word TEXT PRIMARY KEY, said TEXT NOT NULL)")
        self.db.execute("CREATE TABLE IF NOT EXISTS setting (name TEXT PRIMARY KEY, value TEXT NOT NULL)")

    def lacks(self):
        """What the first boards did not have. Nothing else changed, so an older board.py can read the file too."""
        have = {row[1] for row in self.db.execute("PRAGMA table_info(asked)")}
        return [c for c in ("held TEXT", "name TEXT", "count INTEGER NOT NULL DEFAULT 1") if c.split()[0] not in have]

    def grow(self):
        """Another process may be at it too, so it looks again once nobody else can write. All of it is done, or none."""
        self.db.execute("BEGIN IMMEDIATE")
        try:
            for column in self.lacks():
                self.db.execute(f"ALTER TABLE asked ADD COLUMN {column}")
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def why(self, kind, *texts):
        """Why this is to be held back, or None."""
        found = None
        if kind != "w":
            blocked = [w for w, in self.db.execute("SELECT word FROM blocked")]
            found = next(filter(None, (suspect(t, blocked) for t in texts)), None)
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

    def approve(self, ids, which=None):
        return sum(self.db.execute("UPDATE asked SET held = NULL WHERE id = ? AND instr(?, kind)", (i, BOARDS[which])).rowcount for i in ids)

    def nameless(self):
        return [text for text, in self.db.execute("SELECT text FROM asked WHERE kind = 'w' AND done != ? AND name IS NULL"
                                                  " GROUP BY text ORDER BY max(done) DESC, max(id) DESC LIMIT ?", (DONE, SHOWN["hop"]))]

    def call(self, place, name):
        # Whoever made the world wrote that, and it goes on the board like anything else.
        why = suspect(name, [w for w, in self.db.execute("SELECT word FROM blocked")])
        self.db.execute("UPDATE asked SET name = ?, held = coalesce(held, ?) WHERE kind = 'w' AND text = ?", (name, why, place))

    def add(self, kind, text, whole=None, had=()):
        """The number it has, or None when there is no room. What is there already is not added twice but counted,
        unless it is in had: the numbers of what the same address sent a moment ago. whole is the text with its mark."""
        held = self.why(kind, text, whole or text)
        there = self.db.execute("SELECT id, text, held FROM asked WHERE kind = ? AND done != ? ORDER BY done = ?, id", (kind, DONE, DECLINED)).fetchall()
        for number, old, was in there:
            # One that is held back must not swallow a better one, which would then never be seen.
            if old == text or same(old) == same(text) and (held or not was):
                if number not in had:
                    self.db.execute("UPDATE asked SET count = min(count + 1, ?) WHERE id = ?", (COUNTED, number))
                return number
        kinds = BOARDS["hop" if kind == "w" else "wishes"]
        def drop(which, *more):
            return self.db.execute(f"DELETE FROM asked WHERE id = (SELECT min(id) FROM asked WHERE instr(?, kind) AND {which})", (kinds, *more)).rowcount
        if held and self.db.execute("SELECT count(*) FROM asked WHERE instr(?, kind) AND held IS NOT NULL", (kinds,)).fetchone()[0] >= HELD:
            drop("held IS NOT NULL")
        if self.db.execute("SELECT count(*) FROM asked WHERE instr(?, kind)", (kinds,)).fetchone()[0] >= KEPT:
            # Finished things make room, then what is held back, then worlds that VRChat had no name for and only one person
            # asked for. The other open ones do not, or a flood would wash them away.
            if not (drop("done IN (?, ?)", DONE, DECLINED) or drop("held IS NOT NULL")
                    or drop("kind = 'w' AND name IS NULL AND count = 1 AND done = ? AND day < date('now', '-1 day')", OPEN)):
                return None
        return self.db.execute("INSERT INTO asked (kind, text, day, held) VALUES (?, ?, date('now'), ?)", (kind, text, held)).lastrowid

    def board(self, which=None):
        """The lines of one board, or of both as they were when there was one."""
        lines = []
        if which != "hop":
            for kind, state, text in self.db.execute("SELECT kind, done, text FROM asked WHERE instr(?, kind) AND done != ? AND held IS NULL"
                                                     " ORDER BY id DESC LIMIT ?", (BOARDS["wishes"], DECLINED, SHOWN["wishes"])):
                lines.append(f"{kind if which else 'r'}\t{state}\t{text}")
        if which != "wishes":
            # By how new it is, never by how many asked: then there is nothing to be had by asking often. A world can be
            # there twice, if an old wish for it was opened again.
            for text, name, state, count in self.db.execute("SELECT text, max(name), max(done), max(count) FROM asked WHERE kind = 'w' AND done != ? AND held IS NULL"
                                                            " GROUP BY text ORDER BY max(done) DESC, max(id) DESC LIMIT ?", (DONE, SHOWN["hop"])):
                lines.append(f"w\t{text}")
                if which and state == DOING:
                    lines.append(f"c\t{text}")
                if name:
                    lines.append(f"n\t{text}\t{name}")
                if which and count > 1:
                    lines.append(f"v\t{text}\t{count}")
        return lines

    def rows(self, which=None, everything=False):
        out = []
        for number, kind, state, text, name, count, day, held in self.db.execute(
                "SELECT id, kind, done, text, name, count, day, held FROM asked WHERE instr(?, kind) AND (done IN (?, ?) OR ?) ORDER BY id",
                (BOARDS[which], OPEN, DOING, everything)):
            board = "hop" if kind == "w" else "wishes"
            out.append({"id": number, "board": board, "kind": KINDS[kind], "state": STATES[board][state], "text": text, "name": name,
                        "count": count, "day": day, "held": held is not None, "why": held})
        return out

    def mark(self, ids, state, which=None):
        return sum(self.db.execute("UPDATE asked SET done = ? WHERE id = ? AND instr(?, kind)", (state, i, BOARDS[which])).rowcount for i in ids)

    def tests(self, everything=False):
        return self.db.execute("SELECT id, works, fails, text, day, done FROM test WHERE done = 0 OR ? ORDER BY id DESC", (everything,)).fetchall()

    def test(self, text):
        return self.db.execute("INSERT INTO test (text, day) VALUES (?, date('now'))", (short(clean(urllib.parse.quote(text))),)).lastrowid

    def found(self, number, works):
        column = "works" if works else "fails"
        return self.db.execute(f"UPDATE test SET {column} = min({column} + 1, ?) WHERE id = ? AND done = 0", (COUNTED, number)).rowcount

    def visited(self):
        """The hop is over. How many worlds were chosen."""
        return self.db.execute("UPDATE asked SET done = ? WHERE kind = 'w' AND done = ?", (DONE, DOING)).rowcount

    def delete(self, ids, which=None):
        return sum(self.db.execute("DELETE FROM asked WHERE id = ? AND instr(?, kind)", (i, BOARDS[which])).rowcount for i in ids)


def ask(store, limiter, address, raw, which=None):
    whole = clean(raw)
    place = world(whole)
    kind, text = ("w", place) if place else sort(whole)
    if not whole:
        return EMPTY
    if which == "hop" and not place:
        return NO_WORLD
    if which == "wishes" and place:
        return A_WORLD
    if not place and LINKISH.search(whole):
        return LINK
    if not text:
        return EMPTY
    if not limiter.may_add(address):
        return WAIT
    number = store.add(kind, short(text), short(whole), limiter.had(address))
    if number is None:
        return FULL
    limiter.did_add(address, number)
    return ADDED


def found(store, limiter, address, raw):
    """Somebody tried a thing in the dev room. One address counts once for each in a while."""
    what = FOUND.fullmatch(raw)
    if not what:
        return EMPTY
    one, number = limiter.entry(address), "t" + what[1]
    if one is None:
        return WAIT
    if number not in one[3]:
        if not store.found(int(what[1]), what[2] == "y"):
            return EMPTY
        # There are only as many as there are things to test, so this is not one of the few that an address may add.
        one[3].add(number)
    return ADDED


PATHS = {"/": None, "/hop/": "hop", "/wishes/": "wishes", "/tests/": "tests"}


class Handler(http.server.BaseHTTPRequestHandler):
    timeout = 5
    server_version, sys_version = "board", ""

    def do_GET(self):
        path, asked, query = self.path.partition("?")
        if path not in PATHS:
            return self.say(404, "nothing here")
        which = PATHS[path]
        # Only Caddy can reach this port, and it puts the caller's address last.
        address = self.headers.get("X-Forwarded-For", "").split(",")[-1].strip()
        limiter, store = self.server.limiter, self.server.store
        if not limiter.read(address):
            return self.say(429, WAIT)
        # Browsers say what they fetch a thing for, and VRChat does not. A picture on somebody's page may have this for its
        # address, and everybody who looks at that page would be asking for something: what comes from a browser only reads.
        asked = asked and not self.headers.get("Sec-Fetch-Mode")
        if len(query) > QUERY:
            return self.say(414, "too long")
        try:
            if which == "tests":
                how = found(store, limiter, address, query) if asked else BOARD
                lines = [f"t\t{number}\t{works}\t{fails}\t{text}" for number, works, fails, text, *_ in store.tests()[:SHOWN["tests"]]]
            else:
                how = ask(store, limiter, address, query, which) if asked else BOARD
                lines = store.board(which)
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


def show(store, which, everything):
    rows = store.rows(which, everything)
    for one in rows:
        print(f"{one['id']:5}  {one['day']}  {'HELD' if one['held'] else one['state']:8}  {'' if one['kind'] == 'wish' else one['kind'] + '  '}{one['text']}"
              + (f"  {one['name']}" if one["name"] else "") + (f"  x{one['count']}" if one["count"] > 1 else "")
              + (f"  ({one['state']}, held back: {one['why']})" if one["held"] else ""))
    if not rows:
        print("nothing")
    if store.holding():
        print("everything is held back until it is approved")


def main(argv):
    which = argv[0] if argv and argv[0] in STATES else None
    if which:
        # "hop" is "list" for one board, and "hop choose 3" a command that leaves the other alone.
        argv = argv[1:] if argv[1:] and argv[1] not in ("all", "--json") else ["list"] + argv[1:]
    what, rest = (argv + ["help"])[0], argv[1:]
    if what == "serve" and not which:
        return Server().serve_forever()
    if what == "list" and rest in ([], ["all"], ["--json"], ["all", "--json"]):
        if "--json" in rest:
            print(json.dumps(Store().rows(which, "all" in rest), indent=2))
        else:
            show(Store(), which, "all" in rest)
        return 0
    if which == "hop" and what == "clear" and not rest:
        print(Store().visited(), "visited")
        return 0
    if what in [*MOVES[which], "delete", "approve"] and rest and all(re.fullmatch(r"[0-9]{1,15}(-[0-9]{1,15})?", i) for i in rest):
        ids = set()
        for first, last in ((i.split("-")[0], i.split("-")[-1]) for i in rest):
            ids |= set(range(int(first), min(int(last), int(first) + 9999) + 1))
        store = Store()
        n = store.delete(ids, which) if what == "delete" else store.approve(ids, which) if what == "approve" else store.mark(ids, MOVES[which][what], which)
        print(f"{n} of {len(ids)}")
        for one in store.rows(which) if what in ("choose", "start") else ():
            if one["id"] in ids and one["held"]:
                print(f"{one['id']} is held back, so nobody sees it until it is approved")
        return 0 if n == len(ids) else 1
    if which:
        print(__doc__.split("\n\n")[1])
        return 2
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
    if what == "tests":
        store, do, rest = Store(), (rest or ["list"])[0], rest[1:]
        if do in ("list", "all") and not rest:
            for number, works, fails, text, day, done in reversed(store.tests(do == "all")):
                print(f"{number:5}  {day}  {'done' if done else 'open'}  works {works}, does not {fails}  {text}")
            return 0
        if do == "add" and rest:
            print(store.test(" ".join(rest)))
            return 0
        ways = {"done": "UPDATE test SET done = 1 WHERE id = ?", "undo": "UPDATE test SET done = 0 WHERE id = ?", "delete": "DELETE FROM test WHERE id = ?"}
        if do in ways and rest and all(re.fullmatch("[0-9]{1,9}", i) for i in rest):
            n = sum(store.db.execute(ways[do], (int(i),)).rowcount for i in rest)
            print(f"{n} of {len(rest)}")
            return 0 if n == len(rest) else 1
    if what == "names" and not rest:
        print(name_them(Store(), SHOWN["hop"]), "named")
        return 0
    print(__doc__.split("\n\n")[1])
    return 0 if what in ("help", "-h", "--help") else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
