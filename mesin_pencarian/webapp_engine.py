"""Jembatan antara web (Flask) dan engine di folder ``mesin_pencarian``.

- Daftar A = TF-IDF cosine, cuma pakai abstrak.
- Daftar B = bisa dipilih: Cosine Similarity, BM25F, atau BM25 Okapi.

Import engine-nya sengaja lazy (di dalam method) biar Flask tetap bisa start
walau dataset / library belum siap.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from urllib.parse import quote_plus

ROOT = Path(__file__).resolve().parent
MESIN_DIR = ROOT

# folder mesin_pencarian perlu masuk sys.path karena module di dalamnya masih
# pakai import gaya lama (contoh: from constant import ...)
if str(MESIN_DIR) not in sys.path:
    sys.path.insert(0, str(MESIN_DIR))


class WebSearchEngine:
    # bobot field buat cosine multi-field (A tetap pakai abstrak saja)
    WEIGHTS = {"title": 0.40, "abstract": 0.20, "author": 0.10}
    COLUMNS = ("title", "abstract", "author")

    def __init__(self) -> None:
        self._ready: bool | None = None  # None = belum dicoba, True/False = hasil init
        self.error: str | None = None
        self._df = None
        self._merged = None
        self._pre = None
        self._tfidf_fits: dict[str, object] = {}
        self._tfidf_matrix: dict[str, object] = {}
        self._bm25f = None
        self._bm25_okapi = None

    def init(self) -> bool:
        """Load dataset + bikin matriks TF-IDF. Aman dipanggil berkali-kali."""
        if self._ready is not None:
            return self._ready

        try:
            import pandas as pd
            from constant import merged_dataset_path, processed_data_path
            from preprocessing import PrePorcessing
            from sklearn.feature_extraction.text import TfidfVectorizer

            # kalau parquet belum ada, jalanin preprocessing dulu
            if not (
                os.path.exists(processed_data_path)
                and os.path.exists(merged_dataset_path)
            ):
                PrePorcessing().process_dataset()

            self._pre = PrePorcessing()
            self._df = pd.read_parquet(processed_data_path)
            self._merged = pd.read_parquet(merged_dataset_path)

            # fit tf-idf per kolom (judul, abstrak, penulis)
            for column in self.COLUMNS:
                texts = self._df[column].apply(self._join_cell)
                vectorizer = TfidfVectorizer(token_pattern=r"\S+", lowercase=False)
                self._tfidf_matrix[column] = vectorizer.fit_transform(texts)
                self._tfidf_fits[column] = vectorizer

            self._ready = True
        except Exception as exc:
            # simpan pesan error biar bisa ditampilin di UI
            self.error = f"{type(exc).__name__}: {exc}"
            self._ready = False

        return self._ready

    @staticmethod
    def _join_cell(value) -> str:
        # isi parquet itu numpy array token, jadi disatukan jadi string dulu
        if isinstance(value, str):
            return value
        try:
            return " ".join(str(part) for part in value)
        except TypeError:
            return str(value)

    def _query_text(self, query: str) -> str:
        # preprocessing query pakai wordnet expansion (fitur baru di preprocessing)
        tokens = self._pre.text_preprocessing(query, use_wordnet=True)
        if isinstance(tokens, (list, tuple)):
            return " ".join(str(tok) for tok in tokens)
        return str(tokens)

    def _query_tokens(self, query: str) -> list[str]:
        # BM25 butuh list token; tetap pakai wordnet expansion
        tokens = self._pre.text_preprocessing(query, use_wordnet=True)
        if isinstance(tokens, (list, tuple)):
            return [str(tok) for tok in tokens]
        return str(tokens).split()

    def _search(self, query: str, method: str, k: int = 5) -> list[dict]:
        if not self.init():
            return []

        import numpy as np
        from sklearn.metrics.pairwise import cosine_similarity

        query_text = self._query_text(query)
        if not query_text.strip():
            return []

        # A cuma abstrak; B (cosine) pakai semua field dengan bobot
        columns = ("abstract",) if method == "a" else self.COLUMNS
        score = np.zeros(len(self._df))

        for column in columns:
            query_vec = self._tfidf_fits[column].transform([query_text])
            similarity = cosine_similarity(self._tfidf_matrix[column], query_vec).flatten()
            score += (1.0 if method == "a" else self.WEIGHTS[column]) * similarity

        # urutkan skor dari besar ke kecil, ambil yang skornya > 0
        order = np.argsort(score)[::-1]
        results: list[dict] = []
        for index in order:
            if score[index] <= 0:
                break
            results.append(self._row(int(index), float(score[index]), len(results) + 1))
            if len(results) >= k:
                break

        return results

    def _get_bm25f(self):
        # BM25F dari mesin_pencarian, index-nya di-cache sendiri (joblib)
        if self._bm25f is None:
            from bm25f import BM25F

            self._bm25f = BM25F()
        return self._bm25f

    def _search_bm25f(self, query: str, k: int = 5) -> list[dict]:
        if not self.init():
            return []

        tokens = self._query_tokens(query)
        if not tokens:
            return []

        items = self._get_bm25f().search(tokens)
        return self._items_to_rows(items[:k])

    def _get_bm25_okapi(self):
        # BM25 Okapi dari mesin_pencarian, index-nya juga di-cache (joblib)
        if self._bm25_okapi is None:
            from bm25_okapi import BM25Okapi

            self._bm25_okapi = BM25Okapi()
        return self._bm25_okapi

    def _search_bm25_okapi(self, query: str, k: int = 5) -> list[dict]:
        if not self.init():
            return []

        tokens = self._query_tokens(query)
        if not tokens:
            return []

        items = self._get_bm25_okapi().search(tokens)
        return self._items_to_rows(items[:k])

    @staticmethod
    def _scholar_url(title: str) -> str:
        # dataset NIPS gak punya URL, jadi kita arahkan ke pencarian Google Scholar
        return "https://scholar.google.com/scholar?q=" + quote_plus(str(title))

    @staticmethod
    def _items_to_rows(items: list) -> list[dict]:
        # hasil BM25 berupa DatasetItem (tanpa skor) -> ubah ke dict buat UI
        rows: list[dict] = []
        for rank, item in enumerate(items, start=1):
            title = str(getattr(item, "title", ""))
            authors = getattr(item, "authors", "")
            if isinstance(authors, (list, tuple)):
                authors = "; ".join(str(author) for author in authors)

            rows.append(
                {
                    "rank": rank,
                    "doc_id": rank - 1,
                    "score": None,
                    "title": title,
                    "abstract": str(getattr(item, "abstract", "")),
                    "authors": str(authors),
                    "year": str(getattr(item, "year", "")),
                    "url": WebSearchEngine._scholar_url(title),
                }
            )
        return rows

    def _row(self, index: int, score: float, rank: int) -> dict:
        row = self._merged.iloc[index]

        def pick(*names: str):
            # ambil kolom pertama yang ada (jaga-jaga nama kolom beda)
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
            "url": self._scholar_url(str(pick("title"))),
        }

    def search_a(self, query: str, k: int = 5) -> list[dict]:
        """Daftar A: TF-IDF cosine, abstrak saja (query pakai WordNet)."""
        return self._search(query, "a", k)

    def search_b(self, query: str, k: int = 5) -> list[dict]:
        """Daftar B default: BM25F multi-field (query pakai WordNet)."""
        return self._search_bm25f(query, k)

    def search_b_method(self, query: str, method: str = "bm25f", k: int = 5) -> list[dict]:
        """Daftar B sesuai metode: ``cosine``, ``bm25f``, atau ``bm25_okapi``."""
        if method == "cosine":
            return self.search_cosine(query, k)
        if method == "bm25_okapi":
            return self._search_bm25_okapi(query, k)
        return self._search_bm25f(query, k)

    def search_cosine(self, query: str, k: int = 5) -> list[dict]:
        """Cosine multi-field (buat eksperimen)."""
        return self._search(query, "b", k)


_engine: WebSearchEngine | None = None


def get_engine() -> WebSearchEngine:
    # singleton, biar engine + cache cuma dibuat sekali
    global _engine
    if _engine is None:
        _engine = WebSearchEngine()
    return _engine
