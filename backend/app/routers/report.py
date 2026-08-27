import asyncio
import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from ..services.smart_generation_service import build_report_smart
from ..services.streaming_service import STREAM_HEADERS, stream_operation

router = APIRouter()


@router.get("/{user_id}")
async def get_report(user_id: str):
    return await build_report_smart(user_id)


@router.post("/generate")
async def generate_report(user_id: str = "demo-student"):
    return await build_report_smart(user_id)


@router.post("/generate/stream")
async def generate_report_stream(user_id: str = "demo-student"):
    live_events: asyncio.Queue[dict] = asyncio.Queue()
    received = 0
    last_emitted = 0

    def on_chunk(chunk: str):
        nonlocal received, last_emitted
        received += len(chunk)
        if received - last_emitted >= 120:
            last_emitted = received
            live_events.put_nowait({"event": "preview", "data": {"text": f"模型已流式生成 {received} 字报告分析..."}})

    async def operation():
        return await build_report_smart(user_id, on_chunk=on_chunk)

    stages = [
        {"message": "正在汇总测评结果和学习轨迹...", "preview": "汇总学习行为数据", "progress": 18},
        {"message": "正在分析掌握度和错题分布...", "preview": "定位薄弱知识点", "progress": 42},
        {"message": "正在生成针对性改进建议...", "preview": "生成个性化建议", "progress": 66},
        {"message": "正在调整后续学习路径...", "preview": "形成路径调整方案", "progress": 82},
        {"message": "正在校验报告主题一致性...", "waiting": "模型正在完成报告分析，请稍候...", "progress": 94},
    ]
    return StreamingResponse(
        stream_operation(operation, stages, live_events=live_events),
        media_type="text/event-stream",
        headers=STREAM_HEADERS,
    )
