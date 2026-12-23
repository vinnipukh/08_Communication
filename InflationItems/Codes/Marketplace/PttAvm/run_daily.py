"""Unattended daily PTT AVM run: scrape the whole site, then upload the CSVs to Hugging Face.

Meant for a Windows Task Scheduler "At log on" trigger (see README, "Otomatik günlük çalıştırma").
Safe to start on every log-on: it exits at once if today's files are already on Hugging Face.

    python run_daily.py            # scrape + upload
    python run_daily.py --upload-only   # skip the scrape, upload today's local files

Log: <repo-root>/logs/pttavm_auto/<date>.log (gitignored).
"""
from __future__ import annotations

import argparse
import ctypes
import glob
import os
import socket
import subprocess
import sys
import time
from datetime import date, datetime
from pathlib import Path

# pythonw (the windowless interpreter Task Scheduler uses) has no stdout/stderr; the Hugging Face
# upload's progress bars write to stderr and crash with "'NoneType' object has no attribute 'write'".
for _name in ("stdout", "stderr"):
    if getattr(sys, _name) is None:
        setattr(sys, _name, open(os.devnull, "w"))
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")

REPO_ROOT = Path(__file__).resolve().parents[4]
SCRAPER = Path(__file__).resolve().with_name("scraper.py")
LOG_DIR = REPO_ROOT / "logs" / "pttavm_auto"
HF_REPO = os.environ.get("PTTAVM_HF_REPO", "InflationResearchStudy/InflationResearchStudy")
SCRAPER_ARGS = ["--workers", "8", "--size", "72", "--max-pages", "0", "--stream"]
NETWORK_HOSTS = ("bff.pttavm.com", "huggingface.co")
LOCK_MAX_AGE_S = 6 * 3600


def log(logfile: Path, message: str) -> None:
    line = f"{datetime.now():%H:%M:%S} [runner] {message}"
    with logfile.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def keep_awake() -> None:
    """Stop Windows from sleeping while the run is in progress (cleared when the process exits)."""
    if os.name == "nt":
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)


def process_alive(pid: int) -> bool:
    """Whether ``pid`` is a running process (a lock left by a reboot or crash must not block the next run)."""
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    PROCESS_QUERY_LIMITED_INFORMATION, STILL_ACTIVE = 0x1000, 259
    handle = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return False
    try:
        code = ctypes.c_ulong()
        ok = ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
        return bool(ok) and code.value == STILL_ACTIVE
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)


def wait_for_network(logfile: Path, timeout_s: int = 900) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            for host in NETWORK_HOSTS:
                socket.getaddrinfo(host, 443)
            return True
        except OSError:
            time.sleep(15)
    log(logfile, f"network not reachable after {timeout_s}s")
    return False


def today_files(day: str) -> list[str]:
    pattern = str(REPO_ROOT / "InflationItems" / "Datas" / "*" / "PttAvm" / f"pttavm_{day}.csv")
    return sorted(glob.glob(pattern))


def already_uploaded(api, day: str) -> bool:
    """True when the 08_Communication file for ``day`` is on the Hugging Face dataset."""
    path = f"InflationItems/Datas/08_Communication/PttAvm/pttavm_{day}.csv"
    try:
        return bool(api.get_paths_info(HF_REPO, [path], repo_type="dataset"))
    except Exception:
        return False


def run_scraper(logfile: Path) -> int:
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    with logfile.open("ab") as out:
        proc = subprocess.run(
            [sys.executable, "-u", str(SCRAPER), *SCRAPER_ARGS],
            cwd=REPO_ROOT, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
            creationflags=flags,
        )
    return proc.returncode


def count_failures(logfile: Path) -> tuple[int, int]:
    """(requests that failed all retries, network failures) found in this run's log."""
    exhausted = network = 0
    with logfile.open("rb") as fh:
        for chunk in fh.read().replace(b"\r", b"\n").split(b"\n"):
            if b"[WARNING]" not in chunk:
                continue
            if b"after 3 tries" in chunk:
                exhausted += 1
            elif b"failed:" in chunk:
                network += 1
    return exhausted, network


def upload(api, files: list[str], day: str, logfile: Path) -> bool:
    from huggingface_hub import CommitOperationAdd

    ops = [
        CommitOperationAdd(path_in_repo=Path(p).relative_to(REPO_ROOT).as_posix(), path_or_fileobj=p)
        for p in files
    ]
    for attempt in range(1, 4):
        try:
            commit = api.create_commit(
                HF_REPO, repo_type="dataset", operations=ops,
                commit_message=f"Add PttAvm whole-site scrape {day} (per TÜİK division)",
            )
            log(logfile, f"uploaded {len(ops)} files: {commit.commit_url}")
            return True
        except Exception as exc:  # network drop, HF hiccup
            log(logfile, f"upload attempt {attempt} failed: {exc}")
            time.sleep(60 * attempt)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--upload-only", action="store_true", help="skip the scrape, upload today's local files")
    args = parser.parse_args()

    day = date.today().isoformat()
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logfile = LOG_DIR / f"{day}.log"
    lock = LOG_DIR / "run.lock"

    if lock.exists():
        try:
            holder = int(lock.read_text().strip())
        except ValueError:
            holder = 0
        if holder and process_alive(holder) and time.time() - lock.stat().st_mtime < LOCK_MAX_AGE_S:
            log(logfile, f"another run (pid {holder}) is in progress, exiting")
            return 0
        log(logfile, "stale lock from an interrupted run, taking over")
    lock.write_text(str(os.getpid()))
    try:
        keep_awake()
        log(logfile, f"start {day}")
        if not wait_for_network(logfile):
            return 1

        from huggingface_hub import HfApi

        api = HfApi()
        if already_uploaded(api, day):
            log(logfile, f"{day} is already on Hugging Face, nothing to do")
            return 0

        if not args.upload_only:
            started = time.monotonic()
            code = run_scraper(logfile)
            log(logfile, f"scraper exit code {code} after {(time.monotonic() - started) / 60:.1f} min")
            if code != 0:
                return 1
            exhausted, network = count_failures(logfile)
            log(logfile, f"requests that failed all retries: {exhausted}, network failures: {network}")

        files = today_files(day)
        if len(files) < 5:
            log(logfile, f"only {len(files)} files for {day}, not uploading")
            return 1
        if not wait_for_network(logfile):
            return 1
        return 0 if upload(api, files, day, logfile) else 1
    finally:
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
