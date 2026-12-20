"""Step 6 (check a): every OT source disease text vs the MONDO id OT assigned (names/synonyms/hierarchy from the
Open Targets 26.09 disease index, data/opentargets/disease; OLS labels used as a second source in s07).
Output: out/text_id_classes.parquet (one row per distinct (text, ot_id) with class and the splits that use it).
Classes: exact | narrow_syn (id broader) | broad_syn (text broader) | id_ancestor (text names a descendant of id:
text narrower, OK upward) | id_descendant (text names an ancestor: label narrower than trial) | other_id (text is the
name of an unrelated MONDO term) | contains (all id-name tokens inside text) | contained (text tokens inside id name) |
partial | no_overlap
"""
import re

import pandas as pd
import pyarrow.parquet as pq

from common import O, OTD

L = pd.read_parquet(O / "ev_links.parquet")
dz = pq.read_table(OTD, columns=["id", "name", "exactSynonyms", "relatedSynonyms", "narrowSynonyms", "broadSynonyms",
                                 "ancestors", "descendants"]).to_pandas()
dz = dz.set_index("id")

BRIT = [("tumour", "tumor"), ("oesophag", "esophag"), ("haem", "hem"), ("anaem", "anem"), ("leukaem", "leukem"),
        ("oedema", "edema"), ("paediatr", "pediatr"), ("diarrhoea", "diarrhea"), ("faec", "fec"), ("oestr", "estr"),
        ("ischaem", "ischem"), ("caesar", "cesar"), ("anaesth", "anesth"), ("gynaec", "gynec"), ("foet", "fet")]
MOD = {"advanced", "metastatic", "recurrent", "refractory", "relapsed", "locally", "unresectable", "stage", "early",
       "newly", "diagnosed", "primary", "secondary", "chronic", "acute", "severe", "moderate", "mild", "adult", "adults",
       "pediatric", "childhood", "patients", "patient", "with", "the", "of", "and", "or", "in", "a", "an", "type",
       "disease", "disorder", "syndrome", "i", "ii", "iii", "iv", "nos", "human", "to", "due", "associated", "high",
       "low", "grade", "risk", "previously", "treated", "untreated", "persistent", "progressive", "resistant"}
CAN = {"cancer": "CANC", "carcinoma": "CANC", "neoplasm": "CANC", "tumor": "CANC", "malignancy": "CANC", "malignant": "CANC",
       "neoplasms": "CANC", "tumors": "CANC", "cancers": "CANC", "carcinomas": "CANC", "malignancies": "CANC"}


def norm(s):
    s = (s or "").lower()
    for a, b in BRIT:
        s = s.replace(a, b)
    s = re.sub(r"'s\b", "", s)
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return s


def toks(s):
    out = set()
    for w in norm(s).split():
        w = CAN.get(w, w)
        if w in MOD:
            continue
        if len(w) > 4 and w.endswith("s") and not w.endswith("ss") and not w.endswith("is") and not w.endswith("us"):
            w = w[:-1]
        out.add(w)
    return out


def lst(x):
    return [] if x is None else list(x)


name_index = {}
for i, r in dz.iterrows():
    if not i.startswith("MONDO_"):
        continue
    for n in [r["name"]] + lst(r.exactSynonyms) + lst(r.relatedSynonyms):
        name_index.setdefault(norm(n), set()).add(i)

pairs = L.dropna(subset=["ot_id"]).groupby(["text", "ot_id"]).agg(
    splits=("split", lambda s: ",".join(sorted(set(s)))), n_rows=("nct", "size"),
    n_test=("split", lambda s: int((s == "test").sum())), n_val=("split", lambda s: int((s == "val").sum()))).reset_index()
rows = []
for r in pairs.itertuples(index=False):
    t = norm(r.text)
    if r.ot_id not in dz.index:
        rows.append({"cls": "id_not_in_index"}); continue
    z = dz.loc[r.ot_id]
    ex = {norm(n) for n in [z["name"]] + lst(z.exactSynonyms) + lst(z.relatedSynonyms)}
    nar = {norm(n) for n in lst(z.narrowSynonyms)}
    bro = {norm(n) for n in lst(z.broadSynonyms)}
    anc, des = set(lst(z.ancestors)), set(lst(z.descendants))
    hit = name_index.get(t, set())
    if t in ex:
        c = "exact"
    elif t in nar:
        c = "narrow_syn"
    elif t in bro:
        c = "broad_syn"
    elif hit:
        if any(r.ot_id in set(lst(dz.loc[h].ancestors)) for h in hit if h in dz.index):
            c = "id_ancestor"
        elif hit & anc:
            c = "id_descendant"
        else:
            c = "other_id"
    else:
        tt = toks(r.text)
        best = None
        for n in sorted(ex | nar):
            nt = toks(n)
            if not nt:
                continue
            if nt <= tt:
                best = "contains"; break
            if tt and tt <= nt:
                best = best or "contained"
            elif tt & nt:
                best = best if best in ("contained",) else "partial"
        c = best or "no_overlap"
    rows.append({"cls": c, "id_name": z["name"], "text_hits": ";".join(sorted(hit))[:200]})
out = pd.concat([pairs, pd.DataFrame(rows)], axis=1)
out.to_parquet(O / "text_id_classes.parquet")
for s in ["test", "val", "train"]:
    x = out[out.splits.str.contains(s)]
    print(s, x.cls.value_counts().to_dict())
