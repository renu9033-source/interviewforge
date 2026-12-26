export const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request(path, options = {}) {
  let res;
  try {
    res = await fetch(`${API_BASE}/api${path}`, options);
  } catch {
    throw new Error(`Cannot reach the backend at ${API_BASE}. Start it with "uvicorn app.main:app --reload --port 8000" in the backend folder, then retry.`);
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = data.detail ?? "Request failed";
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return data;
}

const json = (body) => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const api = {
  health: () => request("/health"),
  login: (name, email) => request("/users/login", json({ name, email })),
  startInterview: (formData) => request("/interview/start", { method: "POST", body: formData }),
  submitAnswer: (sessionId, body) => request(`/interview/${sessionId}/answer`, json(body)),
  finishInterview: (sessionId) => request(`/interview/${sessionId}/finish`, { method: "POST" }),
  match: (formData) => request("/interview/match", { method: "POST", body: formData }),
  problems: (email) => request(`/coding/problems?email=${encodeURIComponent(email)}`),
  problem: (slug) => request(`/coding/problems/${slug}`),
  review: (slug, code) => request("/coding/review", json({ slug, code })),
  submit: (email, slug, code) => request("/coding/submit", json({ email, slug, code })),
  hint: (email, slug) => request("/coding/hint", json({ email, slug })),
  dashboard: (email) => request(`/dashboard/${encodeURIComponent(email)}`),
  leaderboard: () => request("/leaderboard"),
  exportUrl: (email) => `${API_BASE}/api/export/${encodeURIComponent(email)}/csv`,
};
