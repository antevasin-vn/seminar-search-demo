"""Bước 6 · Đo độ trễ 100 truy vấn mỗi cách bằng trường took (slide 25, R3).

  python 06_latency.py
  python 06_latency.py --hybrid app      (license Basic: hybrid = hai truy vấn + gộp)
Truy vấn = tiêu đề của 100 bài ngẫu nhiên (seed cố định) trong tập thử.
Thời gian kNN/hybrid KHÔNG gồm bước encode câu hỏi; bước encode được đo riêng.
"""
import argparse
import random
import time

from common import PAPERS, encode_query, es_client, model, percentile, read_jsonl, save_json
from search_lib import bm25, hybrid, knn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--hybrid", default="auto", choices=["auto", "es", "app"])
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    es = es_client()
    titles = [d["title"] for d in read_jsonl(PAPERS)]
    rng = random.Random(a.seed)
    queries = rng.sample(titles, a.n)
    warm = rng.sample(titles, 10)

    enc_ms, vecs = [], []
    for q in warm:
        encode_query(q)
    for q in queries:
        t0 = time.perf_counter()
        vecs.append(encode_query(q))
        enc_ms.append((time.perf_counter() - t0) * 1000)

    for q in warm:                                   # làm nóng cache
        v = encode_query(q)
        bm25(es, q); knn(es, v); hybrid(es, q, v, mode=a.hybrid)

    took = {"bm25": [], "knn": [], "hybrid": []}
    wall = {"bm25": [], "knn": [], "hybrid": []}
    for q, v in zip(queries, vecs):
        for name, fn in (("bm25", lambda: bm25(es, q)), ("knn", lambda: knn(es, v)),
                         ("hybrid", lambda: hybrid(es, q, v, mode=a.hybrid))):
            t0 = time.perf_counter()
            _, t = fn()
            wall[name].append((time.perf_counter() - t0) * 1000)
            took[name].append(t)

    def summ(xs):
        return {"p50": round(percentile(xs, 50), 1), "p95": round(percentile(xs, 95), 1),
                "mean": round(sum(xs) / len(xs), 1)}

    out = {
        "queries": a.n,
        "hybrid_mode": "app (tự chuyển do retriever rrf lỗi)" if getattr(hybrid, "_warned", False) else a.hybrid,
        "slide25_latency_took_ms": {m: summ(took[m]) for m in took},
        "client_wall_ms": {m: summ(wall[m]) for m in wall},
        "query_encoding_ms": summ(enc_ms),
        "R3_target_p95_ms": 200,
    }
    out["R3_met"] = {m: out["slide25_latency_took_ms"][m]["p95"] < 200 for m in took}
    save_json("06_latency.json", out)
    for m in took:
        s = out["slide25_latency_took_ms"][m]
        print(f"{m:<7} p50 {s['p50']:>6} ms   p95 {s['p95']:>6} ms")
    print(f"encode e5 ({model().device}): p50 {out['query_encoding_ms']['p50']} ms")


if __name__ == "__main__":
    main()
