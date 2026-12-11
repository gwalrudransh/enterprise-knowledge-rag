"""Citation verification: is each cited claim actually supported by the cited source?

Checks per sentence: (1) every number in the claim appears in the cited source, and
(2) enough of the claim's content words overlap with it. Sentences failing either
check are reported as unsupported, and citations are marked verified or not.
"""
import re
from dataclasses import dataclass

from app.embeddings import tokenize
from app.generation import Answer
from app.retrieval.base import Hit

STOP = set("the a an and or of to in on for is are was were be by with as at from that this it its "
           "within must may can will per each any all".split())
MIN_OVERLAP = 0.5


def _content_words(text: str) -> set[str]:
    return {t for t in tokenize(text) if t not in STOP and not t.isdigit()}


def _numbers(text: str) -> set[str]:
    return set(re.findall(r"\d+(?:\.\d+)?", text.replace(",", "")))


@dataclass
class ClaimCheck:
    sentence: str
    cited: list[int]
    supported: bool
    reason: str


def split_claims(answer: str) -> list[str]:
    # A citation marker belongs to the sentence it follows ("... year. [1] Next"), so never
    # split between a sentence end and its marker.
    parts = re.split(r"(?<=[.!?])\s+(?!\[\d+\])|(?<=\])\s+|\n+", answer)
    return [s.strip() for s in parts if s.strip()]


def verify_answer(answer: Answer, hits: list[Hit]) -> tuple[list[ClaimCheck], Answer]:
    checks: list[ClaimCheck] = []
    ok_cites: set[int] = set()
    bad_cites: set[int] = set()
    for sent in split_claims(answer.answer):
        cited = [int(n) for n in re.findall(r"\[(\d+)\]", sent) if 1 <= int(n) <= len(hits)]
        claim = re.sub(r"\[\d+\]", "", sent)
        if not cited:
            checks.append(ClaimCheck(sent, [], False, "no citation"))
            continue
        source = " ".join(hits[n - 1].chunk.text for n in cited)
        missing = _numbers(claim) - _numbers(source)
        words = _content_words(claim)
        overlap = len(words & _content_words(source)) / len(words) if words else 1.0
        if missing:
            checks.append(ClaimCheck(sent, cited, False, f"numbers not in source: {sorted(missing)}"))
            bad_cites.update(cited)
        elif overlap < MIN_OVERLAP:
            checks.append(ClaimCheck(sent, cited, False, f"low overlap {overlap:.2f}"))
            bad_cites.update(cited)
        else:
            checks.append(ClaimCheck(sent, cited, True, "supported"))
            ok_cites.update(cited)
    for c in answer.citations:
        c.verified = c.n in ok_cites and c.n not in bad_cites
    return checks, answer
