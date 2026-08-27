from __future__ import annotations

import json
from typing import Any

from ..database import get_db, upsert_profile
from .profile_service import ensure_profile
from .session_service import normalize_list, read_session, update_session
from .topic_service import infer_topic


def calculate_mastery(old_score: float, test_score: float) -> float:
    return round(0.7 * old_score + 0.3 * test_score, 2)


def update_profile_mastery(user_id: str, topic_scores: dict[str, float]) -> dict[str, Any]:
    profile_record = ensure_profile(user_id)
    profile = profile_record["profile"]
    mastery = profile.get("mastery_score", {})
    for topic, score in topic_scores.items():
        mastery[topic] = calculate_mastery(float(mastery.get(topic, 0.35)), score)
    profile["mastery_score"] = mastery
    if mastery:
        profile["ability_scores"]["当前掌握度"] = round(sum(mastery.values()) / len(mastery) * 100)
    return upsert_profile(user_id, profile_record["name"], profile)


def build_report(user_id: str) -> dict[str, Any]:
    profile_record = ensure_profile(user_id)
    profile = profile_record["profile"]
    session = read_session()
    topic = session.get("topic") or profile.get("topic") or "课程专题"
    blueprint = infer_topic(topic)
    with get_db() as conn:
        rows = conn.execute(
            "SELECT result_json FROM exam_results WHERE user_id = ? ORDER BY created_at DESC LIMIT 5",
            (user_id,),
        ).fetchall()

    results = [json.loads(row["result_json"]) for row in rows]
    latest = results[0] if results else {}
    mastery = profile.get("mastery_score", {})
    overall = round(sum(mastery.values()) / max(len(mastery), 1), 2)
    mistake_distribution = latest.get(
        "topic_scores",
        {"信息熵": 0.62, "信息增益": 0.45, "基尼系数": 0.52, "随机森林": 0.70, "剪枝": 0.55},
    )
    weak_points = normalize_list(latest.get("weak_points"), []) or [name for name, score in mastery.items() if score < 0.58]
    if not weak_points:
        weak_points = normalize_list(profile.get("weak_points"), blueprint["weak_points"])[:3]

    def build_memory_plan() -> list[dict[str, Any]]:
        details = latest.get("details") or []
        grouped: dict[str, dict[str, int]] = {}
        if details:
            for item in details:
                name = item.get("topic") or topic
                grouped.setdefault(name, {"total": 0, "wrong": 0})
                grouped[name]["total"] += 1
                if not item.get("correct"):
                    grouped[name]["wrong"] += 1
        else:
            for name in weak_points:
                grouped[name] = {"total": 1, "wrong": 1}
        plan = []
        for index, (name, stat) in enumerate(grouped.items()):
            mastery_value = max(0.25, 1 - stat["wrong"] / max(stat["total"], 1))
            interval = 5 if mastery_value > 0.75 else 2 if mastery_value > 0.45 else 1
            retention = round(mastery_value * (0.82 if interval == 1 else 0.88 if interval == 2 else 0.92), 2)
            risk = "低风险" if retention > 0.75 else "中风险" if retention > 0.45 else "高风险"
            plan.append(
                {
                    "id": f"memory-{index}",
                    "topic": name,
                    "mastery": round(mastery_value, 2),
                    "wrong_count": stat["wrong"],
                    "last_review": "今天",
                    "next_review": f"{interval} 天后",
                    "retention": retention,
                    "risk": risk,
                    "method": "间隔重复 + 错题归因" if stat["wrong"] else "联想记忆 + 例题迁移",
                    "task": f"复习 {name}，完成 1 道解释题和 1 道应用题，并记录错因。",
                }
            )
        return plan

    report = {
        "user_id": user_id,
        "topic": topic,
        "title": f"{topic}学习效果报告",
        "overall_mastery": overall,
        "score_percent": latest.get("score_percent", 72),
        "knowledge_mastery": mastery,
        "weak_points": weak_points,
        "mistake_distribution": mistake_distribution,
        "behavior": {
            "completed_resources": 7,
            "questions_asked": 4,
            "average_answer_speed": "中等",
            "active_learning_score": profile.get("ability_scores", {}).get("学习主动性", 80),
            "study_minutes": 135,
        },
        "next_steps": [
            f"重新学习{weak_points[0]}",
            f"围绕{topic}增加专项练习",
            f"完成{topic}实验或实践任务",
            "复盘错题并更新学习路径",
        ],
        "path_adjustment": f"检测到“{'、'.join(weak_points[:2])}”掌握度偏低，建议增加专项练习并暂缓进入{topic}综合任务。",
        "latest_exam": latest,
        "memory_plan": build_memory_plan(),
        "summary": f"本次报告围绕{topic}生成。当前主要薄弱点为{'、'.join(weak_points[:3])}，建议先完成针对性讲义和练习，再进入实验或项目实践。",
    }
    update_session(report=report, memory_plan=report["memory_plan"])
    return report
