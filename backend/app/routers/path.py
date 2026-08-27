import asyncio
import json
from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from ..database import get_db
from ..schemas.common import PathGenerateRequest, PathUpdateRequest
from ..services.profile_service import ensure_profile
from ..services.session_service import normalize_list, read_session, update_session
from ..services.smart_generation_service import build_learning_path_smart
from ..services.streaming_service import STREAM_HEADERS, stream_operation

router = APIRouter()


async def _generate_path(payload: PathGenerateRequest, on_chunk=None):
    session = read_session()
    stored_profile = ensure_profile(payload.user_id)["profile"]
    profile = {**stored_profile, **(session.get("profile") or {}), **(payload.profile or {})}
    if payload.weak_points:
        profile["weak_points"] = payload.weak_points
    if payload.course:
        profile["course"] = payload.course
    if payload.exam_result:
        profile["exam_result"] = payload.exam_result
    if payload.resource_preferences:
        profile["resource_preference"] = payload.resource_preferences
    topic = payload.topic or session.get("topic") or profile.get("topic") or payload.goal
    profile["topic"] = topic
    result = await build_learning_path_smart(profile, topic, on_chunk=on_chunk)
    path = result["path"]
    with get_db() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO learning_paths (user_id, path_json, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP)",
            (payload.user_id, json.dumps(path, ensure_ascii=False)),
        )
    weak = "、".join(normalize_list(profile.get("weak_points"), [])[:2]) or "当前薄弱点"
    update_session(topic=topic, course=payload.course or profile.get("course"), goal=payload.goal or profile.get("goal"), profile=profile, learning_path=path)
    return {
        "user_id": payload.user_id,
        "goal": payload.goal,
        "topic": topic,
        "path": path,
        "generation_mode": result.get("generation_mode"),
        "llm_provider": result.get("llm_provider"),
        "llm_error": result.get("llm_error"),
        "sources": result.get("sources", []),
        "adjustment_rule": f"{weak}正确率低于60%时，回退到专项练习。",
    }


@router.post("/generate")
async def generate_path(payload: PathGenerateRequest):
    return await _generate_path(payload)


@router.post("/generate/stream")
async def generate_path_stream(payload: PathGenerateRequest):
    live_events: asyncio.Queue[dict] = asyncio.Queue()
    received = 0
    last_emitted = 0

    def on_chunk(chunk: str):
        nonlocal received, last_emitted
        received += len(chunk)
        if received - last_emitted >= 120:
            last_emitted = received
            live_events.put_nowait({"event": "preview", "data": {"text": f"模型已流式生成 {received} 字路径内容..."}})

    async def operation():
        return await _generate_path(payload, on_chunk=on_chunk)

    stages = [
        {"message": "正在读取画像、薄弱点和测评结果...", "preview": "汇总个性化依据", "progress": 15},
        {"message": "正在拆分当前主题的知识阶段...", "preview": "规划阶段知识点", "progress": 36},
        {"message": "正在匹配资源、任务与检测要求...", "preview": "配置阶段资源和任务", "progress": 58},
        {"message": "正在根据薄弱点调整学习顺序...", "preview": "动态调整学习顺序", "progress": 78},
        {"message": "正在校验路径完整性...", "waiting": "模型正在完善阶段内容，请稍候...", "progress": 92},
    ]
    return StreamingResponse(
        stream_operation(operation, stages, live_events=live_events),
        media_type="text/event-stream",
        headers=STREAM_HEADERS,
    )


@router.get("/{user_id}")
def get_path(user_id: str):
    with get_db() as conn:
        row = conn.execute("SELECT path_json FROM learning_paths WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        session = read_session()
        from ..services.topic_service import build_learning_path_for_topic

        profile = session.get("profile") or {}
        path = build_learning_path_for_topic(profile, session.get("topic"))
        update_session(learning_path=path)
        return {"user_id": user_id, "topic": session.get("topic"), "path": path, "adjustment_rule": "薄弱点正确率低于60%时，回退到专项练习。"}
    path = json.loads(row["path_json"])
    session = read_session()
    if not isinstance(path, list) or len(path) < 4:
        from ..services.topic_service import build_learning_path_for_topic

        profile = session.get("profile") or {}
        path = build_learning_path_for_topic(profile, session.get("topic"))
        update_session(learning_path=path)
        return {"user_id": user_id, "topic": session.get("topic"), "path": path, "adjustment_rule": "薄弱点正确率低于60%时，回退到专项练习。"}
    return {"user_id": user_id, "topic": session.get("topic"), "path": path, "adjustment_rule": "薄弱点正确率低于60%时，回退到专项练习。"}


@router.post("/update")
def update_stage(payload: PathUpdateRequest):
    current = get_path(payload.user_id)["path"]
    for stage in current:
        if stage["id"] == payload.stage_id:
            stage["status"] = payload.status
            stage["mastery"] = payload.mastery
    with get_db() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO learning_paths (user_id, path_json, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP)",
            (payload.user_id, json.dumps(current, ensure_ascii=False)),
        )
    update_session(learning_path=current)
    return {"user_id": payload.user_id, "path": current}
