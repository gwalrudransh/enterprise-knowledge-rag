import { useEffect, useRef, useState } from "react";
import { ask, Citation, QueryResult } from "../api";
import { useSession } from "../session";
import DocViewer from "./DocViewer";

type Turn = { id: number; question: string; result?: QueryResult; error?: string; ms?: number };

function Answer({ text, onCite }: { text: string; onCite: (n: number) => void }) {
  return <>{text.split(/(\[\d+\])/g).map((p, i) => {
    const m = p.match(/^\[(\d+)\]$/);
    return m ? <button key={i} className="cite" onClick={() => onCite(Number(m[1]))}>{m[1]}</button> : <span key={i}>{p}</span>;
  })}</>;
}

export default function Ask({ initial }: { initial?: string }) {
  const { persona, kb } = useSession();
  const [turns, setTurns] = useState<Turn[]>([]);
  const [active, setActive] = useState<number | null>(null);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [view, setView] = useState<{ docId: string; snippet?: string } | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const started = useRef(false);
  const seq = useRef(0);

  useEffect(() => { setTurns([]); setActive(null); }, [persona]);   // a new identity never sees the previous one's answers
  useEffect(() => { if (initial && !started.current) { started.current = true; submit(initial); } }, [initial]);
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [turns, active]);

  async function submit(q: string) {
    if (!q.trim() || busy) return;
    const id = ++seq.current;
    setInput(""); setBusy(true); setActive(null);
    setTurns(t => [...t, { id, question: q }]);
    const t0 = performance.now();
    try {
      const result = await ask(persona.roles, q, kb || null);
      setTurns(t => t.map(x => x.id === id ? { ...x, result, ms: Math.round(performance.now() - t0) } : x));
    } catch (e: any) {
      setTurns(t => t.map(x => x.id === id ? { ...x, error: e.message } : x));
    } finally { setBusy(false); }
  }

  const shown = active === null ? turns : turns.filter(t => t.id === active);
  const last = shown[shown.length - 1];
  const r = last?.result;
  const open = (c: Citation) => setView({ docId: c.doc_id, snippet: c.snippet });

  return (
    <div className="chat">
      <aside className="hist">
        <button className="btn block" onClick={() => { setActive(null); setTurns([]); }}>+ New question</button>
        <div className="label">Recent</div>
        {[...turns].reverse().map(t => <button key={t.id} className={"hitem" + (active === t.id ? " on" : "")} onClick={() => setActive(t.id)}>{t.question}</button>)}
        {turns.length === 0 && <p className="muted small">Your questions this session appear here.</p>}
      </aside>

      <section className="conv">
        <div className="scroll">
          {shown.length === 0 && (
            <div className="empty">
              <h2 className="mono">Ask your company's documents</h2>
              <p className="muted">Answers cite the exact source and are checked against it. Switch the persona above to see access control.</p>
              <div className="chips">{["How many days of annual leave do I get?", "How quickly must a security incident be reported?", "What is the supplier liability cap in the Acme contract?", "What is the Engineering annual budget?"].map(s =>
                <button key={s} className="pill" onClick={() => submit(s)}>{s}</button>)}</div>
            </div>
          )}
          {shown.map(t => (
            <div key={t.id} className="turn">
              <div className="q">{t.question}</div>
              {t.error && <div className="warn">{t.error}</div>}
              {!t.result && !t.error && <div className="muted">Searching…</div>}
              {t.result && <div className="a">
                <p><Answer text={t.result.answer} onCite={n => { const c = t.result!.citations.find(c => c.n === n); if (c) open(c); }} /></p>
                <div className="badges">
                  {t.result.has_sources && <span className={"badge " + (t.result.fully_verified ? "ok" : "warn")}>{t.result.fully_verified ? "✓ Verified" : "⚠ Not fully verified"}</span>}
                  <span className="badge">routed: {Array.isArray(t.result.routed_to) ? t.result.routed_to.join(", ") : "all"}</span>
                  {t.result.cached && <span className="badge">cached</span>}
                </div>
                {t.result.verification.filter(c => !c.supported).map((c, k) => <div key={k} className="flag">Unsupported claim: “{c.sentence}” ({c.reason})</div>)}
              </div>}
            </div>
          ))}
          <div ref={endRef} />
        </div>
        <form className="inputbar" onSubmit={e => { e.preventDefault(); submit(input); }}>
          <div className="askbar"><span className="ac mono">&gt;</span>
            <input value={input} onChange={e => setInput(e.target.value)} placeholder="Ask a question…" disabled={busy} />
            <button className="btn sm" disabled={busy || !input.trim()}>Ask</button></div>
        </form>
      </section>

      <aside className="side">
        <div className="label">Sources</div>
        {!r && <p className="muted small">Sources for the latest answer appear here.</p>}
        {r?.citations.map(c => (
          <button key={c.n} className="src" onClick={() => open(c)}>
            <b>[{c.n}] {c.source}</b>
            <span className="muted small">{c.location} · v{c.version}{c.verified === false ? " · ⚠ unverified" : c.verified ? " · ✓ verified" : ""}</span>
            <span className="muted small snip">{c.snippet}</span>
          </button>))}
        {r && !r.has_sources && <p className="muted small">No source passages found for this question.</p>}
        {r && <>
          <div className="label">Pipeline</div>
          <div className="pipe mono small">
            <div>routed → <span className="ac">{Array.isArray(r.routed_to) ? r.routed_to.join(", ") : "all"}</span></div>
            <div>hits → {r.citations.length}</div>
            <div>verify → {r.verification.filter(c => c.supported).length}/{r.verification.length} claims</div>
            <div>latency → {last?.ms} ms{r.cached ? " (cached)" : ""}</div>
          </div></>}
      </aside>
      {view && <DocViewer roles={persona.roles} docId={view.docId} snippet={view.snippet} onClose={() => setView(null)} />}
    </div>
  );
}
