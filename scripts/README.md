# scripts/

Local maintenance scripts for this repository. They are not deployed to the scraper server.

## sync_research_study.py

Copies new committed TÜİK 04/08/09 data from this repository into the sibling
`InflationResearchStudy` clone and pushes its `master` branch.

```bash
python scripts/sync_research_study.py            # sync, commit, push
python scripts/sync_research_study.py --dry-run  # list what would be added
```

What it does, in order:

1. Pulls this repository (`git pull --ff-only origin main`). If the pull is blocked by local
   work-in-progress edits, it logs a warning and continues from the current `HEAD`.
2. Aborts if the `InflationResearchStudy` clone has staged or modified tracked files
   (untracked files are fine and never touched); otherwise pulls `origin/master` with
   `git pull --rebase`.
3. Reads the files committed on `HEAD` under:
   - `InflationItems/Datas/04_Housing` — except `Hepsiemlak` (Emlakjet is included)
   - `InflationItems/Datas/08_Communication`
   - `InflationItems/Datas/09_Recreation`

   Only `<name>_YYYY-MM-DD.csv` files are considered. Untracked or modified files in the
   working tree are ignored, so scrapers in progress are never synced by accident.
4. Picks the files that do not exist yet in the destination working tree, checks the four
   required headers (`product_name`, `price`, `category_number`, `sub_category_number`),
   writes them, stages exactly those files and commits:

   ```text
   chore(data): add new 04/08/09 scraper data through YYYY-MM-DD
   ```

5. Pulls `--rebase` and pushes `origin/master` (retries up to 3 times if another contributor
   pushed first). It never force-pushes and never stages anything besides its own files.

Options:

| Option | Effect |
|---|---|
| `--dry-run` | Print the missing files per category/date range; write nothing |
| `--no-pull` | Skip the pulls (offline / local check) |
| `--no-push` | Commit locally but do not push |
| `--source PATH` | Source repo (default: this repository) |
| `--dest PATH` | Destination repo (default: `$IRS_DIR`, else `../InflationResearchStudy`) |

Each run appends to `logs/sync_research_study.log` (gitignored).

### Daily schedule (Windows Task Scheduler example)

```bat
schtasks /Create /TN "InflationStudy-SyncResearchStudy" /SC DAILY /ST 19:00 ^
  /TR "\"<python.exe>\" \"<repo-root>\scripts\sync_research_study.py\""
```

Use the full path to `python.exe` and to the script; run `schtasks /Run /TN InflationStudy-SyncResearchStudy`
once to verify and check `logs/sync_research_study.log`.
