import { useEffect, useState } from "react";
import { AuditEvent, auditLog } from "../api";
import { useSession } from "../session";
import { Pill, Status } from "../ui";

const FILTERS: [string, (e: AuditEvent) => boolean][] = [
  ["All events", () => true], ["Blocked", e => e.result === "blocked"],
  ["Flagged", e => e.result === "flagged"], ["Syncs", e => e.kind === "sync"],
];
const ago = (ts: number) => { const s = Math.max(1, Math.round(Date.now() / 1000 - ts)); return s < 90 ? `${s} sec` : s < 5400 ? `${Math.round(s / 60)} min` : `${Math.round(s / 3600)} hr`; };
const tone = (r: AuditEvent["result"]) => r === "verified" ? "good" : r === "blocked" || r === "flagged" ? "warn" : "mute";
const label: Record<AuditEvent["result"], string> = { verified: "Verified", flagged: "Flagged", blocked: "Blocked", sync: "Sync", no_answer: "No answer" };

export default function Audit({ onCount }: { onCount: (n: number) => void }) {
  const { persona } = useSession();
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [f, setF] = useState(0);
  const [err, setErr] = useState("");
  useEffect(() => {
    const load = () => auditLog(persona.roles).then(e => { setEvents(e); onCount(e.filter(x => x.result === "blocked").length); setErr(""); }).catch(e => setErr(e.message));
    load(); const t = setInterval(load, 5000); return () => clearInterval(t);
  }, [persona]);
  const rows = events.filter(FILTERS[f][1]);
  const csv = () => {
    const body = ["time,roles,kind,result,text", ...rows.map(e => [new Date(e.ts * 1000).toISOString(), e.roles, e.kind, e.result, `"${e.text.replace(/"/g, '""')}"`].join(","))].join("\n");
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([body], { type: "text/csv" })); a.download = "audit-log.csv"; a.click();
  };
  return (
    <div className="page">
      <div className="phead col"><h2 className="mono">Audit log</h2><p className="muted">Every question, block and sync, newest first.</p></div>
      <div className="panel">
        <div className="toolbar"><div className="row">{FILTERS.map(([n], i) => <Pill key={n} on={f === i} onClick={() => setF(i)}>{n}</Pill>)}</div>
          <button className="btn ghost sm" onClick={csv}>Export CSV</button></div>
        <div className="trow thead aud"><div>Time</div><div>User</div><div>Event</div><div>Result</div></div>
        {rows.map((e, i) => (
          <div key={i} className="trow aud"><div className="mono ink">{ago(e.ts)}</div><div className="ink">{e.roles}</div>
            <div className="ink">{e.text}</div><div><Status tone={tone(e.result)}>{label[e.result]}</Status></div></div>))}
        {err && <p className="warn pad">{err}</p>}
        {!err && rows.length === 0 && <p className="muted pad">No events yet. Ask a question or sync a folder.</p>}
      </div>
    </div>
  );
}
