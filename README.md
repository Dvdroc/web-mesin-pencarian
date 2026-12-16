# Web Mesin Pencari Makalah + Kuesioner Evaluasi A/B

Aplikasi web (Python / Flask) untuk mencari makalah ilmiah dan mengevaluasi hasil
pencarian lewat **kuesioner A/B minimal 20 responden**, mengikuti template dosen.

- **Daftar A** = TF-IDF cosine pada **abstrak** saja (baseline).
- **Daftar B** bisa dipilih: **Cosine Similarity, BM25F, atau BM25 Okapi** (default BM25F).
- Query memakai **WordNet synonym expansion** (dari `preprocessing.py`).
- Tiap judul hasil punya **link Google Scholar** (dataset NIPS tidak menyimpan URL).
- Jawaban **duplikat** (nama + query sama) otomatis diabaikan saat evaluasi.

---

## 1. Struktur file

| File / folder | Fungsi |
|---|---|
| `mesin_pencarian/webapp.py` | Server Flask: pencarian, kuesioner, evaluasi, simpan jawaban |
| `mesin_pencarian/webapp_engine.py` | Adapter engine: Daftar A (TF-IDF) & Daftar B (Cosine/BM25F/BM25 Okapi) |
| `templates/index.html` | Tampilan UI 3 tab (tanpa framework JS) |
| `mesin_pencarian/` | Engine IR: `preprocessing.py`, `cosine_similarity.py`, `bm25_okapi.py`, `bm25f.py`, `constant.py`, `main.py`, `windows_ui.py` |
| `data/eval_queries.json` | 5 topik/query uji (`Q01`–`Q05`) |
| `data/questionnaire_responses.csv` | Dibuat otomatis saat responden menyimpan jawaban (tidak di-commit) |
| `pyproject.toml` / `uv.lock` | Dependensi & versi terkunci |
| `requirements.txt` | Dependensi minimal (Flask) |

> File helper lokal (online/tunnel/status) **tidak di-commit** (ada di `.gitignore`).

---

## 2. Setup environment

Paling gampang pakai `uv`:

```powershell
uv sync
uv sync --all-groups   # opsional (dev/lint)
```

Atau pakai `.venv` yang sudah ada:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## 3. Jalankan web

Jalankan **dari folder root project** (penting, karena path dataset relatif):

```powershell
.venv\Scripts\python.exe mesin_pencarian\webapp.py
```

Buka **http://127.0.0.1:5000**.

Saat pertama kali dipakai, engine mengunduh dataset **NIPS Papers** dari Kaggle
(±141 MB) lalu menyiapkan `mesin_pencarian/data/processed_data.parquet` dan
`merged_data.parquet`. Butuh internet dan bisa beberapa menit; run berikutnya cepat.

---

## 4. Cara pakai (3 tab)

### Tab 1 — Pencarian Makalah
1. Ketik query (mis. `deep learning image classification`).
2. Pilih jumlah hasil (Top 5 / 10 / 20), klik **Cari**.
3. Hasil **Daftar A** (TF-IDF) dan **Daftar B** tampil berdampingan.
   **Daftar B bisa dipilih**: Cosine Similarity, BM25F, atau BM25 Okapi.
4. Klik judul untuk membuka **Google Scholar** (link pencarian makalah).

### Tab 2 — Kuesioner Evaluasi (20 responden)
1. Isi **Nama / NIM**.
2. Pilih **Topik / Query** (`Q01`–`Q05`).
3. Jawab **Q1** (frekuensi mencari) dan **Q2** (familiaritas topik).
4. Nilai **Daftar A** (6 pernyataan, skala `1–5` atau `TM`).
5. Pilih **Metode B** (Cosine Similarity / BM25F / BM25 Okapi).
6. Nilai **Daftar B** (6 pernyataan, skala `1–5` atau `TM`).
7. Jawab **Q5** (daftar mana yang lebih membantu) dan **Q6** (alasan, opsional).
8. Klik **Simpan Jawaban Kuesioner**. Progress bar menuju target 20 responden.

Tombol **Cetak / PDF** tersedia untuk versi cetak (2 halaman).

