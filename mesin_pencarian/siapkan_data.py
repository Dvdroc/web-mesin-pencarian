"""Ubah file dataset NIPS Papers (papers.csv, authors.csv, paper_authors.csv) menjadi data/corpus.csv yang kecil.

Pemakaian:  python siapkan_data.py FOLDER_NIPS [JUMLAH]      (JUMLAH bawaan 1000)
"""

import csv
import sys
from collections import defaultdict
from pathlib import Path

csv.field_size_limit(sys.maxsize)  # kolom paper_text sangat panjang


def main(folder, limit=1000):
    folder = Path(folder)
    by_paper = defaultdict(list)
    if (folder / "authors.csv").exists() and (folder / "paper_authors.csv").exists():
        with (folder / "authors.csv").open(encoding="utf-8-sig", newline="") as f:
            names = {r["id"]: r["name"] for r in csv.DictReader(f)}
        with (folder / "paper_authors.csv").open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                by_paper[r["paper_id"]].append(names.get(r["author_id"], ""))
    out = []
    with (folder / "papers.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            title = (row.get("title") or "").strip()
            abstract = (row.get("abstract") or "").strip()
            if (
                not title
                or len(abstract.split()) < 10
                or "abstract missing" in abstract.lower()
            ):
                continue
            authors = (row.get("authors") or "").strip() or "; ".join(
                a for a in by_paper.get(row.get("id", ""), []) if a
            )
            out.append(
                {
                    "title": title,
                    "authors": authors,
                    "year": (row.get("year") or "").strip(),
                    "abstract": " ".join(abstract.split()),
                }
            )
            if len(out) >= limit:
                break
    Path("data").mkdir(exist_ok=True)
    with open("data/corpus.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["title", "authors", "year", "abstract"])
        w.writeheader()
        w.writerows(out)
    print(f"data/corpus.csv dibuat: {len(out)} makalah.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1000)
