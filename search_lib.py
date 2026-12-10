"""Ba cách truy hồi (slide 21) và RRF ở tầng ứng dụng (slide 22)."""
import time

from common import BM25_FIELDS, INDEX, SOURCE_FIELDS


def rrf(*rankings, k=60):
    """Reciprocal Rank Fusion: score(d) = Σ 1/(k + rank). rank bắt đầu từ 1."""
    score = {}
    for ranking in rankings:
        for rank, doc in enumerate(ranking, 1):
            score[doc] = score.get(doc, 0.0) + 1.0 / (k + rank)
    return sorted(score, key=lambda d: (-score[d], d)), score


def _hits(resp):
    return [(h["_id"], h["_source"].get("title", "")) for h in resp["hits"]["hits"]]


def bm25(es, q, size=10, index=INDEX):
    r = es.search(index=index, size=size, source=SOURCE_FIELDS,
                  query={"multi_match": {"query": q, "fields": BM25_FIELDS}})
    return _hits(r), r["took"]


def knn(es, qvec, size=10, k=None, num_candidates=200, index=INDEX):
    k = max(k or size, size)
    r = es.search(index=index, size=size, source=SOURCE_FIELDS,
                  knn={"field": "embedding", "query_vector": qvec, "k": k,
                       "num_candidates": max(num_candidates, k)})
    return _hits(r), r["took"]


def hybrid_es(es, q, qvec, size=10, window=100, index=INDEX):
    """Retriever rrf của Elasticsearch (cần license trial/trả phí)."""
    body = {"size": size, "_source": SOURCE_FIELDS, "retriever": {"rrf": {
        "retrievers": [
            {"standard": {"query": {"multi_match": {"query": q, "fields": BM25_FIELDS}}}},
            {"knn": {"field": "embedding", "query_vector": qvec, "k": window,
                     "num_candidates": max(200, window)}},
        ],
        "rank_window_size": window, "rank_constant": 60}}}
    r = es.search(index=index, body=body)   # body= để chạy được cả với client cũ chưa có tham số retriever
    return _hits(r), r["took"]


def hybrid_app(es, q, qvec, size=10, window=100, index=INDEX):
    """Hai truy vấn riêng rồi gộp RRF trong Python (dùng được với license Basic miễn phí)."""
    b, tb = bm25(es, q, size=window, index=index)
    v, tv = knn(es, qvec, size=window, k=window, num_candidates=max(200, window), index=index)
    t0 = time.perf_counter()
    order, _ = rrf([d for d, _ in b], [d for d, _ in v])
    fuse_ms = (time.perf_counter() - t0) * 1000
    titles = dict(b + v)
    return [(d, titles[d]) for d in order[:size]], tb + tv + fuse_ms


def hybrid(es, q, qvec, size=10, window=100, mode="auto", index=INDEX):
    """mode: es | app | auto (thử es, lỗi license thì chuyển sang app)."""
    if mode == "app":
        return hybrid_app(es, q, qvec, size, window, index)
    try:
        return hybrid_es(es, q, qvec, size, window, index)
    except Exception as e:  # thường là lỗi license non-compliant
        if mode == "es":
            raise
        if not getattr(hybrid, "_warned", False):
            print(f"[!] retriever rrf không chạy được ({type(e).__name__}); chuyển sang gộp ở ứng dụng")
            hybrid._warned = True
        return hybrid_app(es, q, qvec, size, window, index)
