---
name: api-testing
description: Use when writing unit, integration or API tests for this FastAPI service.
---
# API testing
- Run `python -m pytest -q`. Tests use in-memory stores via `api.build_state("memory", registry_path=None)`, so no services are needed.
- API tests use `fastapi.testclient.TestClient`; set `app.config.settings.ingest_root` with `monkeypatch` and pass `X-User-Roles: admin` to ingest.
- Cover: happy path, permission boundaries (role A vs role B on the same query), cache hit/invalidations, incremental sync (added/updated/unchanged/removed), and error codes (400/403).
- Write the failing test first, then the fix. Re-run only failing tests while iterating, then the full suite once before pushing.
- Real-backend tests (pgvector, OpenSearch, Redis) belong behind a marker and run only with `docker compose up -d`.
