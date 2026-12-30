#!/usr/bin/env bash
# Run ONE scraper safely from cron:  run_scraper.sh <name>
#
# - global lock: scrapers never run at the same time (a late job waits its turn)
# - hard timeout: a hung scraper cannot block the next day
# - disk guard: skips the run when the disk is nearly full
# - kills any leftover Chrome after the run (RAM)
# - per-run log in server_logs/, one status line per run in log.txt
set -u

ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"  # <repo-root>: bin/ lives directly under it
PY="$ROOT/venv/bin/python"
CODES="$ROOT/InflationItems/Codes/08_Communication"
TELECOM="$CODES/Telecom"
MARKETPLACE="$ROOT/InflationItems/Codes/Marketplace"
HOUSING="$ROOT/InflationItems/Codes/04_Housing"
RECREATION="$ROOT/InflationItems/Codes/09_Recreation"
LOG_DIR="$ROOT/server_logs"
STATUS_LOG="$ROOT/log.txt"
LOCK=/tmp/scraper.lock
MIN_FREE_MB=1500

NAME="${1:-}"
HF_THIS=0  # 1 = upload this run's CSVs to Hugging Face (see the bottom of the script)
case "$NAME" in
  samsung)  TIMEOUT=20m;  CMD=("$PY" -u "$CODES/Samsung/scripts/main.py") ;;
  huawei)   TIMEOUT=10m;  CMD=("$PY" -u "$CODES/Huawei/huawei_scraper.py") ;;
  xiaomi)   TIMEOUT=15m;  CMD=("$PY" -u "$CODES/Xiaomi/xiaomi_scraper.py") ;;
  pozitif)  TIMEOUT=15m;  CMD=("$PY" -u "$CODES/PozitifTeknoloji/pozitifTeknoloji_scraper.py") ;;
  beymen)   TIMEOUT=45m;  CMD=("$PY" -u "$CODES/Beymen/scraper.py") ;;
  dr)       TIMEOUT=20m;  CMD=("$PY" -u "$CODES/DR/dr_scraper.py") ;;
  vatan)    TIMEOUT=120m; CMD=("$PY" -u "$CODES/VatanComputer/vatan_comp.py") ;;
  pttavm)   TIMEOUT=30m;  CMD=("$PY" -u "$MARKETPLACE/PttAvm/scraper.py") ;;
  # daily plan is ~300 requests at 2 req/s (Cloudflare 429s above 4 req/s): ~3 min, 30 min is headroom
  n11)      TIMEOUT=30m;  CMD=("$PY" -u "$MARKETPLACE/n11/scraper.py") ;;
  telecom)  TIMEOUT=90m;  CMD=("$PY" -u "$TELECOM/scraper.py") ;;
  internet) TIMEOUT=75m;  CMD=("$PY" -u "$TELECOM/internet.py") ;;
  streaming) TIMEOUT=15m; CMD=("$PY" -u "$TELECOM/streaming.py") ;;
  repair)   TIMEOUT=90m;  CMD=("$PY" -u "$TELECOM/repair.py") ;;
  # TÜİK 04 sources that time out from GitHub runner IPs (the rest run in scraper_04_utilities.yml)
  naturalgas) TIMEOUT=15m; CMD=("$PY" -u "$HOUSING/NaturalGas/scraper.py") ;;
  iski)     TIMEOUT=10m;  CMD=("$PY" -u "$HOUSING/Water/scraper.py" --source iski) ;;
  aski)     TIMEOUT=10m;  CMD=("$PY" -u "$HOUSING/Water/scraper.py" --source aski) ;;
  # TÜİK 09 (no browser). The many short scrapers are bundled by run_group.py (one job per group,
  # each scraper with its own limit); the group timeout is just above the sum of those limits' realistic use.
  rec_small)  TIMEOUT=45m;  CMD=("$PY" -u "$RECREATION/run_group.py" small) ;;
  rec_medium) TIMEOUT=120m; CMD=("$PY" -u "$RECREATION/run_group.py" medium) ;;
  rec_shops)  TIMEOUT=240m; CMD=("$PY" -u "$RECREATION/run_group.py" shops) ;;
  # D&R stops itself at 285 min and writes what it has, before the hard 300 min timeout kills it
  rec_dr)     TIMEOUT=300m; CMD=("$PY" -u "$RECREATION/DR/dr_scraper.py" --max-minutes 285) ;;
  # Tech retail (curl_cffi, no browser; added 2026-12-18, not in crontab yet). Default = TÜİK 08 categories;
  # run the script by hand with --all-categories for the whole store. Cimri (Cloudflare challenge) and
  # Easycep (store empty) are not listed. Gürgençler/Teknobiyotik honour robots.txt Crawl-delay (10 s / 5 s).
  teknosa)        TIMEOUT=120m; CMD=("$PY" -u "$CODES/Teknosa/teknosa_scraper.py") ;;
  # whole Teknosa catalogue (~370k products, ~17 min, 40 MB CSV, no browser): OCC search with facet
  # partitions (see the scraper docstring). Runs at the end of the main queue; the 40 MB CSV is pushed to
  # GitHub like the other stores and mirrored to Hugging Face (HF_THIS=1).
  teknosa_full)   HF_THIS=1; TIMEOUT=60m; CMD=("$PY" -u "$CODES/Teknosa/teknosa_scraper.py" --all-categories --max-minutes 45) ;;
  reeder)         TIMEOUT=10m;  CMD=("$PY" -u "$CODES/Reeder/reeder_scraper.py") ;;
  appletr)        TIMEOUT=30m;  CMD=("$PY" -u "$CODES/AppleTR/appletr_scraper.py") ;;
  epey)           TIMEOUT=180m; CMD=("$PY" -u "$CODES/Epey/epey_scraper.py") ;;
  itopya)         TIMEOUT=45m;  CMD=("$PY" -u "$CODES/Itopya/itopya_scraper.py") ;;
  incehesap)      TIMEOUT=45m;  CMD=("$PY" -u "$CODES/Incehesap/incehesap_scraper.py") ;;
  troy)           TIMEOUT=30m;  CMD=("$PY" -u "$CODES/Troy/troy_scraper.py") ;;
  arcelik)        TIMEOUT=20m;  CMD=("$PY" -u "$CODES/Arcelik/arcelik_scraper.py") ;;
  beko)           TIMEOUT=20m;  CMD=("$PY" -u "$CODES/Beko/beko_scraper.py") ;;
  casper)         TIMEOUT=10m;  CMD=("$PY" -u "$CODES/Casper/casper_scraper.py") ;;
  getmobil)       TIMEOUT=60m;  CMD=("$PY" -u "$CODES/Getmobil/getmobil_scraper.py") ;;
  ttemagaza)      TIMEOUT=10m;  CMD=("$PY" -u "$CODES/TurkTelekomEmagaza/turktelekom_emagaza_scraper.py") ;;
  akakce)         TIMEOUT=240m; CMD=("$PY" -u "$CODES/Akakce/akakce_scraper.py") ;;
  sinerji)        TIMEOUT=20m;  CMD=("$PY" -u "$CODES/Sinerji/sinerji_scraper.py") ;;
  gaminggentr)    TIMEOUT=20m;  CMD=("$PY" -u "$CODES/GamingGenTr/gaminggentr_scraper.py") ;;
  turkcellpasaj)  TIMEOUT=20m;  CMD=("$PY" -u "$CODES/TurkcellPasaj/turkcellpasaj_scraper.py") ;;
  vodafonemagaza) TIMEOUT=45m;  CMD=("$PY" -u "$CODES/VodafoneMagaza/vodafonemagaza_scraper.py") ;;
  monster)        TIMEOUT=10m;  CMD=("$PY" -u "$CODES/MonsterNotebook/monsternotebook_scraper.py") ;;
  vestel)         TIMEOUT=20m;  CMD=("$PY" -u "$CODES/Vestel/vestel_scraper.py") ;;
  gurgencler)     TIMEOUT=60m;  CMD=("$PY" -u "$CODES/Gurgencler/gurgencler_scraper.py") ;;
  gamegaraj)      TIMEOUT=20m;  CMD=("$PY" -u "$CODES/Gamegaraj/gamegaraj_scraper.py") ;;
  teknobiyotik)   TIMEOUT=45m;  CMD=("$PY" -u "$CODES/Teknobiyotik/teknobiyotik_scraper.py") ;;
  *) echo "usage: $0 {samsung|huawei|xiaomi|pozitif|beymen|dr|vatan|pttavm|n11|telecom|internet|streaming|repair|naturalgas|iski|aski|rec_small|rec_medium|rec_shops|rec_dr|teknosa|teknosa_full|reeder|appletr|epey|itopya|incehesap|troy|arcelik|beko|casper|getmobil|ttemagaza|akakce|sinerji|gaminggentr|turkcellpasaj|vodafonemagaza|monster|vestel|gurgencler|gamegaraj|teknobiyotik}"; exit 2 ;;
