import { ReactNode } from "react";
import { useSession, PERSONAS } from "./session";

export const go = (path: string) => { location.hash = path; };

export function Logo({ size = 22, word = 17 }: { size?: number; word?: number }) {
  return (
    <a className="logo" href="#/" style={{ fontSize: word }}>
      <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true"><path d="M4 21V7h3.5v2.5h2V7h5v2.5h2V7H20v14h-5v-5a3 3 0 0 0-6 0v5Z" fill="var(--ac)" /></svg>
      Citadel
    </a>
  );
}

const TABS = [["Ask", "/ask"], ["Library", "/library"], ["Admin", "/admin"], ["Audit log", "/audit"]] as const;

export function AppHeader({ route, kbs }: { route: string; kbs: string[] }) {
  const { persona, setPersona, kb, setKb, signOut, account } = useSession();
  const isAdmin = persona.roles.includes("admin");
  return (
    <header className="appbar">
      <Logo />
      <nav className="tabs">
        {TABS.filter(([, p]) => isAdmin || (p !== "/admin" && p !== "/audit")).map(([t, p]) =>
          <a key={p} href={"#" + p} className={route === p ? "on" : ""}>{t}</a>)}
      </nav>
      <div className="right">
        {account
          ? <span className="sel">{account.email}<b className="mono ac">{account.roles.join(", ") || "employee"}</b></span>
          : <label className="sel">Viewing as:
              <select value={persona.label} onChange={e => setPersona(PERSONAS.find(p => p.label === e.target.value)!)}>
                {PERSONAS.map(p => <option key={p.label}>{p.label}</option>)}
              </select>
            </label>}
        <select className="pill-sel" value={kb} onChange={e => setKb(e.target.value)} aria-label="Knowledge base">
          <option value="">Auto-route</option>
          {kbs.map(k => <option key={k} value={k}>{k}</option>)}
        </select>
        <button className="ghost" onClick={() => { signOut(); go("/"); }}>Sign out</button>
      </div>
    </header>
  );
}

export const Pill = ({ children, on, onClick }: { children: ReactNode; on?: boolean; onClick?: () => void }) =>
  <button className={"pill" + (on ? " on" : "")} onClick={onClick}>{children}</button>;

export const Status = ({ tone, children }: { tone: "good" | "warn" | "mute"; children: ReactNode }) =>
  <span className={"status " + tone}><i />{children}</span>;
