"""Search by meaning: a small static embedding model (no torch) combined with the BM25 word ranking."""
import numpy as np
import streamlit as st

MODEL = "minishlab/potion-base-8M"
# Reciprocal rank fusion constant: damps the difference between neighboring ranks.
FUSION_K = 60


@st.cache_resource(show_spinner=False)
def load_model():
    """Downloads about 30 MB on first use. Raises if it cannot, so the failure is not cached."""
    from model2vec import StaticModel

    return StaticModel.from_pretrained(MODEL)


def normalize(vectors):
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.where(norms == 0, 1, norms)


def fuse(rankings, limit):
    """Positions that rank well in any of the rankings (lists of indices, best first)."""
    scores = {}
    for ranking in rankings:
        for rank, i in enumerate(ranking):
            scores[i] = scores.get(i, 0.0) + 1 / (FUSION_K + rank)
    return sorted(scores, key=lambda i: (-scores[i], i))[:limit]


class Hybrid:
    """Word and meaning search over one textsearch.Index. `encode` maps a list of texts to a 2-D array."""

    def __init__(self, index, encode):
        self.index, self.encode = index, encode
        self.vectors = normalize(encode([m["Passage"] for m in index.meta])) if index.meta else None

    def search(self, query, limit=10, pool=50):
        if self.vectors is None:
            return []
        similarity = self.vectors @ normalize(self.encode([query]))[0]
        meaning = [int(i) for i in np.argsort(-similarity)[:pool]]
        words = self.index.ranked(query)[:pool]
        return [self.index.meta[i] for i in fuse([words, meaning], limit)]
