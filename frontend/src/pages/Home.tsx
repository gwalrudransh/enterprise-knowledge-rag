import { useState } from "react";
import { Logo, go } from "../ui";
import { useSession } from "../session";

const STEPS = [
  ["01", "Ingest", "PDF, DOCX, XLSX and HTML are parsed into page-aware chunks, versioned and tagged with who may read them."],
  ["02", "Retrieve", "BM25 and vector search run side by side, fused and reranked by a cross-encoder, filtered by the caller's roles."],
  ["03", "Verify", "Each claim is checked against the passage it cites. Wrong numbers and unsupported sentences are flagged."],
  ["04", "Cite", "Every answer links to the exact page, sheet or section, and the version it came from."],
];
const FEATS = [
  ["Hybrid retrieval", "BM25 plus dense vectors, fused with RRF, then cross-encoder reranking."],
  ["Access control", "Role filters run inside the search query, so restricted text never reaches the model."],
  ["Versioned index", "Only changed files are re-indexed. Citations name the exact revision."],
  ["Citation checks", "Numbers and claims are verified against the cited passage."],
  ["Query routing", "Questions go to the right knowledge base automatically."],
  ["Audit trail", "Every answer carries its file, page and version, so any claim can be checked later."],
];
const METRICS = ["Retrieval hit rate", "Context precision", "Context recall", "Faithfulness", "Citation accuracy", "p95 latency"];
const CHIPS = ["How many days of annual leave do I get?", "What is the supplier liability cap?", "How fast must incidents be reported?"];

export default function Home() {
  const { signedIn } = useSession();
  const [q, setQ] = useState("");
  const open = () => go(signedIn ? "/ask" : "/login");
  const ask = (text: string) => { if (text.trim()) go(`/ask?q=${encodeURIComponent(text)}`); };
  return (
    <div className="home">
      <div className="topnav">
        <Logo size={26} word={20} />
        <nav>
          <a href="#/">Product</a><a href="#how">How it works</a><a href="#security">Security</a>
          <a href="https://github.com/gwalrudransh/enterprise-knowledge-rag" target="_blank" rel="noreferrer">Docs</a>
          <button className="btn" onClick={open}>Open workspace</button>
        </nav>
      </div>
      <section className="hero">
        <div>
          <div className="kicker mono">$ citadel ask --verify --cite</div>
          <h1 className="mono">Query your docs. Ship with citations.</h1>
          <p className="lead">Citadel answers questions across every policy, SOP and contract, and shows the exact page it found each answer on.</p>
          <div className="row"><button className="btn lg" onClick={open}>Open workspace</button><a className="btn ghost lg" href="#how">See how it works</a></div>
        </div>
        <div className="card termcard mono">
          <div className="muted">routed: <b className="ac">legal</b> · hits: 5 · rerank: 38ms · p95: 410ms</div>
          <p className="sans">Total liability of the supplier is capped at 2 million USD per contract year. <span className="cite">1</span></p>
          <div className="ac">✓ verified · legal_vendor_contract.pdf · p3 · v1</div>
        </div>
      </section>
      <section className="try">
        <div className="kicker mono center">Try it now</div>
        <form className="askbar" onSubmit={e => { e.preventDefault(); ask(q); }}>
          <span className="ac mono">&gt;</span>
          <input value={q} onChange={e => setQ(e.target.value)} placeholder="Ask your company's documents…" />
          <button className="btn sm">Ask</button>
        </form>
        <div className="chips">{CHIPS.map(c => <button key={c} className="pill" onClick={() => ask(c)}>{c}</button>)}</div>
      </section>
      <section id="how" className="block">
        <div className="kicker mono">How it works</div>
        <h2 className="mono">From file to cited answer in four steps</h2>
        <div className="grid4">{STEPS.map(([n, t, d]) =>
          <div className="card" key={n}><div className="ac mono small">{n}</div><h3 className="mono">{t}</h3><p className="muted">{d}</p></div>)}</div>
      </section>
      <section id="security" className="block">
        <div className="kicker mono">Built for enterprises</div>
        <h2 className="mono">Everything an auditor asks for</h2>
        <div className="grid3">{FEATS.map(([t, d]) => <div className="feat" key={t}><h4 className="mono">{t}</h4><p className="muted">{d}</p></div>)}</div>
      </section>
      <section className="block">
        <div className="card metrics">
          <div>
            <div className="kicker mono">Quality you can audit</div>
            <h2 className="mono">Measured on every change</h2>
            <p className="muted">Retrieval and answer quality are scored against a golden question set on every update, so regressions show up before users see them.</p>
          </div>
          <div className="mgrid">{METRICS.map(m => <div className="mcell" key={m}><span className="ac">✓</span>{m}</div>)}</div>
        </div>
      </section>
      <footer className="foot"><Logo size={20} word={16} /><span className="muted small">Cited answers across every policy, SOP and contract.</span></footer>
    </div>
  );
}
