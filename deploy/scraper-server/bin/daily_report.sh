#!/usr/bin/env bash
# Send a Telegram summary of one day's scraper runs:  daily_report.sh [tech|telecom|recreation|github] [YYYY-MM-DD]
#
# - tech (default): the 7 tech product scrapers, the TÜİK 04 server jobs, and a GitHub Actions summary
#   (Emlakjet + TÜİK 04 Utilities latest runs and committed CSV verification)
# - telecom: the telecom/internet/streaming/repair jobs, one line each with the
#   row total of all their sources, plus a line per source that is missing or dropped
# - recreation: the four TÜİK 09 jobs (rec_small, rec_medium, rec_shops, rec_dr), same layout as telecom
# - github: standalone GitHub Actions summary (same check included at the bottom of tech)
# - reads the status lines run_scraper.sh wrote to log.txt (default: today)
# - counts the rows in each CSV and flags a big drop vs the day before
# - needs TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env
# - one status line per run in log.txt ("OK in N min · push: …"); the push result never hides the run result
set -u

ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"  # <repo-root>: bin/ lives directly under it
DATAS="$ROOT/InflationItems/Datas"
TECH_DATA="$DATAS/08_Communication"
STATUS_LOG="$ROOT/log.txt"
LOCK=/tmp/scraper.lock
DROP_PCT=20   # warn when a CSV has this many % fewer rows than the day before
GH_REPO="${GH_REPO:-vinnipukh/08_Communication}"
PY="${PY:-$ROOT/venv/bin/python}"
[ -x "$PY" ] || PY="$(command -v python3 || command -v python || true)"

if [ -f "$ROOT/.env" ]; then
  set -a; . "$ROOT/.env"; set +a
fi

GROUP=tech
case "${1:-}" in tech|telecom|recreation|github) GROUP=$1; shift ;; esac
DAY="${1:-$(date +%F)}"
PREV=$(date -d "$DAY -1 day" +%F)

status() { echo "$(date '+%F %T') [report] $*" >> "$STATUS_LOG"; }

# <run_scraper.sh name>:<space-separated CSV path prefixes under DATAS> (rows are summed)
TECH=(
  samsung:08_Communication/Samsung/samsung
  huawei:08_Communication/Huawei/huawei
  xiaomi:08_Communication/Xiaomi/xiaomi_urunler
  pozitif:08_Communication/PozitifTeknoloji/pozitifTeknoloji
  dr:08_Communication/DR/dr
  beymen:08_Communication/Beymen/beymen
  vatan:08_Communication/VatanComputer/vatan_computer
  "naturalgas:04_Housing/IGDAS/igdas 04_Housing/Baskentgaz/baskentgaz 04_Housing/Izmirgaz/izmirgaz"
  iski:04_Housing/ISKI/iski
  aski:04_Housing/ASKI/aski
)
# Flat 08 layout: every source has its own folder under TECH_DATA; internet and repair files
# share folders with other jobs and carry an _internet_ / _repair_ infix.
# <run_scraper.sh name>:<space-separated CSV path prefixes under TECH_DATA>
TELECOM=(
  "telecom:Turkcell/turkcell Vodafone/vodafone TurkTelekom/turktelekom NetGSM/netgsm"
  "internet:Kablonet/kablonet_internet Milleni/milleni_internet Superonline/superonline_internet TurkNet/turknet_internet TurkTelekom/turktelekom_internet Vodafone/vodafone_internet"
  "streaming:AmazonPrime/prime AppleTVPlus/appletv DisneyPlus/disney GAIN/gain HBOMax/hbomax MUBI/mubi Netflix/netflix Spotify/spotify TVPlus/tvplus Tabii/tabii Tivibu/tivibu YouTubePremium/youtube"
  "repair:Apple/apple_repair Samsung/samsung_repair Huawei/huawei_repair GSMIletisim/gsmiletisim_repair"
)

