#!/usr/bin/env python3
"""Copy new TÜİK 04/08/09 data into the sibling InflationResearchStudy clone.

The sync is a one-way mirror of committed data from this repository to
``../InflationResearchStudy`` (override with ``--dest`` or ``IRS_DIR``):

* categories: ``04_Housing`` (excluding ``Hepsiemlak`` and ``Emlakjet``),
  ``08_Communication`` and ``09_Recreation``
* only files already committed on this repo's ``HEAD`` are considered
  (untracked / modified working-tree files are ignored)
* only ``<name>_YYYY-MM-DD.csv`` files that do not exist yet in the
  destination working tree (tracked or untracked) are copied
* every copied file is checked for the four required headers
  (``product_name``, ``price``, ``category_number``, ``sub_category_number``)
* the new files are committed as
  ``chore(data): add new 04/08/09 scraper data through YYYY-MM-DD``
  and pushed to ``origin/master`` after ``pull --rebase``

The script never force-pushes, never touches ``Codes/`` and never stages
anything except the files it copied itself.

Usage:
    python scripts/sync_research_study.py [--dry-run] [--no-pull] [--no-push]
                                          [--source PATH] [--dest PATH]

Runs append to ``logs/sync_research_study.log`` (gitignored).
"""

from __future__ import annotations

import argparse
import csv
import logging
import os
import re
import subprocess
import sys
import time
from pathlib import Path

CATEGORIES = ("04_Housing", "08_Communication", "09_Recreation")
EXCLUDED_STORES = {("04_Housing", "Hepsiemlak"), ("04_Housing", "Emlakjet")}
DATE_RE = re.compile(r"_(\d{4}-\d{2}-\d{2})\.csv$")
REQUIRED_HEADER = {"product_name", "price", "category_number", "sub_category_number"}
SOURCE_BRANCH = "main"
DEST_BRANCH = "master"
STAGE_BATCH = 100
BLOB_BATCH = 25
PUSH_ATTEMPTS = 3

log = logging.getLogger("sync")


class SyncError(RuntimeError):
    """Unrecoverable sync problem; the message is shown to the user."""


def run_git(repo: Path, *args: str, check: bool = True, input_bytes: bytes | None = None):
    cmd = ["git", "-C", str(repo), *args]
    res = subprocess.run(cmd, input=input_bytes, capture_output=True)
    if check and res.returncode != 0:
        stderr = res.stderr.decode("utf-8", "replace").strip()
        stdout = res.stdout.decode("utf-8", "replace").strip()
        detail = stderr or stdout or f"exit code {res.returncode}"
        raise SyncError(f"git {' '.join(args)}: {detail}")
    return res


def setup_logging(source: Path) -> None:
    log.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%Y-%m-%d %H:%M:%S")
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(logging.Formatter("%(message)s"))
    log.addHandler(console)
    log_dir = source / "logs"
    if log_dir.is_dir():
        file_handler = logging.FileHandler(log_dir / "sync_research_study.log", encoding="utf-8")
        file_handler.setFormatter(fmt)
        log.addHandler(file_handler)


def ensure_repo(path: Path, label: str) -> None:
    if not path.is_dir():
        raise SyncError(f"{label} not found: {path}")
    res = run_git(path, "rev-parse", "--is-inside-work-tree", check=False)
    if res.returncode != 0:
        raise SyncError(f"{label} is not a git repository: {path}")


def ensure_clean_tracked_tree(dest: Path) -> None:
    """Abort when the destination has staged or modified tracked files."""
    staged = run_git(dest, "diff", "--cached", "--name-only", "-z").stdout
    if staged.strip(b"\0"):
        raise SyncError(
            f"{dest} has staged changes; commit or unstage them before syncing"
        )
    modified = run_git(dest, "diff", "--name-only", "-z").stdout
    if modified.strip(b"\0"):
        raise SyncError(
            f"{dest} has uncommitted changes to tracked files; commit or stash them before syncing"
        )


def pull_source(source: Path) -> None:
    """Fast-forward the source repo; a failure is a warning (sync uses HEAD)."""
    res = run_git(source, "pull", "--ff-only", "origin", SOURCE_BRANCH, check=False)
    if res.returncode == 0:
        out = res.stdout.decode("utf-8", "replace").strip().splitlines()
        log.info("source pull: %s", out[-1] if out else "ok")
    else:
        err = res.stderr.decode("utf-8", "replace").strip()
        log.warning("source pull skipped (%s); using current HEAD", err or "pull failed")


