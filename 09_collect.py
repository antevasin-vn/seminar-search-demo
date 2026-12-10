"""Bước 9 · Gom mọi kết quả thành results/RESULTS.md, xếp theo ô trống trên từng slide."""
from common import RESULTS, load_json


def g(d, *path, default="[chưa chạy]"):
    for p in path:
        if not isinstance(d, dict) or p not in d or d[p] is None:
            return default
        d = d[p]
    return d


def main():
    ds = load_json("01_dataset_counts.json", {})
    enc = load_json("02a_encoding.json", {})
    main_idx = load_json("02b_index_arxiv-demo.json", {})
    r1s = load_json("02b_index_bench-refresh-1s.json", {})
    txt = load_json("02b_index_bench-text-only.json", {})
    rel = load_json("05_relevance.json", {})
    lat = load_json("06_latency.json", {})
    fr = load_json("07_freshness.json", {})
    fo = load_json("08_failover.json", {})
    L = ["# Kết quả demo – điền vào slide", ""]

    L += ["## Slide 4 · From snapshot to test set", "| Step | Papers |", "|---|---|"]
    for k, v in g(ds, "slide4_table", default={}).items():
        L.append(f"| {k} | {v:,} |")
    L += [f"Khoảng ngày của tập thử: {g(ds, 'test_set_date_range')}", ""]

    k, nq = g(rel, "k", default=10), g(rel, "n_queries", default=12)
    L += [f"## Slide 24 · nDCG@{k} trên {nq} truy vấn", "| Query type | BM25 | kNN | Hybrid |", "|---|---|---|---|"]
    names = {"exact": "Exact term", "paraphrase": "Paraphrase", "vietnamese": "Vietnamese", "all": f"All {nq} queries"}
    for t, n in names.items():
        row = g(rel, "slide24_table", t, default={})
        L.append(f"| {n} | " + " | ".join(str(row.get(m, '[chưa chạy]')) for m in ("bm25", "knn", "hybrid")) + " |")
    L += [f"Đồng thuận giữa hai người gán nhãn: {g(rel, 'annotator_agreement')}", ""]

    L += ["## Slide 25 · Performance", "Bulk indexing 100K:", "| Setting | Time | Papers/s |", "|---|---|---|",
          f"| refresh 1 s (default) | {g(r1s, 'seconds')} s | {g(r1s, 'papers_per_s')} |",
          f"| refresh off (-1) | {g(main_idx, 'seconds')} s | {g(main_idx, 'papers_per_s')} |", "",
          "| Method | p50 | p95 |", "|---|---|---|"]
    for m, n in (("bm25", "BM25"), ("knn", "kNN"), ("hybrid", "Hybrid (RRF)")):
        L.append(f"| {n} | {g(lat, 'slide25_latency_took_ms', m, 'p50')} ms | {g(lat, 'slide25_latency_took_ms', m, 'p95')} ms |")
    L += [f"Hybrid mode: {g(lat, 'hybrid_mode')}", "",
          "| Index | Size (primaries) |", "|---|---|",
          f"| text fields only | {g(txt, 'size_primaries_gb')} GB |",
          f"| text + int8 vectors | {g(main_idx, 'size_primaries_gb')} GB |", "",
          f"Node failure: es02 stopped: health {g(fo, 'health_seen_after_stop')}, green again after "
          f"{g(fo, 'green_again_with_node_down_s')} s, {g(fo, 'answered')} of {g(fo, 'queries')} queries answered.",
          f"Query encoding with e5: {g(lat, 'query_encoding_ms', 'p50')} ms (p50, {g(enc, 'device')}). "
          f"Encoding all {g(enc, 'papers')} papers took {g(enc, 'minutes')} min.", ""]

    s26 = g(rel, "slide26", default={})
    L += ["## Slide 26 · Against our requirements",
          f"- R1 · Relevance: best nDCG@{k} {s26.get('R1_best_ndcg', '[chưa chạy]')}, by {s26.get('R1_best_method', '[chưa chạy]')}",
          f"- R2 · Query types: hybrid worst on {s26.get('R2_hybrid_worst_on_types', '[chưa chạy]')} of 3 types",
          f"- R3 · Speed: p95 {g(lat, 'slide25_latency_took_ms', 'hybrid', 'p95')} ms (hybrid), target 200 ms · đạt: {g(lat, 'R3_met')}",
          f"- R4 · Freshness: searchable after {g(fr, 'median_s')} s (median, max {g(fr, 'max_s')} s)",
          f"- R5 · Failover: {g(fo, 'answered')} of {g(fo, 'queries')} queries answered"]
    p = RESULTS / "RESULTS.md"
    p.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(p.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
