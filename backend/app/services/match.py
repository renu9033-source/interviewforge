"""Resume to job-description matching with TF-IDF vectors and cosine similarity.

This is classic information retrieval: each document becomes a weighted bag of words
(term frequency scaled by how rare the term is across the two documents), and the angle
between the two vectors measures overlap. The highest-weight job-description terms that
the resume lacks become the "skill gap" list.
"""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def match_resume(resume_text: str, jd_text: str) -> dict:
    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        sublinear_tf=True,
        token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z+#.]{1,}\b",
    )
    matrix = vectorizer.fit_transform([resume_text, jd_text])
    score = float(cosine_similarity(matrix[0], matrix[1])[0][0])

    terms = vectorizer.get_feature_names_out()
    resume_vec = matrix[0].toarray()[0]
    jd_vec = matrix[1].toarray()[0]

    ranked = [i for i in np.argsort(jd_vec)[::-1] if jd_vec[i] > 0][:25]
    matched = [terms[i] for i in ranked if resume_vec[i] > 0][:10]
    missing = [terms[i] for i in ranked if resume_vec[i] == 0][:10]

    if missing:
        suggestion = f"Show evidence of {', '.join(missing[:3])}: add a project, a tool, or a measurable result."
    else:
        suggestion = "Strong keyword coverage. Next, make each bullet point show impact with numbers."

    return {
        "match_score": round(score * 100, 1),
        "matched": matched,
        "missing": missing,
        "suggestion": suggestion,
    }