esac

cd "$ROOT" || exit 1
mkdir -p "$LOG_DIR"

# cron has no shell environment: load optional settings (e.g. CHROME_VERSION_MAIN)
if [ -f "$ROOT/.env" ]; then
  set -a; . "$ROOT/.env"; set +a
fi
export PYTHONIOENCODING=utf-8 LANG=C.UTF-8 LC_ALL=C.UTF-8

status() { echo "$(date '+%F %T') [$NAME] $*" >> "$STATUS_LOG"; }

free_mb=$(df -Pm "$ROOT" | awk 'NR==2 {print $4}')
if [ "${free_mb:-0}" -lt "$MIN_FREE_MB" ]; then
  status "SKIPPED: only ${free_mb} MB free on disk - upload and delete old data (see README)"
  exit 1
fi

exec 9>"$LOCK"
if ! flock -w 21600 9; then
  status "SKIPPED: another scraper held the lock for 6h"
  exit 1
fi

RUN_LOG="$LOG_DIR/${NAME}_$(date +%F_%H%M).log"
status "start (timeout $TIMEOUT)"
start=$(date +%s)
timeout --kill-after=2m "$TIMEOUT" "${CMD[@]}" >> "$RUN_LOG" 2>&1
rc=$?
dur=$(( ($(date +%s) - start) / 60 ))

