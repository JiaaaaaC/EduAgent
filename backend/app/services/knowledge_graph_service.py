from __future__ import annotations

import json
import re
from typing import Any, Callable

from ..rag.knowledge_base import retrieve_for_learning
from .llm_client import get_llm_client
from .topic_service import build_knowledge_graph, is_generic_node_name, normalize_topic


ALLOWED_TYPES = {
    "center",
    "basic",
    "core",
    "property",
    "structure",
    "method",
    "tool",
    "application",
    "mistake",
    "task",
    "feedback",
}

TYPE_ALIASES = {
    "中心主题": "center",
    "前置知识": "basic",
    "核心概念": "core",
    "核心知识": "core",
    "公式/规则": "property",
    "公式/结构": "property",
    "公式结构": "property",
    "性质": "property",
    "典型结构": "structure",
    "设计方法": "method",
    "方法步骤": "method",
    "典型器件/工具": "tool",
    "典型器件": "tool",
    "工具": "tool",
    "应用场景": "application",
    "易错点": "mistake",
    "练习检测": "task",
    "练习任务": "task",
    "测评反馈": "feedback",
}

CATEGORY_LABELS = {
    "center": "中心主题",
    "basic": "前置知识",
    "core": "核心概念",
    "property": "公式/规则",
    "structure": "典型结构",
    "method": "设计方法",
    "tool": "典型器件/工具",
    "application": "应用场景",
    "mistake": "易错点",
    "task": "练习检测",
    "feedback": "测评反馈",
}


def _extract_json_object(text: str) -> dict[str, Any] | None:
    if not text:
        return None
    cleaned = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.S)
    if fenced:
        cleaned = fenced.group(1)
    else:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start >= 0 and end > start:
            cleaned = cleaned[start : end + 1]
    try:
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def _safe_id(value: str, index: int) -> str:
    raw = re.sub(r"[^0-9A-Za-z_\-\u4e00-\u9fff]+", "_", value or "").strip("_")
    return raw[:36] or f"node_{index}"


def _normalize_type(value: Any) -> str:
    raw = str(value or "core").strip()
    raw = TYPE_ALIASES.get(raw, raw)
    return raw if raw in ALLOWED_TYPES else "core"


def _as_list(value: Any, fallback: list[str] | None = None) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        return [item.strip() for item in re.split(r"[、,，;；\n]+", value) if item.strip()]
    return list(fallback or [])


def _is_low_quality_graph(nodes: list[dict[str, Any]], topic: str) -> bool:
    if len(nodes) < 8:
        return True
    generic_markers = [
        "专业知识节点",
        "定义、作用",
        "定义与作用",
        "适用条件",
        "重要知识节点",
        "相关练习",
        "核心问题",
    ]
    weak_count = 0
    non_center = 0
    for node in nodes:
        if node.get("id") == "center":
            continue
        non_center += 1
        text = f"{node.get('name', '')} {node.get('description', '')} {' '.join(_as_list(node.get('key_points'), []))}"
        if is_generic_node_name(str(node.get("name", ""))) or any(marker in text for marker in generic_markers):
            weak_count += 1
    return weak_count / max(non_center, 1) > 0.45


