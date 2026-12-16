"""Server web buat mesin pencari makalah + kuesioner evaluasi A/B.

Cara jalanin (dari folder root project):
    python mesin_pencarian/webapp.py
terus buka http://127.0.0.1:5000

Catatan metode:
- Daftar A = TF-IDF cosine (abstrak saja)
- Daftar B = bisa dipilih: Cosine Similarity / BM25F / BM25 Okapi
"""

from __future__ import annotations

import csv
import json
import os
import statistics
import threading
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path

from flask import Flask, Response, jsonify, render_template, request
from webapp_engine import get_engine

try:
    from scipy.stats import wilcoxon
except ImportError:  # scipy belum tentu ada, jadi jangan bikin server gagal start
    wilcoxon = None

# --- path & setting dasar ---
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
DATA_DIR = PROJECT_ROOT / "resources"
QUERIES_PATH = DATA_DIR / "eval_queries.json"
RESPONSES_PATH = DATA_DIR / "questionnaire_responses.csv"
TARGET_RESPONDENTS = 20

# opsi jawaban kuesioner, disamain sama template dari dosen
SEARCH_FREQ_OPTIONS = (
    "Tidak pernah",
    "Jarang",
    "Kadang-kadang",
    "Sering",
    "Sangat sering",
)
FAMILIARITY_OPTIONS = (
    "Belum familiar",
    "Sedikit familiar",
    "Cukup familiar",
    "Sangat familiar",
)
PREFERENCE_OPTIONS = (
    "Daftar A",
    "Daftar B",
    "Keduanya sama membantu",
    "Keduanya kurang membantu",
    "Tidak dapat menilai",
)
LIKERT_OPTIONS = ("1", "2", "3", "4", "5", "TM")

# metode yang bisa dipilih buat Daftar B
B_METHODS = {
    "cosine": "Cosine Similarity",
    "bm25f": "BM25F",
    "bm25_okapi": "BM25 Okapi",
}
DEFAULT_B_METHOD = "bm25f"

# 6 pernyataan yang dinilai responden buat tiap daftar
QUESTIONNAIRE_STATEMENTS = (
    ("s1", "Makalah pada peringkat pertama sesuai dengan maksud pencarian."),
    (
        "s2",
        "Sebagian besar makalah pada tiga peringkat teratas relevan dengan maksud pencarian.",
    ),
    ("s3", "Makalah yang paling relevan muncul lebih awal dalam daftar."),
    ("s4", "Saya menemukan makalah yang sesuai tanpa perlu melihat seluruh daftar."),
    ("s5", "Judul dan cuplikan abstrak membantu saya menilai relevansi makalah."),
    ("s6", "Secara keseluruhan, saya puas dengan hasil pada daftar ini."),
)

# urutan kolom waktu jawaban disimpan ke CSV
CSV_HEADER = [
    "respondent_id",
    "respondent_name",
    "query_id",
    "query_text",
    "method_b",
    "search_freq",
    "topic_familiarity",
    "a_s1",
    "a_s2",
    "a_s3",
    "a_s4",
    "a_s5",
    "a_s6",
    "b_s1",
    "b_s2",
    "b_s3",
    "b_s4",
    "b_s5",
    "b_s6",
    "preference",
    "reason",
    "timestamp",
]

app = Flask(__name__, template_folder=str(PROJECT_ROOT / "templates"))
app.secret_key = os.environ.get("SECRET_KEY", "dev-mesin-pencarian")

# lock ini penting biar nulis CSV gak tabrakan kalau ada beberapa responden sekaligus
_csv_lock = threading.Lock()
# hasil pencarian A/B di-cache per query biar gak bolak-balik hitung
_list_cache: dict[str, dict] = {}


# =========================== fungsi bantu ===========================
def load_queries() -> list[dict]:
    """Load user queries."""
    # baca daftar query dari JSON; kalau belum ada, balikin list kosong
    if QUERIES_PATH.exists():
        return json.loads(QUERIES_PATH.read_text(encoding="utf-8"))
    return []


def queries_by_id() -> dict[str, dict]:
    """Get user queries by id."""
    # index query biar gampang dicari berdasarkan query_id
    return {q["query_id"]: q for q in load_queries()}


