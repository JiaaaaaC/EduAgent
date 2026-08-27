import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from ..schemas.common import TutorChatRequest
from ..services.tutor_service import answer_question, answer_question_stream

router = APIRouter()


@router.post("/chat")
async def chat(payload: TutorChatRequest):
    return await answer_question(
        payload.user_id,
        payload.question,
        payload.mode,
        payload.stage,
        agent_role=payload.agent_role,
        multi_agent=payload.multi_agent,
    )


@router.post("/chat/stream")
async def chat_stream(payload: TutorChatRequest):
    async def events():
        async for item in answer_question_stream(
            payload.user_id,
            payload.question,
            payload.mode,
            payload.stage,
            agent_role=payload.agent_role,
            multi_agent=payload.multi_agent,
        ):
            yield f"event: {item['event']}\ndata: {json.dumps(item['data'], ensure_ascii=False)}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")