# TÜİK 09: one source folder per store under Datas/09_Recreation, file <prefix>_<day>.csv.
# The run_group.py bundles (small / medium / shops) and DR are the run_scraper.sh jobs rec_*.
# <run_scraper.sh name>:<space-separated CSV path prefixes under Datas/09_Recreation>
RECREATION=(
  "rec_small:Avansas/avansas Diyanet/diyanet HisarTurizm/hisar_turizm MACFit/macfit Nezih/nezih Korayspor/korayspor Milli_Piyango/milli_piyango IstanbulAkvaryum/istanbulakvaryum KidZania/kidzania AnkaraVHO/ankara_vho IVHO/ivho VetArt/vetart SporIstanbul/sporistanbul ArnavutkoyBelediyesi/arnavutkoy Grupanya/grupanya"
  "rec_medium:Kitapyurdu/kitapyurdu Jolly/jolly SPX/spx Sportive/sportive Biletinial/biletinial DugunBuketi/dugunbuketi DugunCom/dugun_com Petchef/petchef TemizMama/temizmama"
  "rec_shops:Petlebi/petlebi ToyzzShop/toyzzshop Petzzshop/petzzshop Decathlon/decathlon Zuhal_Muzik/zuhal_muzik"
  "rec_dr:DR/dr"
)

rows() { [ -f "$1" ] && echo $(( $(wc -l < "$1") - 1 )); }  # minus the header

# a source's CSV for one day: <prefix>_<day>.csv (bounded test runs write *_limit.csv, never counted)
day_csv() { [ -f "$BASE/$1_$2.csv" ] && echo "$BASE/$1_$2.csv"; }

# summed rows of <day> over the prefixes under DATAS; empty when none of the CSVs exists
sum_rows() {
  local day=$1 p n total=""; shift
  for p in "$@"; do
    n=$(rows "$DATAS/${p}_$day.csv") && total=$(( ${total:-0} + n ))
  done
  echo "$total"
}

dropped() {  # now before [pct] -> true when now is pct % (default DROP_PCT) or more below before
  local pct=${3:-$DROP_PCT}
  [ -n "$2" ] && [ "$2" -gt 0 ] && [ $(( $1 * 100 )) -lt $(( $2 * (100 - pct) )) ]
}

# Sources whose row count is not a stable catalogue. Biletinial's theatre rows are sessions of the
# 50-event /tr-tr/tiyatro landing list, which rotates during the day (2026-12-19: 1205 rows vs 2171
# with the same 50 events parsed; only 4/50 events shared with the previous day, 4 had no ticket price).
# Keep showing the row count but warn only on a collapse (>= 60% drop).
drop_pct_for() {
  case "$1" in
    Biletinial) echo 60 ;;
    *) echo "$DROP_PCT" ;;
  esac
}

# Sets icon/note from the last log.txt status line of job $1 (icon empty when it ended OK).
# The line is "<result>[ · <push result>]", result = OK in … / FAILED … / TIMEOUT … / SKIPPED … / start …
job_status() {
  local last push
  last=$(grep -E "^$DAY [0-9:]+ \[$1\] " "$STATUS_LOG" 2>/dev/null | tail -n 1 | cut -d' ' -f4-)
  push=""
  [[ "$last" == *" · "* ]] && { push=${last#* · }; last=${last%% · *}; }
  icon=""; note=""; took=""; pushfail=""
  [[ "$push" == *FAILED* ]] && pushfail=1
  case "$last" in
    "OK in"*)
      took=${last#OK in }
      [ -n "$pushfail" ] && took+=" · PUSH FAILED" ;;
    "")
      icon="❌"; note="did not run" ;;
    start*)
      if flock -n "$LOCK" true 2>/dev/null; then
        icon="❌"; note="started but never finished (killed?)"
      else
        icon="⏳"; note="still running"
      fi ;;
    *)
      icon="❌"; note="${last%% (see*}"   # FAILED / TIMEOUT / SKIPPED
      # telecom scrapers log the sources that failed in their run log
      local runlog=${last##*(see }; runlog=${runlog%)}
      local failed
      failed=$(grep -ho 'failed operators: .*' "$runlog" 2>/dev/null | tail -n 1)
      [ -n "$failed" ] && note+=" · $failed"
      [ -n "$pushfail" ] && note+=" · PUSH FAILED" ;;
  esac
}

