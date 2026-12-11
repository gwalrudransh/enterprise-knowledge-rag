import { useState } from "react";
import { useRef } from "react";
import { DocSummary, ingest, SyncResult, uploadDoc } from "../api";
import { useSession } from "../session";
import { Status } from "../ui";

export default function Admin({ docs, blocked, onSync }: { docs: DocSummary[]; blocked: number; onSync: () => void }) {
  const { persona } = useSession();
  const [dir, setDir] = useState("data/corpus");
  const [busy, setBusy] = useState(false);
  const [res, setRes] = useState<SyncResult | null>(null);
  const [err, setErr] = useState("");
  const [last, setLast] = useState<number | null>(null);
  async function run() {
    setBusy(true); setErr(""); setRes(null);
    try { setRes(await ingest(persona.roles, dir)); setLast(Date.now()); onSync(); } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  }
  const [kb, setKb] = useState("hr");
  const [access, setAccess] = useState("all_employees");
  const [drag, setDrag] = useState(false);
  const [note, setNote] = useState("");
  const pick = useRef<HTMLInputElement>(null);
  async function upload(files: FileList | File[]) {
    setBusy(true); setErr(""); setNote("");
    const done: string[] = [];
    try {
      for (const f of Array.from(files)) {
        const r = await uploadDoc(persona.roles, f, kb, access);
        done.push(`${f.name}: ${r.updated.length ? "new version" : r.added.length ? "added" : "unchanged"}`);
      }
      setNote(done.join(" · ")); setLast(Date.now()); onSync();
    } catch (e: any) { setErr(e.message); setNote(done.join(" · ")); } finally { setBusy(false); }
  }
  const chunks = docs.reduce((a, d) => a + d.chunks, 0);
  const ago = last ? "just now" : "—";
  return (
    <div className="page">
      <div className="phead col"><h2 className="mono">Admin</h2><p className="muted">Manage documents: add files, watch indexing, set who may read them.</p></div>
      <div className="panel">
        <div className="kpis">
          <div><span className="muted small">Documents</span><b className="mono">{docs.length}</b></div>
          <div><span className="muted small">Chunks</span><b className="mono">{chunks}</b></div>
          <div><span className="muted small">Last sync</span><b className="mono ac">{ago}</b></div>
          <div><span className="muted small">Blocked</span><b className="mono warn">{blocked}</b></div>
        </div>
        <div className={"drop" + (drag ? " over" : "")}
          onDragOver={e => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
          onDrop={e => { e.preventDefault(); setDrag(false); upload(e.dataTransfer.files); }}>
          <div className="muted">Drop PDF, DOCX, XLSX or HTML here. Pick a knowledge base and who may read them.</div>
          <div className="row">
            <input className="pill-sel" value={kb} onChange={e => setKb(e.target.value)} aria-label="Knowledge base" placeholder="knowledge base" size={10} />
            <input className="pill-sel" value={access} onChange={e => setAccess(e.target.value)} aria-label="Access tags" placeholder="access tags" size={16} />
            <input ref={pick} type="file" multiple hidden accept=".pdf,.docx,.xlsx,.html,.htm" onChange={e => e.target.files && upload(e.target.files)} />
            <button className="btn sm" disabled={busy} onClick={() => pick.current?.click()}>{busy ? "Working…" : "Choose files"}</button>
          </div>
        </div>
        <div className="folder muted small">Or sync a server folder: <input className="inp mono" value={dir} onChange={e => setDir(e.target.value)} aria-label="Folder" />
          <button className="ghost" disabled={busy} onClick={run}>Sync folder</button></div>
        {note && <p className="ac pad small">{note}</p>}
        {err && <p className="warn pad">{err}</p>}
        {res && <p className="muted pad small">{res.added.length} added · {res.updated.length} updated · {res.unchanged.length} unchanged · {res.removed.length} removed · {res.chunks_indexed} chunks indexed</p>}
        <div className="trow thead adm"><div>Document</div><div>Knowledge base</div><div>Ver</div><div>Chunks</div><div>Access</div><div>Status</div></div>
        {docs.map(d => (
          <div key={d.doc_id} className="trow adm">
            <div className="mono ink">{d.doc_id}</div><div className="muted">{d.knowledge_base}</div><div className="muted">v{d.version}</div>
            <div className="muted">{d.chunks || "—"}</div><div className="muted">{d.access_tags.join(", ")}</div>
            <div>{d.chunks ? <Status tone="mute">Indexed</Status> : <Status tone="warn">Needs OCR</Status>}</div>
          </div>))}
        {docs.length === 0 && <p className="muted pad">No documents yet. Sync a folder to get started.</p>}
      </div>
    </div>
  );
}
