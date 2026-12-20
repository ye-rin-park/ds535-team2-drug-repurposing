"""Step 1: per-PrimeKG-pair evidence rows (same mapping code as the v1.2 build) + OT report fields needed by the v1.2.1 rules.
Output: <out>/evidence_links.parquet, <out>/nct_list.txt"""
import sys
from pathlib import Path
import pandas as pd, pyarrow.parquet as pq
G = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(G / "261022/scripts"))
from id_mapping_coverage import DEFAULT_DATA_DIR  # noqa: E402
from temporal_coverage import build_pairs  # noqa: E402
from g1_options import to_pk_pairs  # noqa: E402
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
data_dir = DEFAULT_DATA_DIR.resolve()
ci, lr = build_pairs(data_dir)
pk, links = to_pk_pairs(ci, lr)
rep = pq.read_table(data_dir / "opentargets_26.09_drug/clinical_report/00000000.parquet",
                    columns=["id", "drugs", "diseases", "trialStudyType", "trialPrimaryPurpose", "qualityControls", "title"]).to_pandas()
links = links[["drug", "disease", "ot_pair", "report", "source", "clinicalStage", "trialStartDate", "date", "valid", "trialOverallStatus"]]
links = links.merge(rep.rename(columns={"id": "report"}), on="report", how="left")
# keep only drug texts of this OT pair's ChEMBL ids is done later; store raw lists as JSON strings for parquet safety
import json
for c in ("drugs", "diseases", "qualityControls"):
    links[c] = links[c].map(lambda v: json.dumps(list(v) if v is not None else [], default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
links["drugId_ot"] = links.ot_pair.map(ci.drugId)
links["diseaseId_ot"] = links.ot_pair.map(ci.diseaseId)
links.to_parquet(out / "evidence_links.parquet", index=False)
ncts = sorted({r.upper() for r, s in zip(links.report, links.source) if s == "ClinicalTrials.gov" and isinstance(r, str)})
(out / "nct_list.txt").write_text("\n".join(ncts) + "\n")
print("links", len(links), "pk pairs", links.groupby(["drug", "disease"]).ngroups, "CT.gov NCT", len(ncts))
print(links.source.value_counts().head(10).to_dict())
