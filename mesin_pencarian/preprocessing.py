"""Data preprocessing and dataset preparation."""

import os
import re
import unicodedata

import kagglehub
import nltk
import pandas as pd
from constant import (
    dataset_path,
    merged_dataset_path,
    processed_data_path,
    stopword_path,
)
from nltk.corpus import wordnet
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize
from tqdm.auto import tqdm


class PrePorcessing:
    """Data preprocessing module."""

    def __init__(self):
        self.stopword = self.get_stopword()
        self.lemmatizer = WordNetLemmatizer()
        self.download_nltk_data()

    def get_dataset(self) -> str:
        """Download datasets from kaggle."""
        # Reuse the existing download when the required files are already present.
        if os.path.exists(os.path.join(dataset_path, "papers.csv")):
            return dataset_path

        # Download Dataset (force download to replace a partial/old output_dir)
        path = kagglehub.dataset_download(
            "benhamner/nips-papers",
            output_dir=dataset_path,
            force_download=True,
        )

        return path

    def get_stopword(self) -> set:
        """Download english stopword dataset."""
        # Reuse the existing stopword file when available.
        if os.path.exists(os.path.join(stopword_path, "EN-Stopwords.txt")):
            stopword = stopword_path
        else:
            # Download stop word removal dataset
            stopword = kagglehub.dataset_download(
                "amirhoseinsedaghati/english-stopwords",
                output_dir=stopword_path,
                force_download=True,
            )

        # Load stopword dataset
        try:
            with open(os.path.join(stopword, "EN-Stopwords.txt"), encoding="utf-8") as stop_file:
                return set(stop_file.read().splitlines())
        except FileNotFoundError:
            print("File not found.")
            return None

    def download_nltk_data(self):
        """Get nltk data."""
        nltk_dir = os.path.join(os.environ.get("VIRTUAL_ENV", ".venv"), "nltk_data")
        if nltk_dir not in nltk.data.path:
            nltk.data.path.insert(0, nltk_dir)
        nltk.download("punkt", download_dir=nltk_dir, quiet=True)
        nltk.download("punkt_tab", download_dir=nltk_dir, quiet=True)
        nltk.download("wordnet", download_dir=nltk_dir, quiet=True)

    def _expand_wordnet(self, tokens: list[str], max_synonyms: int = 2) -> list[str]:
        """Expand token using wordnet."""
        expanded = list(tokens)
        seen = set(tokens)

        for term in tokens:
            synsets = wordnet.synsets(term)
            if not synsets:
                continue

            added = 0
            for lemma in synsets[0].lemmas():
                synonym = lemma.name().lower().replace("_", " ")
                if " " not in synonym and synonym not in seen:
                    expanded.append(synonym)
                    seen.add(synonym)
                    added += 1
                    if added >= max_synonyms:
                        break

        return expanded

    def text_preprocessing(
        self,
        text: str,
        remove_stopword_lemmatize: bool = True,
        use_wordnet: bool = False,
    ) -> list[str]:
        """Process dataset and user queries."""
        # Unicode normalization
        text = unicodedata.normalize("NFKD", str(text)).encode("ASCII", "ignore").decode("utf-8")

        # Remove capitalization
        text = text.lower()

        # Punctuation removal
        text = re.sub(r"[^a-z0-9\s]", "", text)

        # Tokenization
        token = word_tokenize(text)

        # Stopword removal & Lemmatization
        if remove_stopword_lemmatize:
            filtered = [term for term in token if term not in self.stopword]
            if use_wordnet:
                filtered = self._expand_wordnet(filtered)
            return [self.lemmatizer.lemmatize(term) for term in filtered]
        else:
            return token

    def process_dataset(self):
        """Process dataset and combine into single csv."""
        dataset_path = self.get_dataset()

        df_papers = pd.read_csv(os.path.join(dataset_path, "papers.csv"))
        df_papers = df_papers.drop(columns=["event_type", "pdf_name", "paper_text"])
        df_papers = df_papers[df_papers["abstract"] != "Abstract Missing"]

        df_authors = pd.read_csv(os.path.join(dataset_path, "authors.csv"))

        df_paper_authors = pd.read_csv(os.path.join(dataset_path, "paper_authors.csv"))
        df_paper_authors = df_paper_authors.drop(columns="id")
        df_paper_authors = (
            df_paper_authors.groupby("paper_id")["author_id"].apply(list).reset_index()
        )

        # Merged dataset
        author_data = dict(zip(df_authors["id"], df_authors["name"], strict=False))
        df_paper_authors["author_id"] = df_paper_authors["author_id"].apply(
            lambda author_list: [
                author_data[author] for author in author_list if author in author_data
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
        df_paper_authors = df_paper_authors.drop(columns="id")
        df_paper_authors = df_paper_authors.rename(columns={"author_id": "author"})
        df_paper_authors = df_paper_authors.dropna()
        df_paper_authors.to_parquet(merged_dataset_path)

        # Proses dataset
        df_paper_authors["author"] = df_paper_authors["author"].str.join(" ")
        tqdm.pandas(desc="Process Title")
        df_paper_authors["title"] = df_paper_authors["title"].progress_apply(
            self.text_preprocessing
        )
        tqdm.pandas(desc="Process Abstract")
        df_paper_authors["abstract"] = df_paper_authors["abstract"].progress_apply(
            self.text_preprocessing
        )
        tqdm.pandas(desc="Process Author")
        df_paper_authors["author"] = df_paper_authors["author"].progress_apply(
            self.text_preprocessing, remove_stopword_lemmatize=False
        )

        df_paper_authors.to_parquet(processed_data_path)
