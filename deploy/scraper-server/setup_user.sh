#!/usr/bin/env bash
# Setup WITHOUT root for a shared server (no sudo, no crontab command): the tech-retail scrapers.
#   bash deploy/scraper-server/setup_user.sh "<HH:MM>" <job> [job ...]
# e.g. bash deploy/scraper-server/setup_user.sh 01:00 teknosa reeder monster casper ttemagaza
#
# - copies bin/*.sh to <repo-root>/bin, makes a Python 3.11 venv with uv (installed into ~/.local/bin)
#   holding only what the curl_cffi scrapers need
# - a systemd *user* timer runs bin/run_queue.sh <jobs> every day at HH:MM Istanbul time
#   (needs "loginctl enable-linger" once, which a normal user may do for itself, so the timer
#   keeps running after logout and reboot)
# - .env (GIT_PUSH, GIT_SSH_KEY, LOCK) is written by hand, see README "Teknoloji perakende sunucuları"
set -euo pipefail
[ $# -ge 2 ] || { echo "usage: $0 HH:MM job [job ...]"; exit 2; }
WHEN="$1"; shift
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
cd "$ROOT"

mkdir -p bin server_logs InflationItems/Datas/08_Communication
cp "$HERE"/bin/*.sh bin/
sed -i 's/\r$//' bin/*.sh
chmod +x bin/*.sh

UV="$(command -v uv || echo "$HOME/.local/bin/uv")"
[ -x "$UV" ] || curl -LsSf https://astral.sh/uv/install.sh | sh
[ -x venv/bin/python ] || "$UV" venv -q --python 3.11 venv
"$UV" pip install -q --python venv/bin/python requests==2.34.2 beautifulsoup4==4.15.0 lxml==6.1.3 curl-cffi==0.16.3
venv/bin/python -c 'import curl_cffi, bs4, lxml, requests; print("python packages OK")'

loginctl enable-linger "$(id -un)" 2>/dev/null || echo "WARNING: could not enable linger; the timer stops at logout"

U="$HOME/.config/systemd/user"
mkdir -p "$U"
cat > "$U/tech-scrapers.service" <<EOF
[Unit]
Description=Tech-retail scrapers (08_Communication)

[Service]
Type=oneshot
Environment=TZ=Europe/Istanbul
ExecStart=/bin/bash -c '$ROOT/bin/run_queue.sh cleanup $* >> $ROOT/log.txt 2>&1'
EOF
cat > "$U/tech-scrapers.timer" <<EOF
[Unit]
Description=Daily tech-retail scrapers

[Timer]
OnCalendar=*-*-* $WHEN:00 Europe/Istanbul
Persistent=true

[Install]
WantedBy=timers.target
EOF
systemctl --user daemon-reload
systemctl --user enable --now tech-scrapers.timer
systemctl --user list-timers tech-scrapers.timer --no-pager
