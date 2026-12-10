#!/usr/bin/env bash
# Khởi động cụm 3 node và đợi tới khi xanh:   bash start_cluster.sh
# Muốn có Kibana (giao diện Dev Tools ở http://localhost:5601):   KIBANA=1 bash start_cluster.sh
set -e
cd "$(dirname "$0")"
if [ "${KIBANA:-0}" = "1" ]; then docker compose --profile kibana up -d; else docker compose up -d; fi
echo "Đang đợi Elasticsearch khởi động (lần đầu phải tải image ~1 GB, có thể mất vài phút)…"
for i in $(seq 1 120); do
  st=$(curl -s "http://localhost:9200/_cluster/health" | sed -n 's/.*"status":"\([a-z]*\)".*/\1/p')
  n=$(curl -s "http://localhost:9200/_cluster/health" | sed -n 's/.*"number_of_nodes":\([0-9]*\).*/\1/p')
  if [ "$st" = "green" ] && [ "$n" = "3" ]; then
    echo "Cụm XANH với 3 node:"; curl -s "http://localhost:9200/_cat/nodes?v&h=name,node.role,master,heap.percent"; exit 0
  fi
  printf "."; sleep 5
done
echo; echo "[X] Sau 10 phút cụm vẫn chưa xanh. Xem lỗi: docker compose logs es01 | tail -50"; exit 1
