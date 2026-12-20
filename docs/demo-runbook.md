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
- The model still encodes documents during searches. Test cold starts, response times and peak RAM before relying on a free instance. Search queries are stored in the database. Review retention and rate limits before sharing the public URL.
