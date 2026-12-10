"""Bước 5 · Tính nDCG@10 từ nhãn đã gán (slide 24, R1–R2 ở slide 26).

  python 05_eval.py
Đọc results/04_runs.json và labels/pool.csv. Nhãn cuối = label_final nếu có, nếu không thì
label_A khi hai người cùng nhãn. Cặp lệch mà chưa có label_final sẽ được liệt kê để xử lý.
"""
import csv
import math
from collections import defaultdict

from common import LABELS, load_json, save_json

METHODS = ["bm25", "knn", "hybrid"]
TYPES = ["exact", "paraphrase", "vietnamese"]
TYPE_NAME = {"exact": "Exact term", "paraphrase": "Paraphrase", "vietnamese": "Vietnamese"}


def dcg(rels):
    return sum((2 ** r - 1) / math.log2(i + 1) for i, r in enumerate(rels, 1))


def ndcg_at(ranking, qrels, k=10):
    ideal = dcg(sorted(qrels.values(), reverse=True)[:k])
    return dcg([qrels.get(d, 0) for d in ranking[:k]]) / ideal if ideal > 0 else 0.0


def cohen_kappa(a, b, labels=(0, 1, 2)):
    n = len(a)
    if n == 0:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(l) / n) * (b.count(l) / n) for l in labels)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def load_qrels(path):
    qrels, unresolved, A, B = defaultdict(dict), [], [], []
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        la, lb, lf = (r.get(k, "").strip() for k in ("label_A", "label_B", "label_final"))
        if la != "" and lb != "":
            A.append(int(la)); B.append(int(lb))
        if lf != "":
            lab = int(lf)
        elif la != "" and la == lb:
            lab = int(la)
        else:
            unresolved.append((r["qid"], r["doc_id"], la, lb))
            continue
        qrels[r["qid"]][r["doc_id"]] = lab
    return qrels, unresolved, A, B


def main():
    runs = load_json("04_runs.json")
    meta = runs.pop("_meta", {})
    k = int(meta.get("depth", 10))
    qrels, unresolved, A, B = load_qrels(LABELS / "pool.csv")
    if unresolved:
        print(f"[!] {len(unresolved)} cặp chưa có nhãn cuối (hai người lệch hoặc còn trống), ví dụ:")
        for u in unresolved[:10]:
            print("   ", u)
        print("    → điền label_final rồi chạy lại. Các cặp này tạm tính là 0.")
    per_q = {}
    for qid, run in runs.items():
        per_q[qid] = {"type": run["type"], "query": run["query"],
                      **{m: round(ndcg_at(run[m], qrels.get(qid, {}), k), 4) for m in METHODS}}
    table = {}
    for t in TYPES:
        qs = [v for v in per_q.values() if v["type"] == t]
        table[t] = {m: round(sum(q[m] for q in qs) / len(qs), 3) if qs else None for m in METHODS}
    table["all"] = {m: round(sum(q[m] for q in per_q.values()) / len(per_q), 3) for m in METHODS}
    hybrid_worst = sum(1 for t in TYPES if table[t]["hybrid"] is not None
                       and table[t]["hybrid"] < min(table[t]["bm25"], table[t]["knn"]))
    best_all = max(METHODS, key=lambda m: table["all"][m])
    out = {"k": k, "n_queries": len(per_q), "per_query": per_q, "slide24_table": table,
           "slide26": {"R1_best_ndcg": table["all"][best_all], "R1_best_method": best_all,
                       "R2_hybrid_worst_on_types": hybrid_worst},
           "annotator_agreement": {"pairs_labelled_by_both": len(A),
                                   "raw_agreement": round(sum(x == y for x, y in zip(A, B)) / len(A), 3) if A else None,
                                   "cohen_kappa": round(cohen_kappa(A, B), 3) if A else None},
           "unresolved_pairs": len(unresolved), "hybrid_mode": meta.get("hybrid_mode")}
    save_json("05_relevance.json", out)
    print(f"\nnDCG@{k:<9}BM25    kNN   Hybrid")
    for t in TYPES + ["all"]:
        row = table[t]
        name = TYPE_NAME.get(t, f"All {len(per_q)} queries")
        print(f"{name:<14}" + "".join(f"{row[m]:>7.3f}" if row[m] is not None else "     –" for m in METHODS))
    print(f"\nHybrid tệ nhất ở {hybrid_worst}/3 loại · kappa = {out['annotator_agreement']['cohen_kappa']}")


if __name__ == "__main__":
    main()
