from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from typing import Any, AsyncIterator


def sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


async def stream_operation(
    operation: Callable[[], Awaitable[dict[str, Any]]],
    stages: list[dict[str, Any]],
    *,
    interval: float = 0.65,
    live_events: asyncio.Queue[dict[str, Any]] | None = None,
) -> AsyncIterator[str]:
    """Run structured generation while continuously emitting useful SSE updates."""
    task = asyncio.create_task(operation())
    last_stage = stages[-1] if stages else {"message": "正在整理生成结果...", "progress": 90}

    try:
        async def flush_live_events() -> list[str]:
            output: list[str] = []
            if live_events is None:
                return output
            while not live_events.empty():
                item = live_events.get_nowait()
                output.append(sse(str(item.get("event") or "preview"), item.get("data") or {}))
            return output

        for stage in stages:
            message = str(stage.get("message") or "正在生成...")
            progress = int(stage.get("progress") or 0)
            yield sse("status", {"message": message})
            yield sse("progress", {"progress": progress, "message": message})
            yield sse("preview", {"text": str(stage.get("preview") or message), "progress": progress})
            if stage.get("agent"):
                yield sse(
                    "agent",
                    {"name": stage["agent"], "status": "running", "message": message},
                )
            try:
                await asyncio.wait_for(asyncio.shield(task), timeout=interval)
                break
            except asyncio.TimeoutError:
                pass
            for event in await flush_live_events():
                yield event
            if task.done():
                break

        pulse = int(last_stage.get("progress") or 90)
        while not task.done():
            pulse = min(96, pulse + 1)
            message = str(last_stage.get("waiting") or last_stage.get("message") or "模型正在整理结果...")
            yield sse("status", {"message": message})
            yield sse("progress", {"progress": pulse, "message": message})
            try:
                await asyncio.wait_for(asyncio.shield(task), timeout=interval)
            except asyncio.TimeoutError:
                pass
            for event in await flush_live_events():
                yield event

        result = await task
        for event in await flush_live_events():
            yield event
        if result.get("llm_error"):
            yield sse("warning", {"message": str(result["llm_error"])})
        yield sse("progress", {"progress": 100, "message": "生成完成"})
        yield sse("done", result)
    except Exception as exc:
        if not task.done():
            task.cancel()
        yield sse("error", {"message": str(exc) or "生成失败，请稍后重试。"})


STREAM_HEADERS = {
    "Cache-Control": "no-cache, no-transform",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}
