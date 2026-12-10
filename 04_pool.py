"""Bước 4 · Chạy 12 truy vấn bằng ba cách, gộp top 10 (pooling) để gán nhãn (slide 24).

  python 04_pool.py                                  (12 truy vấn, top 10 → nDCG@10)
  python 04_pool.py --qids Q01,Q05,Q09 --depth 5     (bản rút gọn: 3 truy vấn, top 5 → nDCG@5)
Kết quả:
  results/04_runs.json      – danh sách xếp hạng của từng cách (dùng lại khi chấm, đảm bảo tái lập)
  labels/pool.csv           – mỗi dòng một cặp (truy vấn, bài). Hai người điền label_A, label_B
                              (0 = không liên quan, 1 = liên quan một phần, 2 = rất liên quan);
                              người thứ ba điền label_final khi hai nhãn lệch.
Mở pool.csv bằng Excel (UTF-8). Gán nhãn khi CHƯA biết bài đến từ cách nào: cột method bị ẩn.
"""
import csv
import random

from common import LABELS, ROOT, encode_query, es_client, read_jsonl, PAPERS, save_json, short
from search_lib import bm25, hybrid, knn


def main(hybrid_mode="auto", depth=10, qids=None):
    es = es_client()
    abstracts = {d["id"]: d["abstract"] for d in read_jsonl(PAPERS)}
    queries = list(csv.DictReader(open(ROOT / "queries.csv", encoding="utf-8")))
    if qids:
        queries = [q for q in queries if q["qid"] in qids]
    old_backup = LABELS / "pool_backup_truoc_khi_gan.csv"
    if old_backup.exists():
        old_backup.unlink()
    runs, rows = {}, []
    for q in queries:
        qvec = encode_query(q["query"])
        r = {"bm25": bm25(es, q["query"], depth)[0], "knn": knn(es, qvec, depth)[0],
             "hybrid": hybrid(es, q["query"], qvec, depth, mode=hybrid_mode)[0]}
        runs[q["qid"]] = {"type": q["type"], "query": q["query"],
                          **{m: [d for d, _ in hits] for m, hits in r.items()}}
        pooled = {}
        for hits in r.values():
            for d, t in hits:
                pooled.setdefault(d, t)
        items = list(pooled.items())
        random.Random(q["qid"]).shuffle(items)      # trộn để người gán không đoán được nguồn
        for d, t in items:
            rows.append({"qid": q["qid"], "type": q["type"], "query": q["query"], "doc_id": d,
                         "title": t, "abstract": short(abstracts.get(d, ""), 400),
                         "label_A": "", "label_B": "", "label_final": ""})
        print(f'{q["qid"]} {q["type"]:<10} pool = {len(items):>2} bài · "{q["query"]}"')
    runs["_meta"] = {"hybrid_mode": "app (tự chuyển)" if getattr(hybrid, "_warned", False) else hybrid_mode,
                     "depth": depth, "queries": len(queries)}
    save_json("04_runs.json", runs)
    out = LABELS / "pool.csv"
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"→ {len(rows)} dòng cần gán nhãn: {out}")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--hybrid", default="auto", choices=["auto", "es", "app"])
    ap.add_argument("--depth", type=int, default=10, help="số bài đầu của mỗi cách đem gộp (và k của nDCG@k)")
    ap.add_argument("--qids", default="", help="chỉ chạy một số truy vấn, ví dụ Q01,Q05,Q09")
    a = ap.parse_args()
    main(a.hybrid, a.depth, [x.strip() for x in a.qids.split(",") if x.strip()] or None)
