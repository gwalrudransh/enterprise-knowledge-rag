"""Langfuse tracing that degrades to a no-op when Langfuse is not configured."""
import os


def _enabled() -> bool:
    return bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"))


def observe(name: str | None = None, **kw):
    if _enabled():
        try:
            from langfuse import observe as lf_observe
            return lf_observe(name=name, **kw)
        except ImportError:
            pass
    return lambda fn: fn
