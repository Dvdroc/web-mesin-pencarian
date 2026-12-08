"""Mesin pencari makalah multi-field (sama dengan notebook): TF-IDF cosine (A) dan BM25F (B)."""

import csv
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

FIELD_WEIGHTS = {"title": 3.0, "authors": 2.0, "abstract": 1.0}
FIELDS = list(FIELD_WEIGHTS)
K1, B_LEN = 1.2, 0.75
STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "been",
    "by",
    "for",
    "from",
    "has",
    "have",
    "in",
    "into",
    "is",
    "it",
    "its",
    "of",
    "on",
    "or",
    "that",
    "the",
    "this",
    "to",
    "was",
    "we",
    "with",
    "which",
    "using",
    "use",
    "based",
    "via",
    "can",
    "our",
    "their",
    "these",
    "those",
    "over",
    "than",
    "also",
    "not",
    "such",
    "both",
    "each",
    "between",
}

DEMO = [
    (
        "Neural networks for image classification",
        "A. Rahman; S. Lestari",
        "2019",
        "Neural networks learn hierarchical features for image classification and reduce error on benchmark datasets.",
    ),
    (
        "Neural language models",
        "S. Lestari; B. Wijaya",
        "2018",
        "Neural networks predict the next word in language modeling and improve perplexity on text corpora.",
    ),
    (
        "Support vector machines for text categorization",
        "B. Wijaya",
        "2017",
        "Support vector machines learn a maximum margin classifier for text classification with sparse features.",
    ),
    (
        "Graph clustering",
        "D. Pratama",
        "2016",
        "Spectral methods group nodes using graph structure and eigenvectors of the Laplacian matrix.",
    ),
    (
        "Convolutional architectures for visual recognition",
        "A. Rahman",
        "2020",
        "We study deep convolutional neural networks for recognition of objects in natural images.",
    ),
    (
        "Kernel methods for regression",
        "R. Hidayat; D. Pratama",
        "2015",
        "Kernel ridge regression and Gaussian processes are compared on several small datasets.",
    ),
    (
        "Reinforcement learning with policy gradients",
        "N. Kurniawan",
        "2019",
        "Policy gradient methods optimize expected reward for agents, using neural networks as the policy.",
    ),
    (
        "Topic models for document collections",
        "S. Lestari",
        "2014",
        "Latent Dirichlet allocation discovers topics in large document collections and supports retrieval.",
    ),
    (
        "Information retrieval with inverted indexes",
        "R. Hidayat",
        "2013",
        "Inverted indexes and TF-IDF weighting rank documents for keyword queries efficiently.",
    ),
    (
        "Clustering of high dimensional data",
        "D. Pratama; N. Kurniawan",
        "2018",
        "K-means and hierarchical clustering are evaluated on high dimensional embeddings of documents.",
    ),
    (
        "Recurrent networks for sequence prediction",
        "B. Wijaya; A. Rahman",
        "2017",
        "Recurrent neural networks model sequences such as speech and text with gated units.",
    ),
    (
        "Bayesian optimization of hyperparameters",
        "N. Kurniawan",
        "2016",
        "Bayesian optimization tunes hyperparameters of machine learning models with few evaluations.",
    ),
]


def stem(token):
    if len(token) > 4 and token.endswith("ies"):
        return token[:-3] + "y"
    if (
        len(token) > 3
        and token.endswith("s")
        and not token.endswith(("ss", "us", "is"))
    ):
        return token[:-1]
    return token


def tokenize(text):
    return [
        stem(t)
        for t in re.findall(r"[a-z0-9]+", (text or "").lower())
        if t not in STOPWORDS
    ]


def load_corpus(path):
    """Baca corpus.csv (title, authors, year, abstract). Jika tidak ada, pakai korpus demo."""
    path = Path(path)
    if not path.exists():
        return [
            dict(zip(("title", "authors", "year", "abstract"), r)) for r in DEMO
        ], True
    with path.open(encoding="utf-8-sig", newline="") as f:
        docs = [
            {
                k: (r.get(k) or "").strip()
                for k in ("title", "authors", "year", "abstract")
            }
            for r in csv.DictReader(f)
        ]
    if not docs:
        raise ValueError(f"{path} kosong.")
    return docs, False


class Mesin:
    def __init__(self, docs):
        self.docs = {
            i: d for i, d in enumerate(docs, 1)
        }  # doc_id mulai dari 1, urut seperti notebook
        tf = {
            i: {
                "title": Counter(tokenize(d["title"])),
                "authors": Counter(tokenize(d["authors"])),
                "abstract": Counter(tokenize(f"{d['abstract']} {d['year']}")),
            }
            for i, d in self.docs.items()
        }
        n = len(tf)
        df = Counter()
        for pf in tf.values():
            df.update(set().union(*pf.values()))
        self.vocab = {t: j for j, t in enumerate(sorted(df))}
        self.postings = defaultdict(dict)
        for i, pf in tf.items():
            for f, counts in pf.items():
                for t, c in counts.items():
                    self.postings[self.vocab[t]].setdefault(i, {})[f] = c
        self.length = {
            i: {f: sum(c.values()) for f, c in pf.items()} for i, pf in tf.items()
        }
        self.avg_len = {
            f: (sum(self.length[i][f] for i in self.length) / n) or 1.0 for f in FIELDS
        }
        self.idf_tfidf = {
            self.vocab[t]: 1 + math.log((1 + n) / (1 + c)) for t, c in df.items()
        }
        self.idf_bm25 = {
            self.vocab[t]: math.log(1 + (n - c + 0.5) / (c + 0.5))
            for t, c in df.items()
        }
        self.norms = {}
        for i, pf in tf.items():
            total = Counter()
            for c in pf.values():
                total.update(c)
            self.norms[i] = math.sqrt(
                sum((c * self.idf_tfidf[self.vocab[t]]) ** 2 for t, c in total.items())
            )

    def search(self, query, k=5, method="bm25f"):
        if k < 1:
            return []
        q = Counter(self.vocab[t] for t in tokenize(query) if t in self.vocab)
        if not q:
            return []
        scores = defaultdict(float)
        if method == "tfidf":
            qw = {t: c * self.idf_tfidf[t] for t, c in q.items()}
            qnorm = math.sqrt(sum(w * w for w in qw.values()))
            for t, w in qw.items():
                for i, pf in self.postings[t].items():
                    scores[i] += w * sum(pf.values()) * self.idf_tfidf[t]
            for i in scores:
                scores[i] /= qnorm * self.norms[i]
        elif method == "bm25f":
            for t, c in q.items():
                for i, pf in self.postings[t].items():
                    tfp = sum(
                        FIELD_WEIGHTS[f]
                        * n
                        / (1 - B_LEN + B_LEN * self.length[i][f] / self.avg_len[f])
                        for f, n in pf.items()
                    )
                    scores[i] += c * self.idf_bm25[t] * tfp / (K1 + tfp)
        else:
            raise ValueError("method harus 'tfidf' atau 'bm25f'")
        return sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:k]
