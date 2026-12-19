#!/usr/bin/env bash
# Daily housekeeping. Never touches the scraped CSVs: those are research data,
# you download and delete them yourself (see export_data.sh).
set -u
ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"  # <repo-root>: bin/ lives directly under it
STATUS_LOG="$ROOT/log.txt"

# per-run logs older than 30 days
find "$ROOT/server_logs" -type f -name '*.log' -mtime +30 -delete 2>/dev/null

# keep log.txt small (last 5000 lines once it passes 5 MB)
if [ -f "$STATUS_LOG" ] && [ "$(stat -c %s "$STATUS_LOG")" -gt 5242880 ]; then
  tail -n 5000 "$STATUS_LOG" > "$STATUS_LOG.tmp" && mv "$STATUS_LOG.tmp" "$STATUS_LOG"
fi

# Samsung resume checkpoints, half-written CSVs from killed runs
find "$ROOT/InflationItems/Codes/08_Communication/Samsung/checkpoints" -type f -mtime +7 -delete 2>/dev/null
find "$ROOT/InflationItems/Datas/08_Communication" "$ROOT/InflationItems/Datas/Marketplace" -type f -name '*.part' -mtime +2 -delete 2>/dev/null
# bounded Telecom test runs (--limit) write *_limit.csv next to the real snapshot
find "$ROOT/InflationItems/Datas/08_Communication" "$ROOT/InflationItems/Datas/Marketplace" -type f -name '*_limit.csv' -mtime +0 -delete 2>/dev/null
# Telecom scrapers also write a per-day log under logs/
find "$ROOT/logs" -type f -name 'telecom*.log' -mtime +30 -delete 2>/dev/null

# temp Chrome profiles left by a crash (only when no Chrome is running). The server .env sets
# TMPDIR="$ROOT/tmp", so telecom/beymen profiles land there as well as in /tmp (cleanup used to
# look only in /tmp and let ~740 MB accumulate under tmp/telecom_chrome_*).
if ! pgrep -x chrome >/dev/null && ! pgrep -x chromium >/dev/null && ! pgrep -x google-chrome >/dev/null; then
  for d in /tmp "$ROOT/tmp"; do
    [ -d "$d" ] || continue
    find "$d" -maxdepth 1 \
         \( -name 'beymen_chrome_*' -o -name 'telecom_chrome_*' -o -name '.org.chromium.*' \
            -o -name 'com.google.Chrome.*' -o -name '.com.google.Chrome.*' -o -name 'natural_gas_ca_*' \) \
         -mmin +720 -exec rm -rf {} + 2>/dev/null
  done
fi

# pip / apt caches
rm -rf "${HOME:-/root}/.cache/pip" 2>/dev/null
apt-get clean 2>/dev/null

free_mb=$(df -Pm "$ROOT" | awk 'NR==2 {print $4}')
data_mb=$(du -sm "$ROOT/InflationItems/Datas" 2>/dev/null | awk '{print $1}')
echo "$(date '+%F %T') [cleanup] free ${free_mb} MB, data ${data_mb:-0} MB" >> "$STATUS_LOG"
