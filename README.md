# Web Mesin Pencari Makalah + Kuesioner Evaluasi A/B

Aplikasi web (Python / Flask) untuk mencari makalah ilmiah dan mengevaluasi hasil
pencarian lewat **kuesioner A/B minimal 20 responden**, sesuai template dosen.

- **Daftar A** = TF-IDF cosine pada **abstrak** saja.
- **Daftar B** = cosine multi-field (**judul 0.4 + abstrak 0.2 + penulis 0.1**).
- Mesinnya memakai folder `mesin_pencarian/` (preprocessing NLTK + cosine similarity).

---

## 1. Struktur file

| File / folder | Fungsi |
|---|---|
| `webapp.py` | Server Flask: tab pencarian, kuesioner, evaluasi, simpan jawaban |
| `webapp_engine.py` | Adapter web ke `mesin_pencarian/` (Daftar A & B) |
| `templates/index.html` | Tampilan UI 3 tab (tanpa framework JS) |
| `mesin_pencarian/` | Mesin IR: `preprocessing.py`, `cosine_similarity.py`, `main.py`, `windows_ui.py`, `constant.py` |
| `data/eval_queries.json` | 5 topik/query uji (`Q01`–`Q05`) untuk kuesioner |
| `data/questionnaire_responses.csv` | Dibuat otomatis saat responden menyimpan jawaban |
| `online.ps1` | Script menyalakan web + Cloudflare Tunnel (akses online) |
| `online.bat` | Klik dua kali untuk menjalankan `online.ps1` |
| `tools/cloudflared.exe` | Binary Cloudflare Tunnel (tidak di-commit) |
| `pyproject.toml` / `uv.lock` | Daftar dependensi & versi terkunci |
| `requirements.txt` | Dependensi minimal (Flask) |

---

## 2. Prasyarat

- **Python 3.12 atau lebih baru** (cek: `python --version`)
- Internet (untuk unduh dependensi + dataset pertama kali)
- Windows / macOS / Linux

---

## 3. Instalasi (sekali saja)

Cara cepat, pakai `uv` yang sudah ada di `.venv`:

```powershell
# dari folder project
.venv\Scripts\python.exe -m pip install uv   # jika belum ada uv
.venv\Scripts\uv.exe sync                    # pasang semua dependensi
```

Atau cara standar `uv`:

```powershell
py -m pip install --user pipx
py -m pipx ensurepath
pipx install uv
uv sync
```

> `.venv/` tidak perlu di-commit (sudah di `.gitignore`). Boleh dibuat ulang kapan saja.

---

## 4. Menjalankan web

```powershell
.venv\Scripts\python.exe webapp.py
```

Buka **http://127.0.0.1:5000**

Saat pertama kali dijalankan, aplikasi mengunduh dataset **NIPS Papers** dari Kaggle
(±141 MB) dan memprosesnya. Ini butuh internet dan bisa beberapa menit. Setelah itu
hasilnya disimpan di `mesin_pencarian/data/` sehingga run berikutnya cepat.

Contoh run dengan `uv`:

```powershell
uv run python webapp.py
```

---

## 5. Cara pakai (3 tab)

### Tab 1 — Pencarian Makalah
1. Ketik query (mis. `deep learning image classification`).
2. Pilih jumlah hasil (Top 5 / 10 / 20), klik **Cari**.
3. Hasil **Daftar A** dan **Daftar B** tampil berdampingan beserta skor dan abstrak.

### Tab 2 — Kuesioner Evaluasi (20 responden)
1. Isi **Nama / NIM**.
2. Pilih **Topik / Query** (`Q01`–`Q05`).
3. Jawab **Q1** (frekuensi mencari) dan **Q2** (familiaritas topik).
4. Nilai **Daftar A** (6 pernyataan, skala `1–5` atau `TM`).
5. Nilai **Daftar B** (6 pernyataan, skala `1–5` atau `TM`).
6. Jawab **Q5** (daftar mana yang lebih membantu) dan **Q6** (alasan, opsional).
7. Klik **Simpan Jawaban Kuesioner**. Progress bar menuju target 20 responden.

Tombol **Cetak / PDF** tersedia untuk versi cetak (2 halaman).

### Tab 3 — Hasil Evaluasi
Menampilkan otomatis: jumlah responden, mean/SD, `% Setuju`, jumlah `TM`,
**Delta (B − A)**, uji **Wilcoxon**, distribusi preferensi, profil responden,
ringkasan per query, dan alasan Q6.

Tab ini **auto-refresh tiap 5 detik** selama tab aktif, jadi angka langsung berubah
saat ada responden baru menyimpan jawaban. Tombol **Muat Ulang Metrik** tetap tersedia.

---

## 6. Akses online tanpa sewa server (Cloudflare Tunnel)

Bisa diakses dari mana saja lewat **Cloudflare Quick Tunnel** — tidak perlu akun
Cloudflare dan tidak perlu hosting. Komputer kamu tetap jadi server; Cloudflare hanya
meneruskan akses dari internet ke `localhost:5000`.

**Cara paling gampang (double-click):**

