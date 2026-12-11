import { createContext, useContext, useEffect, useState, ReactNode } from "react";

export const PERSONAS = [
  { label: "Employee", roles: "" },
  { label: "Finance", roles: "finance" },
  { label: "Legal", roles: "legal" },
  { label: "Executive", roles: "executives" },
  { label: "Admin", roles: "admin" },
];
type Persona = (typeof PERSONAS)[number];
type Ctx = { persona: Persona; setPersona: (p: Persona) => void; kb: string; setKb: (k: string) => void; signedIn: boolean; signIn: () => void; signOut: () => void };
const C = createContext<Ctx>(null as unknown as Ctx);
export const useSession = () => useContext(C);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [label, setLabel] = useState(localStorage.getItem("citadel.persona") ?? "Employee");
  const [kb, setKb] = useState("");
  const [signedIn, setSignedIn] = useState(localStorage.getItem("citadel.in") === "1");
  useEffect(() => { localStorage.setItem("citadel.persona", label); }, [label]);
  const persona = PERSONAS.find(p => p.label === label) ?? PERSONAS[0];
  return (
    <C.Provider value={{
      persona, setPersona: p => setLabel(p.label), kb, setKb, signedIn,
      // Stand-in for SSO: the real build trusts roles from the identity provider's token.
      signIn: () => { localStorage.setItem("citadel.in", "1"); setSignedIn(true); },
      signOut: () => { localStorage.removeItem("citadel.in"); setSignedIn(false); },
    }}>{children}</C.Provider>
  );
}
