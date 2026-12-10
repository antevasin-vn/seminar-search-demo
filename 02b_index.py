"""Bước 2b · Tạo index và nạp dữ liệu bằng Bulk API (slide 20, 25).

Index chính dùng cho demo (tắt refresh khi nạp, có vector):
  python 02b_index.py --index arxiv-demo --refresh -1
So sánh thời gian nạp khi để refresh mặc định 1 giây (rồi xóa index này):
  python 02b_index.py --index bench-refresh-1s --refresh 1s --delete-after
So sánh dung lượng khi KHÔNG có vector (rồi xóa):
  python 02b_index.py --index bench-text-only --refresh -1 --no-vectors --delete-after
"""
import argparse
import json
import time

import numpy as np
from elasticsearch import helpers

from common import EMB, EMB_IDS, PAPERS, es_client, read_jsonl, save_json


def mapping(no_vectors, shards, replicas, refresh):
    props = {
        "id": {"type": "keyword"},
        "title": {"type": "text", "analyzer": "english"},
        "abstract": {"type": "text", "analyzer": "english"},
        "authors": {"type": "text"},
        "categories": {"type": "keyword"},
        "primary_category": {"type": "keyword"},
        "year": {"type": "integer"},
        "date": {"type": "date", "ignore_malformed": True},
    }
    if not no_vectors:
        props["embedding"] = {
            "type": "dense_vector", "dims": 384, "index": True, "similarity": "cosine",
            "index_options": {"type": "int8_hnsw", "m": 16, "ef_construction": 100},
        }
    return {
        "settings": {"number_of_shards": shards, "number_of_replicas": replicas,
                     "refresh_interval": refresh},
        "mappings": {"properties": props},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default="arxiv-demo")
    ap.add_argument("--refresh", default="-1", help='"-1" (tắt khi nạp) hoặc "1s"')
    ap.add_argument("--no-vectors", action="store_true")
    ap.add_argument("--shards", type=int, default=3)
    ap.add_argument("--replicas", type=int, default=1)
    ap.add_argument("--chunk", type=int, default=500)
    ap.add_argument("--delete-after", action="store_true")
    a = ap.parse_args()

    es = es_client()
    print(es.info()["version"]["number"], "·", es.cluster.health()["number_of_nodes"], "node")
    docs = list(read_jsonl(PAPERS))
    vec_by_id = {}
    if not a.no_vectors:
        ids = json.loads(EMB_IDS.read_text(encoding="utf-8"))
        vecs = np.load(EMB)
        vec_by_id = dict(zip(ids, vecs))
        docs = [d for d in docs if d["id"] in vec_by_id]
    print(f"nạp {len(docs):,} bài vào '{a.index}' · refresh={a.refresh} · vectors={not a.no_vectors}")

    if es.indices.exists(index=a.index):
        es.indices.delete(index=a.index)
    es.indices.create(index=a.index, **mapping(a.no_vectors, a.shards, a.replicas, a.refresh))
    es.cluster.health(index=a.index, wait_for_status="green", timeout="60s")

    def actions():
        for d in docs:
            src = {k: d.get(k) for k in ("id", "title", "abstract", "authors", "categories",
                                         "primary_category", "year", "date")}
            if not a.no_vectors:
                src["embedding"] = vec_by_id[d["id"]].tolist()
            yield {"_index": a.index, "_id": d["id"], "_source": src}

    t0 = time.time()
    ok, errors = helpers.bulk(es.options(request_timeout=300), actions(),
                              chunk_size=a.chunk, raise_on_error=False)
    sec = time.time() - t0
    es.indices.put_settings(index=a.index, settings={"refresh_interval": "1s"})
    es.indices.refresh(index=a.index)
    es.indices.flush(index=a.index)
    stats = es.indices.stats(index=a.index, metric=["docs", "store"])["indices"][a.index]
    prim = stats["primaries"]
    out = {
        "index": a.index, "refresh_during_load": a.refresh, "vectors": not a.no_vectors,
        "shards": a.shards, "replicas": a.replicas, "docs_ok": ok,
        "errors": len(errors) if isinstance(errors, list) else errors,
        "seconds": round(sec, 1), "papers_per_s": round(ok / sec, 1),
        "docs_count": prim["docs"]["count"],
        "size_primaries_gb": round(prim["store"]["size_in_bytes"] / 1e9, 3),
        "size_total_gb": round(stats["total"]["store"]["size_in_bytes"] / 1e9, 3),
    }
    save_json(f"02b_index_{a.index}.json", out)
    print(json.dumps(out, indent=2))
    if a.delete_after:
        es.indices.delete(index=a.index)
        print(f"đã xóa index {a.index}")


if __name__ == "__main__":
    main()
