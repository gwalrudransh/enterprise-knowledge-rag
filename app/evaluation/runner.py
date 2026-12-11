"""Run the golden set through the pipeline and report metrics.

    python -m app.evaluation.runner [--ragas] [--out reports/eval.json]
"""
import argparse
import json
import time
from pathlib import Path

from app.config import settings
from app.generation import NOT_FOUND, answer_question
from app.retrieval.base import ALL_EMPLOYEES

from . import metrics as m


def mean(xs):
    xs = list(xs)
    return round(sum(xs) / len(xs), 4) if xs else None


def evaluate_pipeline(retriever, golden: list[dict], top_k: int = 5, llm=None, router=None) -> m.Report:
    rep = m.Report()
    for item in golden:
        tags = {ALL_EMPLOYEES, *item["roles"]}
        t0 = time.perf_counter()
        hits = retriever.search(item["question"], tags, top_k)
        ans = answer_question(item["question"], hits, llm=llm)
        latency = time.perf_counter() - t0
        row = {"question": item["question"], "latency_s": latency, "answer": ans.answer,
               "contexts": [h.chunk.text for h in hits]}
        if item.get("forbidden_docs"):
            row["access_violation"] = any(h.chunk.doc_id in item["forbidden_docs"] for h in hits)
        elif item.get("unanswerable"):
            row["abstained"] = ans.answer == NOT_FOUND or not any(h.score > 0 for h in hits[:1])
        else:
            if router is not None:
                routed = router.route(item["question"], tags)
                row["routing_correct"] = float(bool(routed) and item["docs"][0].split("_")[0] in routed)
            row.update(
                hit_rate=m.hit_rate(hits, item), context_precision=m.context_precision(hits, item),
                context_recall=m.context_recall(hits, item),
                citation_accuracy=m.citation_accuracy(ans.citations, item),
                answer_correct=float(all(m._norm(f) in m._norm(ans.answer) or
                                         any(m._norm(f) in m._norm(c.snippet) for c in ans.citations)
                                         for f in item["facts"])),
                reference=", ".join(item["facts"]))
        rep.per_question.append(row)
    q = [r for r in rep.per_question if "hit_rate" in r]
    rep.summary = {
        "n_questions": len(rep.per_question),
        "retrieval_hit_rate": mean(r["hit_rate"] for r in q),
        "context_precision": mean(r["context_precision"] for r in q),
        "context_recall": mean(r["context_recall"] for r in q),
        "citation_accuracy": mean(r["citation_accuracy"] for r in q),
        "answer_correctness": mean(r["answer_correct"] for r in q),
        "routing_accuracy": mean(r["routing_correct"] for r in q if "routing_correct" in r),
        "access_violations": sum(r.get("access_violation", False) for r in rep.per_question),
        "p95_latency_s": round(m.p95([r["latency_s"] for r in rep.per_question]), 4),
    }
    return rep


def run_ragas(rep: m.Report) -> dict:
    """Faithfulness and answer relevancy via Ragas (needs ANTHROPIC_API_KEY and `pip install .[eval]`)."""
    from anthropic import Anthropic
    from langchain_huggingface import HuggingFaceEmbeddings
    from ragas import EvaluationDataset, evaluate
    from ragas.embeddings import LangchainEmbeddingsWrapper
    from ragas.llms import llm_factory
    from ragas.metrics import AnswerRelevancy, Faithfulness

    llm = llm_factory("claude-sonnet-5-5", provider="anthropic",
                      client=Anthropic(api_key=settings.anthropic_api_key))
    emb = LangchainEmbeddingsWrapper(HuggingFaceEmbeddings(model_name="BAAI/bge-small-en-v1.5"))
    rows = [{"user_input": r["question"], "response": r["answer"],
             "retrieved_contexts": r["contexts"], "reference": r["reference"]}
            for r in rep.per_question if "reference" in r]
    result = evaluate(EvaluationDataset.from_list(rows),
                      metrics=[Faithfulness(), AnswerRelevancy()], llm=llm, embeddings=emb)
    return {k: float(v) for k, v in result._repr_dict.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--golden", default="data/golden_set.json")
    ap.add_argument("--corpus", default="data/corpus")
    ap.add_argument("--backend", default=settings.backend)
    ap.add_argument("--ragas", action="store_true")
    ap.add_argument("--out", default="reports/eval.json")
    a = ap.parse_args()

    from app.api import build_retriever
    from app.ingestion.pipeline import ingest_directory
    retriever = build_retriever(a.backend)
    chunks = ingest_directory(a.corpus)
    retriever.dense.index(chunks)
    retriever.sparse.index(chunks)
    from app.routing import KnowledgeBaseRouter
    router = KnowledgeBaseRouter().fit(chunks)
    rep = evaluate_pipeline(retriever, json.loads(Path(a.golden).read_text()), router=router)
    if a.ragas:
        rep.summary.update(run_ragas(rep))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"summary": rep.summary, "questions": rep.per_question}, indent=2))
    print(json.dumps(rep.summary, indent=2))


if __name__ == "__main__":
    main()