# Query GitHub Actions for the scheduled workflows (Emlakjet + TÜİK 04 Utilities) and verify
# their committed CSVs in origin/main (falls back to the GitHub Contents API if origin/main is absent).
# Outputs "<ok> <total>" on line 1, followed by one status line per workflow.
github_actions_summary() {
  if [ -z "$PY" ]; then
    echo "0 2"
    echo "⚠️ GitHub Actions: python not found"
    return
  fi
  GIT_SSH_COMMAND="ssh -o BatchMode=yes -o ConnectTimeout=20${GIT_SSH_KEY:+ -i $GIT_SSH_KEY -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new}" \
    git -C "$ROOT" fetch -q origin main 2>/dev/null || true
  if ! "$PY" - "$ROOT" "$GH_REPO" "$DAY" "$PREV" <<'PYEOF'
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

root, repo, day, prev = sys.argv[1:5]
IST = timezone(timedelta(hours=3))
TOKEN = os.environ.get("GITHUB_TOKEN", "")

# Active GitHub-sourced TÜİK 04 stores (İGDAŞ/Başkentgaz/İzmirgaz/İSKİ/ASKİ run on the cron server;
# Odunmarket is paused since 2026-12-10 due to HTTP 523).
UTILITY_STORES = [
    ("EPDK", "EPDK/epdk"),
    ("IZSU", "IZSU/izsu"),
    ("Aygaz", "Aygaz/aygaz"),
    ("Milangaz", "Milangaz/milangaz"),
    ("Mogaz", "Mogaz/mogaz"),
    ("Ipragaz", "Ipragaz/ipragaz"),
    ("Armut", "Armut/armut"),
    ("TKI", "TKI/tki"),
    ("Odunal", "Odunal/odunal"),
    ("Ulusoy", "Ulusoy/ulusoy"),
    ("Komurdeposu", "Komurdeposu/komurdeposu"),
    ("Tetik", "Tetik/tetik"),
    ("Yakgelsin", "Yakgelsin/yakgelsin"),
]

WORKFLOWS = [
    ("Emlakjet", "scraper_emlakjet.yml", "emlakjet"),
    ("04_utilities", "scraper_04_utilities.yml", "utilities"),
]


def gh_json(path):
    url = f"https://api.github.com/repos/{repo}/{path}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "inflation-daily-report",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def git_blob_sizes(paths):
    """Return {path: size_bytes} from origin/main, or None if origin/main is unavailable."""
    res = subprocess.run(
        ["git", "-C", root, "rev-parse", "--verify", "-q", "origin/main"],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        return None
    ls = subprocess.run(
        ["git", "-C", root, "ls-tree", "-l", "origin/main", "--", *paths],
        capture_output=True, text=True,
    )
    if ls.returncode != 0:
        return {}
    sizes = {}
    for line in ls.stdout.splitlines():
        if "\t" not in line:
            continue
        meta, path = line.split("\t", 1)
        parts = meta.split()
        if len(parts) >= 4 and parts[3].isdigit():
            sizes[path] = int(parts[3])
    return sizes


def api_file_size(path):
    try:
        data = gh_json(f"contents/{path}")
        return int(data.get("size", 0)) if isinstance(data, dict) else None
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def file_size(sizes_cache, path):
    """Check git tree first; double-check missing paths against the GitHub API in case origin/main is stale."""
    if sizes_cache is not None and path in sizes_cache:
        return sizes_cache[path]
    try:
        return api_file_size(path)
    except Exception:
        return None


def parse_iso(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00")) if ts else None


ok = 0
total = len(WORKFLOWS)
lines = []

for label, wf_file, kind in WORKFLOWS:
    try:
        data = gh_json(f"actions/workflows/{wf_file}/runs?per_page=5")
    except Exception as exc:
        lines.append(f"⚠️ {label}: GitHub API error ({exc})")
        continue

    runs = data.get("workflow_runs") or []
    if not runs:
        lines.append(f"❌ {label}: no runs found")
        continue

    latest = runs[0]
    if latest.get("status") != "completed":
        started = parse_iso(latest.get("run_started_at") or latest.get("created_at"))
        rday = started.astimezone(IST).strftime("%Y-%m-%d") if started else "?"
        lines.append(f"⏳ {label} ({rday}): {latest.get('status')}")
        continue

    started = parse_iso(latest.get("run_started_at") or latest.get("created_at"))
    updated = parse_iso(latest.get("updated_at"))
    rday = started.astimezone(IST).strftime("%Y-%m-%d") if started else "?"
    dur = max(0, int((updated - started).total_seconds() // 60)) if started and updated else 0
    conclusion = latest.get("conclusion") or "unknown"
    stale = rday != "?" and rday < prev

    if kind == "emlakjet":
        csv_rel = f"InflationItems/Datas/04_Housing/Emlakjet/emlakjet_{rday}.csv"
        sizes = git_blob_sizes([csv_rel])
        size = file_size(sizes, csv_rel)
        if conclusion != "success":
            detail = f"{conclusion} in {dur} min"
            detail += f" · {size / 1_048_576:.1f} MB" if size else " · CSV yok"
            lines.append(f"❌ {label} ({rday}): {detail}")
        elif not size:
            lines.append(f"❌ {label} ({rday}): {conclusion} in {dur} min · CSV yok!")
        elif size < 500_000:
            lines.append(f"❌ {label} ({rday}): {conclusion} in {dur} min · CSV eksik ({size // 1024} KB)")
        elif stale:
            lines.append(f"⚠️ {label} ({rday}): son çalışma eski · {size / 1_048_576:.1f} MB")
        else:
            ok += 1
            lines.append(f"✅ {label} ({rday}): OK in {dur} min · {size / 1_048_576:.1f} MB")
    else:
        rel_map = {
            name: f"InflationItems/Datas/04_Housing/{prefix}_{rday}.csv"
            for name, prefix in UTILITY_STORES
        }
        sizes = git_blob_sizes(list(rel_map.values()))
        missing = [name for name, p in rel_map.items() if (file_size(sizes, p) or 0) <= 0]
        present = len(UTILITY_STORES) - len(missing)
        if conclusion != "success" or missing:
            detail = f"{conclusion} in {dur} min · {present}/{len(UTILITY_STORES)} stores"
            if missing:
                detail += f" · eksik: {', '.join(missing)}"
            lines.append(f"❌ {label} ({rday}): {detail}")
        elif stale:
            lines.append(f"⚠️ {label} ({rday}): son çalışma eski · {present}/{len(UTILITY_STORES)} stores")
        else:
            ok += 1
            lines.append(f"✅ {label} ({rday}): OK in {dur} min · {present}/{len(UTILITY_STORES)} stores")

print(f"{ok} {total}")
for line in lines:
    print(line)
PYEOF
  then
    echo "0 2"
    echo "⚠️ GitHub Actions: report helper failed"
  fi
}

ok=0
body=""
gh_section=""
gh_ok=0
gh_total=0
BASE="$TECH_DATA"   # where day_csv looks (telecom): flat 08 layout
[ "$GROUP" = recreation ] && BASE="$DATAS/09_Recreation"

if [ "$GROUP" = github ]; then
  title="GitHub Actions"
  gh_out=$(github_actions_summary)
  read -r ok total <<< "$(printf '%s\n' "$gh_out" | head -n 1)"
  [[ "${ok:-}" =~ ^[0-9]+$ ]] || ok=0
  [[ "${total:-}" =~ ^[0-9]+$ ]] || total=2
  body=$(printf '%s\n' "$gh_out" | tail -n +2)$'\n'
elif [ "$GROUP" = tech ]; then
  title="Scrapers"
  total=${#TECH[@]}
  for entry in "${TECH[@]}"; do
    name=${entry%%:*}
    job_status "$name"
    if [ -z "$icon" ]; then
      now=$(sum_rows "$DAY" ${entry#*:})
      before=$(sum_rows "$PREV" ${entry#*:})
      if [ -z "$now" ] || [ "$now" -le 0 ]; then
        icon="❌"; note="OK but the CSV is empty or missing"
      elif [ -n "$pushfail" ] || dropped "$now" "$before"; then
        icon="⚠️"; note="$now rows (yesterday $before) · $took"
      else
        icon="✅"; note="$now rows · $took"; ok=$(( ok + 1 ))
      fi
    fi
    body+="$icon $name: $note"$'\n'
  done
  gh_out=$(github_actions_summary)
  read -r gh_ok gh_total <<< "$(printf '%s\n' "$gh_out" | head -n 1)"
  [[ "${gh_ok:-}" =~ ^[0-9]+$ ]] || gh_ok=0
  [[ "${gh_total:-}" =~ ^[0-9]+$ ]] || gh_total=2
  gh_body=$(printf '%s\n' "$gh_out" | tail -n +2)
  gh_section=$'\n'"GitHub Actions ($gh_ok/$gh_total OK):"$'\n'"$gh_body"$'\n'
else
  # telecom and recreation: one line per job with the row total of all its sources, plus a line
  # for each source that is missing or dropped
  if [ "$GROUP" = recreation ]; then
    title="Recreation (09)"; JOBS=("${RECREATION[@]}")
  else
    title="Telecom"; JOBS=("${TELECOM[@]}")
  fi
  total=${#JOBS[@]}
  for entry in "${JOBS[@]}"; do
    name=${entry%%:*}
    job_status "$name"
    sum=0; n=0; problems=""
    for prefix in ${entry#*:}; do
      src=${prefix%%/*}
      # a source counts as expected when it wrote a CSV in the last 7 days
      expected=""
      for i in 0 1 2 3 4 5 6 7; do
        [ -n "$(day_csv "$prefix" "$(date -d "$DAY -$i day" +%F)")" ] && { expected=1; break; }
      done
      [ -n "$expected" ] || continue
      now=$(rows "$(day_csv "$prefix" "$DAY")")
      before=$(rows "$(day_csv "$prefix" "$PREV")")
      if [ -z "$now" ] || [ "$now" -le 0 ]; then
        problems+="    ❌ $src: no rows today"$'\n'
      else
        sum=$(( sum + now )); n=$(( n + 1 ))
        dropped "$now" "$before" "$(drop_pct_for "$src")" && problems+="    ⚠️ $src: $now rows (yesterday $before)"$'\n'
      fi
    done
    if [ -z "$icon" ]; then
      if [ "$n" -eq 0 ]; then
        icon="❌"; note="OK but no CSV written"
      elif [ -n "$problems" ] || [ -n "$pushfail" ]; then
        icon="⚠️"; note="$sum rows from $n sources · $took"
      else
        icon="✅"; note="$sum rows from $n sources · $took"; ok=$(( ok + 1 ))
      fi
    elif [ "$n" -gt 0 ]; then
      note+=" · $sum rows from $n sources"
    fi
    body+="$icon $name: $note"$'\n'"$problems"
  done
fi

head="✅"
if [ "$ok" -lt "$total" ] || [ "$gh_ok" -lt "$gh_total" ]; then
  head="⚠️"
fi
disk=$(grep -E "^$DAY [0-9:]+ \[cleanup\] " "$STATUS_LOG" 2>/dev/null | tail -n 1 | sed -n 's/.*free \([0-9]*\) MB.*/\1/p')
msg="$head $title $DAY: $ok/$total OK"$'\n\n'"$body""$gh_section"
[ -n "$disk" ] && msg+=$'\n'"💾 free disk: $(( disk / 1024 )) GB"

# REPORT_DRY_RUN=1: print the message instead of sending it (to check a report by hand)
if [ -n "${REPORT_DRY_RUN:-}" ]; then
  echo "$msg"
  exit 0
fi

if [ -z "${TELEGRAM_BOT_TOKEN:-}" ] || [ -z "${TELEGRAM_CHAT_ID:-}" ]; then
  status "NOT SENT: set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env"
  exit 1
fi

resp=$(curl -sS -m 30 --retry 3 --retry-delay 10 \
  --data-urlencode "chat_id=$TELEGRAM_CHAT_ID" \
  --data-urlencode "text=$msg" \
  "https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/sendMessage" 2>&1)
if [[ "$resp" == *'"ok":true'* ]]; then
  status "$GROUP sent ($ok/$total OK)"
else
  status "$GROUP NOT SENT: ${resp:0:200}"
  exit 1
fi
