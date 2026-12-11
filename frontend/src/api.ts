export const API = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export type Citation = { n: number; doc_id: string; source: string; location: string; snippet: string; version: number; verified: boolean | null };
export type Claim = { sentence: string; cited: number[]; supported: boolean; reason: string };
export type QueryResult = { answer: string; citations: Citation[]; routed_to: string[] | "all"; verification: Claim[]; fully_verified: boolean; has_sources: boolean; cached: boolean };
export type DocSummary = { doc_id: string; version: number; knowledge_base: string; chunks: number; access_tags: string[] };
export type DocChunk = { index: number; text: string; page: number | null; sheet: string | null; heading: string | null };
export type DocDetail = { doc_id: string; version: number; source: string; knowledge_base: string; chunks: DocChunk[] };
export type SyncResult = { added: string[]; updated: string[]; unchanged: string[]; removed: string[]; chunks_indexed: number };

async function call<T>(path: string, roles: string, init?: RequestInit): Promise<T> {
  const r = await fetch(API + path, { ...init, headers: { "Content-Type": "application/json", "X-User-Roles": roles, ...(init?.headers ?? {}) } });
  if (!r.ok) throw new Error(`${r.status} ${(await r.json().catch(() => ({ detail: r.statusText }))).detail ?? r.statusText}`);
  return r.json();
}

export const ask = (roles: string, question: string, knowledge_base: string | null) =>
  call<QueryResult>("/query", roles, { method: "POST", body: JSON.stringify({ question, knowledge_base }) });
export const listDocs = (roles: string) => call<DocSummary[]>("/documents", roles);
export const getDoc = (roles: string, id: string) => call<DocDetail>(`/documents/${encodeURIComponent(id)}`, roles);
export const ingest = (roles: string, directory: string) =>
  call<SyncResult>(`/ingest?directory=${encodeURIComponent(directory)}`, roles, { method: "POST" });

export type AuditEvent = { ts: number; roles: string; kind: "query" | "sync" | "access"; text: string; result: "verified" | "flagged" | "blocked" | "sync" | "no_answer" };
export const auditLog = (roles: string) => call<AuditEvent[]>("/audit", roles);

export async function uploadDoc(roles: string, file: File, knowledge_base: string, access_tags: string): Promise<SyncResult> {
  const fd = new FormData();
  fd.append("file", file); fd.append("knowledge_base", knowledge_base); fd.append("access_tags", access_tags);
  const r = await fetch(API + "/documents/upload", { method: "POST", body: fd, headers: { "X-User-Roles": roles } });
  if (!r.ok) throw new Error(`${r.status} ${(await r.json().catch(() => ({ detail: r.statusText }))).detail ?? r.statusText}`);
  return r.json();
}
