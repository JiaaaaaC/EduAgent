import asyncio

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from ..schemas.common import ProfileExtractRequest, ProfileUpsertRequest
from ..services.profile_service import extract_profile_from_text, ensure_profile, save_profile
from ..services.streaming_service import STREAM_HEADERS, stream_operation

router = APIRouter()


@router.post("/extract")
def extract_profile(payload: ProfileExtractRequest):
    return extract_profile_from_text(payload.text, payload.user_id)


@router.post("/extract/stream")
async def extract_profile_stream(payload: ProfileExtractRequest):
    live_events: asyncio.Queue[dict] = asyncio.Queue()
    loop = asyncio.get_running_loop()
    received = 0
    last_emitted = 0

    def on_chunk(chunk: str):
        nonlocal received, last_emitted
        received += len(chunk)
        if received - last_emitted >= 100:
            last_emitted = received
            loop.call_soon_threadsafe(
                live_events.put_nowait,
                {"event": "preview", "data": {"text": f"模型已流式分析 {received} 字画像信息..."}},
            )

    async def operation():
        return await asyncio.to_thread(extract_profile_from_text, payload.text, payload.user_id, on_chunk)

    stages = [
        {"message": "正在识别专业、年级和课程...", "preview": "解析学习需求", "progress": 12},
        {"message": "正在提取学习主题与目标...", "preview": "识别主题与目标", "progress": 34},
        {"message": "正在分析基础水平和薄弱点...", "preview": "分析能力与薄弱点", "progress": 58},
        {"message": "正在匹配学习与资源偏好...", "preview": "匹配个性化偏好", "progress": 78},
        {"message": "正在生成结构化学习画像...", "waiting": "模型正在校验画像字段，请稍候...", "progress": 92},
    ]
    return StreamingResponse(
        stream_operation(operation, stages, live_events=live_events),
        media_type="text/event-stream",
        headers=STREAM_HEADERS,
    )


@router.post("")
def create_profile(payload: ProfileUpsertRequest):
    return save_profile(payload.user_id, payload.name, payload.profile)


@router.get("/{user_id}")
def read_profile(user_id: str):
    return ensure_profile(user_id)


@router.put("/{user_id}")
def update_profile(user_id: str, payload: ProfileUpsertRequest):
    if user_id != payload.user_id:
        raise HTTPException(status_code=400, detail="user_id mismatch")
    return save_profile(payload.user_id, payload.name, payload.profile)
