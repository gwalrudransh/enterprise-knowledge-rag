import { useEffect, useState } from "react";
import { DocSummary, listDocs } from "./api";
import { SessionProvider, useSession } from "./session";
import { AppHeader, go } from "./ui";
import Home from "./pages/Home";
import Login from "./pages/Login";
import Ask from "./pages/Ask";
import Library from "./pages/Library";
import Admin from "./pages/Admin";
import Audit from "./pages/Audit";

function useRoute() {
  const read = () => { const [p, q] = (location.hash.slice(1) || "/").split("?"); return { path: p, query: new URLSearchParams(q ?? "") }; };
  const [r, setR] = useState(read);
  useEffect(() => { const f = () => setR(read()); addEventListener("hashchange", f); return () => removeEventListener("hashchange", f); }, []);
  return r;
}

function Shell() {
  const { persona, signedIn } = useSession();
  const { path, query } = useRoute();
  const [docs, setDocs] = useState<DocSummary[]>([]);
  const [blocked, setBlocked] = useState(0);
  const isAdmin = persona.roles.includes("admin");
  const refresh = () => listDocs(persona.roles).then(setDocs).catch(() => setDocs([]));
  useEffect(() => { if (signedIn) refresh(); }, [persona, signedIn]);

  const redirect = path === "/" || path === "/login" ? null : !signedIn ? "/login" : (path === "/admin" || path === "/audit") && !isAdmin ? "/ask" : null;
  useEffect(() => { if (redirect) go(redirect); }, [redirect]);
  if (path === "/") return <Home />;
  if (path === "/login") return <Login />;
  if (redirect) return null;

  return (
    <div className="shell">
      <AppHeader route={path} kbs={[...new Set(docs.map(d => d.knowledge_base))]} />
      <main>
        {path === "/library" && <Library docs={docs} />}
        {path === "/admin" && <Admin docs={docs} blocked={blocked} onSync={refresh} />}
        {path === "/audit" && <Audit onCount={setBlocked} />}
        {path !== "/library" && path !== "/admin" && path !== "/audit" && <Ask key={persona.label + (query.get("q") ?? "")} initial={query.get("q") ?? undefined} />}
      </main>
    </div>
  );
}

export default function App() { return <SessionProvider><Shell /></SessionProvider>; }
