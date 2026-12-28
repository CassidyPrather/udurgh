# The board's server

The board in the Commons reads and writes at the address under `board` in
[`world.json`](../Assets/Udurgh/World/world.json). This is what answers there: `board.py`, which needs Python 3.8 or
later and nothing else. Its first lines say what it takes and gives. The world works without it; the board then says so.

## On the server

```bash
usagi list            # what people asked for, with numbers. "usagi list all" has the done ones too
usagi done 3 5        # shown with a tick; a world is no longer offered
usagi undo 3
usagi delete 4        # gone for good
usagi approve 7       # put up what was held back
usagi block some words    # hold back whatever says that, from now on. "unblock", and "blocked" for the list
usagi hold on         # hold back everything until it is approved; "hold off" ends that
usagi names           # ask VRChat what the worlds are called; a timer does this every ten minutes
```

From this repository, `scripts/read-board.py` prints what the board shows, and `scripts/read-board.py --host <host> list`
runs any of the above over ssh. `sudo systemctl stop udurgh-board` closes the board.

## Spam

Most requests go up as they come. One is held back if it looks like an advert, an address, a telephone number, shouting,
a key held down, or has a blocked word in it, however that is spelt. Whoever sent it is thanked like anybody else and
the board does not show it. `usagi list` marks it `HELD` and says why; approve it or delete it. If somebody means it,
`usagi hold on`.

## Installing

```bash
scp -r server <host>:board && ssh <host> 'sudo sh board/install.sh && rm -r board'
```

It listens on 127.0.0.1:8737 as a user of its own, `udurgh`, and keeps one file, `/var/lib/udurgh/board.sqlite`.
Caddy hands it one folder of a site:

```text
handle_path /udurgh/* {
	reverse_proxy 127.0.0.1:8737
}
handle {
	# what was there before
}
```

To take it away: put the Caddyfile back and reload, then

```bash
sudo systemctl disable --now udurgh-board udurgh-names.timer
sudo rm -r /etc/systemd/system/udurgh-board.service /etc/systemd/system/udurgh-names.* /opt/udurgh /usr/local/bin/usagi /var/lib/udurgh
sudo systemctl daemon-reload && sudo userdel udurgh
```

## What it does with strangers

Anybody can write to it; that is the point of it. The limits are at the top of `board.py`: length, how often for one
address and for everybody, and how many rows are kept. Tags, control characters and links are taken out or refused, and
only a well-formed world id can be offered as a portal. Addresses stay in memory for ten minutes and are not written
down. Nobody is asked who they are. What answers them has no way to the internet; what looks up the worlds' names has, and
answers nobody.

```bash
python3 server/test_board.py
```
