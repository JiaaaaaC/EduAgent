from __future__ import annotations

import json
import re
from typing import Any, Callable

from ..rag.knowledge_base import retrieve_for_learning
from .llm_client import get_llm_client
from .report_service import build_report
from .topic_service import build_exam_questions, build_learning_path_for_topic, normalize_topic


def _extract_json(text: str) -> Any:
    if not text:
        return None
    cleaned = text.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, re.S)
    if fenced:
        cleaned = fenced.group(1).strip()
    else:
        start_obj, end_obj = cleaned.find("{"), cleaned.rfind("}")
        start_arr, end_arr = cleaned.find("["), cleaned.rfind("]")
        if start_obj >= 0 and end_obj > start_obj:
            cleaned = cleaned[start_obj : end_obj + 1]
        elif start_arr >= 0 and end_arr > start_arr:
            cleaned = cleaned[start_arr : end_arr + 1]
    try:
        return json.loads(cleaned)
    except Exception:
        return None


def _as_list(value: Any, fallback: list[str] | None = None) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [item.strip() for item in re.split(r"[、,，;；\n]+", value) if item.strip()]
    return list(fallback or [])


def _llm_enabled() -> bool:
    return get_llm_client().provider != "mock"


def _knowledge_context(topic: str, profile: dict[str, Any] | None = None, top_k: int = 5) -> tuple[list[dict[str, Any]], str]:
    profile = profile or {}
    docs = retrieve_for_learning(
        topic,
        subject=str(profile.get("major") or profile.get("subject") or ""),
        course=str(profile.get("course") or ""),
        top_k=top_k,
    )
    context = "\n\n".join(
        f"[{index}] {doc.get('filename') or doc.get('title')} / {doc.get('knowledge_point') or doc.get('topic')} / {doc.get('location')}:\n{doc.get('content', '')[:800]}"
        for index, doc in enumerate(docs, start=1)
    )
    return docs, context


def _source_refs(docs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "document_id": doc.get("document_id"),
            "chunk_id": doc.get("chunk_id"),
            "filename": doc.get("filename") or doc.get("title"),
            "knowledge_point": doc.get("knowledge_point") or doc.get("topic"),
            "location": doc.get("location"),
            "similarity": doc.get("similarity", 0),
            "source": doc.get("source"),
        }
        for doc in docs
    ]


def _normalize_path(raw: Any, topic: str, fallback: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
    stages = raw.get("path") if isinstance(raw, dict) else raw
    if not isinstance(stages, list) or len(stages) < 4:
        return None
    normalized: list[dict[str, Any]] = []
    for index, item in enumerate(stages[:8], start=1):
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or item.get("name") or item.get("stageName") or "").strip()
        description = str(item.get("description") or item.get("goal") or "").strip()
        if not title or not description:
            continue
        normalized.append(
            {
                "id": str(item.get("id") or f"S{index}"),
                "title": title,
                "name": title,
                "stageName": title,
                "description": description,
                "goal": str(item.get("goal") or description),
                "objectives": _as_list(item.get("objectives"), [description]),
                "core_content": _as_list(item.get("core_content") or item.get("knowledge_points"), [title]),
                "resources": _as_list(item.get("resources"), [f"{topic}讲义", "专项练习"]),
                "tasks": _as_list(item.get("tasks"), [f"完成{title}练习"]),
                "assessment": str(item.get("assessment") or item.get("check") or "阶段检测"),
                "check": str(item.get("check") or item.get("assessment") or "阶段检测"),
                "duration": str(item.get("duration") or "1天"),
                "progress": max(0, min(100, int(item.get("progress") or (30 if index == 1 else 0)))),
                "status": str(item.get("status") or ("进行中" if index == 1 else "未开始")),
                "mastery_requirement": str(item.get("mastery_requirement") or item.get("masteryRequirement") or "掌握度达到阶段要求"),
                "masteryRequirement": str(item.get("masteryRequirement") or item.get("mastery_requirement") or "掌握度达到阶段要求"),
                "generation_mode": "llm",
            }
        )
    return normalized if len(normalized) >= 4 else None


async def build_learning_path_smart(
    profile: dict[str, Any],
    topic: str | None = None,
    on_chunk: Callable[[str], Any] | None = None,
) -> dict[str, Any]:
    topic = normalize_topic(topic or profile.get("topic") or "课程专题")
    fallback = build_learning_path_for_topic(profile, topic)
    docs, knowledge_context = _knowledge_context(topic, profile)
    if not _llm_enabled():
        return {"path": fallback, "generation_mode": "mock-template", "sources": _source_refs(docs)}

    weak = _as_list(profile.get("weak_points"), [])
    messages = [
        {"role": "system", "content": "你是高校课程学习路径规划专家。只输出严格 JSON，不要 Markdown。"},
        {
            "role": "user",
            "content": (
                f"请围绕学习主题“{topic}”生成 5-8 个阶段的个性化学习路径。"
                f"学生画像：{json.dumps(profile, ensure_ascii=False)}。薄弱点：{'、'.join(weak)}。"
                "返回 JSON：{\"path\":[{\"id\":\"S1\",\"title\":\"阶段标题\",\"description\":\"阶段说明\","
                "\"objectives\":[\"目标\"],\"core_content\":[\"知识点\"],\"resources\":[\"资源\"],"
                "\"tasks\":[\"任务\"],\"assessment\":\"检测任务\",\"duration\":\"预计用时\","
                "\"progress\":30,\"status\":\"进行中\",\"masteryRequirement\":\"掌握度要求\"}]}。"
                "阶段标题必须是当前主题下的具体知识点或能力，不要写空泛占位。"
            ),
        },
    ]
    if knowledge_context:
        messages.append({"role": "user", "content": f"优先依据以下当前学科与主题的知识库片段规划路径，并保留来源一致性：\n{knowledge_context}"})
    result = await get_llm_client().chat_stream_result(messages, fallback="", on_chunk=on_chunk)
    parsed = _extract_json(result.text)
    path = _normalize_path(parsed, topic, fallback)
    if result.used_mock or not path:
        return {"path": fallback, "generation_mode": "template-fallback", "llm_error": result.error or "模型输出未通过路径结构校验"}
    return {"path": path, "generation_mode": "llm", "llm_provider": result.provider, "sources": _source_refs(docs)}


