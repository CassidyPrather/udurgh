#!/bin/sh
# Installs the board, or brings it up to date. As root, on the server, from this folder: sudo sh install.sh
# It does not touch Caddy; README.md says what to add there.
set -eu
cd "$(dirname "$0")"
getent passwd udurgh >/dev/null || useradd --system --user-group --home-dir /nonexistent --no-create-home --shell /usr/sbin/nologin udurgh
# Nobody writes while the file is copied. The new board.py adds a column to it when it starts; the old one can read that too.
systemctl stop udurgh-names.timer udurgh-names.service udurgh-board.service 2>/dev/null || true
kept=/var/lib/udurgh/board.sqlite
# A copy for each time, or a second try would keep what the first one broke. The last five stay.
if [ -f "$kept" ]; then cp -p "$kept" "$kept.before-$(date +%Y%m%d-%H%M%S)"; fi
ls -1t "$kept".before-* 2>/dev/null | tail -n +6 | while read -r old; do rm -f "$old"; done
install -d -m 755 /opt/udurgh
install -m 644 board.py art.py dev.py /opt/udurgh/
# What hangs on the walls. Caddy reads www, and nobody but udurgh the rest.
install -d -o udurgh -g udurgh -m 755 /srv/udurgh-art
install -m 755 usagi /usr/local/bin/usagi
install -m 644 udurgh-board.service udurgh-names.service udurgh-names.timer udurgh-art.service udurgh-art.timer udurgh-dev.service udurgh-dev.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable udurgh-board.service
systemctl restart udurgh-board.service
systemctl enable --now udurgh-names.timer udurgh-art.timer udurgh-dev.timer