1. Buka folder project di File Explorer.
2. **Klik dua kali `online.bat`**.
3. Tunggu, lalu salin URL `https://xxxx.trycloudflare.com` yang muncul.
4. Bagikan URL ke responden (jangan tutup jendela yang terbuka).

**Cara lewat PowerShell (alternatif):**

```powershell
powershell -ExecutionPolicy Bypass -File .\online.ps1
```

Script akan menyalakan web lalu membuka tunnel. Salin URL yang muncul, contoh:

```
https://kata-acak-panjang.trycloudflare.com
```

Bagikan URL itu ke responden.

**Cara manual:**
```powershell
# terminal 1: jalankan web
.venv\Scripts\python.exe webapp.py

# terminal 2: buka tunnel
tools\cloudflared.exe tunnel --url http://127.0.0.1:5000
```

Catatan:
- Biarkan kedua proses (web + tunnel) tetap jalan selama responden mengisi.
- URL Quick Tunnel **sementara** dan berubah setiap tunnel dijalankan ulang.
- Cloudflare kadang menampilkan halaman peringatan sekali; klik lanjutkan.
- Data jawaban tetap tersimpan **lokal** di `data/questionnaire_responses.csv`.

### Alternatif: satu Wi-Fi saja (tanpa internet)

```powershell
$env:HOST="0.0.0.0"; .venv\Scripts\python.exe webapp.py
```

Cari IP lokal (`ipconfig`), lalu bagikan `http://<IP-LOKAL>:5000`. Contoh:
`http://192.168.1.10:5000`.

---

## 7. Mengambil hasil kuesioner

- Data tersimpan otomatis di **`data/questionnaire_responses.csv`**.
- Unduh lewat web (set password admin dulu):

```powershell
$env:ADMIN_KEY="rahasia"; .venv\Scripts\python.exe webapp.py
```

lalu buka: `http://127.0.0.1:5000/admin/download/questionnaire?key=rahasia`

- Format kolom CSV:

```
respondent_id, respondent_name, query_id, query_text, search_freq,
topic_familiarity, a_s1..a_s6, b_s1..b_s6, preference, reason, timestamp
```

> Unduh berkala. File ini akan tertimpa/bertambah setiap ada responden baru.

---

## 8. Mengubah topik / query kuesioner

Edit **`data/eval_queries.json`**. Setiap entri berisi:

```json
{
  "query_id": "Q01",
  "query_text": "neural information retrieval ranking",
  "intent": "Mencari makalah tentang metode neural untuk pencarian dan perankingan."
}
```

- `query_text` = kata kunci yang dicari engine.
- `intent` = penjelasan maksud, ditampilkan ke responden.
- Jumlah query bebas (tidak harus 5).

---

## 9. Tampilan desktop (opsional)

Mesin yang sama juga punya UI desktop PySide6:

```powershell
cd mesin_pencarian
uv run python main.py
```

---

## 10. Update Python utama & sinkronkan `.venv`

`.venv` terikat ke versi Python saat dibuat. Jika Python utama di-update, venv
harus dibuat ulang.

```powershell
winget install --id Python.Python.3.14 -e   # ganti versi sesuai terbaru
py -0p                                       # lihat versi terpasang
# ubah isi .python-version ke versi terbaru, mis. 3.14
deactivate
Remove-Item -Recurse -Force .venv
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install uv
.venv\Scripts\uv.exe sync
```

> Hentikan dulu proses yang sedang memakai `.venv` sebelum menghapusnya.

---

## 11. Troubleshooting

| Masalah | Solusi |
|---|---|
| `ModuleNotFoundError: No module named 'flask'` | Pastikan menjalankan `.venv\Scripts\python.exe webapp.py`, bukan `py` global |
| `Mesin pencarian belum siap: ... output_dir is not empty` | Unduhan dataset parsial. Hentikan server, hapus isi `mesin_pencarian/data/dataset`, jalankan ulang |
| Hasil pencarian kosong | Pastikan `processed_data.parquet` & `merged_data.parquet` sudah ada / preprocessing selesai |
| Unduhan kagglehub gagal / `ChunkedEncodingError` | Jaringan putus; jalankan ulang, akan mengunduh ulang otomatis |
| `FileExistsError: output_dir is not empty` | Sudah ditangani di `preprocessing.py` (force_download), cukup jalankan ulang |
| Server tidak bisa dibuka dari HP/teman | Jalankan dengan `HOST=0.0.0.0`, cek firewall Windows, pastikan satu Wi-Fi |

---

## 12. Catatan desain

- Responden menilai **dua daftar** hasil atas query yang sama; urutan tetap:
  A = TF-IDF abstrak, B = cosine multi-field.
- Nilai **`TM`** (Tidak dapat menilai) tidak dihitung ke mean, tetapi dicatat.
- Uji **Wilcoxon** memakai mean Likert per responden dan membutuhkan `scipy`.
- Satu responden dinilai per baris; target minimal **20 responden**.
- **UI responsif**: nyaman dipakai dari HP. Tabel Likert & tabel evaluasi bisa digeser
  horizontal di layar kecil, dan hasil pencarian A/B menumpuk vertikal.
