import { useEffect, useState } from "react";
import { api } from "../api";
import { Alert } from "./common.jsx";

export default function CodingPanel({ user }) {
  const [problems, setProblems] = useState([]);
  const [problem, setProblem] = useState(null);
  const [code, setCode] = useState("");
  const [result, setResult] = useState(null);
  const [review, setReview] = useState(null);
  const [hints, setHints] = useState([]);
  const [hintsLeft, setHintsLeft] = useState(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");

  const loadProblems = () => api.problems(user.email).then(setProblems).catch((e) => setMsg(e.message));
  const loadHints = () => api.dashboard(user.email).then((d) => setHintsLeft(d.hints.remaining_today)).catch(() => {});

  useEffect(() => {
    loadProblems();
    loadHints();
  }, [user.email]);

  async function open(slug) {
    setMsg("");
    try {
      const p = await api.problem(slug);
      setProblem(p);
      setCode(localStorage.getItem(`if_code_${slug}`) || p.starter_code);
      setResult(null);
      setReview(null);
      setHints([]);
    } catch (e) {
      setMsg(e.message);
    }
  }

  function editCode(value) {
    setCode(value);
    if (problem) localStorage.setItem(`if_code_${problem.slug}`, value);
  }

  function handleTab(e) {
    if (e.key !== "Tab") return;
    e.preventDefault();
    const { selectionStart: s, selectionEnd: end } = e.target;
    editCode(code.slice(0, s) + "    " + code.slice(end));
    requestAnimationFrame(() => {
      e.target.selectionStart = e.target.selectionEnd = s + 4;
    });
  }

  async function liveReview() {
    setBusy(true);
    setMsg("");
    try {
      setReview(await api.review(problem.slug, code));
    } catch (e) {
      setMsg(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function submit() {
    setBusy(true);
    setMsg("");
    try {
      const data = await api.submit(user.email, problem.slug, code);
      setResult(data);
      setReview(data.review);
      loadProblems();
      loadHints();
    } catch (e) {
      setMsg(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function getHint() {
    setMsg("");
    try {
      const h = await api.hint(user.email, problem.slug);
      setHintsLeft(h.remaining_today);
      if (h.hint) setHints((prev) => [...prev, { n: h.hint_number, text: h.hint }]);
      else setMsg(h.message);
    } catch (e) {
      setMsg(e.message);
    }
  }

  return (
    <section className="coding">
      <aside className="card problem-list">
        <div className="list-head">
          <h3>Problems</h3>
          <span className="pill mint">{hintsLeft ?? "–"} hints today</span>
        </div>
        {problems.map((p) => (
          <button key={p.slug} className={problem?.slug === p.slug ? "problem-item active" : "problem-item"} onClick={() => open(p.slug)}>
            <span className="problem-title">
              {p.solved ? <i className="ti ti-circle-check mint" aria-hidden="true" /> : <i className="ti ti-circle-dashed muted" aria-hidden="true" />}
              {p.title}
            </span>
            <small className="muted">{p.topic} · {p.difficulty}</small>
          </button>
        ))}
      </aside>

      <div className="workspace">
        {!problem ? (
          <div className="card empty">
            <i className="ti ti-code" aria-hidden="true" />
            <h2>Pick a problem to start</h2>
            <p className="muted">You have one shared daily hint allowance across all problems. Live review is free while you type.</p>
          </div>
        ) : (
          <>
            <div className="card">
              <div className="list-head">
                <h2>{problem.title}</h2>
                <span className="pill">{problem.difficulty} · {problem.topic}</span>
              </div>
              <p>{problem.statement}</p>
              <pre className="examples">{problem.examples.map((ex, i) => `Example ${i + 1}: ${problem.function_name}(${ex.args.map((a) => JSON.stringify(a)).join(", ")}) → ${JSON.stringify(ex.expected)}`).join("\n")}{problem.hidden_tests > 0 ? `\n+ ${problem.hidden_tests} hidden tests` : ""}</pre>
            </div>

            <div className="card">
              <div className="editor-bar">
                <span className="muted"><i className="ti ti-file-code" aria-hidden="true" /> solution.py</span>
                <div className="toolbar">
                  <button className="btn ghost" onClick={getHint} disabled={busy}><i className="ti ti-bulb" aria-hidden="true" /> Hint</button>
                  <button className="btn ghost" onClick={liveReview} disabled={busy}><i className="ti ti-eye-check" aria-hidden="true" /> Live review</button>
                  <button className="btn primary" onClick={submit} disabled={busy}><i className="ti ti-player-play" aria-hidden="true" /> {busy ? "Running..." : "Run & submit"}</button>
                </div>
              </div>
              <textarea className="editor" spellCheck={false} value={code} onChange={(e) => editCode(e.target.value)} onKeyDown={handleTab} rows={15} />
              <Alert>{msg}</Alert>
            </div>

            <div className="split">
              <div className="card">
                <h3>Tests</h3>
                {result ? (
                  <>
                    <p><b className="mint">{result.passed}/{result.total}</b> passed · score <b>{result.score}</b></p>
                    {result.error && <Alert>{result.error}</Alert>}
                    <div className="test-dots">
                      {result.results.map((ok, i) => <span key={i} className={ok ? "dot ok" : "dot bad"}>{i + 1}</span>)}
                    </div>
                    {result.hint_penalty > 0 && <p className="muted">Hint penalty: −{result.hint_penalty}</p>}
                  </>
                ) : <p className="muted">Run & submit to see results.</p>}
                {hints.map((h) => <p className="tip" key={h.n}><i className="ti ti-bulb" aria-hidden="true" /> <b>Hint {h.n}:</b> {h.text}</p>)}
              </div>
              <div className="card">
                <h3>Code review</h3>
                {review ? (
                  <>
                    <p>{review.feedback}</p>
                    <p><b>Complexity:</b> {review.complexity}</p>
                    <p className="muted">{review.style_tip}</p>
                  </>
                ) : <p className="muted">Click Live review for feedback on your approach.</p>}
              </div>
            </div>
          </>
        )}
      </div>
    </section>
  );
}
