"""Unduh korpus makalah NeurIPS dari Hugging Face dan ubah menjadi data/corpus.csv (+ data/papers.csv).

Pemakaian:  python unduh_data.py [TAHUN] [JUMLAH]
  TAHUN   2024 (bawaan), 2023, atau keduanya: 2023,2024
  JUMLAH  banyak makalah yang diambil secara acak (bawaan 1000)
Butuh:  pip install datasets     (sudah ada di Google Colab)
"""

import csv
import random
import sys
from pathlib import Path

KOLOM = ["title", "authors", "year", "abstract"]


def tulis_corpus(rows, limit=1000, seed=42, folder="data"):
    """rows: iterable of (tahun, dict dengan title/authors/abstract). Mengembalikan jumlah makalah."""
    kandidat, seen = [], set()
    for tahun, r in rows:
        title = " ".join((r.get("title") or "").split())
        abstract = " ".join((r.get("abstract") or "").split())
        authors = r.get("authors") or []
        if isinstance(authors, str):
            authors = [authors]
        authors = "; ".join(" ".join(a.split()) for a in authors if a and a.strip())
        if (
            not title
            or len(abstract.split()) < 10
            or "abstract missing" in abstract.lower()
        ):
            continue
        if title.lower() in seen:
            continue
        seen.add(title.lower())
        kandidat.append(
            {
                "title": title,
                "authors": authors,
                "year": str(tahun),
                "abstract": abstract,
            }
        )
    random.Random(seed).shuffle(kandidat)  # sampel acak agar topik beragam
    kandidat = kandidat[:limit]
    Path(folder).mkdir(exist_ok=True)
    for nama in (
        "corpus.csv",
        "papers.csv",
    ):  # papers.csv dipakai MODE="folder" di notebook
        with open(Path(folder) / nama, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=KOLOM)
            w.writeheader()
            w.writerows(kandidat)
    return len(kandidat)


def main(tahun_arg="2024", limit=1000):
    from datasets import load_dataset  # pip install datasets

    rows = []
    for tahun in tahun_arg.split(","):
        ds = load_dataset(
            f"NeurIPSConference/NeurIPS{tahun.strip()}-papers", split="train"
        )
        rows.extend((tahun.strip(), dict(r)) for r in ds)
        print(f"NeurIPS {tahun}: {len(ds)} makalah diunduh.")
    n = tulis_corpus(rows, limit)
    print(f"data/corpus.csv dan data/papers.csv dibuat: {n} makalah.")


if __name__ == "__main__":
    main(
        sys.argv[1] if len(sys.argv) > 1 else "2024",
        int(sys.argv[2]) if len(sys.argv) > 2 else 1000,
    )
