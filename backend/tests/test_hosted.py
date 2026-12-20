"""Run with the indexing environment after python -m services.minilm."""
import os
from pathlib import Path
import subprocess
import sys

import pytest


def test_hosted(tmp_path):
    root = Path(__file__).resolve().parents[1]
    if not (root / ".minilm/model_quantized.onnx").exists():
        pytest.skip("Run python -m services.minilm to test hosted search")
    env = dict(os.environ, DATABASE_URL="sqlite:///" + (tmp_path / "corpus.db").as_posix(),
               SCHOLARLYX_HOSTED="1", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    subprocess.run([sys.executable, "-c", """
from fastapi.testclient import TestClient
from main import app
from core.database import Base, engine, SessionLocal
from models import Paper
from build_index import build
from services import snapshot

Base.metadata.create_all(engine)
client = TestClient(app)
assert client.get('/api/v1/health').status_code == 503
with SessionLocal.begin() as db:
    for i, text in enumerate(['neural learning', 'database indexing', 'computer vision',
                              'network routing', 'image recognition', 'data mining']):
        db.add(Paper(source_id=str(i), title=text, abstract=text, publication_year=2019+i, category=text))
build()
assert client.get('/api/v1/health').json()['seeded']
for feature in ['topics', 'clusters']:
    assert client.get('/api/v1/analytics/'+feature).json()['documents_used'] == 6
calls = []
original = snapshot.encode
snapshot.encode = lambda text: calls.append(text) or original(text)
for method in ['boolean', 'bm25', 'tfidf', 'semantic', 'hybrid']:
    payload = dict(method=method, query='database', year_from=2020, year_to=2020, category='DATA')
    response = client.post('/api/v1/search', json=payload)
    assert response.status_code == 200, response.text
    assert [row['title'] for row in response.json()['results']] == ['database indexing']
    payload.pop('category')
    payload['year_to'] = 2024
    result = client.post('/api/v1/search', json=payload).json()['results']
    assert result[0]['title'] == 'database indexing', (method,result)
assert calls == ['database'] * 4, calls
"""], env=env, cwd=root, check=True)