def _validate_llm_graph(raw: dict[str, Any], topic: str) -> dict[str, Any] | None:
    nodes_raw = raw.get("nodes")
    edges_raw = raw.get("edges") or raw.get("links")
    if not isinstance(nodes_raw, list) or not isinstance(edges_raw, list):
        return None

    topic = normalize_topic(topic or raw.get("topic") or "课程专题")
    nodes: list[dict[str, Any]] = []
    id_by_name: dict[str, str] = {}
    seen_ids: set[str] = set()

    for index, item in enumerate(nodes_raw[:28], start=1):
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or item.get("label") or "").strip()
        if not name or (name != topic and is_generic_node_name(name)):
            continue
        node_type = _normalize_type(item.get("type") or item.get("category"))
        node_id = str(item.get("id") or "").strip() or _safe_id(name, index)
        if node_id in seen_ids:
            node_id = f"{node_id}_{index}"
        seen_ids.add(node_id)
        if name == topic or node_type == "center":
            node_id = "center"
            node_type = "center"
        id_by_name[name] = node_id
        nodes.append(
            {
                "id": node_id,
                "name": name,
                "type": node_type,
                "category": CATEGORY_LABELS.get(node_type, node_type),
                "level": 0 if node_type == "center" else int(item.get("level") or 1),
                "description": str(item.get("description") or item.get("core_explanation") or f"{name}是{topic}中的专业知识节点。").strip(),
                "key_points": _as_list(item.get("key_points") or item.get("learning_focus"), [name]),
                "pitfalls": _as_list(item.get("pitfalls"), ["注意适用条件、符号含义和与相近概念的区别。"]),
                "exercise": str(item.get("exercise") or item.get("practice") or f"说明{name}与{topic}的关系。").strip(),
                "relation_to_topic": str(item.get("relation_to_topic") or f"{name}是理解{topic}的重要组成部分。").strip(),
                "structure": str(item.get("structure") or item.get("formula") or "").strip(),
                "example": str(item.get("example") or "").strip(),
            }
        )

    if not any(node["id"] == "center" for node in nodes):
        nodes.insert(
            0,
            {
                "id": "center",
                "name": topic,
                "type": "center",
                "category": "中心主题",
                "level": 0,
                "description": f"{topic}是当前学习主题，图谱围绕其前置知识、核心概念、公式规则、应用和易错点展开。",
                "key_points": [f"{topic}定义", f"{topic}关键方法", f"{topic}应用"],
                "pitfalls": ["不要把学习流程当作知识点。"],
                "exercise": f"用自己的话说明{topic}解决的核心问题。",
                "relation_to_topic": "当前中心主题。",
            },
        )
        id_by_name[topic] = "center"
    else:
        for node in nodes:
            if node["id"] == "center":
                node["name"] = topic

    node_ids = {node["id"] for node in nodes}
    edges: list[dict[str, str]] = []
    for item in edges_raw[:42]:
        if not isinstance(item, dict):
            continue
        source = str(item.get("source") or "").strip()
        target = str(item.get("target") or "").strip()
        source = id_by_name.get(source, source)
        target = id_by_name.get(target, target)
        if source not in node_ids or target not in node_ids or source == target:
            continue
        edges.append(
            {
                "source": source,
                "target": target,
                "relation": str(item.get("relation") or "关联").strip(),
                "description": str(item.get("description") or f"{source}与{target}存在知识关联。").strip(),
            }
        )

    if len(nodes) < 8:
        return None
    if len(edges) < max(6, len(nodes) // 2):
        for node in nodes:
            if node["id"] != "center" and not any(edge["target"] == node["id"] or edge["source"] == node["id"] for edge in edges):
                edges.append({"source": "center", "target": node["id"], "relation": "包含", "description": f"{node['name']}是{topic}的专业知识节点。"})

    if not edges:
        return None
    if _is_low_quality_graph(nodes, topic):
        return None

    return {
        "topic": topic,
        "nodes": nodes,
        "edges": edges,
        "summary": str(raw.get("summary") or f"{topic}知识图谱由大模型生成，并经过节点、关系和空泛内容校验。").strip(),
        "learning_suggestions": _as_list(raw.get("learning_suggestions"), [f"先理解{topic}的核心概念，再通过例题和测评验证掌握情况。"]),
        "generation_mode": "llm",
    }


def _prompt(topic: str, profile: dict[str, Any], knowledge_context: str = "") -> list[dict[str, str]]:
    weak = profile.get("weak_points") or []
    weak_text = "、".join(weak[:5]) if isinstance(weak, list) else str(weak)
    messages = [
        {
            "role": "system",
            "content": (
                "你是高校课程知识图谱生成专家。请只输出严格 JSON，不要 Markdown。"
                "图谱必须展示专业知识点关系，不要输出学习流程空话。"
            ),
        },
        {
            "role": "user",
            "content": f"""
请为学习主题“{topic}”生成专业知识图谱。
学生薄弱点：{weak_text or "暂无"}。

必须返回如下 JSON：
{{
  "topic": "{topic}",
  "nodes": [
    {{
      "id": "center",
      "name": "{topic}",
      "type": "center",
      "description": "专业解释",
      "key_points": ["重点1", "重点2"],
      "pitfalls": ["易错点"],
      "exercise": "小练习",
      "relation_to_topic": "与当前主题的关系"
    }}
  ],
  "edges": [
    {{
      "source": "center",
      "target": "node_id",
      "relation": "包含/推导/应用/前置/易错",
      "description": "关系说明"
    }}
  ],
  "summary": "图谱摘要",
  "learning_suggestions": ["建议1", "建议2"]
}}

要求：
1. nodes 需包含 12-22 个专业节点，id 必须唯一，edges 的 source/target 必须使用 node.id。
2. type 只能使用：center, basic, core, property, structure, method, tool, application, mistake, task, feedback。
3. 节点应是专业概念、公式规则、典型结构、器件工具、方法步骤、应用和易错点。
4. 禁止把“关键方法、核心原理、实践应用、课程作业、实验报告、复习测评”作为主要节点。
5. 每个节点必须有 description、key_points、pitfalls、exercise。
""".strip(),
        },
    ]
    if knowledge_context:
        messages.append({"role": "user", "content": f"优先依据以下当前学科与主题知识库片段构图，节点和关系应能追溯到材料：\n{knowledge_context}"})
    return messages


async def build_knowledge_graph_smart(
    topic: str | None,
    profile: dict[str, Any] | None = None,
    on_chunk: Callable[[str], Any] | None = None,
) -> dict[str, Any]:
    profile = profile or {}
    topic = normalize_topic(topic or profile.get("topic") or "课程专题")
    fallback = build_knowledge_graph(topic, profile)
    docs = retrieve_for_learning(
        topic,
        subject=str(profile.get("major") or profile.get("subject") or ""),
        course=str(profile.get("course") or ""),
        top_k=6,
    )
    fallback["sources"] = [
        {"document_id": doc.get("document_id"), "chunk_id": doc.get("chunk_id"), "filename": doc.get("filename") or doc.get("title"),
         "knowledge_point": doc.get("knowledge_point"), "location": doc.get("location"), "similarity": doc.get("similarity", 0)}
        for doc in docs
    ]
    knowledge_context = "\n\n".join(
        f"{doc.get('filename') or doc.get('title')} / {doc.get('knowledge_point')} / {doc.get('location')}: {doc.get('content', '')[:700]}"
        for doc in docs
    )
    client = get_llm_client()
    if client.provider == "mock":
        fallback["generation_mode"] = "mock-template"
        return fallback

    result = await client.chat_stream_result(_prompt(topic, profile, knowledge_context), fallback="", on_chunk=on_chunk)
    if result.used_mock or not result.text:
        fallback["generation_mode"] = "template-fallback"
        fallback["llm_error"] = result.error
        return fallback

    parsed = _extract_json_object(result.text)
    graph = _validate_llm_graph(parsed or {}, topic)
    if graph:
        graph["llm_provider"] = result.provider
        graph["sources"] = fallback["sources"]
        return graph

    fallback["generation_mode"] = "template-fallback"
    fallback["llm_error"] = "大模型返回的图谱 JSON 未通过结构校验，已使用稳定专业模板。"
    return fallback
