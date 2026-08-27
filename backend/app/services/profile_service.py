from __future__ import annotations

from copy import deepcopy
import json
from typing import Any, Callable

import anyio

from ..database import default_user_id, get_profile, upsert_profile
from .llm_client import get_llm_client
from .session_service import normalize_list, update_session
from .settings_service import get_runtime_llm_config
from .topic_service import DEFAULT_REQUEST, analyze_learning_request


DEMO_PROFILE: dict[str, Any] = analyze_learning_request(DEFAULT_REQUEST)["profile"]
"""默认演示画像。真实生成时由 topic_service 根据用户输入动态构建。"""


def profile_response(user_id: str, name: str, profile: dict[str, Any]) -> dict[str, Any]:
    normalized = deepcopy(DEMO_PROFILE)
    normalized.update(profile or {})
    normalized["weak_points"] = normalize_list(normalized.get("weak_points"), [])
    normalized["resource_preference"] = normalize_list(normalized.get("resource_preference"), [])
    normalized.setdefault("mastery_score", {})
    normalized.setdefault("ability_scores", {})
    return {"user_id": user_id, "name": name, "profile": normalized, **normalized}


def save_profile(user_id: str, name: str, profile: dict[str, Any]) -> dict[str, Any]:
    stored = upsert_profile(user_id, name, profile)
    return profile_response(user_id, name, stored["profile"])


def try_extract_with_llm(text: str, on_chunk: Callable[[str], Any] | None = None) -> dict[str, Any] | None:
    runtime_provider = (get_runtime_llm_config().get("provider") or "mock").lower()
    if runtime_provider == "mock":
        return None
    fallback = json.dumps(analyze_learning_request(text), ensure_ascii=False)
    prompt = (
        "请从学生学习需求中抽取结构化学习画像，返回严格 JSON。字段包括："
        "major, grade, course, topic, goal, foundation_level, weak_points, "
        "learning_style, resource_preference, time_budget, learning_objectives。"
        f"学生输入：{text}"
    )
    result = anyio.run(
        get_llm_client().chat_stream_result,
        [
            {"role": "system", "content": "你是学习画像抽取助手，只返回 JSON，不要解释。"},
            {"role": "user", "content": prompt},
        ],
        fallback,
        on_chunk,
    )
    try:
        raw = result.text.strip()
        if raw.startswith("```"):
            raw = raw.strip("`").replace("json", "", 1).strip()
        data = json.loads(raw)
        if "profile" in data:
            return data
        profile = data
        analyzed = analyze_learning_request(text, explicit_topic=profile.get("topic"))
        analyzed["profile"].update({k: v for k, v in profile.items() if v not in (None, "", [])})
        analyzed["topic"] = analyzed["profile"].get("topic", analyzed["topic"])
        analyzed["course"] = analyzed["profile"].get("course", analyzed["course"])
        analyzed["goal"] = analyzed["profile"].get("goal", analyzed["goal"])
        analyzed["weak_points"] = normalize_list(analyzed["profile"].get("weak_points"), analyzed["weak_points"])
        analyzed["resource_preferences"] = normalize_list(
            analyzed["profile"].get("resource_preference"),
            analyzed["resource_preferences"],
        )
        analyzed["profile"]["weak_points"] = analyzed["weak_points"]
        analyzed["profile"]["resource_preference"] = analyzed["resource_preferences"]
        return analyzed
    except Exception:
        return None


def extract_profile_from_text(
    text: str,
    user_id: str = default_user_id(),
    on_chunk: Callable[[str], Any] | None = None,
) -> dict[str, Any]:
    analyzed = try_extract_with_llm(text, on_chunk=on_chunk) or analyze_learning_request(text)
    profile = analyzed["profile"]
    response = save_profile(user_id, "李同学", profile)
    update_session(
        learning_request=analyzed["learning_request"],
        topic=analyzed["topic"],
        course=analyzed["course"],
        goal=analyzed["goal"],
        profile=profile,
        weak_points=analyzed["weak_points"],
        resource_preferences=analyzed["resource_preferences"],
        resource_package={},
        knowledge_graph={},
        learning_path=[],
        exam_result={},
        report={},
    )
    return response


def ensure_profile(user_id: str = default_user_id()) -> dict[str, Any]:
    existing = get_profile(user_id)
    if existing:
        return profile_response(user_id, existing.get("name", "李同学"), existing["profile_json"])
    return save_profile(user_id, "李同学", deepcopy(DEMO_PROFILE))
