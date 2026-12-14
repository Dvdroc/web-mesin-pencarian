"""Shared constant variable used across code."""

from dataclasses import dataclass

data_path = "mesin_pencarian/data"
dataset_path = f"{data_path}/dataset"
stopword_path = f"{data_path}/stopword"
processed_data_path = f"{data_path}/processed_data.parquet"
merged_dataset_path = f"{data_path}/merged_data.parquet"
tfidf_folder_path = f"{data_path}/tfidf"
bm25_okapi_index_path = f"{data_path}/bm25_okapi_index.joblib"
bm25f_index_path = f"{data_path}/bm25f_index.joblib"

column_list = ["title", "abstract", "author"]


@dataclass
class DatasetItem:
    """Dataclass containing search result item."""

    year: str
    title: str
    abstract: str
    authors: list[str]
