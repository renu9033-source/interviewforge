import { useEffect, useState } from "react";

export function initials(name = "") {
  return name.split(" ").filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join("") || "IF";
}

export function Alert({ children }) {
  return children ? (
    <div className="alert" role="alert">
      <i className="ti ti-alert-circle" aria-hidden="true" />
      <span>{children}</span>
    </div>
  ) : null;
}

/** Animates a number from 0 to value with an ease-out curve. */
export function CountUp({ value, decimals = 0, suffix = "" }) {
  const [shown, setShown] = useState(0);
  useEffect(() => {
    if (typeof value !== "number" || Number.isNaN(value)) return;
    let raf;
    const start = performance.now();
    const duration = 900;
    const tick = (now) => {
      const p = Math.min(1, (now - start) / duration);
      setShown(value * (1 - Math.pow(1 - p, 3)));
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [value]);
  if (typeof value !== "number") return <>{value ?? "–"}</>;
  return <>{shown.toFixed(decimals)}{suffix}</>;
}

export function ScoreBar({ label, value, max = 10 }) {
  const pct = Math.max(0, Math.min(max, value)) / max * 100;
  return (
    <div className="score">
      <div className="score-head">
        <span>{label}</span>
        <b>{Number(value).toFixed(1)}</b>
      </div>
      <div className="bar"><i style={{ width: `${pct}%` }} /></div>
    </div>
  );
}

/** Circular progress ring. value is 0-100. */
export function Ring({ value = 0, size = 128, stroke = 10, label, sub }) {
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const pct = Math.max(0, Math.min(100, value));
  return (
    <div className="ring" style={{ width: size, height: size }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
        <circle cx={size / 2} cy={size / 2} r={r} className="ring-track" strokeWidth={stroke} fill="none" />
        <circle
          cx={size / 2} cy={size / 2} r={r} className="ring-fill" strokeWidth={stroke} fill="none"
          strokeDasharray={c} strokeDashoffset={c * (1 - pct / 100)} strokeLinecap="round"
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
        />
      </svg>
      <div className="ring-center">
        <b><CountUp value={pct} /></b>
        {label && <span>{label}</span>}
        {sub && <small>{sub}</small>}
      </div>
    </div>
  );
}

/** Scatter of session scores with a least-squares trend line and a forecast point. */
export function TrendChart({ points = [], predicted = null }) {
  const W = 640, H = 220, P = 28;
  if (points.length === 0) {
    return <p className="muted">Finish a mock interview to see your score trend.</p>;
  }
  const n = points.length;
  const span = predicted !== null ? n : n - 1 || 1;
  const xAt = (i) => P + (i * (W - 2 * P)) / (span || 1);
  const yAt = (v) => H - P - (Math.max(0, Math.min(100, v)) / 100) * (H - 2 * P);

  // least-squares line for drawing
  const xs = points.map((_, i) => i);
  const mx = xs.reduce((a, b) => a + b, 0) / n;
  const my = points.reduce((a, b) => a + b, 0) / n;
  const den = xs.reduce((a, xi) => a + (xi - mx) ** 2, 0) || 1;
  const slope = xs.reduce((a, xi, i) => a + (xi - mx) * (points[i] - my), 0) / den;
  const intercept = my - slope * mx;
  const lineY = (i) => intercept + slope * i;

  const path = points.map((v, i) => `${i === 0 ? "M" : "L"}${xAt(i)},${yAt(v)}`).join(" ");
  const trendEnd = n + (predicted !== null ? 0 : -1);
  const trend = `M${xAt(0)},${yAt(lineY(0))} L${xAt(Math.max(trendEnd, 0))},${yAt(lineY(Math.max(trendEnd, 0)))}`;

  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="trend" role="img" aria-label="Interview score trend">
      {[0, 25, 50, 75, 100].map((g) => (
        <g key={g}>
          <line x1={P} x2={W - P} y1={yAt(g)} y2={yAt(g)} className="grid-line" />
          <text x={4} y={yAt(g) + 4} className="axis">{g}</text>
        </g>
      ))}
      <path d={trend} className="trend-line" />
      <path d={path} className="score-line" />
      {points.map((v, i) => (
        <circle key={i} cx={xAt(i)} cy={yAt(v)} r={5} className="dot-point">
          <title>{`Session ${i + 1}: ${v}`}</title>
        </circle>
      ))}
      {predicted !== null && (
        <g>
          <circle cx={xAt(n)} cy={yAt(predicted)} r={7} className="forecast" />
          <text x={xAt(n) - 26} y={yAt(predicted) - 12} className="forecast-label">{Math.round(predicted)}</text>
        </g>
      )}
    </svg>
  );
}
