from __future__ import annotations

import json
import uuid
from typing import Any

from ..database import get_db
from .report_service import update_profile_mastery
from .session_service import read_session, update_session
from .topic_service import build_exam_questions


def generate_exam(user_id: str, topic: str) -> dict[str, Any]:
    questions = build_exam_questions(topic)
    update_session(topic=topic, exam_questions=questions, exam_result={}, report={})
    return {"user_id": user_id, "topic": topic, "questions": questions}


def grade_answer(question: dict[str, Any], answer: Any) -> bool:
    got = str(answer or "").strip()
    expected = str(question.get("answer", "")).strip()
    if not got:
        return False
    qtype = question.get("type")
    if qtype in {"choice", "judge"}:
        return got.lower() == expected.lower()
    keywords = []
    for token in re_split_keywords(expected):
        if len(token) >= 2:
            keywords.append(token.lower())
    got_lower = got.lower()
    if any(keyword and keyword in got_lower for keyword in keywords[:8]):
        return True
    return len(got) >= 12


def re_split_keywords(text: str) -> list[str]:
    import re

    return [item for item in re.split(r"[\s，。；;、：:（）()=+\-*/\\[\]<>]+", text) if item]


def grade_exam(user_id: str, topic: str, answers: dict[str, Any]) -> dict[str, Any]:
    session = read_session()
    session_questions = session.get("exam_questions") if session.get("topic") == topic else None
    questions = session_questions if isinstance(session_questions, list) and session_questions else build_exam_questions(topic)
    details = []
    topic_total: dict[str, int] = {}
    topic_correct: dict[str, int] = {}
    correct = 0
    for question in questions:
        qid = question["id"]
        ok = grade_answer(question, answers.get(qid, ""))
        correct += int(ok)
        topic_total[question["topic"]] = topic_total.get(question["topic"], 0) + 1
        topic_correct[question["topic"]] = topic_correct.get(question["topic"], 0) + int(ok)
        details.append({**question, "user_answer": answers.get(qid, ""), "correct": ok})

    topic_scores = {name: round(topic_correct.get(name, 0) / total, 2) for name, total in topic_total.items()}
    update_profile_mastery(user_id, topic_scores)
    weak_points = [name for name, score in topic_scores.items() if score < 0.6]
    score = round(correct / max(len(questions), 1), 2)
    result = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "topic": topic,
        "score": score,
        "score_percent": round(score * 100),
        "correct_count": correct,
        "total": len(questions),
        "details": details,
        "topic_scores": topic_scores,
        "weak_points": weak_points,
        "adjustment": f"建议重新学习{ '、'.join(weak_points) }，并增加专项练习。" if weak_points else f"当前测评表现良好，可以进入{topic}综合实践阶段。",
    }
    with get_db() as conn:
        conn.execute(
            "INSERT INTO exam_results (id, user_id, topic, result_json) VALUES (?, ?, ?, ?)",
            (result["id"], user_id, topic, json.dumps(result, ensure_ascii=False)),
        )
    update_session(topic=topic, exam_result=result, report={})
    return result
