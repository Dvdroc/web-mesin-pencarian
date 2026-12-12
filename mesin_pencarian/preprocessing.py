import os
import re
import unicodedata

import kagglehub
import nltk
import pandas as pd
from constant import dataset_path, processed_data_path, stopword_path
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize
from tqdm import tqdm


class PrePorcessing:
    def __init__(self):
        self.stopword = self.get_stopword()
        self.lemmatizer = WordNetLemmatizer()
        self.download_nltk_data()

    def get_dataset(self) -> str:
        """Download datasets from kaggle."""
        # Download Dataset
        path = kagglehub.dataset_download(
            "benhamner/nips-papers",
            output_dir=dataset_path,
        )

        return path

    def get_stopword(self) -> set:
        """Download english stopword dataset."""
        # Download stop word removal dataset
        stopword = kagglehub.dataset_download(
            "amirhoseinsedaghati/english-stopwords",
            output_dir=stopword_path,
        )

        # Load stopword dataset
        try:
            with open(
                os.path.join(stopword, "EN-Stopwords.txt"), encoding="utf-8"
            ) as stop_file:
                return set(stop_file.read().splitlines())
        except FileNotFoundError:
            print("File not found.")
            return None

    def download_nltk_data(self):
        """get nltk data."""
        nltk_dir = os.path.join(os.environ.get("VIRTUAL_ENV", ".venv"), "nltk_data")
        if nltk_dir not in nltk.data.path:
            nltk.data.path.insert(0, nltk_dir)
        nltk.download("punkt", download_dir=nltk_dir, quiet=True)
        nltk.download("punkt_tab", download_dir=nltk_dir, quiet=True)
        nltk.download("wordnet", download_dir=nltk_dir, quiet=True)

    def text_preprocessing(
        self,
        text: str,
        normalize_unicode: bool = True,
        remove_capitalization: bool = True,
        remove_punctuation: bool = True,
        tokenize: bool = True,
        remove_stopword_lemmatize: bool = True,
    ) -> str | list:
        """Process dataset."""
        # Unicode normalization
        if normalize_unicode:
            text = (
                unicodedata.normalize("NFKD", str(text))
                .encode("ASCII", "ignore")
                .decode("utf-8")
            )

        # Remove capitalization
        if remove_capitalization:
            text = text.lower()

        # Punctuation removal
        if remove_punctuation:
            text = re.sub(r"[^a-z0-9\s]", "", text)

        # Tokenization
        if tokenize:
            token = word_tokenize(text)
        else:
            return text

        # Stopword removal & Lemmatization
        if remove_stopword_lemmatize:
            return [
                self.lemmatizer.lemmatize(term)
                for term in token
                if term not in self.stopword
            ]
        else:
            return token

    def process_dataset(self):
        """Process dataset and combine into single csv."""
        dataset_path = self.get_dataset()

        df_papers = pd.read_csv(os.path.join(dataset_path, "papers.csv"))
        df_papers = df_papers.drop(columns=["event_type", "pdf_name", "paper_text"])
        tqdm.pandas(desc="Process Title")
        df_papers["title"] = df_papers["title"].progress_apply(self.text_preprocessing)
        tqdm.pandas(desc="Process Abstract")
        df_papers["abstract"] = df_papers["abstract"].progress_apply(
            self.text_preprocessing
        )

        df_authors = pd.read_csv(os.path.join(dataset_path, "authors.csv"))
        tqdm.pandas(desc="Process Author")
        df_authors["name"] = df_authors["name"].progress_apply(
            self.text_preprocessing, remove_stopword_lemmatize=False
        )

        df_paper_authors = pd.read_csv(os.path.join(dataset_path, "paper_authors.csv"))
        df_paper_authors = df_paper_authors.drop(columns="id")
        df_paper_authors = (
            df_paper_authors.groupby("paper_id")["author_id"].apply(list).reset_index()
        )
        author_data = dict(zip(df_authors["id"], df_authors["name"]))
        df_paper_authors["author_id"] = df_paper_authors["author_id"].apply(
            lambda author_list: [
                data
                for author in author_list
                if author in author_data
                for data in author_data[author]
            ]
        )
        df_paper_authors = pd.merge(
            df_papers,
            df_paper_authors,
            left_on="id",
            right_on="paper_id",
            how="left",
        )
        df_paper_authors = df_paper_authors.drop(columns="paper_id")

        df_paper_authors.to_csv(processed_data_path)
