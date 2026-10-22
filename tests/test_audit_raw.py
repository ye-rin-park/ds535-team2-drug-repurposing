"""Synthetic-fixture tests for scripts/audit_raw.py (code check only, not research results)."""

import csv
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audit_raw  # noqa: E402


def test_audit_csv_and_zip(tmp_path, monkeypatch):
    monkeypatch.setattr(audit_raw, "STABLE_WAIT_SEC", 0)
    data = tmp_path / "Data"
    data.mkdir()
    (data / "kg.csv").write_text("x_id,relation,y_id\n1,indication,2\n3,target,4\n")
    with zipfile.ZipFile(data / "bundle.zip", "w") as zf:
        zf.writestr("inner/assoc.tsv", "targetId\tdiseaseId\tscore\nT1\tD1\t0.5\n")
        zf.writestr("../evil.txt", "x")
    (data / "broken.zip").write_bytes(b"not a zip")
    import pyarrow as pa, pyarrow.parquet as pq
    (data / "ot").mkdir()
    pq.write_table(pa.table({"drugId": ["CHEMBL4"], "diseaseId": ["EFO_1"]}), data / "ot" / "00000000.parquet")

    out = tmp_path / "out"
    assert audit_raw.main(["--data-dir", str(data), "--out-dir", str(out)]) == 0

    rows = {r["dataset_id"]: r for r in csv.DictReader((out / "manifest.csv").open())}
    assert rows["kg"]["schema"] == "x_id|relation|y_id"
    assert rows["kg"]["row_count"] == "2"
    assert len(rows["kg"]["sha256"]) == 64
    assert "unsafe member paths" in rows["bundle"]["limitation"]
    assert rows["broken"]["detected_format"] == "zip(unreadable)"
    assert rows["ot/00000000"]["row_count"] == "1"
    assert rows["ot/00000000"]["schema"] == "drugId:string|diseaseId:string"
    report = (out / "data_audit.md").read_text()
    assert "targetId, diseaseId, score" in report
