"""Bước 8 · Tắt một node khi đang truy vấn (slide 15, 23 chức năng 6, 25, R5).

  python 08_failover.py              (script tự chạy docker stop es02 ở truy vấn thứ 20)
  python 08_failover.py --manual     (bạn tự gõ docker stop es02 khi script nhắc – hợp để quay video)

Đo: trạng thái cụm theo thời gian, số truy vấn trả lời được trên 100, thời gian xanh trở lại
khi es02 vẫn tắt (replica được dựng lại trên 2 node còn lại), và sau khi bật es02 lại.
Lưu ý: mặc định Elasticsearch chờ 1 phút (index.unassigned.node_left.delayed_timeout) trước khi
dựng lại replica. Script đặt tạm 10s cho demo nhanh, rồi trả về mặc định ở cuối.
"""
import argparse
import random
import subprocess
import time

from common import INDEX, PAPERS, es_client, read_jsonl, save_json
from search_lib import bm25


def health(es):
    try:
        return es.options(request_timeout=3).cluster.health()["status"]
    except Exception as e:
        return f"error:{type(e).__name__}"


def wait_green(es, t_ref, limit=600):
    while time.perf_counter() - t_ref < limit:
        if health(es) == "green":
            return round(time.perf_counter() - t_ref, 1)
        time.sleep(1)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--node", default="es02")
    ap.add_argument("--queries", type=int, default=100)
    ap.add_argument("--interval", type=float, default=0.3)
    ap.add_argument("--stop-at", type=int, default=20)
    ap.add_argument("--delayed-timeout", default="10s")
    ap.add_argument("--manual", action="store_true")
    ap.add_argument("--no-restart", action="store_true")
    a = ap.parse_args()
    if a.node == "es01":
        raise SystemExit("Script kết nối qua es01 (cổng 9200); hãy tắt es02 hoặc es03.")

    es = es_client()
    assert health(es) == "green", "Cụm chưa xanh, đợi rồi chạy lại"
    es.indices.put_settings(index=INDEX, settings={"index.unassigned.node_left.delayed_timeout": a.delayed_timeout})
    titles = random.Random(7).sample([d["title"] for d in read_jsonl(PAPERS)], a.queries)

    timeline, answered, errors, t_stop = [], 0, [], None
    t_start = time.perf_counter()
    for i, q in enumerate(titles, 1):
        if i == a.stop_at:
            if a.manual:
                input(f">>> Gõ 'docker stop {a.node}' ở cửa sổ khác, xong nhấn Enter …")
            else:
                print(f">>> docker stop {a.node}")
                subprocess.run(["docker", "stop", a.node], check=True, capture_output=True)
            t_stop = time.perf_counter()
        try:
            hits, _ = bm25(es.options(request_timeout=10), q, size=10)
            ok = len(hits) > 0
        except Exception as e:
            ok = False
            errors.append(f"q{i}: {type(e).__name__}")
        answered += ok
        st = health(es)
        timeline.append({"q": i, "t": round(time.perf_counter() - t_start, 1), "ok": ok, "health": st})
        print(f"q{i:>3}  {'OK ' if ok else 'ERR'}  health={st}")
        time.sleep(a.interval)

    statuses = [x["health"] for x in timeline if x["q"] >= a.stop_at]
    print("Chờ cụm xanh lại khi node vẫn tắt …")
    green_without = wait_green(es, t_stop)
    restart_green = None
    if not a.no_restart:
        print(f">>> docker start {a.node}")
        subprocess.run(["docker", "start", a.node], check=True, capture_output=True)
        t_restart = time.perf_counter()
        time.sleep(5)
        restart_green = wait_green(es, t_restart)
    es.indices.put_settings(index=INDEX, settings={"index.unassigned.node_left.delayed_timeout": None})

    out = {
        "node_stopped": a.node, "queries": a.queries, "answered": answered,
        "errors": errors[:20], "health_seen_after_stop": sorted(set(statuses)),
        "first_yellow_after_stop_s": next((round(x["t"] - (t_stop - t_start), 1) for x in timeline
                                           if x["q"] >= a.stop_at and x["health"] == "yellow"), None),
        "green_again_with_node_down_s": green_without,
        "green_after_restart_s": restart_green,
        "delayed_timeout_used": a.delayed_timeout, "timeline": timeline,
    }
    save_json("08_failover.json", out)
    print(f"\n{answered}/{a.queries} truy vấn trả lời được · trạng thái sau khi tắt: {out['health_seen_after_stop']}"
          f" · xanh lại sau {green_without} s (node vẫn tắt)")


if __name__ == "__main__":
    main()
