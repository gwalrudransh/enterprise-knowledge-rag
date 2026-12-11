from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://rag:rag@localhost:5432/rag"
    opensearch_url: str = "http://localhost:9200"
    redis_url: str = "redis://localhost:6379/0"
    anthropic_api_key: str = ""
    backend: str = "memory"   # "memory" or "postgres_opensearch"
    ingest_root: str = "."        # /ingest may only read inside this directory
    upload_dir: str = "data/uploads"   # must be inside ingest_root
    max_upload_mb: int = 10
    min_relevance: float = 0.1    # passages sharing less than this fraction of the question's terms are dropped
    auth_mode: str = "dev"        # "dev": roles from X-User-Roles (local demo only). "jwt": signed bearer token required.
    jwt_secret: str = ""          # HS256 signing key; required for /auth/login and for auth_mode=jwt
    jwt_issuer: str = "citadel"
    jwt_ttl_minutes: int = 60
    users_file: str = "data/users.json"
    demo_corpus: str = "demo/corpus"   # committed synthetic documents used by SEED_DEMO
    seed_demo: bool = False       # SEED_DEMO=1: create demo accounts and index synthetic documents at startup
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    chunk_size: int = 800      # approx characters per chunk
    chunk_overlap: int = 120

    model_config = {"env_file": ".env"}


settings = Settings()
