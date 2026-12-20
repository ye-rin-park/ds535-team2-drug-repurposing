"""Step 1b: OT 21.06 snapshot pairs with reference ids (same disease/drug mapping as v1.2 build load_ot2106_pairs).
Output: <out>/ot2106_refs.parquet (drug, disease, source, ref_id), <out>/nct_list_ot2106_extra.txt"""
import sys, zipfile
from collections import defaultdict
from pathlib import Path
import pandas as pd, pyarrow.parquet as pq
G = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(G / "261022/scripts"))
from id_mapping_coverage import BIOMED_ZIP, DEFAULT_DATA_DIR, load_ot  # noqa
from temporal_coverage import load_primekg_full  # noqa
out = Path(sys.argv[1]); data_dir = DEFAULT_DATA_DIR.resolve()
pk_drugs, mondo_to_node, _ = load_primekg_full(data_dir)
_, chembl_to_db, _ = load_ot(data_dir)
with zipfile.ZipFile(data_dir / BIOMED_ZIP) as zf, zf.open("opentargets_26.09/disease/00000000.parquet") as f:
    dis = pq.read_table(f, columns=["id", "dbXRefs", "obsoleteTerms"]).to_pylist()
to_mondo, renamed = defaultdict(set), defaultdict(set)
for r in dis:
    to_mondo[r["id"]] |= {r["id"]} if r["id"].startswith("MONDO_") else {x.replace(":", "_") for x in r["dbXRefs"] or [] if x.startswith("MONDO:")}
    for o in r["obsoleteTerms"] or []:
        renamed[o.replace(":", "_")].add(r["id"])
def nodes(d):
    ids = {d} | renamed.get(d, set())
    mondo = set().union(*(to_mondo.get(i, set()) | ({i} if i.startswith("MONDO_") else set()) for i in ids))
    return set().union(*(mondo_to_node.get(m, set()) for m in mondo)) if mondo else set()
ind = pd.concat(pq.read_table(p, columns=["id", "indications"]).to_pandas() for p in sorted((data_dir / "opentargets_21.06_indication").glob("part-*.parquet")))
rows = [(db, n, ref["source"], rid) for chembl, inds in zip(ind.id, ind.indications) for i in inds
        for db in chembl_to_db.get(chembl, set()) & pk_drugs for n in nodes(i["disease"]) for ref in i["references"] for rid in (ref["ids"] if ref["ids"] is not None else [None])]
m = pd.DataFrame(rows, columns=["drug", "disease", "source", "ref_id"]).drop_duplicates()
m.to_parquet(out / "ot2106_refs.parquet", index=False)
have = set(open(out / "nct_list.txt").read().split())
extra = sorted({r.upper() for s, r in zip(m.source, m.ref_id) if s == "ClinicalTrials" and isinstance(r, str) and r.upper().startswith("NCT")} - have)
(out / "nct_list_ot2106_extra.txt").write_text("\n".join(extra) + "\n")
print("ot2106 pairs", m.groupby(["drug", "disease"]).ngroups, "rows", len(m), "extra NCT to fetch", len(extra))
