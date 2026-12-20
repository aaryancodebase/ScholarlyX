"""A small read-only research corpus, refreshed by restarting the API."""
import os
import re
from collections import Counter
from math import log, sqrt
from threading import Lock
from uuid import UUID

from sqlalchemy import Column, Integer, JSON, LargeBinary, String
from fastapi import HTTPException
from core.database import Base
from services.minilm import REV, encode
import numpy as np

HOSTED = os.getenv("SCHOLARLYX_HOSTED") == "1"


class Snapshot(Base):
    __tablename__ = "scholarlyx_snapshots"
    id = Column(Integer, primary_key=True)
    model = Column(String(64), nullable=False)
    corpus = Column(JSON, nullable=False)
    vectors = Column(LargeBinary, nullable=False)


class Cleaner:
    def __init__(self, stop):
        self.stop = set(stop)

    def process(self, text):
        text = re.sub(r"https?://\S+|www\.\S+|<[^>]+>", " ", text.lower())
        return " ".join(w for w in re.findall(r"[a-z0-9]+(?:[+#]+)?", text) if w not in self.stop)


class Index:
    def __init__(self, row):
        self.data = row.corpus
        self.rows = self.data["rows"]
        self.cleaner = Cleaner(self.data["stop"])
        self.matrix = np.frombuffer(row.vectors, dtype="<f4").reshape(len(self.rows), 384)

    def select(self, payload):
        category = (payload.category or "").casefold()
        return [i for i, (_, year, field, _) in enumerate(self.rows)
                if (payload.year_from is None or year is not None and year >= payload.year_from)
                and (payload.year_to is None or year is not None and year <= payload.year_to)
                and category in (field or "").casefold()]

    def semantic(self, query, indices):
        scores = self.matrix @ encode(query)
        return sorted(enumerate(scores[indices].tolist()), key=lambda pair: pair[1], reverse=True)

    def paper_id(self, indices, rank):
        return UUID(self.rows[indices[rank]][0])


_cached = None
_lock = Lock()


def get_index(db):
    global _cached
    with _lock:
        if _cached is None:
            row = db.get(Snapshot, 1)
            if not row or row.model != REV:
                raise HTTPException(503, "The search index needs to be built.")
            _cached = Index(row)
        return _cached


def tfidf(query, docs):
    # Two passes keep only one document's term counts in memory at a time.
    def terms(doc):
        words = re.findall(r"\b\w\w+\b", doc)
        counts = Counter(words)
        counts.update(a + " " + b for a, b in zip(words, words[1:]))
        return counts

    df = Counter()
    for doc in docs:
        df.update(terms(doc).keys())
    df.update(terms(query).keys())

    def weights(doc):
        return {t: n * (1 + log((len(docs) + 2) / (df[t] + 1))) for t, n in terms(doc).items()}

    def norm(v):
        return sqrt(sum(x*x for x in v.values())) or 1

    q = weights(query)
    length = norm(q)
    scores = []
    for i, doc in enumerate(docs):
        v = weights(doc)
        scores.append((i, sum(v.get(t, 0) * w for t, w in q.items()) / (norm(v) * length)))
    return sorted(scores, key=lambda pair: pair[1], reverse=True)
