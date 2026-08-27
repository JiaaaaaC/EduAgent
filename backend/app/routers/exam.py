import asyncio
import json
from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from ..database import get_db
from ..schemas.common import ExamGenerateRequest, ExamSubmitRequest
from ..services.exam_service import grade_exam
from ..services.session_service import update_session
from ..services.smart_generation_service import build_exam_questions_smart
from ..services.streaming_service import STREAM_HEADERS, stream_operation

router = APIRouter()


@router.post("/generate")
async def generate(payload: ExamGenerateRequest):
    result = await build_exam_questions_smart(payload.topic)
    update_session(topic=payload.topic, exam_questions=result["questions"], exam_result={}, report={})
    return {
        "user_id": payload.user_id,
        "topic": payload.topic,
        "questions": result["questions"],
        "generation_mode": result.get("generation_mode"),
        "llm_provider": result.get("llm_provider"),
        "llm_error": result.get("llm_error"),
        "sources": result.get("sources", []),
    }


@router.post("/generate/stream")
async def generate_stream(payload: ExamGenerateRequest):
    live_events: asyncio.Queue[dict] = asyncio.Queue()
    received = 0
    last_emitted = 0

    def on_chunk(chunk: str):
        nonlocal received, last_emitted
        received += len(chunk)
        if received - last_emitted >= 120:
            last_emitted = received
            live_events.put_nowait({"event": "preview", "data": {"text": f"模型已流式生成 {received} 字题目内容..."}})

    async def operation():
        result = await build_exam_questions_smart(payload.topic, on_chunk=on_chunk)
        update_session(topic=payload.topic, exam_questions=result["questions"], exam_result={}, report={})
        return {
            "user_id": payload.user_id,
            "topic": payload.topic,
            "questions": result["questions"],
            "generation_mode": result.get("generation_mode"),
            "llm_provider": result.get("llm_provider"),
            "llm_error": result.get("llm_error"),
            "sources": result.get("sources", []),
        }

    stages = [
        {"message": "正在解析主题与测评范围...", "preview": "确定知识点覆盖范围", "progress": 14},
        {"message": "正在生成基础与中等难度题目...", "preview": "生成概念和性质题", "progress": 34},
        {"message": "正在设计干扰项与提高题...", "preview": "增强选项区分度", "progress": 54},
        {"message": "正在生成计算、推导或实验分析题...", "preview": "补充综合应用题", "progress": 74},
        {"message": "正在校验答案和解析...", "waiting": "模型正在复核题目质量，请稍候...", "progress": 92},
    ]
    return StreamingResponse(
        stream_operation(operation, stages, live_events=live_events),
        media_type="text/event-stream",
        headers=STREAM_HEADERS,
    )


@router.post("/submit")
def submit(payload: ExamSubmitRequest):
    return grade_exam(payload.user_id, payload.topic, payload.answers)


@router.get("/result/{user_id}")
def result(user_id: str):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT result_json FROM exam_results WHERE user_id = ? ORDER BY created_at DESC LIMIT 10",
            (user_id,),
        ).fetchall()
    return {"items": [json.loads(row["result_json"]) for row in rows]}
