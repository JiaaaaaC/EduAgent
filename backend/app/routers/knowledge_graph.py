from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
import json
from pydantic import BaseModel

from ..database import default_user_id
from ..services.profile_service import ensure_profile
from ..services.session_service import read_session, update_session
from ..services.knowledge_graph_service import build_knowledge_graph_smart
from ..services.topic_service import build_knowledge_graph
from ..services.streaming_service import STREAM_HEADERS, stream_operation

router = APIRouter()


class KnowledgeGraphGenerateRequest(BaseModel):
    user_id: str = default_user_id()
    topic: str | None = None
    profile: dict[str, Any] | None = None


@router.post("/generate")
async def generate_graph(payload: KnowledgeGraphGenerateRequest):
    session = read_session()
    profile = payload.profile or session.get("profile") or ensure_profile(payload.user_id)["profile"]
    topic = payload.topic or session.get("topic") or profile.get("topic")
    graph = await build_knowledge_graph_smart(topic, profile)
    update_session(topic=graph["topic"], knowledge_graph=graph)
    return graph


@router.post("/generate/stream")
async def generate_graph_stream(payload: KnowledgeGraphGenerateRequest):
    live_events: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
    received = 0
    last_emitted = 0

    def on_chunk(chunk: str):
        nonlocal received, last_emitted
        received += len(chunk)
        if received - last_emitted >= 120:
            last_emitted = received
            live_events.put_nowait({"event": "preview", "data": {"text": f"模型已流式生成 {received} 字图谱结构..."}})

    async def operation():
        session = read_session()
        profile = payload.profile or session.get("profile") or ensure_profile(payload.user_id)["profile"]
        topic = payload.topic or session.get("topic") or profile.get("topic")
        graph = await build_knowledge_graph_smart(topic, profile, on_chunk=on_chunk)
        update_session(topic=graph["topic"], knowledge_graph=graph)
        return graph

    stages = [
        {"message": "正在识别主题中的专业概念...", "preview": "提取前置知识与核心概念", "progress": 14},
        {"message": "正在生成公式、结构与方法节点...", "preview": "构建专业知识节点", "progress": 36},
        {"message": "正在推导节点之间的关系...", "preview": "连接前置、推导与应用关系", "progress": 58},
        {"message": "正在补充易错点和练习检测...", "preview": "补充易错点与练习", "progress": 76},
        {"message": "正在校验节点 ID 和关系边...", "waiting": "模型正在校验图谱结构，请稍候...", "progress": 92},
    ]
    return StreamingResponse(
        stream_operation(operation, stages, live_events=live_events),
        media_type="text/event-stream",
        headers=STREAM_HEADERS,
    )


@router.get("/current")
def current_graph():
    session = read_session()
    graph = session.get("knowledge_graph")
    if graph and graph.get("topic") == session.get("topic"):
        return graph
    profile = session.get("profile") or {}
    graph = build_knowledge_graph(session.get("topic"), profile)
    update_session(knowledge_graph=graph)
    return graph
