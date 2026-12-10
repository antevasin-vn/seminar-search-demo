"""Bước 1 · Chuẩn bị tập thử 100K bài cs.* mới nhất (slide 4).

Đầu vào: file JSON của Kaggle (arxiv-metadata-oai-snapshot.json) HOẶC thư mục/file Parquet
của Hugging Face (librarian-bots/arxiv-metadata-snapshot, cùng nguồn với mini-project).

  python 01_prepare_data.py --input ~/data/arxiv-metadata-oai-snapshot.json
  python 01_prepare_data.py --input ~/data/arxiv-parquet/

Kết quả: data/papers_100k.jsonl và results/01_dataset_counts.json (bảng ở slide 4).
"""
import argparse
import heapq
import json
import re
import time
from email.utils import parsedate_to_datetime
from pathlib import Path

from common import PAPERS, save_json

WITHDRAWN = re.compile(r"(this (paper|article|submission|manuscript) (has been|is) withdrawn|\bwithdrawn\b)", re.I)
INLINE_MATH = re.compile(r"\$[^$]*\$")
CITE = re.compile(r"\\cite[pt]?\{[^}]*\}")
WS = re.compile(r"\s+")


def clean(t):
    t = CITE.sub(" ", t or "")
    t = INLINE_MATH.sub(" ", t)
    return WS.sub(" ", t).strip()


def iter_records(path):
    p = Path(path).expanduser()
    files = sorted(p.glob("*.parquet")) if p.is_dir() else [p]
    if files and files[0].suffix == ".parquet":
        import pyarrow.parquet as pq
        for f in files:
            pf = pq.ParquetFile(f)
            cols = [c for c in ["id", "title", "abstract", "authors", "categories",
                                "update_date", "comments", "versions"] if c in pf.schema_arrow.names]
            for batch in pf.iter_batches(columns=cols, batch_size=20000):
                yield from batch.to_pylist()
    else:
        with open(p, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    yield json.loads(line)


def first_version_date(r):
    v = r.get("versions")
    try:
        if v:
            created = v[0]["created"] if isinstance(v[0], dict) else None
            if created:
                return parsedate_to_datetime(created).strftime("%Y-%m-%d")
    except Exception:
        pass
    return str(r.get("update_date") or "")[:10]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--n", type=int, default=100_000)
    ap.add_argument("--out", default=str(PAPERS))
    a = ap.parse_args()

    t0 = time.time()
    c = dict(total=0, cs=0, withdrawn=0, empty=0, duplicates=0)
    seen = {}          # id -> update_date của bản đang giữ
    heap = []          # (date, id, record) – giữ n bài mới nhất
    for r in iter_records(a.input):
        c["total"] += 1
        if c["total"] % 500_000 == 0:
            print(f"  đã đọc {c['total']:,} dòng …")
        cats = (r.get("categories") or "").split()
        if not cats or not cats[0].startswith("cs."):
            continue
        c["cs"] += 1
        title, abstract = clean(r.get("title")), clean(r.get("abstract"))
        if not title or not abstract:
            c["empty"] += 1
            continue
        if WITHDRAWN.search(r.get("comments") or "") or WITHDRAWN.search(abstract[:300]):
            c["withdrawn"] += 1
            continue
        pid, upd = str(r["id"]), str(r.get("update_date") or "")
        if pid in seen:
            c["duplicates"] += 1
            if upd <= seen[pid]:
                continue
        seen[pid] = upd
        date = first_version_date(r)
        rec = dict(id=pid, title=title, abstract=abstract, authors=clean(r.get("authors")),
                   categories=cats, primary_category=cats[0],
                   year=int(date[:4]) if date[:4].isdigit() else None, date=date, update_date=upd)
        item = (date, pid, rec)
        if len(heap) < a.n:
            heapq.heappush(heap, item)
        elif item[:2] > heap[0][:2]:
            heapq.heapreplace(heap, item)

    # bỏ bản cũ của ID trùng còn sót trong heap
    best = {}
    for date, pid, rec in heap:
        if pid not in best or rec["update_date"] > best[pid]["update_date"]:
            best[pid] = rec
    papers = sorted(best.values(), key=lambda r: r["date"], reverse=True)
    with open(a.out, "w", encoding="utf-8") as f:
        for r in papers:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    kept_cs = c["cs"] - c["withdrawn"] - c["empty"] - c["duplicates"]
    out = {
        "input": str(a.input),
        "slide4_table": {
            "Full snapshot, all subjects": c["total"],
            "Keep computer science (cs.*), primary category": c["cs"],
            "Drop withdrawn, empty, duplicates": kept_cs,
            "Test set: most recent cs.* papers": len(papers),
        },
        "dropped": {k: c[k] for k in ("withdrawn", "empty", "duplicates")},
        "test_set_date_range": [papers[-1]["date"], papers[0]["date"]] if papers else None,
        "seconds": round(time.time() - t0, 1),
    }
    save_json("01_dataset_counts.json", out)
    print(json.dumps(out["slide4_table"], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