def _read_rows() -> list[dict]:
    # baca semua baris jawaban dari CSV
    if not RESPONSES_PATH.exists() or RESPONSES_PATH.stat().st_size == 0:
        return []

    with RESPONSES_PATH.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _dedupe_rows(rows: list[dict]) -> list[dict]:
    """Buang duplikat: satu responden = satu jawaban per query.

    Key = (nama responden, query_id). Pengiriman pertama dipertahankan.
    """
    seen: set[tuple[str, str]] = set()
    unique: list[dict] = []

    for row in rows:
        key = (row["respondent_name"].strip().casefold(), row["query_id"].strip())
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)

    return unique


def count_respondents() -> int:
    """Cound user respondent."""
    # jumlah jawaban unik (duplikat sudah dibuang)
    return len(_dedupe_rows(_read_rows()))


def _next_respondent_id(rows: list[dict]) -> str:
    # ID tetap urut walau ada duplikat, biar gak tabrakan
    max_id = 0
    for row in rows:
        rid = (row.get("respondent_id") or "").strip()
        if rid.startswith("R") and rid[1:].isdigit():
            max_id = max(max_id, int(rid[1:]))
    return f"R{max_id + 1:03d}"


def compute_lists(query: dict, k: int = 5, b_method: str = DEFAULT_B_METHOD) -> dict:
    """Hitung top-k Daftar A & B buat satu query (hasilnya di-cache)."""
    query_id = query["query_id"]
    if b_method not in B_METHODS:
        b_method = DEFAULT_B_METHOD

    cache_key = (query_id, b_method)
    if cache_key in _list_cache:
        return _list_cache[cache_key]

    engine = get_engine()
    list_a = engine.search_a(query["query_text"], k=k)
    list_b = engine.search_b_method(query["query_text"], b_method, k=k)

    payload = {
        "query_id": query_id,
        "query_text": query["query_text"],
        "intent": query.get("intent", ""),
        "b_method": b_method,
        "list_a": list_a,
        "list_b": list_b,
        "engine_error": engine.error,
    }
    _list_cache[cache_key] = payload
    return payload


# =========================== hitung evaluasi ===========================
def _summarize_likert(values: list[str]) -> dict:
    # ringkas jawaban likert: rata-rata, sd, persen setuju, dan jumlah TM
    nums = [int(v) for v in values if v in ("1", "2", "3", "4", "5")]
    tm_count = sum(1 for v in values if v == "TM")

    if not nums:
        # semua jawaban TM / kosong
        return {"tm_count": tm_count, "mean": None, "sd": None, "agree_pct": None}

    sd_length = 2
    agree_pct = 4
    return {
        "tm_count": tm_count,
        "mean": round(sum(nums) / len(nums), 4),
        "sd": round(statistics.stdev(nums), 4) if len(nums) >= sd_length else 0.0,
        "agree_pct": round(100.0 * sum(1 for x in nums if x >= agree_pct) / len(nums), 2),
    }


def _distribution(values: list[str], options: tuple[str, ...]) -> list[dict]:
    # hitung frekuensi & persentase tiap opsi (dipakai buat Q1, Q2, Q5)
    counts = Counter(values)
    total = len(values) or 1
    return [
        {
            "label": opt,
            "count": counts[opt],
            "pct": round(100.0 * counts[opt] / total, 2),
        }
        for opt in options
    ]


