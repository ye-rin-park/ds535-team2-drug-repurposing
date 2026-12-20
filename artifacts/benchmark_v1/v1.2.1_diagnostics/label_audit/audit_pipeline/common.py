"""Shared paths/loaders for the v1.2.1 label audit (2026-12-04). Read-only on benchmark files."""
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

M = Path(os.environ.get("LABEL_AUDIT_HOME", "."))  # working folder used for the audit
D = M / "R6_genetic_20261130/bench/Benchmark_v1.2.1/data"
A = M / "label_audit_v121_20261204"
W = A / "input_work"          # extracted from Team/1130/benchmark_v1.2.1_20261113.zip (work/)
C = A / "cache"
O = A / "out"
OTD = M / "data/opentargets/disease/00000000.parquet"
CUTOFF = pd.Timestamp("2021-06-30")


def load():
    p = pd.read_parquet(D / "pairs.parquet")
    tv = pd.read_parquet(D / "trial_evidence.parquet")
    p["disease_id"] = p.disease_id.astype(str)
    tv["disease_id"] = tv.disease_id.astype(str)
    dr = pd.read_parquet(D / "drugs.parquet")
    ds = pd.read_parquet(D / "diseases.parquet")
    ds["disease_id"] = ds.disease_id.astype(str)
    p = p.merge(dr[["drug_id", "drug_name"]], on="drug_id", how="left").merge(
        ds[["disease_id", "disease_name"]], on="disease_id", how="left")
    k = p.set_index(["drug_id", "disease_id"]).split
    tv["split"] = [k.get((a, b), "none") for a, b in zip(tv.drug_id, tv.disease_id)]
    return p, tv, dr, ds


def get(url, tries=4, headers=None):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers=headers or {"User-Agent": "label-audit-script"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return e.read().decode("utf-8", "replace") or "NOT_FOUND"
            time.sleep(2 + 3 * k)
        except Exception:  # noqa: BLE001
            time.sleep(2 + 3 * k)
    return ""


class JCache:
    """Tiny JSON-lines cache: key -> value; appends as it goes so interrupted runs resume."""
    def __init__(self, name):
        self.f = C / f"{name}.jsonl"
        self.d = {}
        if self.f.exists():
            for line in self.f.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    o = json.loads(line)
                    self.d[o["k"]] = o["v"]

    def __contains__(self, k):
        return k in self.d

    def __getitem__(self, k):
        return self.d[k]

    def put(self, k, v):
        self.d[k] = v
        with self.f.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"k": k, "v": v}, ensure_ascii=False) + "\n")
