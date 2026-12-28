#!/bin/sh
# Installs the board, or brings it up to date. As root, on the server, from this folder: sudo sh install.sh
# It does not touch Caddy; README.md says what to add there.
set -eu
cd "$(dirname "$0")"
getent passwd udurgh >/dev/null || useradd --system --user-group --home-dir /nonexistent --no-create-home --shell /usr/sbin/nologin udurgh
install -d -m 755 /opt/udurgh
install -m 644 board.py /opt/udurgh/board.py
install -m 755 usagi /usr/local/bin/usagi
install -m 644 udurgh-board.service udurgh-names.service udurgh-names.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable udurgh-board.service
systemctl restart udurgh-board.service
systemctl enable --now udurgh-names.timer
