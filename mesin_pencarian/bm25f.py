import math
import os
from collections import Counter

import joblib
import pandas as pd
from constant import (
    DatasetItem,
    bm25f_index_path,
    merged_dataset_path,
    processed_data_path,
)


class BM25F:
    def __init__(self):
        self.k1 = 1.5
        self.weights = {
            "title": 3.0,
            "abstract": 1.0,
            "author": 2.0,
            "year": 1.0,
        }
        self.b = {
            "title": 0.75,
            "abstract": 0.75,
            "author": 0.75,
            "year": 0.0,
        }

        self._df_merged = pd.read_parquet(merged_dataset_path)
        self.indexing()

    def indexing(self) -> None:
        """Index dataset per field to use for BM25F search."""
        if os.path.exists(bm25f_index_path):
            index_payload = joblib.load(bm25f_index_path)

            self.corpus_size = index_payload["corpus_size"]
            self.field_avgdl = index_payload["field_avgdl"]
            self.field_lengths = index_payload["field_lengths"]
            self.field_term_counts = index_payload["field_term_counts"]
            self.idf = index_payload["idf"]

            return

        df = pd.read_parquet(processed_data_path)
        fields = ["title", "abstract", "author", "year"]

        self.corpus_size = len(df)
        self.field_lengths: dict[str, list[int]] = {f: [] for f in fields}
        self.field_term_counts: dict[str, list[Counter]] = {f: [] for f in fields}
        doc_freqs: Counter = Counter()

        for _, row in df.iterrows():
            doc_unique_terms: set[str] = set()

            for field in fields:
                tokens = [str(row["year"])] if field == "year" else list(row[field])
                counts = Counter(tokens)

                self.field_lengths[field].append(len(tokens))
                self.field_term_counts[field].append(counts)
                doc_unique_terms.update(counts.keys())

            # Count document frequency
            for term in doc_unique_terms:
                doc_freqs[term] += 1

        # Compute average length
        self.field_avgdl: dict[str, float] = {
            f: (
                sum(self.field_lengths[f]) / self.corpus_size
                if self.corpus_size > 0
                else 0.0
            )
            for f in fields
        }

        # Compute BM25 frequency
        self.idf: dict[str, float] = {}
        for term, df_count in doc_freqs.items():
            self.idf[term] = math.log(
                (self.corpus_size - df_count + 0.5) / (df_count + 0.5) + 1.0
            )

        index_payload = {
            "corpus_size": self.corpus_size,
            "field_avgdl": self.field_avgdl,
            "field_lengths": self.field_lengths,
            "field_term_counts": self.field_term_counts,
            "idf": self.idf,
        }

        joblib.dump(index_payload, bm25f_index_path)

    def search(self, query_tokens: list[str]) -> list[DatasetItem]:
        """Search document using BM25F technique."""
        scored_indices: list[tuple[int, float]] = []
        fields = list(self.weights.keys())

        for doc_idx in range(self.corpus_size):
            # Precompute length normalization denominator
            field_norms: dict[str, float] = {}
            for field in fields:
                avgdl = self.field_avgdl[field]
                if avgdl == 0:
                    field_norms[field] = 1.0
                else:
                    b_f = self.b.get(field, 0.75)
                    doc_len = self.field_lengths[field][doc_idx]
                    field_norms[field] = 1.0 - b_f + b_f * (doc_len / avgdl)

            score = 0.0
            for term in query_tokens:
                idf = self.idf.get(term, 0.0)
                if idf == 0.0:
                    continue

                # Compute weighted pseudo-frequency
                pseudo_tf = 0.0
                for field in fields:
                    freq = self.field_term_counts[field][doc_idx].get(term, 0)
                    if freq > 0:
                        w_f = self.weights[field]
                        pseudo_tf += w_f * (freq / field_norms[field])

                # Apply k1 saturation
                if pseudo_tf > 0.0:
                    score += idf * (pseudo_tf / (pseudo_tf + self.k1))

            if score > 0:
                scored_indices.append((doc_idx, score))

        # Sort score
        scored_indices.sort(key=lambda item: item[1], reverse=True)
        ranked_doc_indices = [doc_idx for doc_idx, _ in scored_indices]
        df_merged = self._df_merged.iloc[ranked_doc_indices]
        return [DatasetItem(*data) for data in df_merged.itertuples(index=False)]
