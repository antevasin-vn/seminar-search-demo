"""Demo chức năng 1 (slide 23): cùng một câu hỏi, ba cách truy hồi, hiện cạnh nhau.

  python 03_search.py "machine unlearning"
  python 03_search.py "make AI models forget training data" --hybrid app
  python 03_search.py "học sâu cho ảnh y tế" --size 5
"""
import argparse
import time

from common import encode_query, es_client, short
from search_lib import bm25, hybrid, knn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("--size", type=int, default=10)
    ap.add_argument("--hybrid", default="auto", choices=["auto", "es", "app"])
    a = ap.parse_args()
    es = es_client()
    t0 = time.perf_counter()
    qvec = encode_query(a.query)
    enc_ms = (time.perf_counter() - t0) * 1000
    runs = {"BM25": bm25(es, a.query, a.size), "kNN": knn(es, qvec, a.size),
            "Hybrid": hybrid(es, a.query, qvec, a.size, mode=a.hybrid)}
    print(f'\nQuery: "{a.query}"   (encode e5: {enc_ms:.0f} ms)\n')
    for name, (hits, took) in runs.items():
        print(f"── {name}  ·  took {took:.0f} ms")
        for i, (pid, title) in enumerate(hits, 1):
            print(f"  {i:>2}. [{pid}] {short(title, 90)}")
        print()
    b, v, h = ({d for d, _ in runs[n][0]} for n in ("BM25", "kNN", "Hybrid"))
    print(f"Trùng nhau trong top {a.size}: BM25∩kNN = {len(b & v)}, Hybrid∩BM25 = {len(h & b)}, Hybrid∩kNN = {len(h & v)}")


if __name__ == "__main__":
    main()
