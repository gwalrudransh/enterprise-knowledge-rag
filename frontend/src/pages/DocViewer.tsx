import { useEffect, useState } from "react";
import { getDoc, DocDetail } from "../api";

export default function DocViewer({ roles, docId, snippet, onClose }: { roles: string; docId: string; snippet?: string; onClose: () => void }) {
  const [doc, setDoc] = useState<DocDetail | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => { setDoc(null); setErr(""); getDoc(roles, docId).then(setDoc).catch(e => setErr(String(e.message))); }, [docId, roles]);
  useEffect(() => { document.querySelector("mark.hl")?.scrollIntoView({ block: "center" }); }, [doc]);
  return (
    <div className="scrim" onClick={onClose}>
      <aside className="drawer" onClick={e => e.stopPropagation()}>
        <div className="dhead"><div><div className="mono">{doc?.source ?? docId}</div>{doc && <div className="muted small">{doc.knowledge_base} · version {doc.version}</div>}</div>
          <button className="ghost" onClick={onClose}>Close</button></div>
        <div className="dbody">
          {err && <p className="warn">{err}</p>}
          {!doc && !err && <p className="muted">Loading…</p>}
          {doc?.chunks.map(c => {
            const hit = snippet && c.text.startsWith(snippet.slice(0, 80));
            return <p key={c.index} className="chunk">{hit ? <mark className="hl">{c.text}</mark> : c.text}
              <small>{c.page ? `page ${c.page}` : c.sheet ? `sheet ${c.sheet}` : c.heading ?? ""}</small></p>;
          })}
        </div>
      </aside>
    </div>
  );
}
