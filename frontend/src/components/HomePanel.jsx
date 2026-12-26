import { useEffect, useState } from "react";
import { api } from "../api";
import { CountUp, Ring, ScoreBar } from "./common.jsx";

const MODULES = [
  { key: "interview", icon: "microphone", title: "Mock interview", text: "Resume-based questions in three interviewer personas. Voice or text, scored on content, clarity, and confidence." },
  { key: "match", icon: "target-arrow", title: "Resume match", text: "TF-IDF and cosine similarity show how closely your resume fits a job, plus the exact keywords you are missing." },
  { key: "coding", icon: "code", title: "Coding round", text: "Six problems with hidden tests, a shared daily hint budget, and a live code review." },
  { key: "progress", icon: "chart-line", title: "Readiness & forecast", text: "A readiness score, a score trend, and a forecast for your next session from a least-squares fit." },
  { key: "leaderboard", icon: "trophy", title: "Weekly leaderboard", text: "See where you stand this week. Points come from your best clean solutions." },
];

export default function HomePanel({ user, onNavigate, active }) {
  const [data, setData] = useState(null);

  useEffect(() => {
    if (active) api.dashboard(user.email).then(setData).catch(() => {});
  }, [user.email, active]);

  const readiness = data?.readiness?.readiness ?? 0;
  const recent = data ? [...data.progress].reverse().slice(0, 5) : [];

  return (
    <section className="page">
      <div className="hero glass">
        <div className="hero-copy">
          <span className="chip"><i className="ti ti-sparkles" aria-hidden="true" /> Hi {user.name.split(" ")[0]}, let's get you interview-ready</span>
          <h1>Rehearse, code, and <span className="grad">prove</span> you are ready.</h1>
          <p className="muted">Every session makes the next one better. Your readiness score blends interview and coding results, and it forecasts where you're heading.</p>
          <div className="hero-actions">
            <button className="btn primary" onClick={() => onNavigate("interview")}><i className="ti ti-player-play" aria-hidden="true" /> Start an interview</button>
            <button className="btn" onClick={() => onNavigate("match")}><i className="ti ti-target-arrow" aria-hidden="true" /> Check resume fit</button>
          </div>
          <div className="kpis">
            <div><span>Sessions</span><b><CountUp value={data ? data.progress.length : 0} /></b></div>
            <div><span>Streak</span><b><CountUp value={data ? data.streak : 0} suffix=" d" /></b></div>
            <div><span>Solved</span><b><CountUp value={data ? data.problems_solved : 0} /></b></div>
            <div><span>Badges</span><b><CountUp value={data ? data.badges.filter((b) => b.earned).length : 0} /></b></div>
          </div>
        </div>
        <div className="hero-side">
          <Ring value={readiness} label="readiness" sub={data?.readiness?.predicted_next != null ? `next ≈ ${Math.round(data.readiness.predicted_next)}` : "start a session"} size={170} />
          <div className="example">
            <span className="section-label">Live feedback preview</span>
            <p className="quote">"Walk me through a trade-off you made in your last project."</p>
            <ScoreBar label="Content" value={7.5} />
            <ScoreBar label="Clarity" value={8.0} />
            <ScoreBar label="Confidence" value={6.5} />
          </div>
        </div>
      </div>

      <div className="section-label">Modules</div>
      <div className="module-grid">
        {MODULES.map((m, i) => (
          <button key={m.key} className="card glass module" style={{ animationDelay: `${i * 70}ms` }} onClick={() => onNavigate(m.key)}>
            <span className="module-icon"><i className={`ti ti-${m.icon}`} aria-hidden="true" /></span>
            <h3>{m.title}</h3>
            <p className="muted">{m.text}</p>
            <span className="module-cta">Open <i className="ti ti-arrow-right" aria-hidden="true" /></span>
          </button>
        ))}
      </div>

      <div className="section-label">Recent sessions</div>
      <div className="card glass">
        {recent.length === 0 ? (
          <p className="muted">No finished interviews yet. Your reports will land here.</p>
        ) : recent.map((s, i) => (
          <div className="session-row" key={i}>
            <div><b>{s.role}</b><small className="muted">{s.date}</small></div>
            <span className={s.score >= 60 ? "score-tag good" : "score-tag"}>{Math.round(s.score)}/100</span>
          </div>
        ))}
      </div>
    </section>
  );
}
