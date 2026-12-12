"""Vercel entrypoint: serves the API under /api (and also at / in case the platform strips the prefix)."""
from fastapi import FastAPI

from app.api import app as api

app = FastAPI(title="Citadel (Vercel)")
app.mount("/api", api)
app.mount("/", api)
