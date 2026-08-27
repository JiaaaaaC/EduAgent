from __future__ import annotations

import json
import re
from copy import deepcopy
from datetime import datetime
from typing import Any

from ..config import RUNTIME_LEARNING_SESSION
from .topic_service import DEFAULT_REQUEST, analyze_learning_request, build_knowledge_graph, build_learning_path_for_topic, build_resource_package


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def normalize_list(value: Any, fallback: list[str] | None = None) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [item.strip() for item in re.split(r"[\s,;\u3001\uff0c\uff1b]+", value) if item.strip()]
    if isinstance(value, dict):
        if isinstance(value.get("items"), list):
            return normalize_list(value["items"], fallback)
        if isinstance(value.get("value"), str):
            return normalize_list(value["value"], fallback)
    return list(fallback or [])


def normalize_session(data: dict[str, Any]) -> dict[str, Any]:
    data = deepcopy(data or {})
    profile = data.get("profile") if isinstance(data.get("profile"), dict) else {}
    defaults = default_session() if not data.get("_normalized_from_default") else {}
    default_weak = defaults.get("weak_points", [])
    default_pref = defaults.get("resource_preferences", [])
    weak_points = normalize_list(data.get("weak_points") or profile.get("weak_points"), default_weak)
    preferences = normalize_list(data.get("resource_preferences") or profile.get("resource_preference"), default_pref)
    topic = data.get("topic") or profile.get("topic") or defaults.get("topic") or "傅里叶变换"
    data["weak_points"] = weak_points
    data["resource_preferences"] = preferences
    if isinstance(profile, dict):
        profile["weak_points"] = normalize_list(profile.get("weak_points"), weak_points)
        profile["resource_preference"] = normalize_list(profile.get("resource_preference"), preferences)
        data["profile"] = profile
    for key in ("learning_path", "exam_questions", "resources", "agent_status", "chat_history", "memory_plan"):
        if not isinstance(data.get(key), list):
            data[key] = defaults.get(key, []) if defaults else []
    if not isinstance(data.get("learning_path"), list) or len(data.get("learning_path", [])) < 4:
        data["learning_path"] = build_learning_path_for_topic(profile, topic)
    graph = data.get("knowledge_graph") if isinstance(data.get("knowledge_graph"), dict) else {}
    graph["nodes"] = graph.get("nodes") if isinstance(graph.get("nodes"), list) else []
    graph["edges"] = graph.get("edges") if isinstance(graph.get("edges"), list) else graph.get("links") if isinstance(graph.get("links"), list) else []
    if not graph["nodes"] or not graph["edges"]:
        graph = build_knowledge_graph(topic, profile)
    data["knowledge_graph"] = graph
    return data


def default_session() -> dict[str, Any]:
    analyzed = analyze_learning_request(DEFAULT_REQUEST)
    profile = analyzed["profile"]
    package = build_resource_package(analyzed["topic"], profile)
    return {
        "learning_request": analyzed["learning_request"],
        "topic": analyzed["topic"],
        "course": analyzed["course"],
        "goal": analyzed["goal"],
        "profile": profile,
        "weak_points": analyzed["weak_points"],
        "resource_preferences": analyzed["resource_preferences"],
        "resource_package": package,
        "knowledge_graph": package.get("knowledge_graph") or build_knowledge_graph(analyzed["topic"], profile),
        "learning_path": build_learning_path_for_topic(profile, analyzed["topic"]),
        "exam_result": {},
        "report": {},
        "chat_history": [],
        "growth": {"points": 0, "badges": [], "timeline": [], "unlocked_knowledge": [], "awardedEvents": []},
        "memory_plan": [],
        "updated_at": now(),
    }


def read_session() -> dict[str, Any]:
    if not RUNTIME_LEARNING_SESSION.exists():
        return default_session()
    try:
        data = json.loads(RUNTIME_LEARNING_SESSION.read_text(encoding="utf-8"))
        base = default_session()
        base.update(data or {})
        return normalize_session(base)
    except Exception:
        return default_session()


def write_session(data: dict[str, Any]) -> dict[str, Any]:
    data = normalize_session(deepcopy(data))
    data["updated_at"] = now()
    RUNTIME_LEARNING_SESSION.parent.mkdir(parents=True, exist_ok=True)
    RUNTIME_LEARNING_SESSION.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def update_session(**updates: Any) -> dict[str, Any]:
    data = read_session()
    for key, value in updates.items():
        if value is not None:
            data[key] = value
    profile = data.get("profile") or {}
    if profile:
        data["topic"] = data.get("topic") or profile.get("topic")
        data["course"] = data.get("course") or profile.get("course")
        data["goal"] = data.get("goal") or profile.get("goal")
        data["weak_points"] = normalize_list(data.get("weak_points") or profile.get("weak_points"), [])
        data["resource_preferences"] = normalize_list(data.get("resource_preferences") or profile.get("resource_preference"), [])
    return write_session(data)


def reset_session() -> dict[str, Any]:
    return write_session(default_session())
