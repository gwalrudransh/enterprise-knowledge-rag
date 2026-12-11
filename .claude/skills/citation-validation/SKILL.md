---
name: citation-validation
description: Use when verifying generated answers are supported by retrieved source passages and citations are accurate.
---
# Citation validation
- Generation asks for `[n]` markers; `answer_question` keeps only markers that map to a real retrieved source.
- `app/verification.verify_answer` checks each sentence: it must cite a source, every number in it must appear in the cited text, and content-word overlap must be >= 0.5. It sets `Citation.verified` and returns per-claim verdicts.
- Known limit: lexical checks catch wrong numbers and unsupported claims, not subtle paraphrase errors. For those, add an LLM-based entailment check behind the same interface and measure it with the eval.
- Unsupported claims must be surfaced (`fully_verified: false`), never hidden.
- Tests: `tests/test_advanced.py` (supported claim, wrong number, missing citation).
