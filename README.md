# ScholarlyX

[Live demo](https://scholarlyx.vercel.app/) · [API documentation](https://scholarlyx-api.onrender.com/docs) · [Deployment guide](docs/demo-runbook.md)

ScholarlyX searches 1,000 computer science papers from [OpenAlex](https://openalex.org/). Compare keyword and semantic rankings, filter by year or subject, and explore publication trends, six LDA topics and five K-Means clusters. The collection contains metadata and abstracts. Paper links lead to the source when available.

## Try it

1. Open [Discover papers](https://scholarlyx.vercel.app/search). The free API may need a minute to wake up after inactivity.
2. Search for `language models` with BM25, then switch to semantic or hybrid search and rerun the query.
3. Try `transformer AND vision` in Boolean mode or open [Text analytics](https://scholarlyx.vercel.app/analytics).

The demo records search text, method, result count and time in PostgreSQL. Avoid entering private information.

## How it works

| Method | Ranking or matching rule |
| --- | --- |
| Boolean | Inverted postings with AND, OR, NOT and parentheses |
| TF-IDF | Cosine similarity over individual terms and adjacent term pairs |
| BM25 | Term frequency and rarity with document-length normalization |
| Semantic | Cosine similarity between normalized MiniLM embeddings |
| Hybrid | 45% BM25 and 55% semantic similarity after min-max normalization |

The React and Vite frontend runs on Vercel. FastAPI runs on Render and reads PostgreSQL on Neon. A private Python job builds the index with quantized MiniLM, ONNX Runtime and scikit-learn. It writes the vectors, processed text and analytics together. The API caches that snapshot and encodes only the query for semantic or hybrid searches. A single worker handles one search at a time to stay within the 512 MB instance limit.

The [evaluation endpoint](backend/api/evaluation.py) takes ranked IDs and relevance judgments. Its `map` field reports average precision for a single query. Average across multiple judged queries for MAP.

## Run locally

Use Node.js 24, Python 3.12 and a separate PostgreSQL database for development. Start in the repository root.

### Backend

Create a virtual environment in `backend` and activate it.

```sh
cd backend
python -m venv .venv
```

Use `.\.venv\\Scripts\\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` on macOS or Linux. Copy `.env.example` to `.env` in this directory. Set DATABASE_URL to your development database, configure OPENALEX_API_KEY for imports, and use DATASET_SIZE=100 for a first run. Keep credentials out of Git.

For the same search implementation as the demo, run the following in the activated environment.

```sh
python -m pip install -r requirements-index.txt
python -m services.minilm
python init_db.py
python -m ingestion.importer
python build_index.py
```

Set SCHOLARLYX_HOSTED=1 in your terminal **before starting the server**. Use `$env:SCHOLARLYX_HOSTED="1"` in PowerShell or `export SCHOLARLYX_HOSTED=1` in a POSIX shell.

```sh
python -m uvicorn main:app --port 8000 --workers 1
```

Check [health](http://127.0.0.1:8000/api/v1/health) for a connected database and `seeded: true`. Rebuild the snapshot and restart the server after changing the corpus. The importer skips duplicates, so verify the final count.

### Frontend

In another terminal from the repository root, run the following and open [localhost:5173](http://localhost:5173).

```sh
cd frontend
npm ci
npm run dev
```

For production builds, set VITE_API_URL to your public HTTPS API base ending in `/api/v1`. Run `npm run lint` and `npm run build`. Never put database credentials in Vite variables.

### Tests and alternate runtime

From the indexing environment in `backend`, install pytest and httpx and run `python -m pytest -q tests/test_hosted.py` after downloading MiniLM. The test uses an isolated SQLite database.

The original on-demand implementation uses `requirements.txt` in a separate environment with SCHOLARLYX_HOSTED unset. It uses Sentence Transformers and recomputes document vectors during searches. See the [deployment guide](docs/demo-runbook.md) for the smaller hosted runtime.

## Author

[Aaryan Bose](https://github.com/aaryancodebase)
