import asyncio
import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from ..agents.learning_agents import generate_resources
from ..database import get_db, rows_to_dicts
from ..schemas.common import ResourceGenerateRequest
from ..services.streaming_service import STREAM_HEADERS, stream_operation

router = APIRouter()


@router.post("/generate")
def generate(payload: ResourceGenerateRequest):
    return generate_resources(payload.user_id, payload.topic)


@router.post("/generate/stream")
async def generate_stream(payload: ResourceGenerateRequest):
    live_events: asyncio.Queue[dict] = asyncio.Queue()
    loop = asyncio.get_running_loop()
    received = 0
    last_emitted = 0

    def on_chunk(chunk: str):
        nonlocal received, last_emitted
        received += len(chunk)
        if received - last_emitted >= 120:
            last_emitted = received
            loop.call_soon_threadsafe(
                live_events.put_nowait,
                {"event": "preview", "data": {"text": f"模型已流式生成 {received} 字讲义内容..."}},
            )

    async def operation():
        return await asyncio.to_thread(generate_resources, payload.user_id, payload.topic, on_chunk)

    stages = [
        {"agent": "ProfileAgent", "message": "正在分析学习画像和当前主题...", "preview": "画像与目标已进入生成上下文", "progress": 10},
        {"agent": "RetrieverAgent", "message": "正在检索课程知识库与主题资料...", "preview": "检索可引用的课程资料", "progress": 22},
        {"agent": "PlannerAgent", "message": "正在规划资源结构与学习顺序...", "preview": "组织资源包章节", "progress": 34},
        {"agent": "ContentAgent", "message": "正在流式生成知识点讲解...", "preview": "生成概念、公式和例题讲解", "progress": 48},
        {"agent": "MindMapAgent", "message": "正在组织知识结构和图谱摘要...", "preview": "构建知识结构", "progress": 61},
        {"agent": "ExerciseAgent", "message": "正在生成练习题、答案和解析...", "preview": "生成分层练习", "progress": 73},
        {"agent": "ExperimentAgent", "message": "正在匹配实验或实操案例...", "preview": "补充实验与实践任务", "progress": 84},
        {"agent": "ReviewAgent", "message": "正在进行主题一致性和可信度审核...", "preview": "审核内容质量与来源", "waiting": "模型正在完成资源包并执行审核，请稍候...", "progress": 93},
    ]
    return StreamingResponse(
        stream_operation(operation, stages, live_events=live_events),
        media_type="text/event-stream",
        headers=STREAM_HEADERS,
    )


@router.get("/list")
def list_resources(user_id: str = "demo-student"):
    with get_db() as conn:
        rows = rows_to_dicts(
            conn.execute(
                "SELECT id, user_id, topic, resources_json, agent_status_json, created_at FROM generated_resources WHERE user_id = ? ORDER BY created_at DESC",
                (user_id,),
            ).fetchall()
        )
    return {"items": rows}


@router.get("/{resource_id}")
def get_resource(resource_id: str):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM generated_resources WHERE id = ?", (resource_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="资源不存在")
    return {
        "id": row["id"],
        "user_id": row["user_id"],
        "topic": row["topic"],
        "resources": json.loads(row["resources_json"]),
        "agent_status": json.loads(row["agent_status_json"]),
        "created_at": row["created_at"],
    }
