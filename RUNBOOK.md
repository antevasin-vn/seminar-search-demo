# Runbook demo seminar "How Search Engines Scale" (macOS)

Bộ demo này tạo ra mọi số liệu còn trống trên slide 4, 23, 24, 25, 26.
Kết quả của từng bước nằm trong thư mục `results/`. Bước cuối gom tất cả vào `results/RESULTS.md`,
xếp theo đúng thứ tự ô trên slide.

Mọi lệnh bên dưới gõ trong ứng dụng **Terminal** (Cmd + Space, gõ "Terminal", Enter).
Gõ từng dòng một, nhấn Enter, đợi xong rồi mới gõ dòng tiếp.

---

## 0. Cài đặt (một lần)

**Cần có sẵn:**
1. **Docker Desktop**, bản đúng với chip máy (Apple hoặc Intel): docker.com/products/docker-desktop.
   Mở ứng dụng Docker, đợi chữ **Engine running**. Vào **Settings › Resources**, chỉnh **Memory ≥ 8 GB**,
   rồi bấm *Apply & restart*.
2. **Python 3.12** từ python.org/downloads/macos. Cài xong, bấm đúp **Install Certificates.command**
   trong cửa sổ Finder hiện ra.

**Copy folder `demo` ra khỏi Google Drive** để Drive không đồng bộ hàng GB dữ liệu sinh ra khi chạy:
trong Finder, kéo folder `demo` (Google Drive › My Drive › BK-MIS › 261_BigData › BTN › seminar)
thả vào thư mục Home. Kết quả là folder `~/demo`.

**Cài thư viện** (5–10 phút):
```bash
cd ~/demo
bash setup_mac.sh
```
Script tự kiểm tra Docker, tìm Python 3.12 (nếu máy chỉ có 3.9 của Apple thì vẫn thử nhưng sẽ cảnh báo),
tạo môi trường `.venv` và cài thư viện. Dòng cuối phải là **XONG**.

**Mỗi lần mở Terminal mới** để làm demo, gõ trước:
```bash
cd ~/demo && source .venv/bin/activate
```
Đầu dòng lệnh sẽ hiện `(.venv)`. Từ đây dùng lệnh `python` (không cần `python3`).

**Dữ liệu arXiv:** cần một trong hai nguồn sau, để ở đâu cũng được, ví dụ `~/data/`.
- Thư mục Parquet của mini-project (`librarian-bots/arxiv-metadata-snapshot`, 11 file). Nên dùng nguồn này
  cho cùng dữ liệu với mini-project, nhưng nhớ sửa tên nguồn ở slide 4.
- File JSON Kaggle `arxiv-metadata-oai-snapshot.json`, đúng như slide 4 đang ghi.

---

## 1. Khởi động cụm 3 node Elasticsearch
```bash
bash start_cluster.sh
```
Lần đầu Docker phải tải image (khoảng 1 GB). Script đợi tới khi cụm **XANH với 3 node** (es01, es02, es03).
- Muốn có Kibana để quay video bằng giao diện Dev Tools: `KIBANA=1 bash start_cluster.sh`,
  rồi mở http://localhost:5601/app/dev_tools#/console
- Máy chỉ có 8 GB RAM: `ES_HEAP=512m ES_MEM=1g bash start_cluster.sh`

---

## 2. Chạy các phép đo tự động (một lệnh)
```bash
bash run_measurements.sh ~/data/arxiv-parquet/
```
(thay bằng đường dẫn dữ liệu của bạn; với file JSON thì ghi đường dẫn tới file `.json`).
Mẹo: gõ `bash run_measurements.sh ` (có dấu cách), rồi **kéo thư mục/file dữ liệu từ Finder thả vào
Terminal**, đường dẫn sẽ tự điền.

Script chạy lần lượt các bước sau. Chạy lại thì bước 1 và 2a được bỏ qua nếu đã xong.

| Bước | Việc làm | Thời gian ước tính | Điền vào |
|---|---|---|---|
| 1 | Lọc 100K bài cs.* mới nhất | 5–15 phút | Slide 4 |
| 2a | Encode e5 (chip Apple dùng GPU) | 10–25 phút (Intel: 20–60) | Slide 25 |
| 2b–2d | Tạo index, so sánh refresh và dung lượng | 10–20 phút | Slide 25 |
| 6 | Độ trễ 100 truy vấn mỗi cách | 2–5 phút | Slide 25, R3 |
| 7 | Bài mới tìm được sau bao lâu | khoảng 30 giây | R4 |
| 4 | Tạo file gán nhãn `labels/pool.csv` | 1–2 phút | Slide 24 |

