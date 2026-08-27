import json
from fastapi import APIRouter, HTTPException

from ..database import get_db

router = APIRouter()


@router.get("/status/{task_id}")
def status(task_id: str):
    with get_db() as conn:
        row = conn.execute("SELECT status_json FROM agent_tasks WHERE id = ?", (task_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"task_id": task_id, "status": json.loads(row["status_json"])}

