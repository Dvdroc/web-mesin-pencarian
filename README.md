# Web mesin pencari makalah (Python / Flask)

Isi folder: `mesin.py` (mesin: TF-IDF cosine = Daftar A, BM25F = Daftar B), `app.py` (web), `siapkan_data.py`, `queries.csv`, `requirements.txt`.
Tanpa JavaScript. Hanya butuh Python dan Flask.

## 1. Jalankan di komputer sendiri
```
pip install -r requirements.txt
python app.py
```

Catatan `.venv`: folder `.venv/` adalah virtual environment lokal tempat paket Python (mis. Flask) dipasang, terpisah dari Python global. Isinya tidak perlu di-commit dan sudah diabaikan oleh `.gitignore`, jadi folder ini boleh dibuat ulang kapan saja.
Buka http://127.0.0.1:5000. Tanpa `data/corpus.csv`, web memakai 12 makalah demo (ada banner kuning).

## 2. Ambil data nyata (korpus NeurIPS dari Hugging Face)
```
pip install datasets
python unduh_data.py 2024 1000
```
Perintah ini mengunduh makalah NeurIPS 2024 (judul, penulis, abstrak), mengambil 1000 secara acak, dan menulis `data/corpus.csv` serta `data/papers.csv`.
Pakai `python unduh_data.py 2023,2024 1000` untuk menggabungkan dua tahun. Makalah tanpa abstrak dan judul ganda dibuang.
Hanya `data/corpus.csv` dan kode yang perlu di-upload ke hosting. Di notebook, pakai `MODE = "folder"` dan `DATA_FOLDER = "data"`.

Alternatif: dataset NIPS Papers dari Kaggle, diproses dengan `python siapkan_data.py FOLDER_NIPS 1000` (butuh login Kaggle).

## 3. Query penilaian
Ubah `queries.csv` (kolom `query_id,query,maksud`). Query yang tidak menghasilkan apa pun otomatis disembunyikan.
Pakai `query_id` dan teks query yang SAMA di notebook (`QUERIES`), dan korpus yang sama, supaya pool dokumen cocok.

## 4. Supaya bisa diakses di mana saja
Taruh folder ini di hosting yang menjalankan Flask (contoh: PythonAnywhere, Render, atau VPS). Titik masuk aplikasi: `app:app`.
Atur variabel lingkungan:
- `SECRET_KEY`: teks acak panjang (untuk sesi responden)
- `ADMIN_KEY`: kata sandi halaman admin (kosong = admin mati)

## 5. Mengambil hasil
- Rekap jumlah responden: `/admin/rekap?key=ADMIN_KEY`
- Unduh `judgments.csv`: `/admin/unduh/judgments?key=ADMIN_KEY`
- Unduh `preferensi.csv`: `/admin/unduh/preferensi?key=ADMIN_KEY`
Letakkan keduanya di folder notebook lalu jalankan sel evaluasi. Unduh berkala: sebagian hosting gratis tidak menjamin file permanen.

## Catatan desain
- Pool dokumen (gabungan top-5 A dan B) ditampilkan acak dan tanpa label metode.
- Separuh responden melihat BM25F sebagai "Daftar A" (penyeimbangan urutan). Di `preferensi.csv`, kolom `preference` sudah dipetakan kembali: A = TF-IDF, B = BM25F. Kolom `tampil_sebagai_A` mencatat tampilan aslinya.
- Satu responden hanya bisa menilai tiap query satu kali.
