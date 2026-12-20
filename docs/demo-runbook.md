# ScholarlyX deployment checklist

This first patch prepares routing and API access. Measure peak memory with the actual model and corpus before publishing.

## Private setup

1. From backend, install the requirements in a virtual environment. Store DATABASE_URL and OPENALEX_API_KEY in an ignored backend/.env file. Start with DATASET_SIZE=100.
2. Run `python init_db.py` and then `python -m ingestion.importer`. Confirm that the import inserted records. The website has no import endpoint.
3. Run `python -m pytest -q tests`. Use `python -m uvicorn main:app --reload` for local testing. Local browser origins default to port 5173.

## Hosting checks

- Keep database credentials on the backend. Set ALLOWED_ORIGINS to the exact HTTPS frontend origin without a path. Separate additional trusted origins with commas.
- Use frontend as the Vercel root. Set VITE_API_URL to the public HTTPS API URL ending in /api/v1 and rebuild. Only public values belong in VITE variables.
- Check /api/v1/health for HTTP 200 and seeded true, then verify the overview count. Refresh /search directly and run all five search methods. Check topics and clusters.
- The original local mode still encodes documents during searches. Test cold starts, response times and peak RAM before relying on a free instance. Search queries are stored in the database. Review retention and rate limits before sharing the public URL.

## Step 2 — hosted mode

Use Python 3.12 in two separate environments. Run commands from backend.
Keep the existing requirements.txt for the original local app. For a public demo follow the steps below instead.

### Private index build

1. Install with `python -m pip install -r requirements-index.txt`. Configure DATABASE_URL privately using a direct PostgreSQL connection. Set OPENALEX_API_KEY only on the importing machine.
2. Run `python -m services.minilm` to fetch and verify the pinned quantized Xenova/all-MiniLM-L6-v2 model from Hugging Face. This CPU encoder needs no CUDA installation.
3. For a disposable smoke test, install pytest and httpx, then run `python -m pytest -q tests/test_hosted.py`. This test uses temporary SQLite and never touches your configured database.
4. Run `python init_db.py`, then `python -m ingestion.importer` if the dataset is missing. Start with DATASET_SIZE=100.
5. Run `python build_index.py`. This builds embeddings, processed text, six topics and five clusters in a single database snapshot. After any corpus or model change rebuild it and restart the API. Keep the corpus fixed between updates.

### Render service

- Root directory `backend`. Build with `python -m pip install -r requirements-hosted.txt && python -m services.minilm`.
- Set SCHOLARLYX_HOSTED=1, OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1, DATABASE_URL and ALLOWED_ORIGINS. Do not send model files or credentials to GitHub.
- Start with `python -m uvicorn main:app --host 0.0.0.0 --port $PORT --workers 1`. Health path is /api/v1/health.
- One active search per process. Concurrent searches receive HTTP 429. Test memory on the actual instance before publishing.

Hosted mode uses token filtering without WordNet, unigram and bigram TF-IDF without the local vocabulary cap, and quantized mean-pooled MiniLM vectors on raw text for both semantic and hybrid ranking. Rankings can differ from local mode. Analytics counts are fixed. The cached snapshot is intended for a small, static portfolio dataset.
