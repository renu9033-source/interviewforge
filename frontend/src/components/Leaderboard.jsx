import { useEffect, useState } from "react";
import { api } from "../api";
import { Alert, initials } from "./common.jsx";

export default function Leaderboard({ user, active }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!active) return;
    api.leaderboard().then(setData).catch((e) => setError(e.message));
  }, [active]);

  if (error) return <Alert>{error}</Alert>;
  if (!data) return <p className="muted">Loading leaderboard…</p>;

  const top = data.rows.slice(0, 3);
  const rest = data.rows.slice(3);

  return (
    <section className="page">
      <header className="page-head">
        <div>
          <h1>Weekly leaderboard</h1>
          <p className="muted">Your best score per problem over the last 7 days. Hints reduce the score, so solve clean.</p>
        </div>
      </header>

      {data.rows.length === 0 ? (
        <div className="card empty"><i className="ti ti-trophy" aria-hidden="true" /><h2>No submissions this week</h2><p className="muted">Be the first on the board.</p></div>
      ) : (
        <>
          <div className="podium">
            {top.map((r) => (
              <div key={r.user_id} className={`card podium-card place-${r.rank}${r.user_id === user.id ? " me" : ""}`}>
                <div className="avatar big">{initials(r.name)}</div>
                <b>{r.name}</b>
                <span className="mint big-num">{r.points}</span>
                <small className="muted">{r.solved} solved · rank {r.rank}</small>
              </div>
            ))}
          </div>
          {rest.length > 0 && (
            <div className="card">
              <table className="table">
                <thead><tr><th>Rank</th><th>Student</th><th>Solved</th><th>Points</th></tr></thead>
                <tbody>
                  {rest.map((r) => (
                    <tr key={r.user_id} className={r.user_id === user.id ? "me-row" : ""}>
                      <td>{r.rank}</td>
                      <td>{r.name} {r.user_id === user.id && <span className="pill mint">you</span>}</td>
                      <td>{r.solved}</td>
                      <td><b>{r.points}</b></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </section>
  );
}
