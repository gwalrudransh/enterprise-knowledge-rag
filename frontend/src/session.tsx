import { createContext, useContext, useEffect, useState, ReactNode } from "react";
import { login as apiLogin } from "./api";

export const PERSONAS = [
  { label: "Employee", roles: "" },
  { label: "Finance", roles: "finance" },
  { label: "Legal", roles: "legal" },
  { label: "Executive", roles: "executives" },
  { label: "Admin", roles: "admin" },
];
type Persona = (typeof PERSONAS)[number];
type Account = { email: string; roles: string[] } | null;
type Ctx = {
  persona: Persona; setPersona: (p: Persona) => void; kb: string; setKb: (k: string) => void;
  account: Account; signedIn: boolean; signIn: (email: string, password: string) => Promise<void>; signOut: () => void;
};
const C = createContext<Ctx>(null as unknown as Ctx);
export const useSession = () => useContext(C);

const readAccount = (): Account => { try { return JSON.parse(sessionStorage.getItem("citadel.account") ?? "null"); } catch { return null; } };

export function SessionProvider({ children }: { children: ReactNode }) {
  const [label, setLabel] = useState(localStorage.getItem("citadel.persona") ?? "Employee");
  const [kb, setKb] = useState("");
  const [account, setAccount] = useState<Account>(readAccount);
  useEffect(() => { localStorage.setItem("citadel.persona", label); }, [label]);
  // With a signed token the roles are the account's, never the switcher's (the server ignores the header anyway).
  const persona = account
    ? { label: account.email, roles: account.roles.join(",") }
    : PERSONAS.find(p => p.label === label) ?? PERSONAS[0];
  return (
    <C.Provider value={{
      persona, setPersona: p => setLabel(p.label), kb, setKb, account, signedIn: !!account,
      signIn: async (email, password) => {
        const r = await apiLogin(email, password);
        sessionStorage.setItem("citadel.token", r.token);
        const acc = { email: r.email, roles: r.roles };
        sessionStorage.setItem("citadel.account", JSON.stringify(acc));
        setAccount(acc);
      },
      signOut: () => { sessionStorage.removeItem("citadel.token"); sessionStorage.removeItem("citadel.account"); setAccount(null); },
    }}>{children}</C.Provider>
  );
}
