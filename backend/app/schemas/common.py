from typing import Any, Literal

import re

from pydantic import BaseModel, Field, field_validator


def _normalize_list(value):
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [item.strip() for item in re.split(r"[\s,;\u3001\uff0c\uff1b]+", value) if item.strip()]
    if isinstance(value, dict):
        if isinstance(value.get("items"), list):
            return _normalize_list(value["items"])
        if isinstance(value.get("value"), str):
            return _normalize_list(value["value"])
    return []


class ProfileExtractRequest(BaseModel):
    user_id: str = "demo-student"
    text: str


class ProfileUpsertRequest(BaseModel):
    user_id: str = "demo-student"
    name: str = "李同学"
    profile: dict[str, Any]


class KnowledgeSearchRequest(BaseModel):
    query: str
    top_k: int = Field(default=8, ge=1, le=50)
    mode: Literal["hybrid", "keyword", "semantic"] = "hybrid"
    subject: str = ""
    course: str = ""
    topic: str = ""
    folder_id: str = ""
    file_types: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    scopes: list[str] = Field(default_factory=list)

    @field_validator("file_types", "tags", "scopes", mode="before")
    @classmethod
    def normalize_filter_lists(cls, value):
        return _normalize_list(value)


class ResourceGenerateRequest(BaseModel):
    user_id: str = "demo-student"
    topic: str = "决策树与随机森林"
    resource_types: list[str] = Field(default_factory=list)


class PathGenerateRequest(BaseModel):
    user_id: str = "demo-student"
    goal: str = "一周内掌握决策树与随机森林"
    topic: str | None = None
    course: str | None = None
    profile: dict[str, Any] = Field(default_factory=dict)
    weak_points: list[str] = Field(default_factory=list)
    resource_preferences: list[str] = Field(default_factory=list)
    exam_result: dict[str, Any] = Field(default_factory=dict)

    @field_validator("weak_points", "resource_preferences", mode="before")
    @classmethod
    def normalize_list_fields(cls, value):
        return _normalize_list(value)


class PathUpdateRequest(BaseModel):
    user_id: str = "demo-student"
    stage_id: str
    status: Literal["未开始", "进行中", "已完成", "待评估"]
    mastery: float = 0.0


class TutorChatRequest(BaseModel):
    user_id: str = "demo-student"
    question: str
    mode: Literal["direct", "socratic", "diagnosis"] = "direct"
    stage: str = "当前学习阶段"
    agent_role: str = "explainer"
    multi_agent: bool = False


class ExamGenerateRequest(BaseModel):
    user_id: str = "demo-student"
    topic: str = "决策树与随机森林"


class ExamSubmitRequest(BaseModel):
    user_id: str = "demo-student"
    topic: str = "决策树与随机森林"
    answers: dict[str, Any]


class ExportRequest(BaseModel):
    title: str
    content: Any
