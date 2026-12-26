# InterviewForge v2: AI Mock Interview Platform

Final-year students upload a resume, paste a job description, and practise a voice or text mock interview. The AI asks role-specific questions, scores each answer on content, clarity, and confidence, and then gives a coding round with live review, a weekly leaderboard, streaks, badges, and skill-gap analysis.

## What's new in v5 (hackathon build)

- **Interviewer personas.** Friendly coach, tough panel, or data science lead. Each changes the questions and the scoring style.
- **Resume match (new module).** TF-IDF vectors and cosine similarity compare your resume with a job description. The page lists matched keywords and the skill gaps you're missing.
- **Readiness and forecast.** Readiness blends interview and coding scores. A least-squares line (numpy) gives a trend slope and a forecast for your next session.
- **Speech analytics.** A 90-second answer timer, filler words highlighted in your transcript, pace and hedge counts.
- **Data export.** `GET /api/export/{email}/csv` produces a tidy table built with pandas, for Excel or a notebook.
- **Interface.** Animated aurora backdrop, glass cards, score rings, a Ctrl+K command palette, and an offline banner when the backend is down.
- **Database migration.** Existing databases gain the `persona` column automatically on startup. No need to drop tables.

## Architecture

```
React (Vite, JavaScript)  ──HTTPS/JSON──>  FastAPI (Python)  ──SQL──>  PostgreSQL
  - Web Speech API (mic)                     - Resume parsing (pypdf)
  - Coding editor + live review              - LLM: Gemini (free tier) / Ollama / offline
  - Dashboard, leaderboard                   - Code runner (subprocess, 3s limit)
                                             - Streaks, badges, skill-gap analytics
```

| Layer | Tool | Why |
|---|---|---|
| Frontend | React + Vite | Interactive UI, cheap to host on Render static sites |
| Backend | FastAPI | Typed, fast, auto docs at `/docs` |
| Database | PostgreSQL via SQLAlchemy | Relational history for sessions, answers, submissions |
| LLM | Gemini 2.5 Flash (free tier) | Free API key from Google AI Studio, strong JSON output |
| Local LLM | Ollama (optional) | Fully offline on your laptop, same code path |
| Voice | Browser Web Speech API | Free, no server load, works in Chrome and Edge |
| Confidence signals | Pace, filler words, hedges | Simple, explainable heuristics blended with LLM scores |

## Modules

1. **Mock interview.** Resume PDF to questions, speech capture, and a 0-10 score per dimension with feedback.
2. **Coding round.** Six problems, a Python editor, hidden tests run in a timed subprocess, and a live code review.
3. **Coding leaderboard.** Weekly points from your best score per problem. Hints reduce the score.
4. **AI skill gap analysis.** Topic-level solve rates, the weakest interview dimension, and recommended problems.
5. **Daily coding streak.** Streaks, a 14-day activity strip, and badges. Hints come from one shared allowance of 5 per day across all questions.

## Scoring

Interview: content 50%, clarity 25%, confidence 25%, scaled to 100. Confidence blends the LLM score (60%) with a speech signal (40%) from pace, filler words, and hedges.

Coding: pass rate across hidden tests, minus 10 points per hint used (max 30).

---

## Run locally on Windows

Prerequisites: Python 3.11+, Node.js 18+, and PostgreSQL (or a free Neon database, see below).

### 1. Backend (PowerShell)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Open `.env` and set `GEMINI_API_KEY` (free key from https://aistudio.google.com/apikey). Set `DATABASE_URL` to your PostgreSQL instance, for example:

```
DATABASE_URL=postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/interviewforge
```

Create the database once in pgAdmin or with `psql`: `CREATE DATABASE interviewforge;`

Tables are created automatically on first start.

```powershell
uvicorn app.main:app --reload --port 8000
```

Open http://localhost:8000/docs to try the API. Run the tests with `pytest -q`.

### 2. Frontend (a second PowerShell window)

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

### Choosing an LLM

| Setting | When to use it |
|---|---|
| `LLM_PROVIDER=gemini` | Deployment and normal use (free tier). Needs `GEMINI_API_KEY`. |
| `LLM_PROVIDER=ollama` | Offline on your laptop. Install Ollama, run `ollama pull llama3.2`, then set this. |
| `LLM_PROVIDER=mock` | No key at all. Rule-based scoring, so the app always runs. |

If the LLM is unreachable or rate-limited, the app falls back to offline scoring automatically, and the UI shows which scorer was used.

### Free PostgreSQL option

Create a free project at https://neon.tech, copy its connection string into `DATABASE_URL`, and you don't need a local PostgreSQL install at all.

---

## Deploy free on Render

Render's free tier covers the API, the static site, and PostgreSQL. Limits: the free web service sleeps after about 15 minutes of inactivity (the first request then takes around a minute), and the free PostgreSQL database expires after 30 days. Upgrade the database plan or move to Neon when you need it to last.

1. Push this folder to a GitHub repository.
2. In Render, choose **New > Blueprint** and select the repository. Render reads `render.yaml` and creates three resources.
3. When prompted, enter `GEMINI_API_KEY`, and set `CORS_ORIGINS` to the frontend URL that Render shows, for example `https://interviewforge-web.onrender.com`. Leave the API URL blank for now.
4. After the API deploys, copy its URL (for example `https://interviewforge-api.onrender.com`). Open the static site's **Environment** tab, set `VITE_API_URL` to that URL, and trigger **Manual Deploy**. Vite bakes the variable in at build time, so this redeploy is required.
5. Open the web URL, log in with your name and email, and test.

## Security notes

- **Code execution.** Student code runs in a subprocess with a 3-second timeout and isolated Python mode (`-I`). That is fine for a demo, but it is not a real sandbox. Before public launch, run submissions in Docker or a service like Judge0, or set `CODE_EXECUTION_ENABLED=false`.
- **Login.** The demo uses name and email with no password. Add real authentication (for example Google sign-in or JWT with passwords) before production.
- **Secrets.** Keep `.env` out of Git. The included `.gitignore` already excludes it.

## Project layout

```
interviewforge/
├── README.md
├── render.yaml
├── backend/
│   ├── requirements.txt
│   ├── .env.example
│   ├── tests/test_smoke.py
│   └── app/
│       ├── main.py            FastAPI app, CORS, startup seeding
│       ├── config.py          env settings, DB URL normalisation
│       ├── database.py        engine, session, user helpers
│       ├── models.py          SQLAlchemy tables
│       ├── seed.py            six coding problems with tests and hints
│       ├── routers/           users, interview, coding, dashboard
│       └── services/
│           ├── llm.py         Gemini / Ollama / offline switch
│           ├── scoring.py     speech metrics, blending, offline scorer
│           ├── code_runner.py timed subprocess test runner
│           ├── analytics.py   streaks, badges, leaderboard, skill gap
│           └── resume.py      PDF text extraction
└── frontend/
    ├── package.json, vite.config.js, index.html
    └── src/
        ├── App.jsx, main.jsx, api.js, styles.css
        ├── hooks/useSpeech.js
        └── components/        InterviewPanel, CodingPanel, DashboardPanel, Leaderboard, common
```
