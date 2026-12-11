import { useState } from "react";
import { DocSummary, ingest, SyncResult } from "../api";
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
        <div className="drop">
          <div className="muted">Sync a folder to add, update or remove documents. Only changed files are re-indexed.</div>
          <div className="row"><input className="inp mono" value={dir} onChange={e => setDir(e.target.value)} aria-label="Folder" />
            <button className="btn sm" disabled={busy} onClick={run}>{busy ? "Syncing…" : "Sync folder"}</button></div>
        </div>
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
