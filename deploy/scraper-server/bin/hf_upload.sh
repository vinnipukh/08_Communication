#!/usr/bin/env bash
# Upload the CSVs a run wrote to the Hugging Face dataset:  hf_upload.sh <epoch-seconds-of-run-start>
#
# Called by run_scraper.sh when HF_UPLOAD=1 in .env (the Teknosa whole-catalogue server: its ~120 MB daily
# CSV is too big for GitHub). Each CSV under InflationItems/Datas/ written since the run started goes to the
# same path in the dataset (HF_REPO, default InflationResearchStudy/InflationResearchStudy), which uses the
# repo's layout. Needs HF_TOKEN (write token) in .env and huggingface_hub in the venv.
set -u
ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"  # <repo-root>: bin/ lives directly under it
SINCE="${1:?usage: hf_upload.sh <epoch-seconds>}"
cd "$ROOT" || exit 1
[ -n "${HF_TOKEN:-}" ] || { echo "hf: FAILED, HF_TOKEN is not set in .env"; exit 1; }

mapfile -t FILES < <(find InflationItems/Datas -type f -name '*.csv' -newermt "@$SINCE" | sort)
if [ ${#FILES[@]} -eq 0 ]; then
  echo "hf: no new CSVs"
  exit 0
fi

HF_REPO="${HF_REPO:-InflationResearchStudy/InflationResearchStudy}" "$ROOT/venv/bin/python" - "${FILES[@]}" <<'EOF'
import os, sys
from huggingface_hub import HfApi, CommitOperationAdd

files = sys.argv[1:]
api = HfApi(token=os.environ["HF_TOKEN"])
ops = [CommitOperationAdd(path_in_repo=f, path_or_fileobj=f) for f in files]
names = ", ".join(os.path.basename(f) for f in files)
info = api.create_commit(repo_id=os.environ["HF_REPO"], repo_type="dataset", operations=ops,
                         commit_message=f"data: {names} (server)")
print(f"hf: {len(files)} file(s) -> {os.environ['HF_REPO']} {info.oid[:7]}")
EOF
