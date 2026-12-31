# Operations runbook

## Start

```powershell
python scripts/build_pillow_backport.py --install --python .\.venv\Scripts\python.exe
.venv\Scripts\python.exe -m pip install -e ".[dev,documents]"
.venv\Scripts\python.exe scripts\generate_fixtures.py
$env:PYTHONPATH = "src"
.venv\Scripts\python.exe -m uvicorn provenyxis.api:app --host 127.0.0.1 --port 8100
```

## Validate

Use `/health`, `/readiness`, `/docs`, `/ui`, and `/metrics`. Upload with `X-Filename`; retrieve with `/v1/retrieve`. Runtime data is local under `data/runtime/` and is ignored by Git.

## Recovery

Stop the process, back up `data/runtime/provenyxis.sqlite3`, and restart. Repeated ingestion of unchanged content is idempotent. A failed new version does not activate its chunks.

## Security

Set `PROVENYXIS_API_KEY` for local authenticated access. Without it, the service exposes only public records. Do not expose this development service to a network without adding a real identity provider, TLS, rate limits, and policy administration.
