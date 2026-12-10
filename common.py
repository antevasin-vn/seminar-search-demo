"""Cấu hình chung cho mọi script demo."""
import json
import math
import os
import re
import warnings

# Python cài sẵn của macOS dùng LibreSSL → urllib3 cảnh báo NotOpenSSLWarning; không ảnh hưởng kết quả.
warnings.filterwarnings("ignore", message=".*OpenSSL.*")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
from pathlib import Path

ES_URL = os.getenv("ES_URL", "http://localhost:9200")
INDEX = os.getenv("INDEX", "arxiv-demo")
MODEL_NAME = os.getenv("MODEL_NAME", "intfloat/multilingual-e5-small")
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"
LABELS = ROOT / "labels"
for _d in (DATA, RESULTS, LABELS):
    _d.mkdir(exist_ok=True)

PAPERS = DATA / "papers_100k.jsonl"
EMB = DATA / "emb_100k.npy"
EMB_IDS = DATA / "emb_100k_ids.json"
SOURCE_FIELDS = ["id", "title", "year", "primary_category"]
BM25_FIELDS = ["title^2", "abstract"]


def es_client():
    from elasticsearch import Elasticsearch
    return Elasticsearch(ES_URL, request_timeout=120, retry_on_timeout=True, max_retries=3)


_model = None


def pick_device(prefer=None):
    """auto: chip Apple → mps (GPU), máy có NVIDIA → cuda, còn lại → cpu."""
    prefer = prefer or os.getenv("DEVICE", "auto")
    if prefer != "auto":
        return prefer
    try:
        import torch
        if torch.backends.mps.is_available():
            return "mps"
        if torch.cuda.is_available():
            return "cuda"
    except Exception:
        pass
    return "cpu"


def model(device=None):
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(MODEL_NAME, device=pick_device(device))
    return _model


def passage_text(d):
    return "passage: " + d["title"] + ". " + d["abstract"]


def encode_query(q):
    return model().encode("query: " + q, normalize_embeddings=True).tolist()


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def save_json(name, obj):
    p = RESULTS / name
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"→ đã lưu {p}")
    return p


def load_json(name, default=None):
    p = RESULTS / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def percentile(values, q):
    """Percentile kiểu nearest-rank (q trong 0..100)."""
    if not values:
        return None
    s = sorted(values)
    k = max(0, min(len(s) - 1, math.ceil(q / 100 * len(s)) - 1))
    return s[k]


def short(text, n=70):
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= n else text[: n - 1] + "…"
