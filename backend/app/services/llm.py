"""One interface, three providers: gemini (free tier), ollama (local), mock (offline).

Every public function returns a usable result even when the LLM fails, so the app never
crashes on a rate limit or network error. The label tells the UI which scorer was used.
"""
import json
import re

import httpx

from app import config
from app.services import scoring

JSON_RULE = "Respond with valid JSON only. No markdown fences and no preamble."

PERSONAS = {
    "coach": {
        "name": "Friendly coach",
        "system": "You are a warm, encouraging interview coach. Be specific and supportive, and name one concrete thing to improve.",
    },
    "panel": {
        "name": "Tough panel",
        "system": "You are a demanding senior panel member at a top technology company. Be direct. Penalise vague answers and missing specifics.",
    },
    "data_lead": {
        "name": "Data science lead",
        "system": "You are a data science hiring lead. Probe for metrics, experiment design, assumptions, and trade-offs. Penalise answers without numbers.",
    },
}


def normalise_persona(key: str) -> str:
    return key if key in PERSONAS else "coach"


class LLMUnavailable(Exception):
    pass


def _call(system: str, user: str, max_tokens: int = 900) -> str:
    provider = config.LLM_PROVIDER
    if provider == "gemini":
        if not config.GEMINI_API_KEY:
            raise LLMUnavailable("GEMINI_API_KEY is not set")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{config.GEMINI_MODEL}:generateContent"
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {
                "temperature": 0.4,
                "maxOutputTokens": max_tokens,
                "responseMimeType": "application/json",
            },
        }
        resp = httpx.post(url, params={"key": config.GEMINI_API_KEY}, json=body, timeout=60)
        if resp.status_code != 200:
            raise LLMUnavailable(f"Gemini error {resp.status_code}")
        return resp.json()["candidates"][0]["content"]["parts"][0]["text"]

    if provider == "ollama":
        resp = httpx.post(
            f"{config.OLLAMA_URL}/api/chat",
            json={
                "model": config.OLLAMA_MODEL,
                "stream": False,
                "format": "json",
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            },
            timeout=180,
        )
        resp.raise_for_status()
        return resp.json()["message"]["content"]

    raise LLMUnavailable("LLM_PROVIDER is 'mock'")


def _parse(raw: str):
    cleaned = re.sub(r"```(?:json)?", "", raw).strip()
    match = re.search(r"[\[{].*[\]}]", cleaned, re.S)
    if not match:
        raise LLMUnavailable("Model returned no JSON")
    return json.loads(match.group(0))


def generate_questions(role: str, resume_text: str, jd: str, n: int, persona: str = "coach") -> tuple[list[str], str]:
    try:
        system = PERSONAS[normalise_persona(persona)]["system"] + " Write interview questions. " + JSON_RULE
        user = f"""Target role: {role}

Job description:
{jd}

Candidate resume:
{resume_text[:6000]}

Write {n} interview questions:
- About half should probe specific projects or experience from the resume.
- The rest should test skills required by the job description.
- Include one behavioural question (teamwork, conflict, or failure).
- Each question must be answerable in 1-3 minutes.

Return a JSON array of strings."""
        questions = [str(q).strip() for q in _parse(_call(system, user, 1200)) if str(q).strip()]
        if len(questions) < n:
            raise LLMUnavailable("Too few questions returned")
        return questions[:n], config.LLM_PROVIDER
    except Exception as exc:  # noqa: BLE001
        return scoring.fallback_questions(role, jd, n), f"offline ({exc.__class__.__name__})"


def evaluate_answer(role: str, question: str, transcript: str, metrics: dict, persona: str = "coach") -> tuple[dict, str]:
    try:
        system = PERSONAS[normalise_persona(persona)]["system"] + " " + JSON_RULE
        user = f"""Role: {role}
Question: {question}
Candidate's spoken answer (transcribed): {transcript}
Speech metrics: {metrics['wpm']} words per minute, {metrics['filler_count']} filler words, {metrics['hedge_count']} hedging phrases.

Score each from 0 to 10:
- content: correctness, depth, relevance
- clarity: structure and simple wording
- confidence: assertive phrasing and ownership of the answer (judge wording, not nerves)

Return JSON in exactly this shape:
{{"content": number, "clarity": number, "confidence": number,
  "feedback": "2-3 specific sentences", "tip": "one sentence"}}"""
        data = _parse(_call(system, user, 600))
        result = {
            "content": max(0.0, min(10.0, float(data["content"]))),
            "clarity": max(0.0, min(10.0, float(data["clarity"]))),
            "confidence": max(0.0, min(10.0, float(data["confidence"]))),
            "feedback": str(data["feedback"]),
            "tip": str(data["tip"]),
        }
        return result, config.LLM_PROVIDER
    except Exception:  # noqa: BLE001
        return scoring.fallback_evaluation(question, transcript, metrics), "offline"


def review_code(title: str, statement: str, code: str, test_summary: str) -> dict:
    try:
        system = "You are a senior engineer doing a code review in a coding interview. " + JSON_RULE
        user = f"""Problem: {title}
{statement}

Candidate code:
{code[:6000]}

Test result: {test_summary}

Return JSON:
{{"feedback": "2-3 sentences on correctness and edge cases",
  "complexity": "time and space, e.g. O(n) time, O(n) space",
  "style_tip": "one concrete readability or idiom tip"}}"""
        data = _parse(_call(system, user, 500))
        return {
            "feedback": str(data["feedback"]),
            "complexity": str(data["complexity"]),
            "style_tip": str(data["style_tip"]),
        }
    except Exception:  # noqa: BLE001
        return scoring.fallback_code_review(test_summary)
