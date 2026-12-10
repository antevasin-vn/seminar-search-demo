# Seminar demo: How Search Engines Scale (Elasticsearch)

Demo and measurements for the Big Data seminar (HCMUT, topic #8: Search Engine) by
Nguyễn Ngọc Anh · Hồ Vũ Thuận · Lưu Thị Thu.

A 3-node Elasticsearch 8.15 cluster on one laptop indexes the 100,000 newest computer-science
papers from the arXiv metadata snapshot, then measures what the slides claim: BM25, kNN (HNSW)
and hybrid (RRF) retrieval, refresh, index size, query latency and node failure.

Related mini-project (full 3.2M-paper system): https://github.com/nanangn57/academic-paper-search ·
live demo: https://main.d308dqxb724cr5.amplifyapp.com/

## Results (MacBook, Apple GPU, Docker Desktop)

| Measure | Result |
|---|---|
| Data | 3,224,635 records → 842,828 cs.* (primary) → 841,270 after dropping withdrawn/empty → test set 100,000 (14 Apr – 22 Oct 2026) |
| Encoding (multilingual-e5-small, 384 dims) | 13.7 min for 100K papers on the Apple GPU (mps); 8.4 ms per query (p50) |
| Bulk load, 100K papers with int8 HNSW vectors | refresh 1 s: 39.0 s · refresh off: 62.7 s (refresh 1 s leaves unmerged segments: 1.18 vs 0.98 GB right after loading) |
| Index size (primaries) | text only 0.15 GB · text + int8 vectors 0.93 GB after force merge |
| Query latency, `took`, 100 queries | p50 / p95: BM25 5 / 10 ms · kNN 3 / 7 ms · hybrid (rrf retriever) 7 / 12 ms |
| Freshness | new paper searchable after 0.49 s (median of 5) |
| Node failure (es02 stopped) | 100 of 100 queries answered; yellow at once, green again after 26.7 s (delayed_timeout set to 10 s) |
| Relevance (illustration, not a benchmark) | on-topic papers in top 5, one query per type: BM25 6/15 · kNN 12/15 · hybrid 11/15 |

Raw outputs are in `results/` (`RESULTS.md`, one JSON per step, `examples.txt`).

## Run it (macOS)

Needs Docker Desktop (≥ 8 GB memory) and Python 3.10+ (3.9 works).

```bash
bash setup_mac.sh                      # virtual env + libraries
bash start_cluster.sh                  # 3-node cluster, waits for green
source .venv/bin/activate
python -c "from huggingface_hub import snapshot_download as s; s('librarian-bots/arxiv-metadata-snapshot', repo_type='dataset', local_dir='../data/arxiv-parquet', allow_patterns=['*.parquet'])"
bash run_measurements.sh ../data/arxiv-parquet/data
python 03_search.py "make AI models forget training data"
python 08_failover.py
python 09_collect.py                   # → results/RESULTS.md
```

Step-by-step guide in Vietnamese: `RUNBOOK.md`. Kibana Dev Tools commands for the live demo: `demo_devtools.txt`.

## Files

| File | Step |
|---|---|
| `docker-compose.yml` | 3-node cluster (+ optional Kibana) |
| `01_prepare_data.py` | filter the snapshot to the 100K newest cs.* papers |
| `02a_encode.py`, `02b_index.py` | e5 embeddings; index with mapping, bulk load, size |
| `03_search.py`, `search_lib.py` | BM25, kNN, hybrid (rrf retriever or app-side RRF) side by side |
| `04_pool.py`, `label.py`, `05_eval.py` | pooling, terminal labelling tool, nDCG@k |
| `06_latency.py`, `07_freshness.py`, `08_failover.py` | latency, refresh, node failure |
| `09_collect.py` | gather results by slide |

Data is not stored here: `01_prepare_data.py` reads the Parquet snapshot (CC0) downloaded as above.
