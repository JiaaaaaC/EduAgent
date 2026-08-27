from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from ..services.session_service import read_session, reset_session, write_session

router = APIRouter()


class SessionSaveRequest(BaseModel):
    state: dict[str, Any]


@router.get("/current")
def current_session():
    return read_session()


@router.post("/save")
def save_session(payload: SessionSaveRequest):
    return write_session(payload.state)


@router.post("/reset")
def reset_current_session():
    return reset_session()