def evaluate(path: Path) -> dict:  # noqa: PLR0915
    """Baca CSV jawaban terus rangkum jadi statistik buat dashboard."""
    empty = {
        "n_responses": 0,
        "n_respondents": 0,
        "n_duplicates_removed": 0,
        "meets_min_20": False,
        "overall": {
            "mean_a": None,
            "sd_a": None,
            "mean_b": None,
            "sd_b": None,
            "delta": None,
            "wilcoxon_p": None,
        },
        "statements": [],
        "preferences": _distribution([], PREFERENCE_OPTIONS),
        "profile": {
            "search_freq": _distribution([], SEARCH_FREQ_OPTIONS),
            "topic_familiarity": _distribution([], FAMILIARITY_OPTIONS),
        },
        "per_query": [],
        "per_method": [],
        "reasons": [],
    }

    # belum ada data -> balikin struktur kosong biar UI tetap aman
    if not path.exists() or path.stat().st_size == 0:
        return empty

    with path.open(encoding="utf-8-sig", newline="") as f:
        raw_rows = list(csv.DictReader(f))

    # Buang jawaban duplikat (nama + query sama); yang pertama dipakai.
    rows = _dedupe_rows(raw_rows)
    n_duplicates_removed = len(raw_rows) - len(rows)

    if not rows:
        return empty

    keys = [key for key, _ in QUESTIONNAIRE_STATEMENTS]

    # rangkum per pernyataan (A vs B)
    statements_summary = []
    for key, text in QUESTIONNAIRE_STATEMENTS:
        sa = _summarize_likert([r[f"a_{key}"].strip() for r in rows])
        sb = _summarize_likert([r[f"b_{key}"].strip() for r in rows])
        delta = (
            round(sb["mean"] - sa["mean"], 4)
            if sa["mean"] is not None and sb["mean"] is not None
            else None
        )
        statements_summary.append(
            {
                "key": key,
                "statement": text,
                "mean_a": sa["mean"],
                "sd_a": sa["sd"],
                "agree_pct_a": sa["agree_pct"],
                "tm_a": sa["tm_count"],
                "mean_b": sb["mean"],
                "sd_b": sb["sd"],
                "agree_pct_b": sb["agree_pct"],
                "tm_b": sb["tm_count"],
                "delta": delta,
            }
        )

    # kumpulin skor per baris responden + data buat uji Wilcoxon
    row_a_means: list[float] = []
    row_b_means: list[float] = []
    paired_a: list[float] = []
    paired_b: list[float] = []
    by_query: dict[str, list] = defaultdict(list)
    by_method: dict[str, list] = defaultdict(list)
    reasons = []

    for row in rows:
        a_nums = [
            int(row[f"a_{k}"]) for k in keys if row[f"a_{k}"].strip() in ("1", "2", "3", "4", "5")
        ]
        b_nums = [
            int(row[f"b_{k}"]) for k in keys if row[f"b_{k}"].strip() in ("1", "2", "3", "4", "5")
        ]

        a_mean = (sum(a_nums) / len(a_nums)) if a_nums else None
        b_mean = (sum(b_nums) / len(b_nums)) if b_nums else None

        if a_mean is not None:
            row_a_means.append(a_mean)
        if b_mean is not None:
            row_b_means.append(b_mean)
        if a_mean is not None and b_mean is not None:
            paired_a.append(a_mean)
            paired_b.append(b_mean)

        by_query[row["query_id"].strip()].append((row, a_mean, b_mean))
        method_key = (row.get("method_b") or "unknown").strip().lower()
        by_method[method_key].append((row, a_mean, b_mean))

        reason = (row.get("reason") or "").strip()
        if reason:
            reasons.append(
                {
                    "respondent_id": row["respondent_id"].strip(),
                    "query_id": row["query_id"].strip(),
                    "preference": row["preference"].strip(),
                    "reason": reason,
                }
            )

    mean_a = round(sum(row_a_means) / len(row_a_means), 4) if row_a_means else None
    mean_b = round(sum(row_b_means) / len(row_b_means), 4) if row_b_means else None
    overall_delta = round(mean_b - mean_a, 4) if mean_a is not None and mean_b is not None else None

    # uji Wilcoxon cuma bisa kalau ada >=2 pasangan & ada beda skor
    wilcoxon_p = None
    paired_a_length = 2
    b_a_totals = 1e-12
    if (
        wilcoxon is not None
        and len(paired_a) >= paired_a_length
        and any(abs(b - a) > b_a_totals for a, b in zip(paired_a, paired_b, strict=False))
    ):
        try:
            wilcoxon_p = round(float(wilcoxon(paired_b, paired_a).pvalue), 4)
        except ValueError:
            wilcoxon_p = None

    # ringkasan per query
    per_query = []
    for query_id in sorted(by_query):
        items = by_query[query_id]
        query_text = items[0][0]["query_text"].strip()
        qa = [a for _, a, _ in items if a is not None]
        qb = [b for _, _, b in items if b is not None]
        prefs = Counter(r["preference"].strip() for r, _, _ in items)

        per_query.append(
            {
                "query_id": query_id,
                "query_text": query_text,
                "n_responses": len(items),
                "mean_a": round(sum(qa) / len(qa), 4) if qa else None,
                "mean_b": round(sum(qb) / len(qb), 4) if qb else None,
                "pref_a": prefs["Daftar A"],
                "pref_b": prefs["Daftar B"],
                "pref_tie": prefs["Keduanya sama membantu"]
                + prefs["Keduanya kurang membantu"]
                + prefs["Tidak dapat menilai"],
            }
        )

    # perbandingan antar metode Daftar B (cosine / bm25f / bm25_okapi)
    per_method = []
    ordered_methods = list(B_METHODS.keys())
    for method_key in sorted(
        by_method, key=lambda m: ordered_methods.index(m) if m in ordered_methods else 999
    ):
        items = by_method[method_key]
        qa = [a for _, a, _ in items if a is not None]
        qb = [b for _, _, b in items if b is not None]
        prefs = Counter(r["preference"].strip() for r, _, _ in items)

        mean_b_method = round(sum(qb) / len(qb), 4) if qb else None
        mean_a_method = round(sum(qa) / len(qa), 4) if qa else None
        delta_method = (
            round(mean_b_method - mean_a_method, 4)
            if mean_b_method is not None and mean_a_method is not None
            else None
        )

        per_method.append(
            {
                "method": method_key,
                "label": B_METHODS.get(method_key, method_key),
                "n_responses": len(items),
                "mean_a": mean_a_method,
                "mean_b": mean_b_method,
                "delta": delta_method,
                "pref_a": prefs["Daftar A"],
                "pref_b": prefs["Daftar B"],
                "pref_tie": prefs["Keduanya sama membantu"]
                + prefs["Keduanya kurang membantu"]
                + prefs["Tidak dapat menilai"],
            }
        )

    # Di sini "responden" = "jawaban unik" (duplikat sudah dibuang).
    sd_length = 2
    return {
        "n_responses": len(rows),
        "n_respondents": len(rows),
        "n_duplicates_removed": n_duplicates_removed,
        "meets_min_20": len(rows) >= TARGET_RESPONDENTS,
        "overall": {
            "mean_a": mean_a,
            "sd_a": round(statistics.stdev(row_a_means), 4)
            if len(row_a_means) >= sd_length
            else 0.0,
            "mean_b": mean_b,
            "sd_b": round(statistics.stdev(row_b_means), 4)
            if len(row_b_means) >= sd_length
            else 0.0,
            "delta": overall_delta,
            "wilcoxon_p": wilcoxon_p,
        },
        "statements": statements_summary,
        "preferences": _distribution([r["preference"].strip() for r in rows], PREFERENCE_OPTIONS),
        "profile": {
            "search_freq": _distribution(
                [r["search_freq"].strip() for r in rows], SEARCH_FREQ_OPTIONS
            ),
            "topic_familiarity": _distribution(
                [r["topic_familiarity"].strip() for r in rows], FAMILIARITY_OPTIONS
            ),
        },
        "per_query": per_query,
        "per_method": per_method,
        "reasons": reasons,
    }


