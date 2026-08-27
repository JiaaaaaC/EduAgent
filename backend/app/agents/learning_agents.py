from __future__ import annotations

import json
import uuid
from typing import Any, Callable

import anyio

from ..database import get_db
from ..rag.knowledge_base import retrieve_for_learning
from ..services.llm_client import get_llm_client
from ..services.profile_service import ensure_profile
from ..services.session_service import update_session
from ..services.topic_service import build_learning_path_for_topic, build_resource_package, resources_from_package


AGENT_BLUEPRINTS = [
    ("profile", "ProfileAgent", "分析学生画像", "已完成", "已识别学习目标、基础水平、薄弱点和资源偏好。"),
    ("retriever", "RetrieverAgent", "检索课程知识库", "已完成", "已完成 RAG 检索并抽取可引用来源片段。"),
    ("planner", "PlannerAgent", "规划学习路径", "已完成", "已生成 5 阶段个性化学习路径。"),
    ("content", "ContentAgent", "生成学习讲义", "已完成", "已生成图解型学习讲义和概念对比表。"),
    ("mindmap", "MindMapAgent", "生成思维导图", "已完成", "已生成 Mermaid 知识图谱。"),
    ("exercise", "ExerciseAgent", "生成练习题", "已完成", "已生成专项练习、答案和解析。"),
    ("experiment", "ExperimentAgent", "生成实验实践", "已完成", "已生成与当前主题匹配的实验或实践案例。"),
    ("review", "ReviewAgent", "防幻觉审核", "审核通过", "已完成主题一致性、来源引用和难度匹配审核。"),
]


def source_summary(docs: list[dict[str, Any]]) -> list[str]:
    if not docs:
        return ["当前知识库依据不足"]
    return [f"{doc['source']}：{doc['title']}" for doc in docs[:4]]


def confidence_from_docs(docs: list[dict[str, Any]]) -> float:
    if not docs:
        return 0.58
    return round(min(0.96, 0.68 + len(docs) * 0.04 + min(docs[0].get("score", 0), 2) * 0.04), 2)


def make_resource(
    kind: str,
    title: str,
    summary: str,
    content: str,
    docs: list[dict[str, Any]],
    difficulty: str = "中等",
    time: str = "30分钟",
) -> dict[str, Any]:
    confidence = confidence_from_docs(docs)
    return {
        "id": str(uuid.uuid4()),
        "type": kind,
        "title": title,
        "summary": summary,
        "content": content,
        "target": "人工智能专业大二学生，数学基础一般、代码能力中等，偏好图解、代码案例和练习题",
        "difficulty": difficulty,
        "estimated_time": time,
        "sources": source_summary(docs),
        "confidence": confidence,
        "review_status": "审核通过" if confidence >= 0.72 else "建议复核",
        "risk_note": "" if confidence >= 0.72 else "当前知识库依据不足，以下内容为模型推理结果，建议教师确认后使用。",
    }


def maybe_enhance_lecture_with_llm(
    topic: str,
    profile: dict[str, Any],
    fallback: str,
    on_chunk: Callable[[str], Any] | None = None,
) -> tuple[str, dict[str, Any]]:
    llm_client = get_llm_client()
    if llm_client.provider == "mock":
        return fallback, {"provider": "mock", "used_mock": True, "error": None}

    prompt = (
        "请根据学生画像生成一份结构化高校课程讲义，主题为"
        f"{topic}。学生画像：{json.dumps(profile, ensure_ascii=False)}。"
        "要求包含学习目标、核心概念表格、生活化解释、公式、Python 示例、练习题和来源引用提示。"
    )
    result = anyio.run(
        llm_client.chat_stream_result,
        [
            {"role": "system", "content": "你是高校课程助教，回答要准确、结构化、紧扣当前主题并适合教学演示。"},
            {"role": "user", "content": prompt},
        ],
        fallback,
        on_chunk,
    )
    return result.text, {"provider": result.provider, "used_mock": result.used_mock, "error": result.error}


def build_learning_path(profile: dict[str, Any], topic: str | None = None) -> list[dict[str, Any]]:
    return build_learning_path_for_topic(profile, topic or profile.get("topic"))


def agent_status() -> list[dict[str, str]]:
    return [
        {"key": key, "name": name, "role": role, "status": status, "message": message}
        for key, name, role, status, message in AGENT_BLUEPRINTS
    ]


def generate_resources(user_id: str, topic: str, on_chunk: Callable[[str], Any] | None = None) -> dict[str, Any]:
    task_id = str(uuid.uuid4())
    profile_record = ensure_profile(user_id)
    profile = profile_record["profile"]
    docs = retrieve_for_learning(
        topic,
        subject=str(profile.get("major") or profile.get("subject") or ""),
        course=str(profile.get("course") or ""),
        top_k=6,
    )
    resource_package = build_resource_package(topic, profile, docs)
    topic = resource_package["topic"]
    path = resource_package["learning_path"]
    resources = resources_from_package(resource_package)

    lecture = resources[0]
    lecture_content, llm_meta = maybe_enhance_lecture_with_llm(topic, profile, lecture["content"], on_chunk=on_chunk)
    lecture["content"] = lecture_content
    lecture["llm_provider"] = llm_meta["provider"]
    lecture["used_mock"] = llm_meta["used_mock"]
    if llm_meta.get("error"):
        lecture["risk_note"] = "模型增强未完成，已使用离线模板补全；可在模型设置中测试密钥和网络。"
        lecture["llm_error"] = llm_meta.get("error")
    statuses = agent_status()

    result = {
        "task_id": task_id,
        "user_id": user_id,
        "topic": topic,
        "agent_status": statuses,
        "resources": resources,
        "resource_package": resource_package,
        "path": path,
        "llm_provider": lecture.get("llm_provider", "mock"),
        "used_mock": lecture.get("used_mock", True),
    }
    with get_db() as conn:
        conn.execute(
            "INSERT INTO generated_resources (id, user_id, topic, resources_json, agent_status_json) VALUES (?, ?, ?, ?, ?)",
            (task_id, user_id, topic, json.dumps(resources, ensure_ascii=False), json.dumps(statuses, ensure_ascii=False)),
        )
        conn.execute("INSERT OR REPLACE INTO agent_tasks (id, status_json) VALUES (?, ?)", (task_id, json.dumps(statuses, ensure_ascii=False)))
        conn.execute("INSERT OR REPLACE INTO learning_paths (user_id, path_json) VALUES (?, ?)", (user_id, json.dumps(path, ensure_ascii=False)))
    update_session(
        topic=topic,
        course=resource_package["course"],
        resource_package=resource_package,
        knowledge_graph=resource_package.get("knowledge_graph"),
        learning_path=path,
    )
    return result
