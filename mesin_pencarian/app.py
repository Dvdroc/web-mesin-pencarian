"""Web mesin pencari makalah + pengumpul relevance judgement. Python murni (Flask), tanpa JavaScript.

Jalankan lokal:  python app.py      lalu buka http://127.0.0.1:5000
Variabel lingkungan (opsional): SECRET_KEY, ADMIN_KEY, DATA_DIR (bawaan ./data)
"""

import csv
import hashlib
import hmac
import os
import random
import secrets
import threading
from datetime import datetime
from pathlib import Path

from flask import (
    Flask,
    abort,
    redirect,
    render_template_string,
    request,
    send_file,
    session,
    url_for,
)
from mesin import Mesin, load_corpus

BASE = Path(__file__).resolve().parent
DATA_DIR = BASE / "resources" / "data"
DATA_DIR.mkdir(exist_ok=True)
K_EVAL = 5
ADMIN_KEY = os.environ.get("ADMIN_KEY", "")  # kosong = halaman admin dimatikan
JUDGMENTS = DATA_DIR / "judgments.csv"
PREFS = DATA_DIR / "preferensi.csv"
LOCK = threading.Lock()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(16)

docs, IS_DEMO = load_corpus(DATA_DIR / "corpus.csv")
mesin = Mesin(docs)


def load_queries():
    with (BASE / "resources" / "queries.csv").open(
        encoding="utf-8-sig", newline=""
    ) as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:  # lewati query yang tidak menghasilkan apa-apa pada korpus ini
        if mesin.search(r["query"], K_EVAL, "tfidf") or mesin.search(
            r["query"], K_EVAL, "bm25f"
        ):
            out.append(r)
    return out


QUERIES = load_queries()
QUERY_BY_ID = {q["query_id"]: q for q in QUERIES}

CSS = """
body{font-family:system-ui,sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem;line-height:1.5;color:#1f2933}
h1{font-size:1.5rem} h2{font-size:1.15rem;margin-top:2rem}
.card{border:1px solid #d5dbe1;border-radius:8px;padding:.7rem 1rem;margin:.6rem 0}
.meta{color:#52606d;font-size:.9rem} .warn{background:#fff4d6;border:1px solid #e9c46a;padding:.5rem 1rem;border-radius:8px}
.err{background:#fde8e8;border:1px solid #e07a7a;padding:.5rem 1rem;border-radius:8px}
.ok{background:#e3f6e8;border:1px solid #7ac28f;padding:.5rem 1rem;border-radius:8px}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:1rem} @media(max-width:700px){.cols{grid-template-columns:1fr}}
input[type=text],select,textarea{padding:.4rem;font-size:1rem;max-width:100%} button{padding:.5rem 1.2rem;font-size:1rem;cursor:pointer}
nav a{margin-right:1rem} label.opt{margin-right:1rem;white-space:nowrap}
"""

BASE_HTML = """<!doctype html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{{ title }}</title>
<style>{{ css }}</style></head><body>
<nav><a href="{{ url_for('beranda') }}">Cari makalah</a><a href="{{ url_for('nilai_daftar') }}">Penilaian responden</a></nav>
{% if demo %}<p class="warn">Mode demo: korpus berisi 12 makalah sintetis, bukan data penelitian.</p>{% endif %}
{{ body|safe }}</body></html>"""


def page(title, template, **ctx):
    body = render_template_string(template, **ctx)
    return render_template_string(
        BASE_HTML, title=title, css=CSS, demo=IS_DEMO, body=body
    )


def csv_safe(text):
    text = (text or "").strip()
    return "'" + text if text[:1] in "=+-@" else text