Nếu bước 2a báo lỗi liên quan đến `mps`, chạy riêng `python 02a_encode.py --device cpu`, rồi chạy lại lệnh trên.

Muốn chạy thử nhanh trước: `python 01_prepare_data.py --input <dữ liệu> --n 5000` và
`python 02a_encode.py`. Khi chạy thật thì xóa folder `data` trước để làm lại với 100K.

---

## 3. Thử tìm kiếm
```bash
python 03_search.py "machine unlearning"
python 03_search.py "make AI models forget training data"
python 03_search.py "học sâu cho ảnh y tế"
```
Kết quả hiện ba cột BM25, kNN và Hybrid cạnh nhau.

---

## 4. Gán nhãn (việc tay, 1–2 giờ)
1. Mở `~/demo/labels/pool.csv` bằng **Numbers** hoặc **Excel**. Mỗi dòng là một cặp truy vấn và bài báo,
   đã trộn thứ tự nên người gán không biết bài đến từ cách nào.
2. **Hai người** gán nhãn độc lập, điền vào cột `label_A` và `label_B`:
   **0** = không liên quan, **1** = liên quan một phần, **2** = rất liên quan.
3. Người thứ ba điền `label_final` ở những dòng hai nhãn khác nhau.
4. Lưu lại đúng tên `pool.csv`, định dạng **CSV**. Numbers: File › Export To › CSV, chọn Unicode (UTF-8).
5. Tính điểm:
   ```bash
   python 05_eval.py
   ```
   Nếu còn dòng thiếu nhãn cuối, script sẽ liệt kê các dòng đó.

Không kịp gán khoảng 300 dòng? Mở `04_pool.py`, đổi `depth=10` thành `depth=5`, chạy lại `python 04_pool.py`,
rồi ghi rõ là nDCG@5 trên slide.

---

## 5. Đo chịu lỗi: tắt một node (làm sau cùng)
```bash
python 08_failover.py
```
Script chạy 100 truy vấn, tự tắt es02 ở truy vấn thứ 20, ghi lại trạng thái cụm (vàng, rồi xanh), sau đó
tự bật es02 lại. Khi quay video, dùng `python 08_failover.py --manual`, rồi tự gõ `docker stop es02`
ở một cửa sổ Terminal khác khi script nhắc.

---

## 6. Gom kết quả
```bash
python 09_collect.py
open results/RESULTS.md
```
Gửi file `RESULTS.md` này để điền số vào slide 4, 24, 25, 26.

---

## Quay video demo (slide 23)
Mở hai cửa sổ: Terminal và Kibana Dev Tools (hoặc Terminal thứ hai). Lệnh có sẵn trong `demo_devtools.txt`.
1. **Search three ways:** `python 03_search.py "..."`.
2. **Explain a ranking:** `GET arxiv-demo/_explain/<id>` (slide 10).
3. **Analyze text:** `POST _analyze` (slide 6).
4. **New paper searchable:** `PUT arxiv-demo/_doc/demo-live-1`, rồi tìm ngay và sau khoảng 1 giây.
5. **Shards across nodes:** `GET _cat/shards/arxiv-demo?v` (slide 12).
6. **Node failure:** `python 08_failover.py --manual`.

## Đọc kết quả cho trung thực
- `took` là thời gian phía Elasticsearch, chưa gồm encode câu hỏi (ghi riêng ở slide 25).
- 3 node chạy trên một máy Mac, dùng chung CPU và ổ đĩa: kết quả cho thấy xu hướng, không phải số đo hệ thống thật.
- Nếu retriever `rrf` lỗi license, script tự gộp RRF trong Python (slide 21–22). `RESULTS.md` ghi rõ chế độ đã dùng.
- `08_failover.py` đặt tạm 10 giây chờ trước khi dựng lại replica (mặc định của Elasticsearch là 1 phút).

## Gặp lỗi thường gặp
| Lỗi | Cách xử lý |
|---|---|
| `command not found: docker` | Mở ứng dụng Docker Desktop, đợi Engine running |
| `Connection refused` ở cổng 9200 | Cụm chưa chạy: `bash start_cluster.sh` |
| Cụm mãi không xanh / container tự tắt | Docker thiếu RAM: tăng Memory trong Settings, hoặc dùng `ES_HEAP=512m ES_MEM=1g` |
| `No module named ...` | Quên `source .venv/bin/activate` |
| Lỗi SSL khi tải mô hình | Bấm đúp *Install Certificates.command* trong /Applications/Python 3.12 |

## Dọn dẹp
```bash
docker compose down        # dừng cụm, giữ dữ liệu
docker compose down -v     # dừng và xóa dữ liệu index
```
