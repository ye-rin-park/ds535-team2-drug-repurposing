"""Fetch CT.gov API v2 records for a list of NCT ids (resumable). Same endpoint/params as Jihyeon's 11/09 pull.
Usage: python fetch_ctgov.py <nct_list.txt> <out.jsonl.gz> <fields>
Each output line: {"nct": ..., "fetched_at": ISO time, "study": <protocolSection(+derivedSection)>}"""
import gzip, json, sys, time, datetime, urllib.request, urllib.parse
ids_file, out, fields = sys.argv[1], sys.argv[2], sys.argv[3]
ids = [l.strip() for l in open(ids_file) if l.strip()]
done = set()
try:
    with gzip.open(out, "rt") as f:
        for line in f: done.add(json.loads(line)["nct"])
except FileNotFoundError:
    pass
todo = [i for i in ids if i not in done]
print(f"total {len(ids)} done {len(done)} todo {len(todo)}", flush=True)
URL = "https://clinicaltrials.gov/api/v2/studies"
for k in range(0, len(todo), 100):
    if True:
        chunk = todo[k:k + 100]
        q = urllib.parse.urlencode({"filter.ids": ",".join(chunk), "pageSize": 100, "fields": fields})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(f"{URL}?{q}", timeout=60) as r:
                    data = json.load(r); break
            except Exception as e:
                print("retry", k, e, flush=True); time.sleep(5 * (attempt + 1))
        else:
            print("FAILED chunk", k, flush=True); continue
        f = gzip.open(out, "at")  # one gzip member per chunk: a kill loses at most one chunk
        now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        got = set()
        for s in data.get("studies", []):
            nct = s["protocolSection"]["identificationModule"]["nctId"]; got.add(nct)
            f.write(json.dumps({"nct": nct, "fetched_at": now, "study": s}) + "\n")
        for miss in set(chunk) - got:
            f.write(json.dumps({"nct": miss, "fetched_at": now, "study": None}) + "\n")
        f.close()
        if k % 5000 == 0: print(k + len(chunk), "/", len(todo), flush=True)
        time.sleep(1.2)
print("done", flush=True)
