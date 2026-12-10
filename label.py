"""Công cụ gán nhãn trong Terminal cho slide 24 (nDCG@10).

  python label.py A        người A chấm (không thấy nhãn của B)
  python label.py B        người B chấm (không thấy nhãn của A)
  python label.py C        người C xử lý những cặp A và B chấm khác nhau
  python label.py status   xem tiến độ

Mỗi câu trả lời được lưu ngay vào labels/pool.csv: có thể dừng (gõ q) rồi chạy lại để làm tiếp.
Phím: 0 / 1 / 2 = nhãn · b = quay lại cặp trước · s = bỏ qua tạm · q = lưu và thoát
"""
import csv
import os
import shutil
import sys
import textwrap
from pathlib import Path

POOL = Path(__file__).resolve().parent / "labels" / "pool.csv"
B, DIM, CYAN, YEL, GRN, RST = "\033[1m", "\033[2m", "\033[36m", "\033[33m", "\033[32m", "\033[0m"
SCALE = (f"{B}2{RST} = đúng chủ đề   {B}1{RST} = liên quan một phần   {B}0{RST} = không liên quan"
         f"   {DIM}(b = quay lại · s = bỏ qua · q = lưu & thoát){RST}")
TYPE_VI = {"exact": "từ khóa chính xác", "paraphrase": "diễn đạt khác từ vựng",
           "vietnamese": "tiếng Việt – chấm theo Ý NGHĨA so với bài tiếng Anh"}


def load():
    if not POOL.exists():
        sys.exit(f"Không thấy {POOL}. Chạy trước: python 04_pool.py")
    with open(POOL, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        rows = list(r)
        return rows, r.fieldnames


def save(rows, fields):
    tmp = POOL.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, POOL)


def backup_once():
    bak = POOL.with_name("pool_backup_truoc_khi_gan.csv")
    if not bak.exists():
        shutil.copy(POOL, bak)


def filled(v):
    return str(v).strip() in ("0", "1", "2")


def disagree(r):
    return filled(r["label_A"]) and filled(r["label_B"]) and r["label_A"].strip() != r["label_B"].strip()


def status(rows):
    n = len(rows)
    a = sum(filled(r["label_A"]) for r in rows)
    b = sum(filled(r["label_B"]) for r in rows)
    dis = [r for r in rows if disagree(r)]
    c_done = sum(filled(r["label_final"]) for r in dis)
    print(f"\nTổng {n} cặp · A đã chấm {a}/{n} · B đã chấm {b}/{n} · "
          f"lệch nhau {len(dis)} (C đã xử lý {c_done}/{len(dis)})")
    if a == n and b == n and c_done == len(dis):
        print(f"{GRN}Đã đủ nhãn. Chạy: python 05_eval.py rồi python 09_collect.py{RST}")
    return a, b, len(dis), c_done


def show(r, i, total, who, extra=""):
    width = min(shutil.get_terminal_size((100, 30)).columns, 110) - 2
    os.system("clear")
    print(f"{DIM}Người {who} · cặp {i}/{total} · truy vấn {r['qid']} ({TYPE_VI.get(r['type'], r['type'])}){RST}\n")
    print(f"{CYAN}{B}CÂU HỎI:{RST} {B}{r['query']}{RST}\n")
    print(f"{YEL}{B}BÀI BÁO:{RST} {B}{r['title']}{RST}  {DIM}[{r['doc_id']}]{RST}\n")
    print(textwrap.fill(r.get("abstract", ""), width=width, initial_indent="  ", subsequent_indent="  "))
    if extra:
        print("\n" + extra)
    print("\n" + SCALE)


def ask():
    while True:
        try:
            k = input(f"{B}Nhãn > {RST}").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return "q"
        if k in ("0", "1", "2", "b", "s", "q"):
            return k
        print("  Gõ 0, 1, 2 (hoặc b, s, q) rồi nhấn Enter.")


def run(who):
    rows, fields = load()
    backup_once()
    col = {"A": "label_A", "B": "label_B", "C": "label_final"}[who]
    if who == "C":
        todo = [i for i, r in enumerate(rows) if disagree(r) and not filled(r["label_final"])]
        missing = sum(1 for r in rows if not (filled(r["label_A"]) and filled(r["label_B"])))
        if missing:
            print(f"{YEL}Lưu ý: còn {missing} cặp A hoặc B chưa chấm; C nên làm sau khi A và B xong.{RST}")
    else:
        todo = [i for i, r in enumerate(rows) if not filled(r[col])]
    if not todo:
        print(f"{GRN}Người {who} không còn cặp nào cần chấm.{RST}")
        status(rows)
        return
    total = len(todo)
    pos, history, skipped = 0, [], []
    while pos < len(todo):
        idx = todo[pos]
        r = rows[idx]
        extra = ""
        if who == "C":
            extra = f"{B}A chấm {r['label_A']} · B chấm {r['label_B']}{RST} → chọn nhãn cuối"
        show(r, pos + 1, total, who, extra)
        k = ask()
        if k == "q":
            break
        if k == "b":
            if history:
                prev = history.pop()
                rows[todo[prev]][col] = ""
                save(rows, fields)
                pos = prev
            continue
        if k == "s":
            skipped.append(idx)
            pos += 1
            continue
        r[col] = k
        save(rows, fields)
        history.append(pos)
        pos += 1
    os.system("clear")
    print(f"Đã lưu vào {POOL}")
    if skipped:
        print(f"{YEL}{len(skipped)} cặp bị bỏ qua; chạy lại 'python label.py {who}' để chấm nốt.{RST}")
    status(rows)


def main():
    who = (sys.argv[1] if len(sys.argv) > 1 else "").strip().upper()
    if who == "STATUS":
        status(load()[0])
    elif who in ("A", "B", "C"):
        run(who)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