def pull_dest(dest: Path) -> None:
    res = run_git(dest, "pull", "--rebase", "origin", DEST_BRANCH, check=False)
    if res.returncode != 0:
        err = (res.stderr or res.stdout).decode("utf-8", "replace").strip()
        raise SyncError(f"destination pull --rebase failed: {err}")


def source_entries(source: Path) -> list[tuple[str, str]]:
    """Return (path, blob_oid) for committed 04/08/09 data files at HEAD."""
    pathspecs = [f"InflationItems/Datas/{cat}" for cat in CATEGORIES]
    res = run_git(source, "ls-tree", "-r", "-z", "--full-tree", "HEAD", "--", *pathspecs)
    entries: list[tuple[str, str]] = []
    for raw in res.stdout.split(b"\0"):
        if not raw:
            continue
        meta, _, path_bytes = raw.partition(b"\t")
        fields = meta.decode("ascii").split()
        if len(fields) < 3 or fields[1] != "blob":
            continue
        path = path_bytes.decode("utf-8", "surrogateescape")
        parts = path.split("/")
        if len(parts) != 5:  # InflationItems/Datas/<Category>/<Store>/<file>
            continue
        category, store, name = parts[2], parts[3], parts[4]
        if (category, store) in EXCLUDED_STORES:
            continue
        if not DATE_RE.search(name):
            continue
        entries.append((path, fields[2]))
    return entries


def destination_existing(dest: Path) -> set[str]:
    pathspecs = [f"InflationItems/Datas/{cat}" for cat in CATEGORIES]
    res = run_git(dest, "ls-files", "-z", "--", *pathspecs)
    tracked = {
        p.decode("utf-8", "surrogateescape")
        for p in res.stdout.split(b"\0")
        if p
    }
    return tracked


def fetch_blobs(source: Path, oids: list[str]) -> list[bytes | None]:
    """Read blobs from HEAD in small batches; order matches ``oids``."""
    blobs: list[bytes | None] = []
    for start in range(0, len(oids), BLOB_BATCH):
        chunk = oids[start : start + BLOB_BATCH]
        payload = ("\n".join(chunk) + "\n").encode("ascii")
        res = run_git(source, "cat-file", "--batch", input_bytes=payload)
        out = res.stdout
        pos = 0
        for _ in chunk:
            nl = out.index(b"\n", pos)
            header = out[pos:nl].decode("ascii", "replace").split()
            pos = nl + 1
            if len(header) >= 3 and header[1] == "blob":
                size = int(header[2])
                blobs.append(out[pos : pos + size])
                pos += size + 1  # trailing newline after the content
            else:
                blobs.append(None)
    return blobs


def has_required_header(data: bytes) -> bool:
    if not data.strip():
        return False
    first_line = data.split(b"\n", 1)[0].rstrip(b"\r")
    try:
        text = first_line.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = first_line.decode("utf-8", "replace")
    header = next(csv.reader([text]), [])
    fields = {field.strip() for field in header}
    return REQUIRED_HEADER.issubset(fields)


def file_date(path: str) -> str:
    match = DATE_RE.search(path)
    return match.group(1) if match else ""


def summarize(paths: list[str]) -> str:
    by_cat: dict[str, list[str]] = {}
    for path in paths:
        parts = path.split("/")
        by_cat.setdefault(parts[2], []).append(path)
    lines = []
    for cat in CATEGORIES:
        cat_paths = by_cat.get(cat, [])
        if not cat_paths:
            continue
        dates = sorted({file_date(p) for p in cat_paths if file_date(p)})
        span = f"{dates[0]}..{dates[-1]}" if dates else "?"
        lines.append(f"  {cat}: {len(cat_paths)} file(s) ({span})")
    return "\n".join(lines)


def stage_files(dest: Path, paths: list[str]) -> None:
    for start in range(0, len(paths), STAGE_BATCH):
        run_git(dest, "add", "--", *paths[start : start + STAGE_BATCH])


