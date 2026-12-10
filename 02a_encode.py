"""Bước 2a · Tạo embedding e5 cho tập thử (slide 17, 25: thời gian encode).

  python 02a_encode.py               (toàn bộ 100K: Mac chip Apple khoảng 10–25 phút, CPU 20–60 phút)
  python 02a_encode.py --limit 2000  (chạy thử nhanh)
"""
import argparse
import json
import time

import numpy as np

from common import EMB, EMB_IDS, MODEL_NAME, PAPERS, model, passage_text, read_jsonl, save_json


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--device", default="auto", help="auto | mps | cpu (nếu mps lỗi thì dùng --device cpu)")
    a = ap.parse_args()
    docs = list(read_jsonl(PAPERS))[: a.limit]
    texts = [passage_text(d) for d in docs]
    m = model(a.device)
    print(f"encode {len(docs):,} bài trên thiết bị: {m.device}")
    t0 = time.time()
    vecs = m.encode(texts, batch_size=a.batch_size, normalize_embeddings=True,
                    show_progress_bar=True, convert_to_numpy=True).astype("float32")
    sec = time.time() - t0
    np.save(EMB, vecs)
    EMB_IDS.write_text(json.dumps([d["id"] for d in docs]), encoding="utf-8")
    save_json("02a_encoding.json", {
        "model": MODEL_NAME, "papers": len(docs), "dims": int(vecs.shape[1]),
        "minutes": round(sec / 60, 2), "papers_per_s": round(len(docs) / sec, 1),
        "device": str(m.device),
    })


if __name__ == "__main__":
    main()
