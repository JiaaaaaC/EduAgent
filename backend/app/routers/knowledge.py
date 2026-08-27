from __future__ import annotations

import json
import re
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from ..config import EXPORT_DIR, UPLOAD_DIR
from ..rag.knowledge_base import (
    add_document_version,
    create_folder,
    delete_folder,
    delete_knowledge_document,
    ensure_default_folders,
    get_document,
    ingest_document,
    knowledge_stats,
    list_documents,
    list_folders,
    list_knowledge,
    list_versions,
    reindex_document,
    rollback_version,
    search_knowledge,
    update_document,
    update_folder,
)
from ..schemas.common import KnowledgeSearchRequest

router = APIRouter()


class FolderPayload(BaseModel):
    name: str
    parent_id: str | None = None
    subject: str = ""
    course: str = ""
    category: str = "资料"
    scope: str = "private"
    owner_id: str = "demo-student"


class FolderUpdatePayload(BaseModel):
    name: str | None = None
    parent_id: str | None = None
    subject: str | None = None
    course: str | None = None
    category: str | None = None
    scope: str | None = None


class DocumentUpdatePayload(BaseModel):
    folder_id: str | None = None
    title: str | None = None
    subject: str | None = None
    course: str | None = None
    topic: str | None = None
    source: str | None = None
    difficulty: str | None = None
    scope: str | None = None
    permission: str | None = None
    review_status: str | None = None
    favorite: bool | None = None
    tags: list[str] | str | None = None


class RollbackPayload(BaseModel):
    version_number: int = Field(ge=1)


class ChunkExportPayload(BaseModel):
    chunks: list[dict[str, Any]] = Field(default_factory=list)
    format: str = "markdown"
    title: str = "知识库精选资料"


def _safe_filename(filename: str) -> str:
    original = Path(filename or "upload.txt").name
    stem = re.sub(r"[^\w\u4e00-\u9fff.-]+", "_", Path(original).stem)[:80] or "upload"
    return f"{stem}_{uuid.uuid4().hex[:8]}{Path(original).suffix.lower()}"


async def _save_upload(file: UploadFile) -> Path:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    path = UPLOAD_DIR / _safe_filename(file.filename or "upload.txt")
    path.write_bytes(await file.read())
    return path


def _metadata(
    folder_id: str, subject: str, course: str, project: str, topic: str, source: str,
    difficulty: str, scope: str, permission: str, tags: str,
) -> dict[str, Any]:
    return {
        "folder_id": folder_id or "folder_private",
        "subject": subject.strip(), "course": course.strip(), "project": project.strip(),
        "topic": topic.strip(), "source": source.strip() or "用户上传资料",
        "difficulty": difficulty, "scope": scope, "permission": permission,
        "tags": tags,
    }


@router.get("/stats")
def stats():
    ensure_default_folders()
    return knowledge_stats()


@router.get("/folders")
def folders():
    return {"items": list_folders()}


@router.post("/folders")
def add_folder(payload: FolderPayload):
    try:
        return create_folder(payload.model_dump())
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.patch("/folders/{folder_id}")
def edit_folder(folder_id: str, payload: FolderUpdatePayload):
    try:
        return update_folder(folder_id, payload.model_dump(exclude_none=True))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.delete("/folders/{folder_id}")