# =========================== route Flask ===========================
@app.get("/")
def index():
    """Get index html."""
    return render_template("index.html")


@app.get("/api/search")
def api_search():
    """Set search api."""
    query = request.args.get("q", "").strip()
    b_method = request.args.get("b", DEFAULT_B_METHOD).strip()
    if b_method not in B_METHODS:
        b_method = DEFAULT_B_METHOD

    try:
        k = max(1, min(50, int(request.args.get("k", "5"))))
    except ValueError:
        return jsonify({"error": "Parameter k tidak valid."}), 400

    engine = get_engine()
    list_a = engine.search_a(query, k=k) if query else []
    list_b = engine.search_b_method(query, b_method, k=k) if query else []

    return jsonify(
        {
            "query": query,
            "b_method": b_method,
            "count_a": len(list_a),
            "count_b": len(list_b),
            "list_a": list_a,
            "list_b": list_b,
            "engine_error": engine.error,
        }
    )


@app.get("/api/queries")
def api_queries():
    """Set api queries."""
    # metadata yang dibutuhin UI kuesioner
    return jsonify(
        {
            "queries": load_queries(),
            "statements": [list(item) for item in QUESTIONNAIRE_STATEMENTS],
            "options": {
                "search_freq": list(SEARCH_FREQ_OPTIONS),
                "topic_familiarity": list(FAMILIARITY_OPTIONS),
                "preference": list(PREFERENCE_OPTIONS),
                "likert": list(LIKERT_OPTIONS),
                "b_methods": B_METHODS,
                "default_b_method": DEFAULT_B_METHOD,
            },
            "n_respondents": count_respondents(),
            "target_respondents": TARGET_RESPONDENTS,
        }
    )


