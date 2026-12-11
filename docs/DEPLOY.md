# Deploy on Vercel (two projects from this repo)

The UI and the API are separate Vercel projects. Both come from the same GitHub repo.

## 1. API project (FastAPI)
1. Vercel dashboard, **Add New, Project**, import `enterprise-knowledge-rag`.
2. **Root Directory**: leave as the repo root. **Framework Preset**: FastAPI (auto-detected; the entrypoint is set in `pyproject.toml` as `app.api:app`).
3. **Environment Variables**:

| Name | Value |
|---|---|
| `BACKEND` | `memory` |
| `AUTH_MODE` | `jwt` |
| `JWT_SECRET` | a long random string, for example `openssl rand -hex 32` (must be identical on every instance) |
| `SEED_DEMO` | `1` |
| `USERS_FILE` | `/tmp/users.json` |
| `INGEST_ROOT` | `/tmp` |
| `UPLOAD_DIR` | `/tmp/uploads` |
| `CORS_ORIGINS` | the UI URL from step 2, for example `https://citadel-ui.vercel.app` (set after step 2, then redeploy) |
| `ANTHROPIC_API_KEY` | optional: Claude-written answers instead of extractive ones |

4. Deploy and note the URL (for example `https://citadel-api.vercel.app`). `GET /health` should return `{"status":"ok"}`.

## 2. UI project (React + Vite)
1. **Add New, Project**, import the same repo.
2. **Root Directory**: `frontend`. Framework Preset: Vite.
3. **Environment Variable**: `VITE_API_URL` = the API URL from step 1 (no trailing slash).
4. Deploy, then put this URL into the API project's `CORS_ORIGINS` and redeploy the API.

Sign in with `admin@citadel.dev` / `legal@citadel.dev` / `finance@citadel.dev` / `exec@citadel.dev` / `employee@citadel.dev`, password `citadel-demo`.

## What to expect on serverless
- The slim install (`pip install .`, about 90 MB) has no Postgres, OpenSearch, Redis or neural models, so it runs the in-memory backend with hashing embeddings and an overlap reranker.
- Each function instance seeds its own demo accounts and the 14 documents in `demo/corpus` on its first request (a second or two). Uploads, the audit log and the index live in that instance's memory or `/tmp`, so they can disappear when the instance is recycled or differ between instances. It is a demo, not durable storage.
- For the real stack (pgvector, OpenSearch, Redis, cross-encoder) run `docker compose up -d` locally or on a VM and `pip install ".[stack]"`.
- The demo accounts and their password are public. Do not put real documents into a deployment that uses them.
