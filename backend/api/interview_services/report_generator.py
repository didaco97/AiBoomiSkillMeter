"""
Deterministic interview report generation.

This keeps the AI interview feature Tavus-only for live conversation while
still producing a stable SkillMeter report without requiring Gemini.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, Iterable, List


TOPIC_STOP_WORDS = {
    "and",
    "for",
    "with",
    "the",
    "your",
    "into",
    "from",
    "level",
    "interview",
    "about",
}

REASONING_KEYWORDS = {
    "approach",
    "tradeoff",
    "tradeoffs",
    "debug",
    "design",
    "because",
    "first",
    "then",
    "next",
    "optimize",
    "scalable",
    "performance",
    "testing",
    "monitoring",
    "edge",
    "fallback",
    "bottleneck",
}

PROBLEM_SOLVING_PATTERNS = (
    "step by step",
    "i would start",
    "i would first",
    "one option",
    "another option",
    "the tradeoff",
)

FILLER_PATTERNS = (" um ", " uh ", " like ", " you know ")


def _clamp(value: int, *, minimum: int = 1, maximum: int = 10) -> int:
    return max(minimum, min(maximum, value))


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-zA-Z][a-zA-Z0-9+#._-]*", (text or "").lower())


def _unique(items: Iterable[str]) -> List[str]:
    seen = set()
    result: List[str] = []
    for item in items:
        clean = (item or "").strip()
        if clean and clean not in seen:
            seen.add(clean)
            result.append(clean)
    return result


def normalize_transcript_messages(messages: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    normalized: List[Dict[str, Any]] = []
    sequence_number = 1

    for message in messages or []:
        if not isinstance(message, dict):
            continue

        role = str(message.get("role", "")).strip().lower()
        content = str(message.get("content", "")).strip()
        if not content:
            continue

        if role == "user":
            speaker = "user"
        elif role == "assistant":
            speaker = "ai"
        else:
            continue

        normalized.append(
            {
                "speaker": speaker,
                "text": content,
                "sequence_number": sequence_number,
            }
        )
        sequence_number += 1

    return normalized


def generate_interview_report(
    *,
    skill_topic: str,
    level: str,
    transcript_entries: Iterable[Dict[str, Any]],
    perception_analysis: Any = None,
) -> Dict[str, Any]:
    entries = [
        {
            "speaker": str(entry.get("speaker", "")).strip().lower(),
            "text": str(entry.get("text", "")).strip(),
        }
        for entry in transcript_entries or []
        if str(entry.get("text", "")).strip()
    ]

    candidate_answers = [entry["text"] for entry in entries if entry["speaker"] == "user"]
    interviewer_turns = [entry["text"] for entry in entries if entry["speaker"] == "ai"]

    if not candidate_answers:
        return {
            "performance_summary": (
                "The interview session ended before enough candidate speech was captured to score reliably."
            ),
            "strengths": ["Session started successfully"],
            "improvements": [
                "Speak for a little longer so SkillMeter can evaluate your answers",
                "Make sure the Tavus room has microphone access before starting",
            ],
            "topic_knowledge_score": 3,
            "communication_score": 3,
            "problem_solving_score": 3,
            "recommendation": "Retry the mock interview after confirming microphone access and room permissions.",
        }

    candidate_corpus = " ".join(candidate_answers)
    candidate_tokens = _tokenize(candidate_corpus)
    topic_tokens = [
        token
        for token in _tokenize(skill_topic)
        if len(token) > 2 and token not in TOPIC_STOP_WORDS
    ]

    unique_candidate_tokens = set(candidate_tokens)
    unique_topic_tokens = set(topic_tokens)
    topic_hits = len(unique_candidate_tokens & unique_topic_tokens)
    topic_coverage = topic_hits / max(1, len(unique_topic_tokens))

    answer_count = len(candidate_answers)
    total_words = len(candidate_tokens)
    avg_words_per_answer = total_words / max(1, answer_count)
    reasoning_hits = sum(candidate_corpus.lower().count(keyword) for keyword in REASONING_KEYWORDS)
    structured_reasoning_hits = sum(
        candidate_corpus.lower().count(pattern) for pattern in PROBLEM_SOLVING_PATTERNS
    )
    filler_hits = sum(candidate_corpus.lower().count(pattern.strip()) for pattern in FILLER_PATTERNS)
    question_count = len(interviewer_turns)

    topic_knowledge_score = 4
    topic_knowledge_score += round(topic_coverage * 4)
    if answer_count >= 4:
        topic_knowledge_score += 1
    if reasoning_hits >= 3:
        topic_knowledge_score += 1
    topic_knowledge_score = _clamp(topic_knowledge_score)

    communication_score = 4
    if answer_count >= max(3, question_count // 2):
        communication_score += 2
    elif answer_count <= 1:
        communication_score -= 1

    if 20 <= avg_words_per_answer <= 120:
        communication_score += 2
    elif avg_words_per_answer < 10:
        communication_score -= 2
    elif avg_words_per_answer > 180:
        communication_score -= 1

    if filler_hits >= 8:
        communication_score -= 1
    communication_score = _clamp(communication_score)

    problem_solving_score = 4
    if reasoning_hits >= 3:
        problem_solving_score += 2
    if structured_reasoning_hits >= 1:
        problem_solving_score += 2
    if answer_count >= 4:
        problem_solving_score += 1
    if avg_words_per_answer < 12:
        problem_solving_score -= 1
    problem_solving_score = _clamp(problem_solving_score)

    overall_score = round(
        (topic_knowledge_score + communication_score + problem_solving_score) / 3
    )

    perception_text = json.dumps(perception_analysis, default=str).lower() if perception_analysis else ""

    strengths: List[str] = []
    improvements: List[str] = []

    if topic_knowledge_score >= 7:
        strengths.append(f"Showed solid working knowledge of {skill_topic}.")
    if communication_score >= 7:
        strengths.append("Explained ideas clearly and kept answers understandable.")
    if problem_solving_score >= 7:
        strengths.append("Used a structured reasoning process instead of guessing.")
    if answer_count >= 4:
        strengths.append("Stayed engaged through multiple interview rounds.")
    if "engaged" in perception_text or "attentive" in perception_text:
        strengths.append("Maintained strong on-camera engagement during the mock interview.")

    if topic_knowledge_score <= 5:
        improvements.append(f"Go deeper on core {skill_topic} concepts before the next round.")
    if communication_score <= 5:
        improvements.append("Use more complete examples so your answers sound clearer and more convincing.")
    if problem_solving_score <= 5:
        improvements.append("Walk through trade-offs and step-by-step decisions more explicitly.")
    if avg_words_per_answer < 12:
        improvements.append("Add more detail to each answer instead of stopping at a headline-level response.")
    if filler_hits >= 8:
        improvements.append("Reduce filler words to make answers sound more confident.")
    if "distract" in perception_text or "look away" in perception_text:
        improvements.append("Keep steadier focus on the interview window and camera during responses.")

    strengths = _unique(strengths)[:4] or [
        "Completed the session and attempted the interview seriously.",
        "Stayed responsive throughout the conversation.",
    ]
    improvements = _unique(improvements)[:4] or [
        "Keep practicing deeper follow-up answers on this topic.",
        "Use clearer examples to support each answer.",
    ]

    if overall_score >= 8:
        summary = (
            f"This was a strong {level} {skill_topic} interview. Your answers were relevant, clear, and "
            "showed enough reasoning depth to move forward confidently."
        )
        recommendation = (
            "Strong pass for another round. Keep the same structure and add a few more concrete project examples."
        )
    elif overall_score >= 6:
        summary = (
            f"This was a solid {level} {skill_topic} interview with good fundamentals, but a few answers "
            "needed more depth or sharper structure."
        )
        recommendation = (
            "Reasonable pass with follow-up focus. Tighten explanations and be more explicit about trade-offs."
        )
    else:
        summary = (
            f"This interview showed early familiarity with {skill_topic}, but the responses were not yet strong "
            "enough to demonstrate consistent interview readiness."
        )
        recommendation = (
            "Practice a few more mock rounds before the next attempt, focusing on clearer examples and deeper reasoning."
        )

    return {
        "performance_summary": summary,
        "strengths": strengths,
        "improvements": improvements,
        "topic_knowledge_score": topic_knowledge_score,
        "communication_score": communication_score,
        "problem_solving_score": problem_solving_score,
        "recommendation": recommendation,
    }
