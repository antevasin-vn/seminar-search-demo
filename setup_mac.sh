#!/usr/bin/env bash
# Cài môi trường Python cho demo (chạy MỘT lần):   bash setup_mac.sh
set -e
cd "$(dirname "$0")"

echo "== 1. Kiểm tra Docker"
if ! command -v docker >/dev/null 2>&1; then
  echo "   [X] Chưa có Docker. Cài Docker Desktop: https://www.docker.com/products/docker-desktop/"; exit 1
fi
if ! docker info >/dev/null 2>&1; then
  echo "   [X] Docker đã cài nhưng chưa chạy. Mở ứng dụng Docker, đợi 'Engine running' rồi chạy lại."; exit 1
fi
echo "   OK: $(docker --version)"

echo "== 2. Chọn Python"
PY=""
for c in python3.12 python3.13 python3.11 python3.10 python3; do
  if command -v "$c" >/dev/null 2>&1; then PY="$c"; break; fi
done
[ -z "$PY" ] && { echo "   [X] Chưa có Python. Cài Python 3.12 từ https://www.python.org/downloads/macos/"; exit 1; }
VER=$("$PY" -c 'import sys; print("%d.%d" % sys.version_info[:2])')
echo "   Dùng $PY (Python $VER)"
if [ "$VER" = "3.9" ] || [ "$VER" = "3.8" ]; then
  echo "   [!] Python $VER đã cũ; nên cài Python 3.12. Vẫn thử tiếp…"
fi

echo "== 3. Tạo môi trường .venv và cài thư viện (5–10 phút)"
if [ -d .venv ]; then
  OLD=$(.venv/bin/python -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null || echo "?")
  if [ "$OLD" != "$VER" ]; then echo "   .venv cũ dùng Python $OLD → tạo lại"; rm -rf .venv; fi
fi
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/python -m pip install --upgrade pip -q
.venv/bin/python -m pip install -r requirements.txt

echo "== 4. Kiểm tra thư viện"
.venv/bin/python - <<'PYEOF'
import elasticsearch, sentence_transformers, numpy, pyarrow, torch
print("   elasticsearch", elasticsearch.__versionstr__, "· sentence-transformers", sentence_transformers.__version__)
dev = "mps (GPU chip Apple)" if torch.backends.mps.is_available() else "cpu"
print("   thiết bị encode:", dev)
PYEOF

echo
echo "XONG. Mỗi lần mở Terminal mới, gõ:"
echo "   cd $(pwd) && source .venv/bin/activate"