# Nothing else on this server uses Chrome, so anything left is an orphan.
pkill -9 -f 'undetected_chromedriver|chromedriver' 2>/dev/null
pkill -9 -f '(google-chrome|chrome).*--headless' 2>/dev/null

case $rc in
  0)       result="OK in ${dur} min" ;;
  124|137) result="TIMEOUT after ${dur} min (see $RUN_LOG)" ;;
  *)       result="FAILED rc=$rc after ${dur} min (see $RUN_LOG)" ;;
esac

# Optional: push the CSVs to GitHub (GIT_PUSH=1 in .env). Still inside the lock,
# so two pushes never overlap; also after a failure (partial data is saved).
# The push result goes on the same status line, after the run result, so the
# last line per scraper in log.txt still starts with OK / FAILED / TIMEOUT.
if [ "${GIT_PUSH:-0}" = 1 ]; then
  if timeout 10m "$ROOT/bin/push_data.sh" "$NAME" >> "$RUN_LOG" 2>&1; then
    result="$result · $(tail -n 1 "$RUN_LOG")"
  else
    result="$result · PUSH FAILED (see $RUN_LOG)"
  fi
fi
# Optional: upload the run's CSVs to the Hugging Face dataset (HF_UPLOAD=1 in .env, or HF_THIS=1 for this run)
if [ "${HF_UPLOAD:-0}" = 1 ] || [ "$HF_THIS" = 1 ]; then
  if timeout 30m "$ROOT/bin/hf_upload.sh" "$start" >> "$RUN_LOG" 2>&1; then
    result="$result · $(tail -n 1 "$RUN_LOG")"
  else
    result="$result · HF UPLOAD FAILED (see $RUN_LOG)"
  fi
fi
status "$result"
exit $rc
