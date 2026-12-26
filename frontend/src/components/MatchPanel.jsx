import { useState } from "react";
import { api } from "../api";
import { Alert, Ring } from "./common.jsx";

export default function MatchPanel() {
  const [file, setFile] = useState(null);
  const [jd, setJd] = useState("");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function check(e) {
    e.preventDefault();
    if (!file) return setError("Upload your resume as a PDF.");
    setBusy(true);
    setError("");
    try {
      const fd = new FormData();
      fd.append("job_description", jd);
      fd.append("resume", file);
      setResult(await api.match(fd));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="page">
      <header className="page-head">
        <div>
          <h1>Resume match</h1>
          <p className="muted">TF-IDF turns your resume and the job posting into weighted word vectors. Cosine similarity measures how closely they point in the same direction.</p>
        </div>
      </header>

      <div className="split">
        <form className="card glass" onSubmit={check}>
          <div className="field"><label>Job description</label>
            <textarea rows={10} required value={jd} placeholder="Paste the full posting for the best result" onChange={(e) => setJd(e.target.value)} />
          </div>
          <label className={file ? "dropzone filled" : "dropzone"}>
            <i className={file ? "ti ti-file-check" : "ti ti-upload"} aria-hidden="true" />
            <span>{file ? file.name : "Upload your resume (PDF)"}</span>
            <input type="file" accept="application/pdf" onChange={(e) => setFile(e.target.files[0] || null)} />
          </label>
          <Alert>{error}</Alert>
          <button className="btn primary block" disabled={busy}>
            <i className="ti ti-target-arrow" aria-hidden="true" /> {busy ? "Analysing…" : "Analyse fit"}
          </button>
        </form>

        <aside className="card glass">
          {!result ? (
            <div className="empty-state">
              <i className="ti ti-chart-dots-3" aria-hidden="true" />
              <p className="muted">Your match score, matched keywords, and skill gaps appear here.</p>
            </div>
          ) : (
            <>
              <div className="match-top">
                <Ring value={result.match_score} label="match" size={150} />
                <p className="tip"><i className="ti ti-bulb" aria-hidden="true" /> {result.suggestion}</p>
              </div>
              <h4>Matched keywords</h4>
              <div className="chips">
                {result.matched.length ? result.matched.map((k) => <span key={k} className="chip ok">{k}</span>) : <span className="muted">None yet</span>}
              </div>
              <h4>Missing from your resume</h4>
              <div className="chips">
                {result.missing.length ? result.missing.map((k) => <span key={k} className="chip gap">{k}</span>) : <span className="muted">Nothing missing. Nice.</span>}
              </div>
            </>
          )}
        </aside>
      </div>
    </section>
  );
}
