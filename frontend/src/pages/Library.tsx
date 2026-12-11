import { useState } from "react";
import { DocSummary } from "../api";
import { useSession } from "../session";
import DocViewer from "./DocViewer";

export default function Library({ docs }: { docs: DocSummary[] }) {
  const { persona, kb, setKb } = useSession();
  const [filter, setFilter] = useState("");
  const [open, setOpen] = useState<string | null>(null);
  const kbs = [...new Set(docs.map(d => d.knowledge_base))];
  const rows = docs.filter(d => d.doc_id.toLowerCase().includes(filter.toLowerCase()) && (!kb || d.knowledge_base === kb));
  return (
    <div className="page">
      <div className="phead"><h2 className="mono">Library</h2>
        <div className="row">
          <input className="inp" placeholder="Filter documents…" value={filter} onChange={e => setFilter(e.target.value)} />
          <select className="pill-sel" value={kb} onChange={e => setKb(e.target.value)}><option value="">All knowledge bases</option>{kbs.map(k => <option key={k}>{k}</option>)}</select>
        </div></div>
      <div className="panel">
        <div className="trow thead lib"><div>Document</div><div>KB</div><div>Ver</div><div>Chunks</div><div>Access</div></div>
        {rows.map(d => (
          <button key={d.doc_id} className="trow lib link" onClick={() => setOpen(d.doc_id)}>
            <div className="ink">{d.doc_id}</div><div><span className="pill sm">{d.knowledge_base}</span></div>
            <div className="ac mono">v{d.version}</div><div className="muted">{d.chunks}</div><div className="muted">{d.access_tags.join(" · ")}</div>
          </button>))}
        {rows.length === 0 && <p className="muted pad">No documents visible to this role.</p>}
      </div>
      {open && <DocViewer roles={persona.roles} docId={open} onClose={() => setOpen(null)} />}
    </div>
  );
}
