"""Search engine using Cosine Similarity model."""

import os

import joblib
import numpy as np
import pandas as pd
from constant import (
    DatasetItem,
    column_list,
    merged_dataset_path,
    processed_data_path,
    tfidf_folder_path,
)
from preprocessing import PrePorcessing
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class CosineSimilarity:
    """Cosine Similarity search module."""

    def __init__(self):
        self.weights = {
            "title": 0.40,
            "abstract": 0.20,
            "author": 0.10,
        }

        # Cache
        self._df_merged = pd.read_parquet(merged_dataset_path)
        self._fits: dict[str, TfidfVectorizer] = {}
        self._tfidf: dict[str, sparse.csr_matrix] = {}
        self.indexing()

    def get_tfidf(self, column: pd.Series):
        """Calculate tfidf and save the results."""
        column = column.apply(" ".join)

        vectorizer = TfidfVectorizer(token_pattern=r"\S+", lowercase=False)

        # Fit
        vectorizer.fit(column)
        joblib.dump(vectorizer, f"{tfidf_folder_path}/fit_{column.name}.joblib")

        # Transform
        tfidf_matrix = vectorizer.transform(column)
        sparse.save_npz(f"{tfidf_folder_path}/transform_{column.name}", tfidf_matrix)

    def indexing(self):
        """Get cache and other necessary data for search."""
        # Compute tfidf
        if not os.path.exists(tfidf_folder_path):
            os.makedirs(tfidf_folder_path, exist_ok=True)
            df = pd.read_parquet(processed_data_path)

            for column in column_list:
                self.get_tfidf(df[column])

        for column in column_list:
            self._fits[column] = joblib.load(f"{tfidf_folder_path}/fit_{column}.joblib")
            self._tfidf[column] = sparse.load_npz(f"{tfidf_folder_path}/transform_{column}.npz")

    def search(self, query: str) -> list[DatasetItem]:
        """Get text ranking using cosine similarity."""
        score = np.zeros(len(self._df_merged))
        for column in column_list:
            # Transform the query
            processed_query = " ".join(PrePorcessing().text_preprocessing(query))
            query_tfidf = self._fits[column].transform([processed_query])

            # Calculate cosine similarity
            column_score = cosine_similarity(self._tfidf[column], query_tfidf).flatten()

            # Add cosine similarity result to score
            score += self.weights[column] * column_score

        # Process result
        rank = np.argsort(score)[::-1]
        rank_result = [index for index in rank if score[index] > 0]

        df_merged = self._df_merged.iloc[rank_result].copy()

        return [DatasetItem(*data) for data in df_merged.itertuples(index=False)]
