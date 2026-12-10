#!/usr/bin/env bash
# Chạy liền các bước đo (trừ gán nhãn và tắt node):
#   bash run_measurements.sh ~/data/arxiv-parquet/          (hoặc đường dẫn file JSON Kaggle)
# Nếu dữ liệu đã chuẩn bị/encode rồi, script tự bỏ qua bước đó.
set -e
cd "$(dirname "$0")"
source .venv/bin/activate
IN="${1:-}"

if [ ! -f data/papers_100k.jsonl ]; then
  [ -z "$IN" ] && { echo "Cần đường dẫn dữ liệu: bash run_measurements.sh <thư mục Parquet hoặc file JSON>"; exit 1; }
  echo "== Bước 1: chuẩn bị 100K bài"; python 01_prepare_data.py --input "$IN"
fi
if [ ! -f data/emb_100k.npy ]; then
  echo "== Bước 2a: encode e5"; python 02a_encode.py
fi
echo "== Bước 2b: index chính (tắt refresh khi nạp)";   python 02b_index.py --index arxiv-demo --refresh -1
echo "== Bước 2c: so sánh refresh 1 s";                python 02b_index.py --index bench-refresh-1s --refresh 1s --delete-after
echo "== Bước 2d: so sánh index không có vector";      python 02b_index.py --index bench-text-only --refresh -1 --no-vectors --delete-after
echo "== Bước 6: đo độ trễ";                           python 06_latency.py
echo "== Bước 7: bài mới tìm được sau bao lâu";        python 07_freshness.py
echo "== Bước 4: tạo file gán nhãn";                   python 04_pool.py
python 09_collect.py > /dev/null
echo
echo "XONG phần đo tự động. Việc còn lại:"
echo "  1. Gán nhãn labels/pool.csv (xem RUNBOOK mục 4), rồi: python 05_eval.py"
echo "  2. Tắt node để đo chịu lỗi:                         python 08_failover.py"
echo "  3. Gom kết quả:                                     python 09_collect.py   → results/RESULTS.md"
