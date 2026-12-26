import { useEffect, useMemo, useState } from "react";
import { api } from "./api";
import HomePanel from "./components/HomePanel.jsx";
import InterviewPanel from "./components/InterviewPanel.jsx";
import MatchPanel from "./components/MatchPanel.jsx";
import CodingPanel from "./components/CodingPanel.jsx";
import DashboardPanel from "./components/DashboardPanel.jsx";
import Leaderboard from "./components/Leaderboard.jsx";
import { Alert, initials } from "./components/common.jsx";

const NAV = [
  { key: "home", label: "Home", icon: "layout-dashboard" },
  { key: "interview", label: "Mock interview", icon: "microphone" },
  { key: "match", label: "Resume match", icon: "target-arrow" },
  { key: "coding", label: "Coding", icon: "code" },
  { key: "progress", label: "Progress", icon: "chart-line" },
  { key: "leaderboard", label: "Leaderboard", icon: "trophy" },
];

function Login({ onLogin }) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      onLogin(await api.login(name, email));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login">
      <section className="login-copy">
        <span className="chip"><i className="ti ti-sparkles" aria-hidden="true" /> AI interview coach for placement season</span>
        <h1>Practise the interview <span className="grad">before</span> the interview.</h1>
        <p className="muted">Upload your resume, pick an interviewer persona, speak your answers, and watch your readiness climb with every session.</p>
        <ul className="feature-list">
          <li><i className="ti ti-microphone" aria-hidden="true" /> Voice answers with pace, filler-word, and hedge analysis</li>
          <li><i className="ti ti-target-arrow" aria-hidden="true" /> Resume-to-job matching with TF-IDF and cosine similarity</li>
          <li><i className="ti ti-chart-line" aria-hidden="true" /> Readiness score with a least-squares trend forecast</li>
          <li><i className="ti ti-code" aria-hidden="true" /> Coding round with hidden tests, hints, and live review</li>
        </ul>
      </section>
      <form className="card glass login-card" onSubmit={submit}>
        <h2>Sign in</h2>
        <p className="muted">Demo login. Your college email is your student ID.</p>
        <div className="field"><label>Full name</label><input value={name} onChange={(e) => setName(e.target.value)} required /></div>
        <div className="field"><label>College email</label><input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></div>
        <Alert>{error}</Alert>
        <button className="btn primary block" disabled={busy}>
          {busy ? "Signing in..." : <>Continue <i className="ti ti-arrow-right" aria-hidden="true" /></>}
        </button>
      </form>
    </div>
  );
}

function CommandPalette({ open, onClose, commands }) {
  const [query, setQuery] = useState("");
  useEffect(() => { if (open) setQuery(""); }, [open]);
  const list = useMemo(
    () => commands.filter((c) => c.label.toLowerCase().includes(query.toLowerCase())),
    [commands, query]
  );
  if (!open) return null;
  return (
    <div className="palette-backdrop" onClick={onClose}>
      <div className="palette glass" onClick={(e) => e.stopPropagation()}>
        <input
          autoFocus
          placeholder="Jump to a module…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && list[0]) { list[0].run(); onClose(); }
            if (e.key === "Escape") onClose();
          }}
        />
        <div className="palette-list">
          {list.map((c) => (
            <button key={c.label} onClick={() => { c.run(); onClose(); }}>
              <i className={`ti ti-${c.icon}`} aria-hidden="true" /> {c.label}
            </button>
          ))}
          {list.length === 0 && <p className="muted">No match.</p>}
        </div>
      </div>
    </div>
  );
}

export default function App() {
  const [user, setUser] = useState(() => {
    try { return JSON.parse(localStorage.getItem("if_user")); } catch { return null; }
  });
  const [tab, setTab] = useState("home");
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [backendOk, setBackendOk] = useState(true);

  useEffect(() => {
    api.health().then(() => setBackendOk(true)).catch(() => setBackendOk(false));
  }, []);

  useEffect(() => {
    const onKey = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((o) => !o);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const logout = () => {
    localStorage.removeItem("if_user");
    setUser(null);
  };

  const commands = [
    ...NAV.map((n) => ({ label: n.label, icon: n.icon, run: () => setTab(n.key) })),
    { label: "Log out", icon: "logout", run: logout },
  ];

  if (!user) {
    return (
      <div className="aurora">
        <Login onLogin={(u) => { localStorage.setItem("if_user", JSON.stringify(u)); setUser(u); }} />
      </div>
    );
  }

  return (
    <div className="aurora">
      <div className="app">
        <header className="topbar glass">
          <div className="brand"><span className="logo"><i className="ti ti-message-chatbot" aria-hidden="true" /></span>InterviewForge</div>
          <nav className="nav" aria-label="Main">
            {NAV.map((n) => (
              <button key={n.key} className={tab === n.key ? "nav-item active" : "nav-item"} onClick={() => setTab(n.key)}>
                <i className={`ti ti-${n.icon}`} aria-hidden="true" />
                <span>{n.label}</span>
              </button>
            ))}
          </nav>
          <div className="top-right">
            <button className="kbd-hint" onClick={() => setPaletteOpen(true)} title="Command palette">
              <i className="ti ti-command" aria-hidden="true" /> K
            </button>
            <div className="avatar" title={user.name}>{initials(user.name)}</div>
            <button className="icon-btn" onClick={logout} aria-label="Log out" title="Log out">
              <i className="ti ti-logout" aria-hidden="true" />
            </button>
          </div>
        </header>

        <main className="content">
          {!backendOk && (
            <Alert>The backend is not responding. Start it in the backend folder, then refresh this page.</Alert>
          )}
          {/* Panels stay mounted so an interview in progress survives a tab switch */}
          <div hidden={tab !== "home"}><HomePanel user={user} active={tab === "home"} onNavigate={setTab} /></div>
          <div hidden={tab !== "interview"}><InterviewPanel user={user} /></div>
          <div hidden={tab !== "match"}><MatchPanel active={tab === "match"} /></div>
          <div hidden={tab !== "coding"}><CodingPanel user={user} /></div>
          <div hidden={tab !== "progress"}><DashboardPanel user={user} active={tab === "progress"} /></div>
          <div hidden={tab !== "leaderboard"}><Leaderboard user={user} active={tab === "leaderboard"} /></div>
        </main>
      </div>
      <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} commands={commands} />
    </div>
  );
}
