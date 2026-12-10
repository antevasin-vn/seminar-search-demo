"""Bước 7 · Bài mới tìm được sau bao lâu (slide 11, 23 chức năng 4, R4).

  python 07_freshness.py
Thêm một bài giả có từ khóa duy nhất (không dùng refresh=true), rồi tìm liên tục mỗi 50 ms
cho tới khi thấy. Lặp 5 lần, xóa bài thử sau khi đo.
"""
import time
import uuid

from common import INDEX, es_client, percentile, save_json


def main(rounds=5, timeout=30):
    es = es_client()
    interval = es.indices.get_settings(index=INDEX, name="index.refresh_interval",
                                       include_defaults=True)
    secs = []
    for i in range(rounds):
        token = "freshtest" + uuid.uuid4().hex[:10]
        doc_id = f"demo-{token}"
        es.search(index=INDEX, size=0, query={"match_all": {}})   # giữ index ở trạng thái "đang được tìm"
        t0 = time.perf_counter()
        es.index(index=INDEX, id=doc_id, document={
            "id": doc_id, "title": f"Demo paper {token}", "abstract": f"Freshness test {token}.",
            "primary_category": "cs.IR", "categories": ["cs.IR"], "year": 2026})
        found = None
        while time.perf_counter() - t0 < timeout:
            r = es.search(index=INDEX, size=1, query={"match": {"title": token}})
            if r["hits"]["total"]["value"] > 0:
                found = time.perf_counter() - t0
                break
            time.sleep(0.05)
        es.delete(index=INDEX, id=doc_id, refresh=True)
        print(f"lần {i + 1}: {'%.2f s' % found if found else 'không thấy trong %d s' % timeout}")
        if found:
            secs.append(found)
        time.sleep(1.5)
    out = {"rounds": rounds, "seconds": [round(s, 2) for s in secs],
           "median_s": round(percentile(secs, 50), 2) if secs else None,
           "max_s": round(max(secs), 2) if secs else None,
           "refresh_interval_setting": interval.body}
    save_json("07_freshness.json", out)


if __name__ == "__main__":
    main()
