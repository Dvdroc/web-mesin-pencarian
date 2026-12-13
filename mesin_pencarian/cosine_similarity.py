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
    def __init__(self):
        self.weights = {
            "title": 0.40,
            "abstract": 0.20,
            "author": 0.10,
        }

    def get_tfidf(self, column: pd.Series):
        """Calculate tfidf and save the results"""
        column = column.apply(lambda data: " ".join(data))

        vectorizer = TfidfVectorizer(token_pattern=r"\S+", lowercase=False)

        # Fit
        vectorizer.fit(column)
        joblib.dump(vectorizer, f"{tfidf_folder_path}/fit_{column.name}.joblib")

        # Transform
        tfidf_matrix = vectorizer.transform(column)
        sparse.save_npz(f"{tfidf_folder_path}/transform_{column.name}", tfidf_matrix)

    def search(self, query: str) -> list[DatasetItem]:
        """Get text ranking using cosine similarity."""
        # Read processed data
        df = pd.read_parquet(processed_data_path)

        # Compute tfidf
        if not os.path.exists(tfidf_folder_path):
            os.makedirs(tfidf_folder_path, exist_ok=True)

            for column in column_list:
                self.get_tfidf(df[column])

        score = np.zeros(len(df))
        for column in column_list:
            # Load tfidf fits
            fits: TfidfVectorizer = joblib.load(
                f"{tfidf_folder_path}/fit_{column}.joblib"
            )
            tfidf: sparse.csr_matrix = sparse.load_npz(
                f"{tfidf_folder_path}/transform_{column}.npz"
            )

            # Transform the query
            query_tfidf = fits.transform(PrePorcessing().text_preprocessing(query))

            # Calculate cosine similarity
            column_score = cosine_similarity(tfidf, query_tfidf).flatten()

            # Add cosine similarity result to score
            score += self.weights[column] * column_score

        # Process result
        rank = np.argsort(score)[::-1]
        rank_result = [index for index in rank if score[index] > 0]

        df_merged = pd.read_parquet(merged_dataset_path)
        df_merged = df_merged.iloc[rank_result].copy()

        return [DatasetItem(*data) for data in df_merged.itertuples(index=False)]
