"""Query-result cache keyed by question, role set and index generation.

Redis when reachable, otherwise a process-local dict. Bumping the generation (done
after every index change) invalidates all entries, so stale answers never outlive
a document update. The key includes the caller's roles, so cached answers never
leak across permission levels.
"""
import hashlib
import json


class QueryCache:
    def __init__(self, redis_url: str | None = None, ttl: int = 3600):
        self.ttl, self.local, self.generation, self.r = ttl, {}, 0, None
        if redis_url:
            try:
                import redis
                self.r = redis.Redis.from_url(redis_url, socket_connect_timeout=1)
                self.r.ping()
            except Exception:
                self.r = None

    def _key(self, question, tags, kb, top_k):
        raw = json.dumps([question.strip().lower(), sorted(tags), kb, top_k, self.generation])
        return "rag:q:" + hashlib.sha256(raw.encode()).hexdigest()

    def get(self, question, tags, kb, top_k):
        k = self._key(question, tags, kb, top_k)
        if self.r:
            v = self.r.get(k)
            return json.loads(v) if v else None
        return self.local.get(k)

    def set(self, question, tags, kb, top_k, value: dict):
        k = self._key(question, tags, kb, top_k)
        if self.r:
            self.r.setex(k, self.ttl, json.dumps(value))
        else:
            self.local[k] = value

    def invalidate(self):
        self.generation += 1
        self.local.clear()
