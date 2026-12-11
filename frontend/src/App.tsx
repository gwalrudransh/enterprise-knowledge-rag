import { useEffect, useRef, useState } from "react";
import { ask, getDoc, ingest, listDocs, Citation, DocDetail, DocSummary, QueryResult, SyncResult } from "./api";

const PERSONAS = [
  { label: "Employee", roles: "" },
  { label: "Finance", roles: "finance" },
  { label: "Legal", roles: "legal" },
  { label: "Executive", roles: "executives" },
  { label: "Admin", roles: "admin" },
];
const SUGGESTIONS = ["How many days of annual leave do I get?", "How quickly must a security incident be reported?", "What is the supplier liability cap in the Acme contract?", "What is the Engineering annual budget?"];

type Turn = { question: string; result?: QueryResult; error?: string };
type Focus = { docId: string; chunkText?: string };

function renderAnswer(text: string, onCite: (n: number) => void) {
  return text.split(/(\[\d+\])/g).map((p, i) => {
    const m = p.match(/^\[(\d+)\]$/);
    return m ? <button key={i} className="cite-chip" onClick={() => onCite(Number(m[1]))}>{m[1]}</button> : <span key={i}>{p}</span>;
  });
}

export default function App() {
  const [persona, setPersona] = useState(PERSONAS[0]);
  const [kb, setKb] = useState<string>("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [tab, setTab] = useState<"document" | "library" | "admin">("library");
  const [docs, setDocs] = useState<DocSummary[]>([]);
  const [doc, setDoc] = useState<DocDetail | null>(null);
  const [focus, setFocus] = useState<Focus | null>(null);
  const [docError, setDocError] = useState("");
  const endRef = useRef<HTMLDivElement>(null);
  const isAdmin = persona.roles.includes("admin");

  const refreshDocs = () => listDocs(persona.roles).then(setDocs).catch(() => setDocs([]));
  useEffect(() => { refreshDocs(); setDoc(null); setFocus(null); setTurns([]); setTab("library"); }, [persona]);
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [turns]);
  useEffect(() => {
    if (!focus) return;
    setDocError("");
    getDoc(persona.roles, focus.docId).then(setDoc).catch(e => { setDoc(null); setDocError(String(e.message)); });
    setTab("document");
  }, [focus]);
  useEffect(() => { document.querySelector("mark.hl")?.scrollIntoView({ block: "center", behavior: "smooth" }); }, [doc, focus]);

  async function submit(q: string) {
    if (!q.trim() || busy) return;
    setInput(""); setBusy(true);
    setTurns(t => [...t, { question: q }]);
    try {
      const result = await ask(persona.roles, q, kb || null);
      setTurns(t => t.map((x, i) => (i === t.length - 1 ? { ...x, result } : x)));
    } catch (e: any) {
      setTurns(t => t.map((x, i) => (i === t.length - 1 ? { ...x, error: e.message } : x)));
    } finally { setBusy(false); }
  }
  const kbs = [...new Set(docs.map(d => d.knowledge_base))];

  return (
    <div className="app">
      <header>
        <div className="brand"><span className="logo">◈</span> Knowledge Workspace</div>
        <div className="controls">
          <label>Viewing as
            <select value={persona.label} onChange={e => setPersona(PERSONAS.find(p => p.label === e.target.value)!)}>
              {PERSONAS.map(p => <option key={p.label}>{p.label}</option>)}
            </select>
          </label>
          <label>Knowledge base
            <select value={kb} onChange={e => setKb(e.target.value)}>
              <option value="">Auto-route</option>
              {kbs.map(k => <option key={k} value={k}>{k}</option>)}
            </select>
          </label>
        </div>
      </header>

      <main>
        <section className="pane chat">
          <div className="scroll">
            {turns.length === 0 && (
              <div className="empty">
                <h2>Ask your company's documents</h2>
                <p>Answers cite the exact source and are checked against it. Switch persona to see access control.</p>
                <div className="suggestions">{SUGGESTIONS.map(s => <button key={s} onClick={() => submit(s)}>{s}</button>)}</div>
              </div>
            )}
            {turns.map((t, i) => (
              <div key={i} className="turn">
                <div className="q">{t.question}</div>
                {t.error && <div className="err">{t.error}</div>}
                {!t.result && !t.error && <div className="a muted">Searching…</div>}
                {t.result && (
                  <div className="a">
                    <p>{renderAnswer(t.result.answer, n => { const c = t.result!.citations.find(c => c.n === n); if (c) setFocus({ docId: c.doc_id, chunkText: c.snippet }); })}</p>
                    <div className="badges">
                      {t.result.has_sources && <span className={"badge " + (t.result.fully_verified ? "ok" : "warn")}>{t.result.fully_verified ? "✓ Verified against sources" : "⚠ Not fully verified"}</span>}
                      <span className="badge">Routed: {Array.isArray(t.result.routed_to) ? t.result.routed_to.join(", ") : "all KBs"}</span>
                      {t.result.cached && <span className="badge">cached</span>}
                    </div>
                    {t.result.verification.filter(c => !c.supported).map((c, k) => <div key={k} className="flag">Unsupported claim: “{c.sentence}” ({c.reason})</div>)}
                    <div className="cites">
                      {t.result.citations.map((c: Citation) => (
                        <button key={c.n} className="cite-card" onClick={() => setFocus({ docId: c.doc_id, chunkText: c.snippet })}>
                          <div className="cite-head"><b>[{c.n}] {c.source}</b><span>{c.location} · v{c.version}{c.verified === false ? " · ⚠" : c.verified ? " · ✓" : ""}</span></div>
                          <div className="snip">{c.snippet}</div>
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ))}
            <div ref={endRef} />
          </div>
          <form onSubmit={e => { e.preventDefault(); submit(input); }}>
            <input value={input} onChange={e => setInput(e.target.value)} placeholder="Ask a question…" disabled={busy} />
            <button disabled={busy || !input.trim()}>Ask</button>
          </form>
        </section>

        <section className="pane side">
          <nav>
            {(["library", "document", ...(isAdmin ? ["admin"] : [])] as const).map(t =>
              <button key={t} className={tab === t ? "on" : ""} onClick={() => setTab(t as any)}>{t[0].toUpperCase() + t.slice(1)}</button>)}
          </nav>
          <div className="scroll pad">
            {tab === "library" && (docs.length === 0
              ? <p className="muted">No documents visible. {isAdmin ? "Use the Admin tab to ingest a folder." : "Ask an admin to ingest documents."}</p>
              : docs.map(d => (
                <button key={d.doc_id} className="doc-row" onClick={() => setFocus({ docId: d.doc_id })}>
                  <b>{d.doc_id}</b><span>{d.knowledge_base} · v{d.version} · {d.chunks} chunks</span>
                  <span className="tags">{d.access_tags.map(t => <i key={t}>{t}</i>)}</span>
                </button>)))}
            {tab === "document" && (docError ? <p className="err">{docError}</p> : !doc ? <p className="muted">Select a citation or document.</p> : (
              <article>
                <h3>{doc.source}</h3>
                <p className="muted">{doc.knowledge_base} · version {doc.version}</p>
                {doc.chunks.map(c => {
                  const hit = focus?.chunkText && c.text.startsWith(focus.chunkText.slice(0, 80));
                  return <p key={c.index} className="chunk">{hit ? <mark className="hl">{c.text}</mark> : c.text}
                    <small>{c.page ? `page ${c.page}` : c.sheet ? `sheet ${c.sheet}` : c.heading ?? ""}</small></p>;
                })}
              </article>))}
            {tab === "admin" && isAdmin && <Admin roles={persona.roles} onDone={refreshDocs} />}
          </div>
        </section>
      </main>
    </div>
  );
}

function Admin({ roles, onDone }: { roles: string; onDone: () => void }) {
  const [dir, setDir] = useState("data/corpus");
  const [res, setRes] = useState<SyncResult | null>(null);
  const [err, setErr] = useState("");
  async function run() {
    setErr(""); setRes(null);
    try { setRes(await ingest(roles, dir)); onDone(); } catch (e: any) { setErr(e.message); }
  }
  return (
    <div>
      <h3>Sync documents</h3>
      <p className="muted">Re-indexes only new or changed files, bumps versions and removes deleted ones.</p>
      <div className="row"><input value={dir} onChange={e => setDir(e.target.value)} /><button onClick={run}>Sync</button></div>
      {err && <p className="err">{err}</p>}
      {res && <ul className="sync">
        <li><b>{res.added.length}</b> added</li><li><b>{res.updated.length}</b> updated (new version)</li>
        <li><b>{res.unchanged.length}</b> unchanged</li><li><b>{res.removed.length}</b> removed</li>
        <li><b>{res.chunks_indexed}</b> chunks indexed</li></ul>}
    </div>
  );
}
