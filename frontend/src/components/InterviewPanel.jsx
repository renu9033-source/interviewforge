import { useEffect, useMemo, useState } from "react";
import { api } from "../api";
import { useSpeech } from "../hooks/useSpeech";
import { Alert, Ring, ScoreBar } from "./common.jsx";

const TIME_LIMIT = 90;
const FILLER_RE = /\b(um|uh|like|basically|actually|you know|i mean)\b/gi;
const PERSONAS = [
  { key: "coach", name: "Friendly coach", icon: "heart-handshake", desc: "Encouraging. Explains exactly what to improve." },
  { key: "panel", name: "Tough panel", icon: "gavel", desc: "Strict and direct. Penalises vague answers." },
  { key: "data_lead", name: "Data science lead", icon: "chart-dots-3", desc: "Probes metrics, experiments, and trade-offs." },
];
const wordCount = (t) => t.trim().split(/\s+/).filter(Boolean).length;

function Highlighted({ text }) {
  const parts = text.split(FILLER_RE);
  return (
    <p className="transcript">
      {parts.map((part, i) =>
        FILLER_RE.test(part) ? <mark key={i} className="filler">{part}</mark> : <span key={i}>{part}</span>
      )}
    </p>
  );
}

export default function InterviewPanel({ user }) {
  const [stage, setStage] = useState("setup");
  const [form, setForm] = useState({ role: "", jd: "", n: 5, persona: "coach" });
  const [file, setFile] = useState(null);
  const [session, setSession] = useState(null);
  const [idx, setIdx] = useState(0);
  const [answer, setAnswer] = useState("");
  const [result, setResult] = useState(null);
  const [report, setReport] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [timeLeft, setTimeLeft] = useState(TIME_LIMIT);

  const speech = useSpeech((chunk) => setAnswer((prev) => prev + chunk));

  // Countdown per question; stops once the answer is scored
  useEffect(() => {
    if (stage !== "interview" || result) return;
    const id = setInterval(() => setTimeLeft((t) => Math.max(0, t - 1)), 1000);
    return () => clearInterval(id);
  }, [stage, result, idx]);

  useEffect(() => { setTimeLeft(TIME_LIMIT); }, [idx]);

  const personaName = useMemo(() => PERSONAS.find((p) => p.key === form.persona)?.name, [form.persona]);

  async function startInterview(e) {
    e.preventDefault();
    if (!file) return setError("Upload your resume as a PDF to continue.");
    setBusy(true);
    setError("");
    try {
      const fd = new FormData();
      fd.append("name", user.name);
      fd.append("email", user.email);
      fd.append("role", form.role);
      fd.append("job_description", form.jd);
      fd.append("num_questions", String(form.n));
      fd.append("persona", form.persona);
      fd.append("resume", file);
      setSession(await api.startInterview(fd));
      setIdx(0);
      setStage("interview");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function submitAnswer() {
    speech.stop();
    setBusy(true);
    setError("");
    try {
      setResult(await api.submitAnswer(session.session_id, {
        question_index: idx,
        transcript: answer,
        duration_sec: speech.getDuration() || (TIME_LIMIT - timeLeft),
      }));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function finish() {
    setBusy(true);
    try {
      setReport(await api.finishInterview(session.session_id));
      setStage("report");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function next() {
    setResult(null);
    setAnswer("");
    speech.reset();
    if (idx + 1 < session.questions.length) setIdx(idx + 1);
    else finish();
  }

  function restart() {
    setStage("setup");
    setSession(null);
    setReport(null);
    setResult(null);
    setAnswer("");
    setIdx(0);
    setFile(null);
    setForm({ role: "", jd: "", n: 5, persona: "coach" });
    setError("");
  }

  if (stage === "setup") {
    return (
      <section className="page">
        <header className="page-head">
          <div><h1>Mock interview</h1><p className="muted">Pick who is interviewing you, then upload your resume.</p></div>
        </header>
        <div className="persona-grid">
          {PERSONAS.map((p) => (
            <button key={p.key} type="button" className={form.persona === p.key ? "card glass persona active" : "card glass persona"} onClick={() => setForm({ ...form, persona: p.key })}>
              <span className="module-icon"><i className={`ti ti-${p.icon}`} aria-hidden="true" /></span>
              <b>{p.name}</b>
              <small className="muted">{p.desc}</small>
            </button>
          ))}
        </div>
        <div className="split split-setup">
          <form className="card glass" onSubmit={startInterview}>
            <div className="field"><label>Target role</label>
              <input required value={form.role} placeholder="e.g. Data Analyst" onChange={(e) => setForm({ ...form, role: e.target.value })} />
            </div>
            <div className="field"><label>Job description</label>
              <textarea required rows={6} value={form.jd} placeholder="Paste the requirements from the posting" onChange={(e) => setForm({ ...form, jd: e.target.value })} />
            </div>
            <div className="field"><label>Questions: <b className="mint">{form.n}</b></label>
              <input type="range" min="3" max="8" value={form.n} onChange={(e) => setForm({ ...form, n: Number(e.target.value) })} />
            </div>
            <label className={file ? "dropzone filled" : "dropzone"}>
              <i className={file ? "ti ti-file-check" : "ti ti-upload"} aria-hidden="true" />
              <span>{file ? file.name : "Upload your resume (PDF, up to 5 MB)"}</span>
              <input type="file" accept="application/pdf" onChange={(e) => setFile(e.target.files[0] || null)} />
            </label>
            <Alert>{error}</Alert>
            <button className="btn primary block" disabled={busy}>
              {busy ? "Reading resume and writing questions…" : <>Start with {personaName} <i className="ti ti-arrow-right" aria-hidden="true" /></>}
            </button>
          </form>
          <aside className="card glass steps">
            <h3>How a session works</h3>
            <ol>
              <li><b>Questions from your resume.</b> Half probe your projects, half test the job's skills.</li>
              <li><b>90 seconds per answer.</b> Speak in Chrome or Edge, or type. The timer keeps you concise.</li>
              <li><b>Scored and explained.</b> Content, clarity, and confidence, with filler words highlighted.</li>
              <li><b>Readiness updates.</b> Your progress and forecast refresh after each session.</li>
            </ol>
          </aside>
        </div>
      </section>
    );
  }

  if (stage === "report" && report) {
    const dims = { Content: report.content, Clarity: report.clarity, Confidence: report.confidence };
    const weakest = Object.keys(dims).reduce((a, b) => (dims[a] <= dims[b] ? a : b));
    return (
      <section className="page">
        <header className="page-head">
          <div><h1>Interview report</h1><p className="muted">{report.role} · {PERSONAS.find((p) => p.key === report.persona)?.name}</p></div>
          <button className="btn primary" onClick={restart}><i className="ti ti-refresh" aria-hidden="true" /> New interview</button>
        </header>
        <div className="report-top glass card">
          <Ring value={report.overall} label="overall" size={150} />
          <div className="report-dims">
            <ScoreBar label="Content" value={report.content} />
            <ScoreBar label="Clarity" value={report.clarity} />
            <ScoreBar label="Confidence" value={report.confidence} />
            <p className="muted">Focus next time on <b className="mint">{weakest.toLowerCase()}</b>.</p>
          </div>
        </div>
        <div className="stack">
          {report.answers.map((a) => (
            <article className="card glass" key={a.question_index}>
              <div className="answer-head">
                <span className="pill mint">Q{a.question_index + 1}</span>
                <small className="muted">{a.wpm || "typed"} {a.wpm ? "wpm" : ""} · {a.filler_count} filler words</small>
              </div>
              <h3>{a.question}</h3>
              <Highlighted text={a.transcript} />
              <p>{a.feedback}</p>
              <p className="tip"><i className="ti ti-bulb" aria-hidden="true" /> {a.tip}</p>
            </article>
          ))}
        </div>
      </section>
    );
  }

  const total = session.questions.length;
  const progress = ((idx + (result ? 1 : 0)) / total) * 100;
  const overTime = timeLeft === 0;

  return (
    <section className="page">
      <header className="page-head">
        <div>
          <h1>Question {idx + 1} of {total}</h1>
          <p className="muted">{PERSONAS.find((p) => p.key === session.persona)?.name} · scored by {session.question_source}</p>
        </div>
        <div className="progress-wrap"><div className="progress"><i style={{ width: `${progress}%` }} /></div></div>
      </header>

      <div className="split">
        <div className="stack">
          <div className="card glass question">
            <div className="answer-head">
              <span className="eyebrow">Question {idx + 1}</span>
              {!result && (
                <span className={overTime ? "timer over" : "timer"}>
                  <i className="ti ti-clock" aria-hidden="true" /> {Math.floor(timeLeft / 60)}:{String(timeLeft % 60).padStart(2, "0")}
                </span>
              )}
            </div>
            <h2>{session.questions[idx]}</h2>
          </div>

          <div className="card glass">
            <div className="answer-tools">
              {speech.supported ? (
                <button className={speech.listening ? "btn mic live" : "btn mic"} onClick={speech.listening ? speech.stop : speech.start} disabled={!!result}>
                  <i className={speech.listening ? "ti ti-player-stop" : "ti ti-microphone"} aria-hidden="true" />
                  {speech.listening ? "Stop recording" : "Record answer"}
                </button>
              ) : (
                <span className="muted">Voice works in Chrome or Edge. Type your answer instead.</span>
              )}
              <span className="muted">{wordCount(answer)} words</span>
            </div>
            <textarea
              rows={9}
              disabled={!!result}
              value={answer + (speech.interim ? " " + speech.interim : "")}
              onChange={(e) => setAnswer(e.target.value)}
              placeholder="Speak or type your answer. Lead with your point, then one example with a result."
            />
            <Alert>{error}</Alert>
            {!result && (
              <div className="row-end">
                <button className="btn primary" disabled={busy || wordCount(answer) < 8} onClick={submitAnswer}>
                  <i className="ti ti-send" aria-hidden="true" /> {busy ? "Scoring…" : "Submit answer"}
                </button>
              </div>
            )}
          </div>
        </div>

        <aside className="card glass live">
          {!result ? (
            <>
              <h3>Before you answer</h3>
              <p className="muted">Pause for a breath, state your point first, then support it with one example and a measurable result.</p>
              <div className="mini-tiles">
                <div><span>Pace target</span><b>120–160 wpm</b></div>
                <div><span>Fillers</span><b>Under 3 a minute</b></div>
              </div>
            </>
          ) : (
            <>
              <h3>Your score</h3>
              <div className="score-stack">
                <ScoreBar label="Content" value={result.content} />
                <ScoreBar label="Clarity" value={result.clarity} />
                <ScoreBar label="Confidence" value={result.confidence} />
              </div>
              <div className="mini-tiles">
                <div><span>Pace</span><b>{result.metrics.wpm ? `${result.metrics.wpm} wpm` : "Typed"}</b></div>
                <div><span>Fillers</span><b>{result.metrics.filler_count}</b></div>
                <div><span>Hedges</span><b>{result.metrics.hedge_count}</b></div>
              </div>
              <p>{result.feedback}</p>
              <p className="tip"><i className="ti ti-bulb" aria-hidden="true" /> {result.tip}</p>
              <button className="btn primary block" disabled={busy} onClick={next}>
                {idx + 1 < total ? "Next question" : "See final report"} <i className="ti ti-arrow-right" aria-hidden="true" />
              </button>
            </>
          )}
        </aside>
      </div>
    </section>
  );
}
