"""Raw-data audit (데이터 점검 단계): build manifest.csv and a data_audit.md draft.

Reads raw files read-only. Never extracts archives; ZIP members are listed and
text members are peeked through the archive stream.

Usage:
    python scripts/audit_raw.py                      # data dir from $T2_DATA_DIR or ../Data
    python scripts/audit_raw.py --data-dir /path/to/Data --no-hash
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import os
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = Path(os.environ.get("T2_DATA_DIR", REPO_ROOT.parent / "Data"))
DEFAULT_OUT_DIR = REPO_ROOT / "artifacts" / "benchmark_v1"

TEXT_SUFFIXES = {".csv", ".tsv", ".txt", ".json", ".jsonl", ".tab"}
PEEK_ROWS = 5
STABLE_WAIT_SEC = 3

MANIFEST_FIELDS = [
    "dataset_id", "path", "size_bytes", "mtime_utc", "sha256", "detected_format",
    "row_count", "schema", "inspected_scope", "access_status", "source", "release",
    "time_basis", "limitation",
]


def sha256_of(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def is_still_writing(path: Path) -> bool:
    """Heuristic: file size changes within a short window -> upload in progress."""
    before = path.stat().st_size
    time.sleep(STABLE_WAIT_SEC)
    return path.stat().st_size != before


def sniff_header(text_stream: io.TextIOBase, suffix: str) -> tuple[str, list[str]]:
    lines = [line for _, line in zip(range(PEEK_ROWS + 1), text_stream)]
    if not lines:
        return "empty", []
    if suffix in {".json", ".jsonl"}:
        return "json(peek)", [lines[0][:200].rstrip()]
    delim = "\t" if suffix in {".tsv", ".tab"} or lines[0].count("\t") > lines[0].count(",") else ","
    header = next(csv.reader([lines[0]], delimiter=delim))
    return ("tsv" if delim == "\t" else "csv"), header


def count_lines(path: Path) -> int:
    n = 0
    with path.open("rb") as f:
        while block := f.read(1 << 24):
            n += block.count(b"\n")
    return n


def audit_text_file(path: Path, full: bool) -> dict:
    with path.open("r", encoding="utf-8", errors="replace", newline="") as f:
        fmt, header = sniff_header(f, path.suffix.lower())
    rows = count_lines(path) - 1 if full and fmt in {"csv", "tsv"} else ""
    return {
        "detected_format": fmt,
        "schema": "|".join(header),
        "row_count": rows,
        "inspected_scope": "header+full line count" if rows != "" else "header peek only",
    }


def unsafe_member(name: str) -> bool:
    p = PurePosixPath(name)
    return p.is_absolute() or ".." in p.parts


def parquet_footer(source) -> tuple[str, int | str]:
    """Schema and row count from the parquet footer; source is a path or a seekable stream."""
    try:
        import pyarrow.parquet as pq
    except ImportError:
        return "pyarrow not installed", ""
    pf = pq.ParquetFile(source)
    schema = "|".join(f"{f.name}:{f.type}" for f in pf.schema_arrow)
    return schema, pf.metadata.num_rows


def audit_zip(path: Path) -> tuple[dict, list[dict]]:
    members_out: list[dict] = []
    try:
        zf = zipfile.ZipFile(path)
    except zipfile.BadZipFile as e:
        # Could be a split/multi-volume archive or an incomplete download; never concatenate blindly.
        return {"detected_format": "zip(unreadable)", "limitation": f"BadZipFile: {e}"}, []
    with zf:
        infos = zf.infolist()
        total_uncompressed = sum(i.file_size for i in infos)
        unsafe = [i.filename for i in infos if unsafe_member(i.filename)]
        for info in infos:
            if info.is_dir():
                continue
            entry = {
                "member": info.filename,
                "compressed_bytes": info.compress_size,
                "uncompressed_bytes": info.file_size,
                "detected_format": PurePosixPath(info.filename).suffix.lower() or "?",
                "schema": "",
                "row_count": "",
            }
            suffix = PurePosixPath(info.filename).suffix.lower()
            if suffix in TEXT_SUFFIXES:
                with zf.open(info) as raw:
                    stream = io.TextIOWrapper(raw, encoding="utf-8", errors="replace", newline="")
                    fmt, header = sniff_header(stream, suffix)
                entry["detected_format"], entry["schema"] = fmt, "|".join(header)
            elif suffix == ".parquet":
                with zf.open(info) as raw:  # zip member streams are seekable
                    entry["schema"], entry["row_count"] = parquet_footer(raw)
            members_out.append(entry)
    limitation = f"unsafe member paths: {unsafe}" if unsafe else ""
    summary = {
        "detected_format": "zip",
        "schema": f"{len(members_out)} members; uncompressed {total_uncompressed:,} bytes",
        "inspected_scope": "member list + text header peek (no extraction)",
        "limitation": limitation,
    }
    return summary, members_out


def audit_file(path: Path, data_dir: Path, do_hash: bool, full: bool) -> tuple[dict, list[dict]]:
    st = path.stat()
    row = {k: "" for k in MANIFEST_FIELDS}
    row.update({
        "dataset_id": path.relative_to(data_dir).with_suffix("").as_posix(),
        "path": str(path.relative_to(data_dir)),
        "size_bytes": st.st_size,
        "mtime_utc": datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat(timespec="seconds"),
        "source": "미검증",
        "release": "미검증",
        "time_basis": "미검증 (파일 mtime은 근거 발생시각이 아님)",
    })
    if not os.access(path, os.R_OK):
        row["access_status"] = "차단됨(읽기 불가)"
        return row, []
    if is_still_writing(path):
        row["access_status"] = "미검증(업로드 진행 중)"
        row["limitation"] = "size changing during audit; rerun after upload completes"
        return row, []
    row["access_status"] = "검증됨(읽기 가능)"
    if do_hash:
        row["sha256"] = sha256_of(path)
    members: list[dict] = []
    suffix = path.suffix.lower()
    if suffix == ".zip":
        summary, members = audit_zip(path)
        row.update(summary)
    elif suffix in TEXT_SUFFIXES:
        row.update(audit_text_file(path, full))
    elif suffix == ".parquet":
        schema, rows = parquet_footer(path)
        row.update(detected_format="parquet", schema=schema, row_count=rows, inspected_scope="parquet footer")
    else:
        row["detected_format"] = suffix or "?"
        row["inspected_scope"] = "stat only"
    return row, members


def write_report(out_dir: Path, data_dir: Path, rows: list[dict], members: dict[str, list[dict]]) -> None:
    lines = [
        "# Data audit (데이터 점검 초안)",
        "",
        f"- 생성: {datetime.now().astimezone().isoformat(timespec='seconds')} by `scripts/audit_raw.py`",
        f"- 데이터 경로: `{data_dir}`",
        "- 상태 표기: 검증됨 / 미검증 / 부재 확인 / 차단됨. source·release·time_basis는 수동 확인 전까지 `미검증`.",
        "",
        "## Files",
        "",
        "| dataset_id | size (bytes) | format | rows | access | scope | limitation |",
        "| --- | ---: | --- | ---: | --- | --- | --- |",
    ]
    for r in rows:
        lines.append(
            f"| {r['dataset_id']} | {int(r['size_bytes']):,} | {r['detected_format']} | {r['row_count']} "
            f"| {r['access_status']} | {r['inspected_scope']} | {r['limitation']} |"
        )
    for ds, mem in members.items():
        lines += ["", f"## ZIP members: {ds}", "", "| member | uncompressed | format | rows | header/schema |", "| --- | ---: | --- | ---: | --- |"]
        for m in mem:
            header = m["schema"][:300].replace("|", ", ")
            lines.append(f"| {m['member']} | {m['uncompressed_bytes']:,} | {m['detected_format']} | {m['row_count']} | {header} |")
    lines += [
        "",
        "## 수동 확인 필요 (TODO)",
        "",
        "- [ ] 각 파일의 원출처·release·라이선스, 날짜 필드의 의미(사건일 vs 공개일)",
        "- [ ] Open Targets part_1~3: 독립 아카이브인지, part 간 schema 일치·중복·누락",
        "- [ ] kg.csv: PrimeKG 여부, relation 목록, drug-disease 직접 관계(누수 경로)",
        "- [ ] biomed_core: 구성 자료 중 AACT/ChEMBL/repoDB/ID 매핑 포함 여부 (추가 수집 판단)",
        "- [ ] ID namespace·매핑 성공률, 시간 필드 실제 값 분포",
    ]
    (out_dir / "data_audit.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument("--no-hash", action="store_true", help="skip SHA-256 (fast first pass)")
    ap.add_argument("--no-full", action="store_true", help="skip full line counts of text files")
    args = ap.parse_args(argv)

    data_dir = args.data_dir.resolve()
    if not data_dir.is_dir():
        print(f"data dir not found: {data_dir}", file=sys.stderr)
        return 1
    args.out_dir.mkdir(parents=True, exist_ok=True)

    rows, members = [], {}
    # skip hidden files and housekeeping dirs such as _logs/
    is_data = lambda p: p.is_file() and not any(part.startswith((".", "_")) for part in p.relative_to(data_dir).parts)
    for path in sorted(p for p in data_dir.rglob("*") if is_data(p)):
        print(f"auditing {path.name} ...", file=sys.stderr)
        row, mem = audit_file(path, data_dir, do_hash=not args.no_hash, full=not args.no_full)
        rows.append(row)
        if mem:
            members[row["dataset_id"]] = mem

    with (args.out_dir / "manifest.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS)
        w.writeheader()
        w.writerows(rows)
    write_report(args.out_dir, data_dir, rows, members)
    print(f"wrote {args.out_dir / 'manifest.csv'} and data_audit.md ({len(rows)} files)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
