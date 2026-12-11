import { useState } from "react";
import { Logo, go } from "../ui";
import { useSession } from "../session";

const Okta = <svg width="20" height="20" viewBox="0 0 24 24"><circle cx="12" cy="12" r="6.5" fill="none" stroke="#3d8bff" strokeWidth="4" /></svg>;
const Ms = <svg width="20" height="20" viewBox="0 0 24 24"><rect x="2" y="2" width="9.5" height="9.5" fill="#f25022" /><rect x="12.5" y="2" width="9.5" height="9.5" fill="#7fba00" /><rect x="2" y="12.5" width="9.5" height="9.5" fill="#00a4ef" /><rect x="12.5" y="12.5" width="9.5" height="9.5" fill="#ffb900" /></svg>;
const Goog = <svg width="20" height="20" viewBox="0 0 24 24"><path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" /><path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" /><path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z" /><path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" /></svg>;
const Kc = <svg width="20" height="20" viewBox="0 0 24 24"><path d="M12 2 21 7v10l-9 5-9-5V7z" fill="none" stroke="#4d9fe8" strokeWidth="2" strokeLinejoin="round" /><circle cx="10" cy="12" r="2.2" fill="#4d9fe8" /><path d="M12 12h6M16 12v2.5" stroke="#4d9fe8" strokeWidth="2" fill="none" strokeLinecap="round" /></svg>;
const SSO: [string, JSX.Element][] = [["Okta", Okta], ["Microsoft Entra ID", Ms], ["Google Workspace", Goog], ["SAML / Keycloak", Kc]];

const DOCS = [
  { n: "hr_leave_policy.docx", k: "hr", x: 5, y: 11, r: -4, d: 15, w: 190 }, { n: "legal_vendor_contract.pdf", k: "legal", x: 77, y: 9, r: 3, d: 18, w: 210 },
  { n: "it_security_sop.pdf", k: "it", x: 10, y: 57, r: 2, d: 17, w: 190 }, { n: "finance_budget_2026.xlsx", k: "finance", x: 78, y: 63, r: -3, d: 16, w: 210 },
  { n: "hr_remote_work.html", k: "hr", x: 3, y: 35, r: 3, d: 20, w: 170 }, { n: "it_vpn_sop.pdf", k: "it", x: 84, y: 37, r: -2, d: 19, w: 170 },
];
const CHIPS: [string, number, number, number][] = [["[1] p.3 · v2", 23, 26, 7], ["✓ verified", 73, 28, 8], ["[2] §Annual Leave", 15, 68, 9], ["routed: legal", 70, 68, 10]];

export default function Login() {
  const { signIn } = useSession();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async () => {
    setBusy(true); setErr("");
    try { await signIn(email, password); go("/ask"); } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  const sso = () => setErr("Single sign-on is set up per deployment and is not enabled here. Use your email and password.");
  return (
    <div className="login">
      <div className="bg" aria-hidden="true">
        <div className="gridbg" />
        {DOCS.map((d, i) => (
          <div key={i} className="dcard" style={{ left: d.x + "%", top: d.y + "%", width: d.w, ["--r" as string]: d.r + "deg", animationDuration: d.d + "s", animationDelay: -i * 2.3 + "s" }}>
            <div className="dh"><span className="mono">{d.n}</span><span className="ac">{d.k}</span></div>
            {[90, 70, 82, 55].map((w, j) => <div key={j} className="bar" style={{ width: w + "%" }} />)}
          </div>
        ))}
        <svg className="flows" viewBox="0 0 1280 820" preserveAspectRatio="none">
          {["M230 150 C 420 200, 520 330, 640 410", "M1080 130 C 900 200, 780 330, 640 410", "M240 540 C 420 520, 540 470, 640 410", "M1090 590 C 900 540, 760 470, 640 410"].map((d, i) =>
            <path key={i} d={d} className="flow" style={{ animationDuration: 6 + i + "s" }} />)}
          <circle cx="640" cy="410" r="7" className="node" />
        </svg>
        <div className="scan" />
        {CHIPS.map(([t, x, y, dur], i) => <div key={t} className="popchip mono" style={{ left: x + "%", top: y + "%", animationDuration: dur + "s", animationDelay: -i * 2.5 + "s" }}>{t}</div>)}
        <div className="vignette" />
      </div>
      <div className="lcol">
        <div className="center"><Logo size={34} word={28} /></div>
        <div className="center muted">Sign in to your workspace</div>
        <div className="card lcard">
          {SSO.map(([n, icon]) => <button key={n} className="sso" onClick={sso}><span className="ico">{icon}</span>Continue with {n}</button>)}
          <div className="or"><i />or use email<i /></div>
          <form onSubmit={e => { e.preventDefault(); submit(); }}>
            <label className="fld">Work email<input type="email" placeholder="you@company.com" value={email} onChange={e => setEmail(e.target.value)} autoComplete="username" required /></label>
            <label className="fld">Password<input type="password" placeholder="••••••••" value={password} onChange={e => setPassword(e.target.value)} autoComplete="current-password" required /></label>
            {err && <div className="warn small" role="alert">{err}</div>}
            <button className="btn block" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
          </form>
          <div className="lfoot"><span className="muted">Forgot password?</span><span className="ac">Request access</span></div>
        </div>
        <div className="center muted small">Roles come from your identity provider.<br />Access is enforced on every query.</div>
        <div className="center muted small mono">Demo: admin@citadel.dev · citadel-demo</div>
      </div>
    </div>
  );
}
