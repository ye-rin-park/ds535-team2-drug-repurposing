"""DrugBank id -> set of normalized names (DrugBank name + OT/ChEMBL name, synonyms, trade names, incl. salt children)."""
import re
from collections import defaultdict

import pyarrow.parquet as pq

from common import M

STOP = {"hydrochloride", "hcl", "sodium", "potassium", "calcium", "sulfate", "sulphate", "acetate", "maleate", "mesylate",
        "citrate", "tartrate", "phosphate", "fumarate", "succinate", "besylate", "bromide", "chloride", "dihydrate",
        "monohydrate", "hydrate", "anhydrous", "disodium", "magnesium", "tablets", "tablet", "injection", "oral", "iv",
        "mg", "dipropionate", "propionate", "valerate", "hemihydrate"}


def norm(s):
    s = (s or "").lower()
    s = re.sub(r"[®™]", "", s)
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return s


def core(s):
    return " ".join(w for w in norm(s).split() if w not in STOP and not re.fullmatch(r"\d+", w))


def build(drug_table):
    """drug_table: DataFrame with drug_id, drug_name. Returns dict drug_id -> set(normalized names)."""
    t = pq.read_table(M / "data/opentargets/drug_molecule/00000000.parquet",
                      columns=["id", "name", "synonyms", "tradeNames", "crossReferences", "childChemblIds", "parentId"]).to_pylist()
    by = {r["id"]: r for r in t}
    db2ch = defaultdict(set)
    for r in t:
        for ref in r["crossReferences"] or []:
            if ref["source"].lower() == "drugbank":
                for i in ref["ids"] or []:
                    db2ch[i].add(r["id"])
    out = {}
    for r in drug_table.itertuples(index=False):
        names = {norm(r.drug_name), core(r.drug_name)}
        chs = set(db2ch.get(r.drug_id, set()))
        for c in list(chs):
            chs |= set(by[c].get("childChemblIds") or [])
        for c in chs:
            x = by.get(c)
            if not x:
                continue
            for n in [x["name"]] + list(x["synonyms"] or []) + list(x["tradeNames"] or []):
                if isinstance(n, dict):
                    n = n.get("label")
                names.add(norm(n))
                names.add(core(n))
        out[r.drug_id] = {n for n in names if len(n) >= 3}
    return out


def mentions(text, names):
    """True if any name occurs in text as whole words."""
    t = " " + norm(text) + " "
    return any((" " + n + " ") in t for n in names)
