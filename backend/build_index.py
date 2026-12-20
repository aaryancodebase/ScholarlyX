"""Run privately after importing papers. Publish a complete snapshot in one transaction."""
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
from analytics.clustering import cluster_documents
from analytics.topic_modeling import discover_topics
from core.database import SessionLocal, engine
from models import Paper
from services.minilm import REV, encode
from services.snapshot import Cleaner, Snapshot


def build():
    Snapshot.__table__.create(engine, checkfirst=True)
    cleaner = Cleaner(ENGLISH_STOP_WORDS - {"no", "nor", "not"})
    with SessionLocal() as db:
        papers = db.query(Paper).order_by(Paper.id).all()
        if not papers:
            raise RuntimeError("Import papers before building the index.")
        rows, vectors = [], bytearray()
        for paper in papers:
            text = f"{paper.title or ''}. {paper.abstract or ''}"
            rows.append([str(paper.id), paper.publication_year, paper.category, cleaner.process(text)])
            vectors.extend(encode(text).astype("<f4").tobytes())
        db.rollback()  # release the read transaction before training
    docs = [row[3] for row in rows]
    corpus = dict(rows=rows, stop=sorted(cleaner.stop), topics=discover_topics(docs, 6),
                  clusters=cluster_documents(docs, 5))
    with SessionLocal.begin() as db:
        db.merge(Snapshot(id=1, model=REV, corpus=corpus, vectors=bytes(vectors)))
    print(f"Indexed {len(rows)} papers. Restart the hosted API to refresh its cache.")


if __name__ == "__main__":
    build()
