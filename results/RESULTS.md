# Kết quả demo – điền vào slide

## Slide 4 · From snapshot to test set
| Step | Papers |
|---|---|
| Full snapshot, all subjects | 3,224,635 |
| Keep computer science (cs.*), primary category | 842,828 |
| Drop withdrawn, empty, duplicates | 841,270 |
| Test set: most recent cs.* papers | 100,000 |
Khoảng ngày của tập thử: ['2026-04-14', '2026-10-22']

## Slide 24 · Relevance
Not labelled (nDCG not measured). Illustration instead: top 5 of BM25, kNN and hybrid for one query per type in `examples.txt`; on-topic papers in top 5 judged by the team: BM25 6/15 · kNN 12/15 · hybrid 11/15.

## Slide 25 · Performance
Bulk indexing 100K:
| Setting | Time | Papers/s |
|---|---|---|
| refresh 1 s (default) | 39.0 s | 2566.0 |
| refresh off (-1) | 62.2 s | 1608.8 |

| Method | p50 | p95 |
|---|---|---|
| BM25 | 5 ms | 10 ms |
| kNN | 3 ms | 7 ms |
| Hybrid (RRF) | 7 ms | 12 ms |
Hybrid mode: auto

| Index | Size (primaries) |
|---|---|
| text fields only | 0.151 GB |
| text + int8 vectors | 0.739 GB |

Node failure: es02 stopped: health ['green', 'yellow'], green again after 26.7 s, 100 of 100 queries answered.
Query encoding with e5: 8.4 ms (p50, mps:0). Encoding all 100000 papers took 13.74 min.

## Slide 26 · Against our requirements
- R1 · Relevance: illustrated, not measured (kNN 12/15, BM25 6/15 on-topic in top 5)
- R2 · Hybrid best on the paraphrase query, below kNN on the Vietnamese query
- R3 · Speed: p95 12 ms (hybrid), target 200 ms · đạt: {'bm25': True, 'knn': True, 'hybrid': True}
- R4 · Freshness: searchable after 0.49 s (median, max 0.64 s)
- R5 · Failover: 100 of 100 queries answered
