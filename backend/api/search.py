import time
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from core.database import get_db
from models import SearchQuery
from schemas.search import SearchRequest
from threading import BoundedSemaphore
from sqlalchemy.orm import selectinload
from models import Paper
from services.snapshot import HOSTED, get_index, tfidf
if not HOSTED:
    from services.indexing import PaperCorpus
    from services.tfidf import rank_tfidf
slots = BoundedSemaphore(1)
from services.boolean_retrieval import boolean_search, normalize_boolean_query
from services.bm25 import rank_bm25
from services.semantic_search import rank_semantic
from services.hybrid_search import rank_hybrid

router=APIRouter(prefix="/api/v1",tags=["Search"])
@router.post("/search")
def search(payload:SearchRequest,db:Session=Depends(get_db)):
    if not HOSTED:
        return _run(payload, db)
    if not slots.acquire(blocking=False):
        raise HTTPException(429, "Another search is running. Please try again shortly.")
    try:
        return _run(payload, db)
    finally:
        slots.release()


def _run(payload, db):
    started = time.perf_counter()
    if HOSTED:
        index = get_index(db)
        indices = index.select(payload)
        docs = [index.rows[i][3] for i in indices]
        cleaner = index.cleaner
    else:
        corpus = PaperCorpus(db)
        papers, docs = corpus.documents(payload.year_from, payload.year_to, payload.category)
        cleaner = corpus.preprocessor
    if not docs:
        return {"query":payload.query,"method":payload.method,"total":0,"took_ms":0,"results":[]}
    query = cleaner.process(payload.query)
    try:
        if payload.method=="boolean":
            ranked=[(i,1.0) for i in boolean_search(normalize_boolean_query(payload.query,cleaner),docs)]
        elif payload.method=="tfidf": ranked=(tfidf if HOSTED else rank_tfidf)(query,docs)
        elif payload.method=="bm25": ranked=rank_bm25(query,docs)
        elif HOSTED:
            semantic = index.semantic(payload.query, indices)
            ranked = semantic if payload.method == "semantic" else rank_hybrid(query, docs, semantic_scores=semantic)
        elif payload.method=="semantic": ranked=rank_semantic(payload.query,[f"{p.title or ''}. {p.abstract or ''}" for p in papers])
        else: ranked=rank_hybrid(query,docs)
    except ValueError:
        raise HTTPException(422, "Check the query and search operators.") from None
    except Exception:
        raise HTTPException(503, "Search service temporarily unavailable.") from None
    if HOSTED:
        ids = {i:index.paper_id(indices, i) for i, _ in ranked[:payload.limit]}
        matches = db.query(Paper).options(selectinload(Paper.authors)).filter(Paper.id.in_(list(ids.values()))).all()
        by_id = {p.id:p for p in matches}
        if len(by_id) != len(ids):
            raise HTTPException(503, "Paper collection changed. Refresh the index.")
        papers = {i:by_id[key] for i,key in ids.items()}
    results=[]
    for idx,score in ranked[:payload.limit]:
        p=papers[idx]
        results.append({"id":str(p.id),"title":p.title,"abstract":p.abstract,"year":p.publication_year,
            "citations":p.citation_count or 0,"category":p.category,"doi":p.doi,"url":p.paper_url,
            "authors":[a.name for a in p.authors],"score":round(float(score),6),
            "explanation":f"Ranked using {payload.method.upper()}."})
    elapsed=round((time.perf_counter()-started)*1000,2)
    db.add(SearchQuery(query_text=payload.query,search_type=payload.method,results_count=len(results)))
    db.commit()
    return {"query":payload.query,"method":payload.method,"total":len(ranked),"took_ms":elapsed,"results":results}