def remove_folder(folder_id: str):
    try:
        return delete_folder(folder_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/list")
def list_docs(
    folder_id: str = "", subject: str = "", course: str = "", topic: str = "",
    scope: str = "", file_type: str = "",
):
    filters = {key: value for key, value in {
        "folder_id": folder_id, "subject": subject, "course": course, "topic": topic,
        "scope": scope, "file_type": file_type,
    }.items() if value}
    return {"items": list_documents(filters) if filters else list_knowledge()}


@router.post("/search")
def search_docs(payload: KnowledgeSearchRequest):
    filters = payload.model_dump(exclude={"query", "top_k", "mode"})
    items = search_knowledge(payload.query, payload.top_k, filters, payload.mode)
    return {
        "query": payload.query, "mode": payload.mode, "items": items,
        "fallback": payload.mode in {"hybrid", "semantic"} and not any(item.get("semantic_score", 0) for item in items),
    }


@router.post("/upload")
async def upload_doc(
    file: UploadFile = File(...),
    folder_id: str = Form("folder_private"), subject: str = Form(""), course: str = Form(""),
    project: str = Form(""), topic: str = Form("课程资料"), source: str = Form("用户上传资料"),
    difficulty: str = Form("中等"), scope: str = Form("private"), permission: str = Form("edit"),
    tags: str = Form(""),
):
    path = await _save_upload(file)
    try:
        return ingest_document(path, _metadata(folder_id, subject, course, project, topic, source, difficulty, scope, permission, tags))
    except (ValueError, RuntimeError) as error:
        path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/upload/batch")
async def upload_batch(
    files: list[UploadFile] = File(...),
    folder_id: str = Form("folder_private"), subject: str = Form(""), course: str = Form(""),
    project: str = Form(""), topic: str = Form("课程资料"), source: str = Form("用户批量上传"),
    difficulty: str = Form("中等"), scope: str = Form("private"), permission: str = Form("edit"),
    tags: str = Form(""),
):
    results: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    metadata = _metadata(folder_id, subject, course, project, topic, source, difficulty, scope, permission, tags)
    for file in files:
        path = await _save_upload(file)
        try:
            results.append(ingest_document(path, metadata))
        except Exception as error:
            path.unlink(missing_ok=True)
            errors.append({"filename": file.filename or "未知文件", "message": str(error)})
    if not results and errors:
        raise HTTPException(status_code=400, detail={"message": "批量上传未成功", "errors": errors})
    return {"message": f"成功导入 {len(results)} 个文件", "items": results, "errors": errors}


@router.get("/documents/{document_id}")
def document_detail(document_id: str):
    document = get_document(document_id)
    if not document:
        raise HTTPException(status_code=404, detail="资料不存在")
    return document


@router.patch("/documents/{document_id}")
def edit_document(document_id: str, payload: DocumentUpdatePayload):
    try:
        return update_document(document_id, payload.model_dump(exclude_none=True))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/documents/{document_id}/versions")
def versions(document_id: str):
    return {"items": list_versions(document_id)}


@router.post("/documents/{document_id}/versions")
async def upload_version(document_id: str, file: UploadFile = File(...)):
    path = await _save_upload(file)
    try:
        return add_document_version(document_id, path)
    except ValueError as error:
        path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/documents/{document_id}/rollback")
def rollback(document_id: str, payload: RollbackPayload):
    try:
        return rollback_version(document_id, payload.version_number)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/documents/{document_id}/reindex")
def reindex(document_id: str):
    try:
        return reindex_document(document_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/documents/{document_id}/source")
def source_detail(document_id: str, chunk_id: str = Query("")):
    document = get_document(document_id)
    if not document:
        raise HTTPException(status_code=404, detail="来源资料不存在")
    chunk = next((item for item in document.get("chunks", []) if item.get("id") == chunk_id), None)
    return {
        "document": {key: document.get(key) for key in ("id", "filename", "title", "subject", "course", "topic", "source", "storage_path")},
        "chunk": chunk,
        "location": (
            f"第 {chunk['page_number']} 页" if chunk and chunk.get("page_number")
            else f"第 {chunk['line_start']}-{chunk.get('line_end') or chunk['line_start']} 行" if chunk and chunk.get("line_start")
            else "资料正文"
        ),
    }


@router.post("/chunks/export")
def export_chunks(payload: ChunkExportPayload):
    if not payload.chunks:
        raise HTTPException(status_code=400, detail="请至少选择一个知识片段")
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    safe_title = re.sub(r"[^\w\u4e00-\u9fff-]+", "_", payload.title)[:60] or "知识库精选资料"
    sections = []
    for index, chunk in enumerate(payload.chunks, start=1):
        source = chunk.get("filename") or chunk.get("title") or chunk.get("source") or "知识库资料"
        location = chunk.get("location") or "资料片段"
        point = chunk.get("knowledge_point") or f"知识片段 {index}"
        sections.append((point, str(chunk.get("content") or chunk.get("context") or chunk.get("snippet") or ""), source, location))
    export_format = payload.format.lower()
    if export_format in {"word", "docx"}:
        from docx import Document

        filename = f"{safe_title}_{uuid.uuid4().hex[:8]}.docx"
        document = Document()
        document.add_heading(payload.title, 0)
        for point, content, source, location in sections:
            document.add_heading(point, level=2)
            document.add_paragraph(content)
            document.add_paragraph(f"来源：{source}；定位：{location}")
        document.save(EXPORT_DIR / filename)
    else:
        suffix = "复习笔记" if export_format == "review" else "学习资料" if export_format == "resource" else "知识片段"
        filename = f"{safe_title}_{suffix}_{uuid.uuid4().hex[:8]}.md"
        lines = [f"# {payload.title}", ""]
        for index, (point, content, source, location) in enumerate(sections, start=1):
            lines.extend([f"## {index}. {point}", "", content, "", f"> 来源：{source}；定位：{location}", ""])
        (EXPORT_DIR / filename).write_text("\n".join(lines), encoding="utf-8")
    return {"filename": filename, "download_url": f"/api/export/download/{filename}", "message": "知识片段已导出"}


@router.delete("/{document_id}")
def delete_doc(document_id: str):
    result = delete_knowledge_document(document_id)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result