### Tab 3 — Hasil Evaluasi
Menampilkan: jumlah responden (jawaban unik), mean/SD, `% Setuju`, jumlah `TM`,
**Delta (B − A)**, uji **Wilcoxon**, distribusi preferensi, profil responden,
**perbandingan antar metode Daftar B** (Cosine/BM25F/BM25 Okapi), ringkasan per query,
dan alasan Q6. Tab ini **auto-refresh tiap 5 detik**.

---

## 5. Duplikat & penilaian

- Duplikat ditentukan dari **(nama responden + query_id)**: pengiriman pertama dipakai,
  sisanya diabaikan.
- Jumlah **responden = jumlah jawaban unik** (setelah duplikat dibuang).
- Nilai **`TM`** (Tidak dapat menilai) tidak dihitung ke mean, tetapi dicatat.
- Uji **Wilcoxon** memakai mean Likert per responden (butuh `scipy`).

---

## 6. Mengubah topik / query kuesioner

Edit `data/eval_queries.json`:

```json
{
  "query_id": "Q01",
  "query_text": "neural information retrieval ranking",
  "intent": "Mencari makalah tentang metode neural untuk pencarian dan perankingan."
}
```

`query_text` = kata kunci yang dicari; `intent` = penjelasan maksud untuk responden.

---

## 7. Data & hasil

- Korpus: NIPS Papers (`kagglehub`), disimpan di `mesin_pencarian/data/` (tidak di-commit).
- Jawaban: `data/questionnaire_responses.csv` (tidak di-commit; backup berkala).
- Unduh lewat web (set `ADMIN_KEY` dulu):

```powershell
$env:ADMIN_KEY="rahasia"; .venv\Scripts\python.exe mesin_pencarian\webapp.py
```

lalu buka `/admin/download/questionnaire?key=rahasia`.

Kolom CSV:
```
respondent_id, respondent_name, query_id, query_text, method_b, search_freq,
topic_familiarity, a_s1..a_s6, b_s1..b_s6, preference, reason, timestamp
```

---

## 8. Akses online (opsional)

Bisa dibagikan lewat **Cloudflare Quick Tunnel** (tanpa akun/hosting). Jalankan web,
lalu di terminal lain:

```powershell
tools\cloudflared.exe tunnel --url http://127.0.0.1:5000 --protocol http2 --edge-ip-version 4
```

Salin URL `https://xxxx.trycloudflare.com` yang muncul. Catatan:
- URL Quick Tunnel **sementara** dan berubah tiap dijalankan ulang.
- Biarkan proses web + tunnel tetap hidup selama responden mengisi.
- Data jawaban tetap tersimpan lokal.

Alternatif satu Wi-Fi (tanpa internet):

```powershell
$env:HOST="0.0.0.0"; .venv\Scripts\python.exe mesin_pencarian\webapp.py
```

Bagikan `http://<IP-LOKAL>:5000`.

---

## 9. Tampilan desktop (opsional)

```powershell
cd mesin_pencarian
uv run python main.py
```

---

## 10. Troubleshooting

| Masalah | Solusi |
|---|---|
| `ModuleNotFoundError: No module named 'flask'` | Jalankan `.venv\Scripts\python.exe mesin_pencarian\webapp.py` dari root project, bukan `py` global |
| `output_dir is not empty` saat unduh dataset | Unduhan parsial; jalankan ulang (preprocessing sudah `force_download`) |
| Hasil pencarian kosong | Pastikan `processed_data.parquet` & `merged_data.parquet` sudah ada |
| Cloudflare `status 429` | Batas sementara Quick Tunnel; tunggu beberapa menit lalu coba lagi |
| `DNS_PROBE_FINISHED_NXDOMAIN` | URL tunnel sudah mati / cache DNS. Pakai URL terbaru, `ipconfig /flushdns`, atau ganti DNS ke 1.1.1.1 |
| WordNet error | `download_nltk_data()` di `preprocessing.py` mengunduh punkt/punkt_tab/wordnet saat init |

---

## 11. Catatan desain

- Responden menilai **dua daftar** atas query yang sama; A = TF-IDF abstrak,
  B = metode yang dipilih (Cosine Similarity / BM25F / BM25 Okapi).
- Query memakai **WordNet synonym expansion** dari `preprocessing.py`.
- Kartu hasil punya micro-interactions (hover, fade-in, loading state) dan responsif di HP.
- Satu baris = satu jawaban; jumlah responden dihitung dari jawaban unik.
