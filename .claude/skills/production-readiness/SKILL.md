---
name: production-readiness
description: Use when reviewing logging, latency, caching, retries, observability and deployment for this service.
---
# Production readiness checklist
- Observability: Langfuse via `app/observability.observe` (no-op without keys). Add structured logs with request ids; never log restricted text.
- Latency: track p95 with the eval runner; cache answers in Redis (invalidated on index change); batch embeddings at ingest.
- Resilience: timeouts and retries (with backoff) around Anthropic, OpenSearch and Postgres calls; the cache must fail open to the local dict.
- Deployment: `Dockerfile`, `docker-compose.yml` (profile `app`), CI in `.github/workflows/ci.yml`. Health at `/health`.
- Known gaps: real auth, rate limiting, async I/O, load testing, migrations for the Postgres schema.
