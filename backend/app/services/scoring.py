"""Speech metrics and offline (rule-based) scoring. Used when no LLM is reachable."""
import re

from app.config import W_CLARITY, W_CONFIDENCE, W_CONTENT

FILLERS = ["um", "uh", "like", "basically", "actually", "you know", "i mean"]
HEDGES = ["i think", "maybe", "probably", "i guess", "not sure", "kind of", "sort of", "i hope", "might be"]
STOP = {
    "with", "that", "this", "will", "have", "from", "your", "experience", "ability", "strong",
    "knowledge", "team", "work", "good", "able", "should", "must", "using", "including", "skills",
}


def _count(text: str, phrases: list[str]) -> int:
    return sum(len(re.findall(r"\b" + re.escape(p) + r"\b", text)) for p in phrases)


def speech_metrics(transcript: str, duration_sec: float) -> dict:
    """Confidence signals from the transcript and recording length (Web Speech API gives both)."""
    text = transcript.lower()
    words = re.findall(r"[a-z']+", text)
    n = len(words)
    fillers = _count(text, FILLERS)
    hedges = _count(text, HEDGES)
    wpm = round(n / (duration_sec / 60), 1) if duration_sec > 0 else 0.0

    filler_rate = fillers / max(n, 1) * 100  # filler words per 100 words
    score = 10.0 - min(filler_rate * 0.4, 5.0) - min(hedges * 0.8, 4.0)
    if wpm and not (110 <= wpm <= 170):  # too slow or too rushed
        score -= 1.5
    return {
        "word_count": n,
        "wpm": wpm,
        "filler_count": fillers,
        "hedge_count": hedges,
        "audio_confidence": round(max(0.0, min(10.0, score)), 1),
    }


def blend_confidence(llm_confidence: float, audio_confidence: float) -> float:
    return round(0.6 * llm_confidence + 0.4 * audio_confidence, 1)


def overall_score(content: float, clarity: float, confidence: float) -> float:
    return round((content * W_CONTENT + clarity * W_CLARITY + confidence * W_CONFIDENCE) * 10, 1)


def fallback_questions(role: str, jd: str, n: int) -> list[str]:
    freq: dict[str, int] = {}
    for word in re.findall(r"[A-Za-z][A-Za-z+#.]{3,}", jd):
        key = word.lower()
        if key not in STOP:
            freq[key] = freq.get(key, 0) + 1
    top = [w for w, _ in sorted(freq.items(), key=lambda kv: -kv[1])][:6]
    skill_qs = [f"How have you used {kw} in practice, and what trade-offs did you face?" for kw in top]
    skill_qs += [
        f"Explain a technical concept you use most in {role} work to a non-expert.",
        "Which tool or technique from your resume would you choose again, and why?",
    ]
    project_q = f"Walk me through a project on your resume most relevant to a {role} role. What was your part?"
    behavioural = [
        "Tell me about a time you disagreed with a teammate. How did you resolve it?",
        "Describe a failure in a project. What did you change afterwards?",
    ]
    pool = [project_q, *skill_qs[:2], behavioural[0], *skill_qs[2:], behavioural[1]]
    return pool[:n]


def fallback_evaluation(question: str, transcript: str, metrics: dict) -> dict:
    words = metrics["word_count"]
    sentences = max(1, len(re.findall(r"[.!?]", transcript)))
    avg_len = words / sentences
    content = round(min(9.0, 2 + words / 15), 1)
    clarity = 8.0 if 8 <= avg_len <= 22 else 5.5
    feedback = (
        "Offline scoring is active, so this is a rule-based estimate. "
        + ("Your answer is short. Add one concrete example with a measurable result."
           if words < 60 else "Good length. Make the impact measurable with numbers.")
    )
    return {
        "content": content,
        "clarity": clarity,
        "confidence": metrics["audio_confidence"],
        "feedback": feedback,
        "tip": "Use the structure situation, action, result, then stop.",
    }


def fallback_code_review(test_summary: str) -> dict:
    return {
        "feedback": f"Offline review: {test_summary}. Add an LLM key for line-level feedback.",
        "complexity": "Not analysed in offline mode",
        "style_tip": "Name variables by their meaning and avoid repeated work inside loops.",
    }
