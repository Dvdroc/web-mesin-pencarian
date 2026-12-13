"""Adapter web untuk mesin pencarian di folder ``mesin_pencarian``.

Daftar A = baseline TF-IDF cosine pada abstrak saja.
Daftar B = cosine similarity multi-field (judul + abstrak + penulis) memakai
bobot yang sama seperti ``mesin_pencarian/cosine_similarity.py``.

Modul ini mengimpor modul milik ``mesin_pencarian`` secara lazy supaya server
web tetap bisa start walaupun dataset/dependensi belum siap.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MESIN_DIR = ROOT / "mesin_pencarian"
if str(MESIN_DIR) not in sys.path:
    sys.path.insert(0, str(MESIN_DIR))


class WebSearchEngine:
    # Bobot sama dengan CosineSimilarity di mesin_pencarian/cosine_similarity.py
    WEIGHTS = {"title": 0.40, "abstract": 0.20, "author": 0.10}
    COLUMNS = ("title", "abstract", "author")

    def __init__(self) -> None:
        self._ready: bool | None = None
        self.error: str | None = None
        self._df = None
        self._merged = None
        self._pre = None
        self._vectorizers: dict[str, object] = {}
        self._matrices: dict[str, object] = {}

    def init(self) -> bool:
        """Siapkan dataset + matriks TF-IDF. Aman dipanggil berulang."""
        if self._ready is not None:
            return self._ready
        try:
            import pandas as pd
            from sklearn.feature_extraction.text import TfidfVectorizer

            from constant import merged_dataset_path, processed_data_path
            from preprocessing import PrePorcessing

            if not (
                os.path.exists(processed_data_path)
                and os.path.exists(merged_dataset_path)
            ):
                PrePorcessing().process_dataset()

            self._pre = PrePorcessing()
            self._df = pd.read_parquet(processed_data_path)
            self._merged = pd.read_parquet(merged_dataset_path)

            for column in self.COLUMNS:
                texts = self._df[column].apply(self._join_cell)
                vectorizer = TfidfVectorizer(
                    token_pattern=r"\S+", lowercase=False
                )
                self._matrices[column] = vectorizer.fit_transform(texts)
                self._vectorizers[column] = vectorizer

            self._ready = True
        except Exception as exc:  # noqa: BLE001 - tampilkan error ke UI
            self.error = f"{type(exc).__name__}: {exc}"
            self._ready = False
        return self._ready

    @staticmethod
    def _join_cell(value) -> str:
        if isinstance(value, str):
            return value
        try:
            return " ".join(str(part) for part in value)
        except TypeError:
            return str(value)

    def _query_text(self, query: str) -> str:
        tokens = self._pre.text_preprocessing(query)
        if isinstance(tokens, (list, tuple)):
            return " ".join(str(tok) for tok in tokens)
        return str(tokens)

    def _search(self, query: str, method: str, k: int = 5) -> list[dict]:
        if not self.init():
            return []
        import numpy as np
        from sklearn.metrics.pairwise import cosine_similarity

        query_text = self._query_text(query)
        if not query_text.strip():
            return []

        columns = ("abstract",) if method == "a" else self.COLUMNS
        score = np.zeros(len(self._df))

        for column in columns:
            query_vec = self._vectorizers[column].transform([query_text])
            similarity = cosine_similarity(
                self._matrices[column], query_vec
            ).flatten()
            weight = 1.0 if method == "a" else self.WEIGHTS[column]
            score += weight * similarity

        order = np.argsort(score)[::-1]
        results: list[dict] = []
        for index in order:
            if score[index] <= 0:
                break
            results.append(self._row(int(index), float(score[index]), len(results) + 1))
            if len(results) >= k:
                break
        return results

    def _row(self, index: int, score: float, rank: int) -> dict:
        row = self._merged.iloc[index]

        def pick(*names: str):
            for name in names:
                if name in row and row[name] is not None:
                    return row[name]
            return ""

        authors = pick("author", "authors")
        if isinstance(authors, (list, tuple)):
            authors = "; ".join(str(author) for author in authors)

        return {
            "rank": rank,
            "doc_id": index,
            "score": round(score, 4),
            "title": str(pick("title")),
            "abstract": str(pick("abstract")),
            "authors": str(authors),
            "year": str(pick("year")),
        }

    def search_a(self, query: str, k: int = 5) -> list[dict]:
        """Daftar A: TF-IDF cosine abstrak saja."""
        return self._search(query, "a", k)

    def search_b(self, query: str, k: int = 5) -> list[dict]:
        """Daftar B: cosine multi-field (judul + abstrak + penulis)."""
        return self._search(query, "b", k)


_engine: WebSearchEngine | None = None


def get_engine() -> WebSearchEngine:
    global _engine
    if _engine is None:
        _engine = WebSearchEngine()
    return _engine
