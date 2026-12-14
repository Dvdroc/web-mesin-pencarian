import math
import os
from collections import Counter
from dataclasses import dataclass

import joblib
import pandas as pd
from constant import bm25_okapi_index_path, merged_dataset_path, processed_data_path


@dataclass
class DatasetItem:
    year: str
    title: str
    abstract: str
    authors: list[str]


class BM25Okapi:
    def __init__(self):
        self.k1 = 1.5
        self.b = 0.75

        # Cache index
        self.corpus_size: int = 0
        self.avgdl: float = 0.0
        self.doc_lengths: list[int] = []
        self.doc_term_counts: list[Counter] = []
        self.idf: dict[str, float] = {}
        self._df_merged = pd.read_parquet(merged_dataset_path)

        self.indexing()

    def indexing(self) -> None:
        """Index dataset to use for BM25 Okapi search."""
        if os.path.exists(bm25_okapi_index_path):
            index_payload = joblib.load(bm25_okapi_index_path)

            self.corpus_size = index_payload["corpus_size"]
            self.avgdl = index_payload["avgdl"]
            self.doc_lengths = index_payload["doc_lengths"]
            self.doc_term_counts = index_payload["doc_term_counts"]
            self.idf = index_payload["idf"]

            return

        df = pd.read_parquet(processed_data_path)

        # Combine all filed
        merged_data: list[list[str]] = []
        for _, row in df.iterrows():
            combined_tokens = (
                list(row["title"])
                + list(row["abstract"])
                + list(row["author"])
                + [str(row["year"])]
            )
            merged_data.append(combined_tokens)

        # Compute document lengths and average document length
        self.corpus_size = len(merged_data)
        self.doc_lengths = [len(doc) for doc in merged_data]
        self.avgdl = (
            sum(self.doc_lengths) / self.corpus_size if self.corpus_size > 0 else 0.0
        )

        # Compute raw term frequencies and document frequencies
        self.doc_term_counts = []
        doc_freqs: Counter = Counter()

        for doc in merged_data:
            term_counts = Counter(doc)
            self.doc_term_counts.append(term_counts)
            for term in term_counts:
                doc_freqs[term] += 1

        # Compute BM25 Okapi IDF for every unique term
        self.idf = {}
        for term, df_count in doc_freqs.items():
            self.idf[term] = math.log(
                (self.corpus_size - df_count + 0.5) / (df_count + 0.5) + 1.0
            )

        index_payload = {
            "corpus_size": self.corpus_size,
            "avgdl": self.avgdl,
            "doc_lengths": self.doc_lengths,
            "doc_term_counts": self.doc_term_counts,
            "idf": self.idf,
        }

        # Save index
        joblib.dump(index_payload, bm25_okapi_index_path)

    def search(self, query_tokens: list[str]) -> list[DatasetItem]:
        """Search document using BM25 Okapi technique."""
        scored_indices: list[tuple[int, float]] = []

        for doc_idx in range(self.corpus_size):
            doc_len = self.doc_lengths[doc_idx]
            if doc_len == 0:
                continue

            score = 0.0
            term_counts = self.doc_term_counts[doc_idx]
            length_norm = self.k1 * (1.0 - self.b + self.b * (doc_len / self.avgdl))

            for term in query_tokens:
                freq = term_counts.get(term, 0)
                if freq > 0:
                    idf = self.idf.get(term, 0.0)
                    numerator = freq * (self.k1 + 1.0)
                    denominator = freq + length_norm
                    score += idf * (numerator / denominator)

            if score > 0:
                scored_indices.append((doc_idx, score))

        # Sort score
        scored_indices.sort(key=lambda item: item[1], reverse=True)
        ranked_doc_indices = [doc_idx for doc_idx, _ in scored_indices]
        df_merged = self._df_merged.iloc[ranked_doc_indices]
        return [DatasetItem(*data) for data in df_merged.itertuples(index=False)]
