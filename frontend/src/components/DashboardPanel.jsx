import { useEffect, useState } from "react";
import { api } from "../api";
import { Alert, CountUp, Ring, TrendChart } from "./common.jsx";

export default function DashboardPanel({ user, active }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!active) return;
    api.dashboard(user.email).then(setData).catch((e) => setError(e.message));
  }, [user.email, active]);

  if (error) return <Alert>{error}</Alert>;
  if (!data) return <p className="muted">Loading your progress…</p>;

  const gap = data.skill_gap;
  const r = data.readiness;
  const earned = data.badges.filter((b) => b.earned).length;

  return (
    <section className="page">
      <header className="page-head">
        <div>
          <h1>Progress & readiness</h1>
          <p className="muted">{data.today_active ? "You're active today. Keep the streak alive." : "Solve a problem or answer a question today to extend your streak."}</p>
        </div>
        <a className="btn" href={api.exportUrl(user.email)} download>
          <i className="ti ti-file-spreadsheet" aria-hidden="true" /> Export CSV for analysis
        </a>
      </header>

      <div className="split split-progress">
        <div className="card glass readiness">
          <Ring value={r.readiness} label="readiness" size={170} sub={r.predicted_next != null ? `next ≈ ${Math.round(r.predicted_next)}` : ""} />
          <div className="readiness-meta">
            <div><span>Interview avg</span><b>{r.interview_avg ?? "–"}</b></div>
            <div><span>Coding avg</span><b>{r.coding_avg ?? "–"}</b></div>
            <div><span>Trend / session</span><b className={r.trend_per_session >= 0 ? "mint" : "warn"}>{r.trend_per_session >= 0 ? "+" : ""}{r.trend_per_session}</b></div>
          </div>
          <p className="muted small">Readiness = 0.7 × interview average + 0.3 × coding average.</p>
        </div>

        <div className="card glass">
          <h3>Interview score trend</h3>
          <TrendChart points={r.points} predicted={r.predicted_next} />
          <p className="muted small">Dots are finished sessions. The dashed line is the least-squares fit. The glowing point is the forecast for your next session.</p>
        </div>
      </div>

      <div className="stats">
        <div className="stat glass"><span>Streak</span><b><CountUp value={data.streak} /> <small>days</small></b><small className="muted">Longest {data.longest_streak}</small></div>
        <div className="stat glass"><span>Problems solved</span><b><CountUp value={data.problems_solved} /></b><small className="muted">of 6 in the bank</small></div>
        <div className="stat glass"><span>Hints left today</span><b>{data.hints.remaining_today}<small>/{data.hints.limit}</small></b><small className="muted">shared across coding</small></div>
        <div className="stat glass"><span>Badges</span><b>{earned}<small>/{data.badges.length}</small></b><small className="muted">unlocked</small></div>
      </div>

      <div className="split">
        <div className="card glass">
          <h3>14-day activity</h3>
          <div className="heat">
            {data.activity.map((a) => <span key={a.day} title={a.day} className={a.active ? "cell on" : "cell"} />)}
          </div>
          <h3 className="section-title">Badges</h3>
          <div className="badges">
            {data.badges.map((b) => (
              <div key={b.name} className={b.earned ? "badge earned" : "badge"}>
                <i className={b.earned ? "ti ti-award-filled" : "ti ti-lock"} aria-hidden="true" />
                <div><b>{b.name}</b><span>{b.description}</span></div>
              </div>
            ))}
          </div>
        </div>

        <div className="card glass">
          <h3>Skill gap analysis</h3>
          {gap.topics.length === 0 ? (
            <p className="muted">Solve a coding problem to see your topic strengths.</p>
          ) : gap.topics.map((t) => (
            <div className="bar-row" key={t.topic}>
              <span>{t.topic}</span>
              <div className="bar"><i style={{ width: `${t.rate}%` }} /></div>
              <span className="muted">{t.solved}/{t.attempted}</span>
            </div>
          ))}
          {gap.interview_weakness && (
            <div className="advice">
              <b><i className="ti ti-target" aria-hidden="true" /> Interview focus: {gap.interview_weakness.dimension}</b>
              <p>Average {gap.interview_weakness.average}/10. {gap.interview_weakness.advice}</p>
            </div>
          )}
          <h4>Recommended next</h4>
          <ul className="recs">
            {gap.recommendations.map((rec) => (
              <li key={rec.slug}><i className="ti ti-arrow-right mint" aria-hidden="true" /> {rec.title} <span className="pill">{rec.topic}</span></li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
