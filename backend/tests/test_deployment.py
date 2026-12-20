"""Exercise the public API against an isolated, disposable database."""
import os
import subprocess
import sys
from pathlib import Path


def test_public_api(tmp_path):
    env = dict(os.environ, DATABASE_URL="sqlite:///" + (tmp_path / "test.db").as_posix(),
               ALLOWED_ORIGINS="https://demo.example")
    subprocess.run([sys.executable, "-c", """
from fastapi.testclient import TestClient
from main import app, engine
from models import Base
client = TestClient(app)
assert client.post('/api/v1/admin/import').status_code == 404
assert client.get('/api/v1/health').status_code == 503
Base.metadata.create_all(engine)
assert client.get('/api/v1/health').json()['seeded'] is False
for origin, expected in [('https://demo.example', 200), ('https://elsewhere.example', 400)]:
    response = client.options('/api/v1/search', headers={
        'Origin': origin, 'Access-Control-Request-Method': 'POST',
        'Access-Control-Request-Headers': 'content-type'})
    assert response.status_code == expected
    assert response.headers.get('access-control-allow-origin') == (origin if expected == 200 else None)
"""], cwd=Path(__file__).resolve().parents[1], env=env, check=True)
