# Deploy on Vercel (one project, two services)

`vercel.json` defines a Vite frontend at `/` and the FastAPI backend at `/api`, so everything is on one domain (no CORS setup).

1. vercel.com, **Add New, Project**, import `enterprise-knowledge-rag`. Vercel reads `vercel.json` and shows the two services.
2. Before deploying, open **Environment Variables** and add:

| Name | Value |
|---|---|
| `BACKEND` | `memory` |
| `AUTH_MODE` | `jwt` |
| `JWT_SECRET` | a long random string (`openssl rand -hex 32`); must be the same on every instance |
| `SEED_DEMO` | `1` |
| `USERS_FILE` | `/tmp/users.json` |
| `INGEST_ROOT` | `/tmp` |
| `UPLOAD_DIR` | `/tmp/uploads` |
| `ANTHROPIC_API_KEY` | optional: Claude-written answers instead of extractive ones |

3. Deploy. Open `https://<your-project>.vercel.app/api/health` (should show `{"status":"ok"}`), then the site root, and sign in as `admin@citadel.dev` with password `citadel-demo`.

## What to expect on serverless
- The slim install (about 90 MB, no Postgres/OpenSearch/Redis/neural models) runs the in-memory backend with hashing embeddings and an overlap reranker.
- Each function instance seeds its own demo accounts and the 14 documents in `demo/corpus` on its first request (a second or two). Uploads, the audit log and the index live in that instance's memory or `/tmp`, so they can disappear when it is recycled or differ between instances. It is a demo, not durable storage.
- For the real stack (pgvector, OpenSearch, Redis, cross-encoder) run `docker compose up -d` and `pip install ".[stack]"` locally or on a VM.
- The demo accounts and their password are public. Do not put real documents into a deployment that uses them.
