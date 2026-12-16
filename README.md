# Web Mesin Pencari Makalah + Kuesioner Evaluasi A/B

Aplikasi web (Python / Flask) untuk mencari makalah ilmiah dan mengevaluasi hasil
pencarian lewat **kuesioner A/B minimal 20 responden**, mengikuti template dosen.

- **Daftar A** = TF-IDF cosine pada **abstrak** saja (baseline).
- **Daftar B** bisa dipilih: **Cosine Similarity, BM25F, atau BM25 Okapi** (default BM25F).
- Query memakai **WordNet synonym expansion** (dari `preprocessing.py`).
- Tiap judul hasil punya **link Google Scholar** (dataset NIPS tidak menyimpan URL).
- Jawaban **duplikat** (nama + query sama) otomatis diabaikan saat evaluasi.

---

## Hasil Respondent 
Total 29 Data

https://github.com/Dvdroc/web-mesin-pencarian/blob/main/questionnaire_responses.csv

| respondent_id | respondent_name                              | query_id | query_text                                       | method_b   | search_freq   | topic_familiarity | a_s1 | a_s2 | a_s3 | a_s4 | a_s5 | a_s6 | b_s1 | b_s2 | b_s3 | b_s4 | b_s5 | b_s6 | preference               | reason                                                                                                                                                                                                                                                                                                                                                                                                           | timestamp                 |
|---------------|----------------------------------------------|----------|--------------------------------------------------|------------|---------------|-------------------|------|------|------|------|------|------|------|------|------|------|------|------|--------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------|
| R001          | Diah Kurnia Sari 235000005                   | Q01      | neural information retrieval ranking             | bm25f      | Sangat sering | Cukup familiar    | 5    | 5    | 3    | 4    | 5    | 3    | 5    | 3    | 5    | 5    | 3    | 5    | Keduanya sama membantu   | neural information retrieval ranking                                                                                                                                                                                                                                                                                                                                                                             | 2026-12-14T15:06:36+00:00 |
| R002          | Irkhamna Insan                               | Q01      | neural information retrieval ranking             | cosine     | Kadang-kadang | Sedikit familiar  | 2    | 1    | 2    | 1    | 5    | 3    | 2    | 1    | 2    | 1    | 5    | 3    | Keduanya kurang membantu | Alasan utamanya karena isi dari dua daftar itu hampir sama, dan semuanya masih paper ranking klasik. Yang di atas (Global Ranking Using Continuous Conditional Random Fields, Ranking Measures and Loss Functions, Statistical Consistency of Top-k Ranking) emang tentang ranking, tapi bukan metode neural. Jadi buat yang nyari “neural information retrieval ranking”, dua-duanya sama-sama kurang membantu. | 2026-12-14T15:25:52+00:00 |
| R003          | Iqbal Zahy Adam 23081010168                  | Q01      | neural information retrieval ranking             | cosine     | Jarang        | Sedikit familiar  | 4    | 4    | 5    | 5    | 4    | 3    | 4    | 4    | 5    | 5    | 4    | 3    | Keduanya sama membantu   |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-14T17:09:45+00:00 |
| R004          | Iqbal Zahy Adam 23081010168                  | Q01      | neural information retrieval ranking             | bm25_okapi | Jarang        | Sedikit familiar  | 4    | 4    | 5    | 5    | 4    | 3    | 4    | 4    | 5    | 5    | 4    | 3    | Keduanya sama membantu   |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-14T17:09:45+00:00 |
| R005          | Iqbal Zahy Adam 23081010168                  | Q01      | neural information retrieval ranking             | bm25f      | Jarang        | Sedikit familiar  | 4    | 4    | 5    | 5    | 4    | 3    | 4    | 4    | 5    | 5    | 4    | 3    | Keduanya sama membantu   |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-14T17:09:45+00:00 |
| R006          | Iqbal Zahy Adam 23081010168                  | Q02      | deep learning image classification convolutional | bm25f      | Kadang-kadang | Sedikit familiar  | 4    | 4    | 5    | 3    | 4    | 3    | 4    | 3    | 4    | 3    | 4    | 4    | Keduanya sama membantu   |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-14T17:10:20+00:00 |
| R007          | Iqbal Zahy Adam 23081010168                  | Q03      | reinforcement learning policy optimization       | bm25_okapi | Jarang        | Sedikit familiar  | 4    | 3    | 4    | 3    | 3    | 3    | 4    | 3    | 4    | 3    | 3    | 3    | Daftar B                 |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-14T17:10:48+00:00 |
| R008          | Iqbal Zahy Adam 23081010168                  | Q04      | graph neural networks node embeddings            | bm25_okapi | Jarang        | Sedikit familiar  | 4    | 3    | 3    | 2    | 3    | 3    | 4    | 4    | 3    | 3    | 3    | 4    | Daftar B                 |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-14T17:11:09+00:00 |
| R009          | Iqbal Zahy Adam 23081010168                  | Q05      | natural language processing machine translation  | cosine     | Jarang        | Belum familiar    | 4    | 4    | 3    | 3    | 3    | 3    | 4    | 3    | 4    | 4    | 3    | 3    | Keduanya sama membantu   |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-14T17:11:52+00:00 |
| R010          | Iqbal Zahy Adam 23081010168                  | Q05      | natural language processing machine translation  | bm25f      | Jarang        | Belum familiar    | 4    | 4    | 3    | 3    | 3    | 3    | 4    | 3    | 4    | 4    | 3    | 3    | Keduanya sama membantu   |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-14T17:11:52+00:00 |
| R011          | Jagad Samudera (23081010359)                 | Q01      | neural information retrieval ranking             | bm25_okapi | Tidak pernah  | Sedikit familiar  | 4    | 3    | 4    | 5    | 3    | 4    | 4    | 4    | 3    | 4    | 3    | 4    | Daftar B                 |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-15T03:01:34+00:00 |
| R012          | Ikhlas Putra Pambagyo (23081010024)          | Q02      | deep learning image classification convolutional | cosine     | Sering        | Sedikit familiar  | 4    | 4    | 2    | 2    | 3    | 3    | 4    | 4    | 2    | 2    | 2    | 3    | Keduanya sama membantu   |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-15T03:19:47+00:00 |
| R013          | Andhika Maula Westin Revolouis (23071010260) | Q01      | neural information retrieval ranking             | cosine     | Sering        | Cukup familiar    | 5    | 5    | 5    | 5    | 5    | 5    | 5    | 5    | 5    | 5    | 5    | 5    | Daftar B                 | keren                                                                                                                                                                                                                                                                                                                                                                                                            | 2026-12-15T03:32:32+00:00 |
| R014          | Miftahus Syifaul Haqqi 23081010197           | Q01      | neural information retrieval ranking             | cosine     | Kadang-kadang | Belum familiar    | 3    | 3    | 3    | 3    | 3    | 3    | 3    | 3    | 3    | 3    | 3    | 3    | Daftar A                 |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-15T04:36:34+00:00 |
| R015          | Achmad Salman Pasha (23081010262)            | Q01      | neural information retrieval ranking             | bm25f      | Jarang        | Belum familiar    | 3    | 4    | 4    | 5    | 4    | 4    | 3    | 4    | 4    | 3    | 4    | 4    | Daftar A                 |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-15T04:44:38+00:00 |
| R016          | Kanianata Fahlevy Nainggolan / 24081010188   | Q01      | neural information retrieval ranking             | bm25f      | Kadang-kadang | Cukup familiar    | 5    | 5    | 5    | 5    | 5    | 5    | 5    | 5    | 5    | 5    | 5    | 5    | Keduanya sama membantu   |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-15T05:02:50+00:00 |
| R017          | Faris Hakim Wicaksono 23081010247            | Q01      | neural information retrieval ranking             | bm25_okapi | Jarang        | Sedikit familiar  | 4    | 3    | 3    | 5    | 5    | 4    | 4    | 4    | 5    | 5    | 4    | 5    | Keduanya sama membantu   |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-15T05:05:53+00:00 |
| R018          | Faris Hakim Wicaksono 23081010247            | Q01      | neural information retrieval ranking             | bm25_okapi | Jarang        | Sedikit familiar  | 4    | 3    | 3    | 5    | 5    | 4    | 4    | 4    | 5    | 5    | 4    | 5    | Keduanya sama membantu   |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-15T05:05:53+00:00 |
| R019          | Rangga Augustus                              | Q01      | neural information retrieval ranking             | bm25f      | Sering        | Belum familiar    | 5    | 4    | 5    | 5    | 5    | 4    | 5    | 5    | 4    | 4    | 5    | 4    | Keduanya sama membantu   | kedua daftar memuat judul yang sesuai dengan yang saya cari, gokil deh                                                                                                                                                                                                                                                                                                                                           | 2026-12-15T05:06:18+00:00 |
| R020          | Adinda Bethantya/24081010099                 | Q01      | neural information retrieval ranking             | cosine     | Kadang-kadang | Belum familiar    | 4    | 4    | 4    | 4    | TM   | 3    | 4    | 4    | 4    | 4    | 3    | 3    | Keduanya sama membantu   |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-15T05:13:46+00:00 |
| R021          | Mila Widya Wardhani                          | Q01      | neural information retrieval ranking             | cosine     | Sering        | Sedikit familiar  | 3    | 3    | 3    | 3    | 3    | 3    | 3    | 4    | 3    | 5    | 3    | 4    | Keduanya sama membantu   |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-15T06:16:08+00:00 |
| R022          | Mikail Zamakhsyari (23081010115)             | Q01      | neural information retrieval ranking             | bm25_okapi | Jarang        | Belum familiar    | 5    | 4    | 5    | 4    | 5    | 4    | 4    | 5    | 4    | 5    | 4    | 5    | Keduanya sama membantu   |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-15T06:24:51+00:00 |
| R023          | Mikail Zamakhsyari (23081010115)             | Q02      | deep learning image classification convolutional | bm25_okapi | Kadang-kadang | Sedikit familiar  | 3    | 4    | 3    | 4    | 3    | 4    | 3    | 3    | 4    | 4    | 3    | 3    | Daftar A                 |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-15T06:26:09+00:00 |
| R024          | Mikail Zamakhsyari (23081010115)             | Q03      | reinforcement learning policy optimization       | bm25_okapi | Jarang        | Sedikit familiar  | 5    | 4    | 5    | 4    | 5    | 4    | 4    | 5    | 4    | 5    | 4    | 5    | Daftar A                 |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-15T06:29:34+00:00 |
| R025          | Mikail Zamakhsyari (23081010115)             | Q04      | graph neural networks node embeddings            | bm25f      | Jarang        | Sedikit familiar  | 5    | 4    | 5    | 4    | 5    | 4    | 4    | 5    | 4    | 5    | 4    | 5    | Keduanya sama membantu   |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-15T06:29:53+00:00 |
| R026          | Narendra Putra Arianto (23081010113)         | Q01      | neural information retrieval ranking             | bm25_okapi | Sering        | Cukup familiar    | 4    | 3    | 5    | 2    | 5    | 4    | 3    | 5    | 4    | 4    | 3    | 4    | Daftar A                 |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-15T07:12:18+00:00 |
| R027          | Haikal Rafi Firdaus 23081010116              | Q01      | neural information retrieval ranking             | bm25f      | Sering        | Cukup familiar    | 4    | 4    | 3    | 4    | 4    | 4    | 4    | 3    | 3    | 2    | 4    | 2    | Daftar A                 |                                                                                                                                                                                                                                                                                                                                                                                                                  | 2026-12-15T08:01:59+00:00 |
| R028          | Lindya Rossita                               | Q01      | neural information retrieval ranking             | cosine     | Jarang        | Cukup familiar    | 3    | 3    | 3    | 4    | 3    | 3    | 3    | 3    | 4    | 3    | 3    | 3    | Daftar A                 | -                                                                                                                                                                                                                                                                                                                                                                                                                | 2026-12-15T09:40:52+00:00 |
| R029          | Muhamad Syaifudin Afandi (23081010001)       | Q01      | neural information retrieval ranking             | cosine     | Sering        | Sedikit familiar  | 4    | 5    | 4    | 4    | 5    | 5    | 4    | 5    | 4    | 3    | 5    | 3    | Keduanya sama membantu   | Daftar A lebih sesuai dengan yg saya cari. Walau sebenarnya keduanya sama sama membantu                                                                                                                                                                                                                                                                                                                          | 2026-12-15T10:42:43+00:00 |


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
