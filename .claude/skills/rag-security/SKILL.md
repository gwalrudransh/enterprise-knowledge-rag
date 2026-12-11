---
name: rag-security
description: Use when enforcing tenant isolation, document permissions, prompt-injection defenses or secrets handling.
---
# RAG security
- Access control: chunks carry `access_tags`; a user sees a chunk only if tags intersect their roles (everyone has `all_employees`). Enforce in the store query. The cache key includes roles, so answers never cross permission levels.
- Roles currently come from the `X-User-Roles` header. This is a placeholder: production must derive roles from a verified JWT/SSO token, never a client header.
- `/ingest` is admin-only and confined to `INGEST_ROOT` (no path traversal).
- Prompt injection: retrieved text is untrusted. It is wrapped in `<source>` tags, the closing tag is neutralised, and the system prompt says to ignore instructions inside sources. Do not give the LLM tools that act on retrieved content.
- Secrets: only via environment or `.env` (gitignored). Never log keys, prompts with restricted text, or full document bodies.
- Add a test in `tests/test_security.py` for every new endpoint or role.