def _normalize_questions(raw: Any, topic: str) -> list[dict[str, Any]] | None:
    questions = raw.get("questions") if isinstance(raw, dict) else raw
    if not isinstance(questions, list) or len(questions) < 5:
        return None
    normalized: list[dict[str, Any]] = []
    for index, item in enumerate(questions[:8], start=1):
        if not isinstance(item, dict):
            continue
        question = str(item.get("question") or "").strip()
        answer = str(item.get("answer") or "").strip()
        analysis = str(item.get("analysis") or item.get("explanation") or "").strip()
        if not question or not answer or not analysis:
            continue
        qtype = str(item.get("type") or "short")
        if qtype not in {"choice", "judge", "short", "calculation", "experiment"}:
            qtype = "short"
        normalized.append(
            {
                "id": f"q{index}",
                "type": qtype,
                "topic": str(item.get("knowledge_point") or item.get("topic") or topic),
                "difficulty": str(item.get("difficulty") or "中等"),
                "question": question,
                "options": _as_list(item.get("options"), []),
                "answer": answer,
                "analysis": analysis,
            }
        )
    return normalized if len(normalized) >= 5 else None


async def build_exam_questions_smart(
    topic: str | None,
    on_chunk: Callable[[str], Any] | None = None,
) -> dict[str, Any]:
    topic = normalize_topic(topic or "课程专题")
    fallback = build_exam_questions(topic)
    docs, knowledge_context = _knowledge_context(topic)
    if not _llm_enabled():
        return {"questions": fallback, "generation_mode": "mock-template", "sources": _source_refs(docs)}

    messages = [
        {"role": "system", "content": "你是高校课程测评命题专家。只输出严格 JSON，不要 Markdown。"},
        {
            "role": "user",
            "content": (
                f"请为“{topic}”生成 6-8 道高质量测评题，包含单选、判断、简答、计算/推导或实验分析。"
                "题目必须有干扰项、知识点、难度、答案和具体解析，不能是空泛题。"
                "返回 JSON：{\"questions\":[{\"type\":\"choice\",\"topic\":\"知识点\",\"difficulty\":\"中等\","
                "\"question\":\"题干\",\"options\":[\"A...\",\"B...\",\"C...\",\"D...\"],\"answer\":\"A\","
                "\"analysis\":\"解析\"}]}。"
            ),
        },
    ]
    if knowledge_context:
        messages.append({"role": "user", "content": f"优先依据以下可追溯知识库片段命题；题目与解析不得脱离当前主题：\n{knowledge_context}"})
    result = await get_llm_client().chat_stream_result(messages, fallback="", on_chunk=on_chunk)
    parsed = _extract_json(result.text)
    questions = _normalize_questions(parsed, topic)
    if result.used_mock or not questions:
        return {"questions": fallback, "generation_mode": "template-fallback", "llm_error": result.error or "模型输出未通过题库结构校验"}
    return {"questions": questions, "generation_mode": "llm", "llm_provider": result.provider, "sources": _source_refs(docs)}


async def build_report_smart(user_id: str, on_chunk: Callable[[str], Any] | None = None) -> dict[str, Any]:
    fallback = build_report(user_id)
    report_topic = normalize_topic(fallback.get("topic") or "课程专题")
    docs, knowledge_context = _knowledge_context(report_topic)
    fallback["sources"] = _source_refs(docs)
    if not _llm_enabled():
        fallback["generation_mode"] = "mock-template"
        return fallback
    topic = normalize_topic(fallback.get("topic") or "课程专题")
    messages = [
        {"role": "system", "content": "你是学习分析报告专家。只输出严格 JSON，不要 Markdown。"},
        {
            "role": "user",
            "content": (
                f"请基于以下基础报告，为主题“{topic}”生成更具体的学习报告增强字段。"
                f"基础报告：{json.dumps(fallback, ensure_ascii=False)[:6000]}。"
                "返回 JSON 字段：summary, weak_points, next_steps, path_adjustment。"
                "要求建议必须围绕当前主题和错题薄弱点，不要空泛。"
            ),
        },
    ]
    if knowledge_context:
        messages.append({"role": "user", "content": f"报告建议需引用以下当前主题知识库依据，并保留文件、知识点和位置：\n{knowledge_context}"})
    result = await get_llm_client().chat_stream_result(messages, fallback="", on_chunk=on_chunk)
    parsed = _extract_json(result.text)
    if isinstance(parsed, dict) and not result.used_mock:
        if parsed.get("summary"):
            fallback["summary"] = str(parsed["summary"])
        if parsed.get("weak_points"):
            fallback["weak_points"] = _as_list(parsed["weak_points"], fallback.get("weak_points", []))
        if parsed.get("next_steps"):
            fallback["next_steps"] = _as_list(parsed["next_steps"], fallback.get("next_steps", []))
        if parsed.get("path_adjustment"):
            fallback["path_adjustment"] = str(parsed["path_adjustment"])
        fallback["generation_mode"] = "llm"
        fallback["llm_provider"] = result.provider
    else:
        fallback["generation_mode"] = "template-fallback"
        fallback["llm_error"] = result.error or "模型输出未通过报告结构校验"
    return fallback
