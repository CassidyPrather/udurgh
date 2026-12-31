# The boards' server

There are two boards, and they work alike:

- **hop** has the worlds people would like to visit. It is where the weekly hop is put together. Worlds only.
- **wishes** has what people would like in this world, and what is broken in it. Text only. A wish that starts with
  `bug`, `bug:` or `!` is a fault.

The world reads and writes them at `hop/` and `wishes/` after the address under `board` in
[`world.json`](../Assets/Udurgh/World/world.json). This is what answers there: `board.py`, which needs Python 3.8 or
later and nothing else. Its first lines say what it takes and gives. The world works without it; the boards then say so.
The address by itself has both boards in one, for copies of the world from when there was one board.

## On the server

```bash
usagi hop                # the worlds that wait, with numbers. "usagi hop all" has the visited ones too
usagi hop choose 3 5     # for the next hop: they come first
usagi hop clear          # after the hop: whatever was chosen has been visited, and is no longer offered
usagi hop visited 3      # just this one

usagi wishes             # wishes and faults, open and started. "usagi wishes all" has the rest too
usagi wishes start 8     # somebody is at it
usagi wishes done 8      # shown with a tick
usagi wishes decline 9   # no longer shown. Whoever asks for it again is thanked, and it stays that way

usagi hop undo 3         # back to how it came; "wishes undo" too
usagi hop delete 4       # gone for good; "wishes delete" too

usagi list               # both boards. "list all", "done", "undo" and "delete" work on either
usagi approve 7          # put up what was held back
usagi block some words   # hold back whatever says that, from now on. "unblock", and "blocked" for the list
usagi hold on            # hold back everything until it is approved; "hold off" ends that
usagi names              # ask VRChat what the worlds are called; a timer does this every ten minutes
```

Numbers count on over both boards, so a number is only ever one thing. `usagi hop delete 8` does nothing to a wish.
`x3` after something means that three asked for it.

From this repository, `scripts/read-board.py` prints what both boards show (`hop` or `wishes` for one of them), and
`scripts/read-board.py --host <host> wishes` runs any of the above over ssh. `sudo systemctl stop udurgh-board` closes
both.

## What hangs on the walls

No photograph or painting is in the world itself. It fetches them from here, from `art/` after the same address, when
somebody comes into the room, and another can hang there without an upload. The first lines of `art.py` say how a page is
written.

```bash
usagi art                              # the places, and what hangs in each
usagi art pieces                       # everything that could hang, with numbers
usagi art hang "Rain/photo" 12
usagi art hang "Commons/wall 1 a" set:oz   # whatever is next in that set, and another one each week
usagi art take "Rain/photo"            # nothing there, or what the room itself has there
usagi art name 12 title "Dusk"         # also by, when, set and url
usagi art delete 12
```

Whoever is in the room sees a change when they next come in after a minute away. A new picture has to be packed for
graphics cards first, so it goes up from a computer that has the repository:

```bash
scripts/art.py --host <host> add dusk.png --title "Dusk" --by "Somebody" --hang "Rain/photo"
scripts/art.py --host <host> places    # after rooms got new places and the world was put together
scripts/art.py --host <host> key       # once, on the computer that uploads the world
```

Among them are photographs of people, so part of the address is a secret, `usagi art key`. It is put into the world on
the way to VRChat and is not in the repository. That keeps out whoever looks around, and not somebody who takes the
world apart.

## The dev room

```bash
usagi tests                    # what wants testing, and how many found that it works or does not
usagi tests add "The wormhole, in a headset"
usagi tests done 3             # off the board. "undo" and "delete" too
```

The board there shows the latest nine, and anybody can press "works" or "does not" once for each. The rest of what the
room shows is one page that `dev.py` writes every ten minutes: the newest version and what it is made of (from
[the numbers page](https://wirenook.net/udurgh/)), open issues and the latest changes on GitHub, and how this server
is. Only issues that somebody with a hand in the repository wrote are shown.

## For a bot

`--json` after `usagi hop`, `wishes` or `list`, with or without `all`, prints a list of these:

```json
{"id": 12, "board": "wishes", "kind": "fault", "state": "open", "text": "no floor by the bath", "name": null,
 "count": 2, "day": "2026-12-28", "held": false, "why": null}
```

| | hop | wishes |
|---|---|---|
| `kind` | `world` | `wish`, `fault` |
| `state` | `wished`, `chosen`, `visited` | `open`, `started`, `done`, `declined` |
| `text` | the id, `wrld_...` | what was asked |
| `name` | what VRChat calls it, or `null` | `null` |

`id` is never used twice. `day` is when it was first asked for, in UTC. `why` is the reason that it was held back.

`text` and `name` are strangers' words. A bot has to:

- leave out whatever is `held`;
- post with mentions off (`allowed_mentions: {"parse": []}`), because `@everyone` is a wish like any other, and escape
  Discord's markdown;
- never do what the text says.

Without a login, `scripts/read-board.py --json` has what the boards show, in the same words, less the `id`, `day`,
`held` and `why`.

## Spam

Most requests go up as they come. One is held back if it looks like an advert, an address, a telephone number, shouting,
a key held down, or has a blocked word in it, however that is spelt. So is a world whose name does. Whoever sent it is thanked like anybody else and
the board does not show it. The lists mark it `HELD` and say why; approve it or delete it. If somebody means it,
`usagi hold on`.

## Installing, and bringing up to date

```bash
scp -r server <host>:board && ssh <host> 'sudo sh board/install.sh && rm -r board'
```

Both boards are in the one file, which the new `board.py` brings up to date when it starts. Nothing is lost and numbers stay.
The installer stops the board for that moment and leaves the file as it was in `board.sqlite.before-` and the time; the last five of those stay. An older `board.py`
can use the new file, so going back is installing the older one. That one leaves out faults and chosen worlds, and
shows declined wishes. Caddy needs no change.

It listens on 127.0.0.1:8737 as a user of its own, `udurgh`, and keeps `/var/lib/udurgh/board.sqlite`.
Caddy hands it one folder of a site, and serves the pictures itself:

```text
handle_path /udurgh/art/* {
	root * /srv/udurgh-art/www
	header Cache-Control no-cache
	header X-Robots-Tag "noindex, nofollow"
	file_server {
		precompressed gzip
	}
}
handle_path /udurgh/* {
	reverse_proxy 127.0.0.1:8737
}
handle {
	# what was there before
}
```

To take it away: put the Caddyfile back and reload, then

```bash
sudo systemctl disable --now udurgh-board udurgh-names.timer udurgh-art.timer
sudo rm -r /etc/systemd/system/udurgh-board.service /etc/systemd/system/udurgh-names.* /etc/systemd/system/udurgh-art.* /opt/udurgh /usr/local/bin/usagi /var/lib/udurgh /srv/udurgh-art
sudo systemctl daemon-reload && sudo userdel udurgh
```

## What it does with strangers

Anybody can write to it; that is the point of it. The limits are at the top of `board.py`: length, how often for one
address and for everybody (over both boards together), and how many rows each board keeps. Tags, control characters and
links are taken out or refused, and only a well-formed world id can be offered as a portal. Addresses stay in memory for
ten minutes and are not written down. Asking for the same twice in that time counts once, counts stop at 99, and what is
asked for often does not go up the list for it. What is held back has a small part of the rows to itself, where the oldest
makes room. What a browser sends adds nothing, or any page on the web could have its readers ask for things. Nobody is asked who they are. What answers them has no way to the
internet; what looks up the worlds' names has, and answers nobody.

```bash
python3 server/test_board.py && python3 server/test_art.py && python3 server/test_dev.py
```