def append_rows(path, header, rows):
    new = not path.exists()
    with path.open("a", encoding="utf-8-sig" if new else "utf-8", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(header)
        w.writerows(rows)


def view(doc_id, score=None):
    d = docs[doc_id - 1]
    return {
        "id": doc_id,
        "title": d["title"],
        "authors": d["authors"],
        "year": d["year"],
        "abstract": d["abstract"],
        "snippet": " ".join(d["abstract"].split())[:250],
        "score": score,
    }


# ---------- pencarian bebas ----------
HOME = """
<h1>Mesin pencari makalah</h1>
<p>Mencari di judul, penulis, tahun, dan abstrak sekaligus ({{ n }} makalah).</p>
<form method="get">
  <input type="text" name="q" value="{{ q }}" size="40" placeholder="mis. neural networks, hinton" autofocus>
  <select name="metode">
    <option value="bm25f" {{ 'selected' if metode == 'bm25f' }}>B · BM25F (bobot field)</option>
    <option value="tfidf" {{ 'selected' if metode == 'tfidf' }}>A · TF-IDF cosine</option>
  </select>
  <button>Cari</button>
</form>
{% if q %}
  {% if not hasil %}<p>Tidak ada hasil.</p>{% endif %}
  {% for r in hasil %}
    <div class="card"><b>{{ loop.index }}. {{ r.title }}</b>
      <div class="meta">{{ r.authors }} · {{ r.year }} · skor {{ '%.3f' % r.score }}</div>
      <div>{{ r.snippet }}</div>
      <details><summary>Abstrak lengkap</summary>{{ r.abstract }}</details></div>
  {% endfor %}
{% endif %}
"""


@app.route("/")
def beranda():
    q = request.args.get("q", "").strip()[:200]
    metode = request.args.get("metode", "bm25f")
    if metode not in ("tfidf", "bm25f"):
        metode = "bm25f"
    hasil = [view(i, s) for i, s in mesin.search(q, 10, metode)] if q else []
    return page(
        "Mesin pencari makalah", HOME, q=q, metode=metode, hasil=hasil, n=len(docs)
    )


# ---------- penilaian responden ----------
def selesai(rid):
    if not PREFS.exists():
        return set()
    with PREFS.open(encoding="utf-8-sig", newline="") as f:
        return {r["query_id"] for r in csv.DictReader(f) if r["respondent_id"] == rid}


LOGIN = """
<h1>Penilaian hasil pencarian</h1>
<p>Terima kasih sudah membantu. Anda akan menilai apakah makalah relevan dengan maksud pencarian,
lalu memilih daftar hasil yang lebih membantu. Satu query butuh sekitar 2 menit.</p>
{% if error %}<p class="err">{{ error }}</p>{% endif %}
<form method="post" action="{{ url_for('nilai_masuk') }}">
  <label>Nama atau NIM Anda: <input type="text" name="rid" maxlength="40" required></label>
  <button>Mulai</button>
</form>
"""

DAFTAR = """
<h1>Pilih query untuk dinilai</h1>
<p>Responden: <b>{{ rid }}</b> · selesai {{ done|length }} dari {{ queries|length }} query.
Disarankan menilai 3 sampai 5 query.</p>
{% if pesan %}<p class="ok">{{ pesan }}</p>{% endif %}
{% for q in queries %}
  <div class="card">{% if q.query_id in done %}✔ {% endif %}<b>{{ q.query }}</b>
    <div class="meta">{{ q.maksud }}</div>
    {% if q.query_id in done %}<span class="meta">sudah dinilai</span>
    {% else %}<a href="{{ url_for('nilai_query', qid=q.query_id) }}">Nilai query ini →</a>{% endif %}</div>
{% endfor %}
<p><a href="{{ url_for('nilai_keluar') }}">Ganti responden</a></p>
"""

FORM = """
<h1>Query: “{{ q.query }}”</h1>
<p><b>Maksud pencarian:</b> {{ q.maksud }}</p>
{% if error %}<p class="err">{{ error }}</p>{% endif %}
<form method="post">
<h2>1. Apakah makalah ini relevan dengan maksud pencarian?</h2>
{% for r in pool %}
  <div class="card"><b>{{ r.title }}</b>
    <div class="meta">{{ r.authors }} · {{ r.year }}</div>
    <div>{{ r.snippet }}</div>
    <details><summary>Abstrak lengkap</summary>{{ r.abstract }}</details>
    <label class="opt"><input type="radio" name="rel_{{ r.id }}" value="1" {{ 'checked' if sel.get('rel_' ~ r.id) == '1' }}> Relevan</label>
    <label class="opt"><input type="radio" name="rel_{{ r.id }}" value="0" {{ 'checked' if sel.get('rel_' ~ r.id) == '0' }}> Tidak relevan</label>
  </div>
{% endfor %}
<h2>2. Bandingkan dua daftar hasil</h2>
<p>Berikut urutan asli yang ditampilkan mesin untuk query ini.</p>
<div class="cols">
{% for nama, daftar in lists %}
  <div><h3>Daftar {{ nama }}</h3>
  {% for r in daftar %}<div class="card"><b>{{ loop.index }}. {{ r.title }}</b><div class="meta">{{ r.authors }} · {{ r.year }}</div></div>{% endfor %}
  {% if not daftar %}<p>Tidak ada hasil.</p>{% endif %}</div>
{% endfor %}
</div>
<p><b>Daftar mana yang lebih membantu Anda menemukan makalah yang sesuai?</b></p>
{% for val, label in [('A','Daftar A'),('B','Daftar B'),('sama','Keduanya sama membantu'),('kurang','Keduanya kurang membantu'),('TM','Tidak dapat menilai')] %}
  <label class="opt"><input type="radio" name="pref" value="{{ val }}" {{ 'checked' if sel.get('pref') == val }}> {{ label }}</label>
{% endfor %}
<p><label>Alasan (opsional):<br><textarea name="alasan" rows="3" cols="60" maxlength="500">{{ sel.get('alasan','') }}</textarea></label></p>
<button>Simpan penilaian</button>
</form>
"""


@app.route("/nilai")
def nilai_daftar():
    rid = session.get("rid")
    if not rid:
        return page("Penilaian", LOGIN, error=None)
    return page(
        "Pilih query",
        DAFTAR,
        rid=rid,
        queries=QUERIES,
        done=selesai(rid),
        pesan=request.args.get("pesan"),
    )


@app.route("/nilai/masuk", methods=["POST"])
def nilai_masuk():
    rid = csv_safe(" ".join(request.form.get("rid", "").split()))[:40]
    if not rid:
        return page("Penilaian", LOGIN, error="Isi nama atau NIM terlebih dahulu.")
    session["rid"] = rid
    return redirect(url_for("nilai_daftar"))


@app.route("/nilai/keluar")
def nilai_keluar():
    session.pop("rid", None)
    return redirect(url_for("nilai_daftar"))


def tampil_A_adalah(rid):
    """Penyeimbangan urutan: separuh responden melihat BM25F sebagai Daftar A."""
    return "bm25f" if int(hashlib.md5(rid.encode()).hexdigest(), 16) % 2 else "tfidf"


@app.route("/nilai/<qid>", methods=["GET", "POST"])
def nilai_query(qid):
    rid = session.get("rid")
    if not rid:
        return redirect(url_for("nilai_daftar"))
    q = QUERY_BY_ID.get(qid) or abort(404)
    if qid in selesai(rid):
        return redirect(url_for("nilai_daftar", pesan="Query itu sudah Anda nilai."))

    hasil = {m: mesin.search(q["query"], K_EVAL, m) for m in ("tfidf", "bm25f")}
    pool_ids = sorted({i for m in hasil.values() for i, _ in m})
    random.Random(f"{rid}|{qid}").shuffle(
        pool_ids
    )  # urutan acak, stabil untuk responden yang sama
    pool = [view(i) for i in pool_ids]
    kiri = tampil_A_adalah(rid)
    kanan = "tfidf" if kiri == "bm25f" else "bm25f"
    lists = [
        ("A", [view(i) for i, _ in hasil[kiri]]),
        ("B", [view(i) for i, _ in hasil[kanan]]),
    ]

    error, sel = None, {}
    if request.method == "POST":
        sel = request.form.to_dict()
        if any(sel.get(f"rel_{i}") not in ("0", "1") for i in pool_ids):
            error = "Masih ada makalah yang belum dinilai."
        elif sel.get("pref") not in ("A", "B", "sama", "kurang", "TM"):
            error = "Pilih daftar yang lebih membantu."
        else:
            pilihan = sel["pref"]
            if pilihan in (
                "A",
                "B",
            ):  # simpan dengan pemetaan tetap: A = TF-IDF, B = BM25F
                dipilih = kiri if pilihan == "A" else kanan
                pilihan = "A" if dipilih == "tfidf" else "B"
            waktu = datetime.now().isoformat(timespec="seconds")
            with LOCK:
                if qid in selesai(rid):
                    return redirect(
                        url_for("nilai_daftar", pesan="Query itu sudah Anda nilai.")
                    )
                append_rows(
                    JUDGMENTS,
                    ["respondent_id", "query_id", "doc_id", "relevance"],
                    [(rid, qid, i, sel[f"rel_{i}"]) for i in pool_ids],
                )
                append_rows(
                    PREFS,
                    [
                        "respondent_id",
                        "query_id",
                        "preference",
                        "tampil_sebagai_A",
                        "alasan",
                        "waktu",
                    ],
                    [
                        (
                            rid,
                            qid,
                            pilihan,
                            kiri,
                            csv_safe(sel.get("alasan", ""))[:500],
                            waktu,
                        )
                    ],
                )
            return redirect(
                url_for("nilai_daftar", pesan="Penilaian tersimpan. Terima kasih!")
            )
    return page("Nilai query", FORM, q=q, pool=pool, lists=lists, error=error, sel=sel)


# ---------- admin ----------
def cek_admin():
    key = request.args.get("key", "")
    if not ADMIN_KEY or not hmac.compare_digest(key.encode(), ADMIN_KEY.encode()):
        abort(404)


@app.route("/admin/unduh/<nama>")
def admin_unduh(nama):
    cek_admin()
    path = {"judgments": JUDGMENTS, "preferensi": PREFS}.get(nama) or abort(404)
    if not path.exists():
        abort(404)
    return send_file(path, as_attachment=True, download_name=path.name)


@app.route("/admin/rekap")
def admin_rekap():
    cek_admin()
    rids = set()
    if JUDGMENTS.exists():
        with JUDGMENTS.open(encoding="utf-8-sig", newline="") as f:
            rids = {r["respondent_id"] for r in csv.DictReader(f)}
    return page(
        "Rekap",
        "<h1>Rekap</h1><p>Responden yang sudah menyimpan penilaian: <b>{{ n }}</b> (target minimal 20).</p>",
        n=len(rids),
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
