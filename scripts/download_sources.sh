#!/usr/bin/env bash
# Download public sources missing from the team collection into $T2_DATA_DIR (default ../Data).
# Idempotent: resumes partial files and skips files whose size already matches.
set -euo pipefail

DATA_DIR="${T2_DATA_DIR:-$(cd "$(dirname "$0")/../.." && pwd)/Data}"
OT_RELEASE="${OT_RELEASE:-26.09}"
OT_BASE="https://ftp.ebi.ac.uk/pub/databases/opentargets/platform/${OT_RELEASE}/output"
OT_DATASETS=(clinical_indication clinical_report drug_molecule drug_mechanism_of_action)

fetch() {  # url dest
  local url=$1 dest=$2 expected
  mkdir -p "$(dirname "$dest")"
  expected=$(curl -sIL "$url" | tr -d '\r' | awk 'tolower($1)=="content-length:"{n=$2} END{print n}')
  if [[ -f "$dest" && -n "$expected" && $(stat -c %s "$dest") == "$expected" ]]; then
    echo "skip (complete): $dest"; return
  fi
  for _ in 1 2 3 4 5; do
    curl -sSL -C - --retry 3 -o "$dest" "$url" || true
    [[ -z "$expected" || $(stat -c %s "$dest") == "$expected" ]] && break
  done
  echo "done: $dest ($(stat -c %s "$dest") bytes)"
}

# PrimeKG kg.csv (Harvard Dataverse doi:10.7910/DVN/IXA7BM, file id 6180620)
fetch "https://dataverse.harvard.edu/api/access/datafile/6180620" "$DATA_DIR/primekg/kg.csv"
echo "aac8191d4fbc5bf09cdf8c3c78b4e75f  $DATA_DIR/primekg/kg.csv" | md5sum -c -

# Open Targets drug / clinical datasets (single-partition parquet in 26.09)
for ds in "${OT_DATASETS[@]}"; do
  fetch "$OT_BASE/$ds/00000000.parquet" "$DATA_DIR/opentargets_${OT_RELEASE}_drug/$ds/00000000.parquet"
done
