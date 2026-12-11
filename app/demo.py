"""Demo seeding (SEED_DEMO=1): synthetic documents, demo accounts and an initial index.
For `docker compose up demo-api demo-web` and local demos only. The demo password is public."""
import secrets
from pathlib import Path

from app import auth
from app.config import settings

DEMO_PASSWORD = "citadel-demo"
ACCOUNTS = [("employee@citadel.dev", []), ("finance@citadel.dev", ["finance"]), ("legal@citadel.dev", ["legal"]),
            ("exec@citadel.dev", ["executives"]), ("admin@citadel.dev", ["admin"])]


def seed(state, corpus_dir: str | None = None) -> dict:
    corpus_dir = corpus_dir or settings.demo_corpus
    if not settings.jwt_secret:
        settings.jwt_secret = secrets.token_hex(32)        # per-process; tokens do not survive a restart
    if not Path(settings.users_file).is_file():
        for email, roles in ACCOUNTS:
            auth.save_user(email, DEMO_PASSWORD, roles)
    if not (Path(corpus_dir) / "manifest.json").is_file():
        from scripts.generate_corpus import main as generate_corpus   # needs reportlab (dev extra)
        generate_corpus(corpus_dir)
    res = state.index.sync(corpus_dir)
    state.router.fit(state.index.all_chunks())
    return {"documents": len(state.index.registry), "chunks": res.chunks_indexed}


_seeded = False


def ensure_seeded(state) -> None:
    """Idempotent, called lazily on the first request (serverless hosts may not run startup events)."""
    global _seeded
    if settings.seed_demo and not _seeded:
        _seeded = True
        seed(state)
