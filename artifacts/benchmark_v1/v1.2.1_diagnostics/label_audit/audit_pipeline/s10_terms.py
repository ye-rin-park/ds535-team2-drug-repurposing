"""Node-name terms (member MONDO names/synonyms incl. descendants) and n-gram helper; shared by s10, s12."""
import re

import pyarrow.parquet as pq

from common import OTD

dz = pq.read_table(OTD, columns=["id", "name", "exactSynonyms", "relatedSynonyms", "descendants"]).to_pandas().set_index("id")


def nn(s):
    s = (s or "").lower()
    for a, b in [("tumour", "tumor"), ("oesophag", "esophag"), ("haem", "hem"), ("anaem", "anem"), ("leukaem", "leukem"),
                 ("oedema", "edema"), ("paediatr", "pediatr"), ("ischaem", "ischem"), ("diarrhoea", "diarrhea")]:
        s = s.replace(a, b)
    s = re.sub(r"'s\b", "", s)
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    # light singularisation per word
    return " ".join(w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith(("ss", "is", "us")) else w for w in s.split())


GENERIC = {"cancer", "carcinoma", "neoplasm", "tumor", "disease", "disorder", "syndrome", "infection", "malignancy",
           "malignant neoplasm", "solid tumor", "pain", "injury", "inflammation", "lesion", "cyst", "ulcer"}
node_names = {}


def node_terms(did):
    if did in node_names:
        return node_names[did]
    ids = set()
    for m in did.split("_"):
        i = f"MONDO_{int(m):07d}"
        ids.add(i)
        if i in dz.index and dz.loc[i, "descendants"] is not None:
            ids |= set(dz.loc[i, "descendants"])
    t = set()
    for i in ids:
        if i not in dz.index:
            continue
        z = dz.loc[i]
        for n in [z["name"]] + list(z.exactSynonyms if z.exactSynonyms is not None else []) + list(
                z.relatedSynonyms if z.relatedSynonyms is not None else []):
            x = nn(n)
            if x and x not in GENERIC and len(x) >= 4:
                t.add(x)
    node_names[did] = t
    return t


def grams(text, k=10):
    w = nn(text).split()
    return {" ".join(w[i:j]) for i in range(len(w)) for j in range(i + 1, min(len(w), i + k) + 1)}