def commit_and_push(dest: Path, max_date: str, no_push: bool) -> str | None:
    message = f"chore(data): add new 04/08/09 scraper data through {max_date}"
    run_git(dest, "commit", "-m", message)
    commit = run_git(dest, "log", "-1", "--format=%h").stdout.decode().strip()
    log.info("committed %s %s", commit, message)
    if no_push:
        log.info("push skipped (--no-push)")
        return commit

    last_error = ""
    for attempt in range(1, PUSH_ATTEMPTS + 1):
        pull = run_git(dest, "pull", "--rebase", "origin", DEST_BRANCH, check=False)
        if pull.returncode != 0:
            err = (pull.stderr or pull.stdout).decode("utf-8", "replace").strip()
            run_git(dest, "rebase", "--abort", check=False)
            raise SyncError(f"pull --rebase before push failed: {err}")
        push = run_git(dest, "push", "origin", DEST_BRANCH, check=False)
        if push.returncode == 0:
            log.info("pushed %s to origin/%s", commit, DEST_BRANCH)
            return commit
        last_error = (push.stderr or push.stdout).decode("utf-8", "replace").strip()
        log.warning("push attempt %d/%d failed: %s", attempt, PUSH_ATTEMPTS, last_error)
        if attempt < PUSH_ATTEMPTS:
            time.sleep(5 * attempt)
    raise SyncError(
        f"push failed after {PUSH_ATTEMPTS} attempts: {last_error}; "
        f"the commit {commit} stays local, run the sync again to retry"
    )


def sync(args: argparse.Namespace) -> int:
    source = args.source.resolve()
    dest = args.dest.resolve()
    ensure_repo(source, "source")
    ensure_repo(dest, "destination")
    setup_logging(source)
    log.info("sync %s -> %s", source, dest)

    ensure_clean_tracked_tree(dest)
    if not args.no_pull:
        pull_source(source)
        pull_dest(dest)
        ensure_clean_tracked_tree(dest)

    candidates = source_entries(source)
    existing = destination_existing(dest)
    missing = [
        (path, oid)
        for path, oid in candidates
        if path not in existing and not (dest / path).exists()
    ]
    log.info(
        "source: %d committed 04/08/09 file(s); missing in destination: %d",
        len(candidates),
        len(missing),
    )
    if not missing:
        log.info("up to date, nothing to do")
        return 0
    if args.dry_run:
        log.info("dry run; would add:\n%s", summarize([p for p, _ in missing]))
        return 0

    paths = [p for p, _ in missing]
    blobs = fetch_blobs(source, [oid for _, oid in missing])
    written: list[str] = []
    skipped: list[str] = []
    total_bytes = 0
    for (path, _oid), data in zip(missing, blobs):
        if data is None or not has_required_header(data):
            skipped.append(path)
            log.warning("skipping %s (missing or invalid header)", path)
            continue
        target = dest / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        total_bytes += len(data)
        written.append(path)
    if skipped:
        log.warning("skipped %d file(s) with invalid headers", len(skipped))
    if not written:
        log.info("nothing valid to add")
        return 0

    log.info(
        "copied %d file(s), %.1f MB:\n%s",
        len(written),
        total_bytes / (1024 * 1024),
        summarize(written),
    )
    stage_files(dest, written)
    staged = [
        p
        for p in run_git(dest, "diff", "--cached", "--name-only", "-z").stdout.decode(
            "utf-8", "surrogateescape"
        ).split("\0")
        if p
    ]
    unexpected = sorted(set(staged) - set(written))
    if unexpected:
        raise SyncError(
            "unexpected files staged besides the synced ones: " + ", ".join(unexpected[:5])
        )
    max_date = max(file_date(p) for p in written)
    commit_and_push(dest, max_date, args.no_push)
    log.info("sync complete")
    return 0


def parse_args(argv: list[str]) -> argparse.Namespace:
    repo_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        description="Copy new committed 04/08/09 data from 08_Communication to InflationResearchStudy."
    )
    parser.add_argument("--source", type=Path, default=repo_root, help="08_Communication clone (default: this repo)")
    parser.add_argument(
        "--dest",
        type=Path,
        default=Path(os.environ.get("IRS_DIR", repo_root.parent / "InflationResearchStudy")),
        help="InflationResearchStudy clone (default: $IRS_DIR or ../InflationResearchStudy)",
    )
    parser.add_argument("--dry-run", action="store_true", help="list what would be added; write nothing")
    parser.add_argument("--no-pull", action="store_true", help="skip git pull in both repositories")
    parser.add_argument("--no-push", action="store_true", help="commit locally but do not push")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        return sync(args)
    except SyncError as exc:
        log.error("sync FAILED: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
