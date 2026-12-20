import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from core.database import engine
from models import Paper, Author, SearchQuery, paper_authors
from services.snapshot import HOSTED, Snapshot
from api.search import router as search_router
from api.papers import router as papers_router
from api.analytics import router as analytics_router
from api.evaluation import router as evaluation_router

app = FastAPI(title="ScholarlyX API", version="2.0.0",
              description="Hybrid academic research retrieval and text analytics platform")
origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
allowed = [origin.strip().rstrip("/") for origin in origins.split(",") if origin.strip()]
if "*" in allowed:
    raise ValueError("Set ALLOWED_ORIGINS to explicit frontend origins.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
# Dataset imports run privately with python -m ingestion.importer.
for router in (search_router, papers_router, analytics_router, evaluation_router):
    app.include_router(router)


@app.get("/")
def root():
    return {"name": "ScholarlyX API", "status": "running", "docs": "/docs"}


@app.get("/api/v1/health")
def health():
    try:
        with engine.connect() as conn:
            for table in (Paper, Author, SearchQuery, paper_authors):
                conn.execute(select(table).limit(0)).close()
            if HOSTED:
                from services.minilm import REV
                if conn.scalar(select(Snapshot.model).where(Snapshot.id == 1)) != REV:
                    raise HTTPException(503, "Build the hosted index first.")
            seeded = conn.execute(select(Paper.id).limit(1)).first() is not None
    except SQLAlchemyError:
        raise HTTPException(503, "Database or schema unavailable.") from None
    return {"status": "healthy", "database": "connected", "seeded": seeded}
