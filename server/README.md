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
```

Requests go on the board as they come: nobody approves them first. `sudo systemctl stop udurgh-board` closes it.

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
sudo systemctl disable --now udurgh-board
sudo rm -r /etc/systemd/system/udurgh-board.service /opt/udurgh /usr/local/bin/usagi /var/lib/udurgh
sudo systemctl daemon-reload && sudo userdel udurgh
```

## What it does with strangers

Anybody can write to it; that is the point of it. The limits are at the top of `board.py`: length, how often for one
address and for everybody, and how many rows are kept. Tags, control characters and links are taken out or refused, and
only a well-formed world id can be offered as a portal. Addresses stay in memory for ten minutes and are not written
down. No names are asked for.

```bash
python3 server/test_board.py
```