@app.get("/api/lists")
def api_lists():
    """Set api lists."""
    query_id = request.args.get("qid", "").strip()
    b_method = request.args.get("b", DEFAULT_B_METHOD).strip()
    if b_method not in B_METHODS:
        b_method = DEFAULT_B_METHOD

    query = queries_by_id().get(query_id)
    if not query:
        return jsonify({"error": "Query tidak ditemukan."}), 404

    payload = compute_lists(query, b_method=b_method)
    if payload.get("engine_error"):
        return jsonify({"error": payload["engine_error"], **payload}), 503

    return jsonify(payload)


@app.post("/api/questionnaire")
def api_questionnaire():
    """Set api questionare."""
    payload = request.get_json(silent=True) or {}

    name = str(payload.get("respondent_name", "")).strip()
    query_id = str(payload.get("query_id", "")).strip()
    method_b = str(payload.get("method_b", DEFAULT_B_METHOD)).strip()
    if method_b not in B_METHODS:
        method_b = DEFAULT_B_METHOD
    search_freq = str(payload.get("search_freq", "")).strip()
    familiarity = str(payload.get("topic_familiarity", "")).strip()
    preference = str(payload.get("preference", "")).strip()
    reason = " ".join(str(payload.get("reason", "")).split())
    a_ratings = payload.get("a_ratings") or {}
    b_ratings = payload.get("b_ratings") or {}

    # validasi input dasar dulu
    queries = queries_by_id()
    if (
        not name
        or query_id not in queries
        or search_freq not in SEARCH_FREQ_OPTIONS
        or familiarity not in FAMILIARITY_OPTIONS
        or preference not in PREFERENCE_OPTIONS
    ):
        return jsonify(
            {"error": "Lengkapi Nama/NIM, Topik, Profil Responden, dan Pilihan Daftar."}
        ), 400

    # semua skor likert wajib diisi (1-5 atau TM)
    keys = [key for key, _ in QUESTIONNAIRE_STATEMENTS]
    a_values = [str(a_ratings.get(k, "")).strip() for k in keys]
    b_values = [str(b_ratings.get(k, "")).strip() for k in keys]
    if any(v not in LIKERT_OPTIONS for v in (*a_values, *b_values)):
        return jsonify(
            {"error": "Semua pernyataan Daftar A dan Daftar B wajib diisi (1-5 atau TM)."}
        ), 400

    timestamp = datetime.now(UTC).isoformat(timespec="seconds")

    # tulis jawaban ke CSV (pakai lock biar aman kalau rame)
    with _csv_lock:
        RESPONSES_PATH.parent.mkdir(parents=True, exist_ok=True)
        respondent_id = _next_respondent_id(_read_rows())

        write_header = not RESPONSES_PATH.exists() or RESPONSES_PATH.stat().st_size == 0
        with RESPONSES_PATH.open("a", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            if write_header:
                writer.writerow(CSV_HEADER)
            writer.writerow(
                [
                    respondent_id,
                    name,
                    query_id,
                    queries[query_id]["query_text"],
                    method_b,
                    search_freq,
                    familiarity,
                    *a_values,
                    *b_values,
                    preference,
                    reason,
                    timestamp,
                ]
            )

        new_count = count_respondents()

    return jsonify({"status": "saved", "respondent_id": respondent_id, "n_respondents": new_count})


@app.get("/api/eval")
def api_eval():
    """Set api eveluation."""
    with _csv_lock:
        report = evaluate(RESPONSES_PATH)
    return jsonify(report)


@app.get("/admin/download/questionnaire")
def admin_download():
    """Download respond."""
    # endpoint download CSV, dilindungi ADMIN_KEY
    key = os.environ.get("ADMIN_KEY", "")
    if not key or request.args.get("key") != key:
        return Response("Forbidden", status=403)

    if not RESPONSES_PATH.exists():
        return Response("Belum ada data.", status=404)

    return Response(
        RESPONSES_PATH.read_text(encoding="utf-8-sig"),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=questionnaire_responses.csv"},
    )


@app.get("/health")
def health():
    """Check api healyh."""
    # dipakai buat ngecek engine udah siap atau belum
    engine = get_engine()
    ready = engine.init()
    return jsonify({"ready": ready, "engine_error": engine.error})


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    app.run(host=host, port=port, debug=False)
