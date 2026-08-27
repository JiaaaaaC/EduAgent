from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from ..config import UPLOAD_DIR
from ..database import get_db, row_to_dict, rows_to_dicts
from ..services.document_parser import parse_document, parse_method_for_file


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[\u4e00-\u9fff]{2,}|[A-Za-z][A-Za-z0-9_+.#-]*|\d+(?:\.\d+)?", (text or "").lower())
    grams: list[str] = []
    for word in words:
        if re.search(r"[\u4e00-\u9fff]", word) and len(word) > 2:
            grams.extend(word[index:index + 2] for index in range(len(word) - 1))
    return words + grams


def normalize_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [item.strip() for item in re.split(r"[、,，;；\s]+", value) if item.strip()]
    return []


def local_embedding(text: str, dimensions: int = 96) -> list[float]:
    """Deterministic offline embedding used when no external embedding service exists."""
    vector = [0.0] * dimensions
    for token in tokenize(text):
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "big") % dimensions
        vector[index] += -1.0 if digest[4] & 1 else 1.0
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [round(value / norm, 6) for value in vector]


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    return max(0.0, min(1.0, sum(a * b for a, b in zip(left, right))))


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


def ensure_default_folders() -> None:
    with get_db() as conn:
        count = conn.execute("SELECT COUNT(*) AS count FROM knowledge_folders").fetchone()["count"]
        if count:
            return
        roots = [
            ("folder_private", None, "个人私有库", 1, "", "", "资料", "private"),
            ("folder_class", None, "班级共享库", 1, "", "", "资料", "class"),
            ("folder_group", None, "小组协作库", 1, "", "", "资料", "group"),
            ("folder_questions", None, "题库", 1, "", "", "题库", "private"),
        ]
        conn.executemany(
            """INSERT INTO knowledge_folders
               (id, parent_id, name, level, subject, course, category, scope)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            roots,
        )


def list_folders() -> list[dict[str, Any]]:
    ensure_default_folders()
    with get_db() as conn:
        folders = rows_to_dicts(conn.execute("SELECT * FROM knowledge_folders ORDER BY level, created_at, name").fetchall())
        counts = {row["folder_id"]: row["count"] for row in conn.execute(
            "SELECT folder_id, COUNT(*) AS count FROM knowledge_documents GROUP BY folder_id"
        ).fetchall()}
    for folder in folders:
        folder["document_count"] = counts.get(folder["id"], 0)
    return folders


def create_folder(data: dict[str, Any]) -> dict[str, Any]:
    ensure_default_folders()
    parent_id = data.get("parent_id") or None
    level = 1
    if parent_id:
        with get_db() as conn:
            parent = conn.execute("SELECT * FROM knowledge_folders WHERE id = ?", (parent_id,)).fetchone()
        if not parent:
            raise ValueError("上级目录不存在")
        level = min(int(parent["level"]) + 1, 3)
    folder_id = _new_id("folder")
    with get_db() as conn:
        conn.execute(
            """INSERT INTO knowledge_folders
               (id, parent_id, name, level, subject, course, category, scope, owner_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                folder_id, parent_id, str(data.get("name") or "新建目录").strip(), level,
                data.get("subject", ""), data.get("course", ""), data.get("category", "资料"),
                data.get("scope", "private"), data.get("owner_id", "demo-student"),
            ),
        )
        row = conn.execute("SELECT * FROM knowledge_folders WHERE id = ?", (folder_id,)).fetchone()
    return row_to_dict(row) or {}


def update_folder(folder_id: str, data: dict[str, Any]) -> dict[str, Any]:
    allowed = {"name", "parent_id", "subject", "course", "category", "scope"}
    updates = {key: value for key, value in data.items() if key in allowed}
    if not updates:
        raise ValueError("没有可更新的目录字段")
    if "parent_id" in updates and updates["parent_id"] == folder_id:
        raise ValueError("目录不能移动到自身")
    assignments = ", ".join(f"{key} = ?" for key in updates)
    with get_db() as conn:
        cursor = conn.execute(
            f"UPDATE knowledge_folders SET {assignments}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (*updates.values(), folder_id),
        )
        if not cursor.rowcount:
            raise ValueError("目录不存在")
        row = conn.execute("SELECT * FROM knowledge_folders WHERE id = ?", (folder_id,)).fetchone()
    return row_to_dict(row) or {}


def delete_folder(folder_id: str) -> dict[str, Any]:
    with get_db() as conn:
        folder = conn.execute("SELECT * FROM knowledge_folders WHERE id = ?", (folder_id,)).fetchone()
        if not folder:
            raise ValueError("目录不存在")
        if folder_id.startswith("folder_") and folder_id in {"folder_private", "folder_class", "folder_group", "folder_questions"}:
            raise ValueError("系统根目录不能删除")
        docs = conn.execute("SELECT COUNT(*) AS count FROM knowledge_documents WHERE folder_id = ?", (folder_id,)).fetchone()["count"]
        children = conn.execute("SELECT COUNT(*) AS count FROM knowledge_folders WHERE parent_id = ?", (folder_id,)).fetchone()["count"]
        if docs or children:
            raise ValueError("目录非空，请先移动或删除其中资料和子目录")
        conn.execute("DELETE FROM knowledge_folders WHERE id = ?", (folder_id,))
    return {"success": True, "message": "目录已删除"}


def _chunk_blocks(blocks: list[dict[str, Any]], topic: str, max_chars: int = 900) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    for block in blocks:
        text = re.sub(r"\n{3,}", "\n\n", str(block.get("text") or "")).strip()
        if not text:
            continue
        parts = [text[index:index + max_chars] for index in range(0, len(text), max_chars)]
        for part_index, part in enumerate(parts):
            heading = str(block.get("heading") or "").strip()
            point = heading or f"{topic}知识片段"
            if len(parts) > 1:
                point = f"{point}（{part_index + 1}）"
            chunks.append({
                "knowledge_point": point[:120],
                "content": part,
                "page_number": block.get("page_number"),
                "line_start": block.get("line_start"),
                "line_end": block.get("line_end"),
            })
    return chunks


def ingest_document(path: Path, metadata: dict[str, Any]) -> dict[str, Any]:
    ensure_default_folders()
    topic = str(metadata.get("topic") or path.stem).strip()
    parsed = parse_document(path, topic)
    document_id = _new_id("doc")
    version_id = _new_id("version")
    folder_id = metadata.get("folder_id") or "folder_private"
    tags = normalize_list(metadata.get("tags"))
    chunks = _chunk_blocks(parsed["blocks"], topic)
    if not chunks:
        raise ValueError("未解析到可建立索引的正文")
    with get_db() as conn:
        conn.execute(
            """INSERT INTO knowledge_documents
               (id, folder_id, filename, title, subject, course, topic, file_type, source,
                difficulty, scope, permission, owner_id, tags_json, review_status,
                parse_status, index_status, storage_path, is_sample)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                document_id, folder_id, path.name, parsed["title"], metadata.get("subject", ""),
                metadata.get("course", ""), topic, path.suffix.lower().lstrip(".") or "text",
                metadata.get("source", "用户上传资料"), metadata.get("difficulty", "中等"),
                metadata.get("scope", "private"), metadata.get("permission", "edit"),
                metadata.get("owner_id", "demo-student"), json.dumps(tags, ensure_ascii=False),
                metadata.get("review_status", "待审核"), "已分块", "已索引", str(path), 0,
            ),
        )
        version_meta = {key: parsed[key] for key in ("outline", "formulas", "code_blocks", "questions", "answers", "parse_method")}
        conn.execute(
            """INSERT INTO knowledge_versions
               (id, document_id, version_number, storage_path, content, metadata_json)
               VALUES (?, ?, 1, ?, ?, ?)""",
            (version_id, document_id, str(path), parsed["full_text"], json.dumps(version_meta, ensure_ascii=False)),
        )
        for index, chunk in enumerate(chunks, start=1):
            keywords = list(dict.fromkeys(tokenize(f"{topic} {chunk['knowledge_point']} {chunk['content']}")[:18]))
            conn.execute(
                """INSERT INTO knowledge_chunks
                   (id, document_id, version_id, chunk_index, knowledge_point, content,
                    page_number, line_start, line_end, keywords_json, embedding_json, metadata_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    _new_id("chunk"), document_id, version_id, index, chunk["knowledge_point"],
                    chunk["content"], chunk.get("page_number"), chunk.get("line_start"),
                    chunk.get("line_end"), json.dumps(keywords, ensure_ascii=False),
                    json.dumps(local_embedding(f"{topic} {chunk['knowledge_point']} {chunk['content']}")),
                    json.dumps({"parse_method": parsed["parse_method"]}, ensure_ascii=False),
                ),
            )
    return {
        "id": document_id, "document_id": document_id, "filename": path.name,
        "title": parsed["title"], "topic": topic, "chunks": len(chunks),
        "parse_method": parsed["parse_method"], "parse_status": "已分块", "index_status": "已索引",
    }


def _decode_document(row: dict[str, Any]) -> dict[str, Any]:
    row["tags"] = normalize_list(row.pop("tags_json", []))
    row["favorite"] = bool(row.get("favorite"))
    row["is_uploaded"] = not bool(row.get("is_sample"))
    row["parse_method"] = parse_method_for_file(row.get("filename", ""))
    return row


def list_documents(filters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    filters = filters or {}
    clauses: list[str] = []
    values: list[Any] = []
    for field in ("folder_id", "subject", "course", "topic", "scope", "file_type"):
        if filters.get(field):
            clauses.append(f"d.{field} = ?")
            values.append(filters[field])
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with get_db() as conn:
        rows = rows_to_dicts(conn.execute(
            f"""SELECT d.*, f.name AS folder_name,
                       (SELECT COUNT(*) FROM knowledge_chunks c
                        JOIN knowledge_versions v ON v.id = c.version_id
                        WHERE c.document_id = d.id AND v.version_number = d.current_version) AS chunk_count
                FROM knowledge_documents d LEFT JOIN knowledge_folders f ON f.id = d.folder_id
                {where} ORDER BY d.favorite DESC, d.updated_at DESC""",
            values,
        ).fetchall())
    return [_decode_document(row) for row in rows]


def list_knowledge() -> list[dict[str, Any]]:
    documents = list_documents()
    with get_db() as conn:
        legacy = rows_to_dicts(conn.execute(
            "SELECT id, title, topic, source, keywords, metadata_json, created_at FROM knowledge_docs ORDER BY id"
        ).fetchall())
    seen_files: set[str] = set()
    for row in legacy:
        metadata = row.get("metadata_json") or {}
        filename = metadata.get("filename") or ""
        if filename and filename in seen_files:
            continue
        if filename:
            seen_files.add(filename)
        documents.append({
            **row, "document_id": row["id"], "filename": filename,
            "file_type": metadata.get("file_type", "sample"),
            "parse_method": metadata.get("parse_method", "示例资料"),
            "chunk_count": metadata.get("chunk_count", 1),
            "index_status": metadata.get("index_status", "已索引"),
            "parse_status": "已分块", "review_status": "已审核",
            "scope": "private", "permission": "read", "favorite": False,
            "tags": normalize_list(row.get("keywords")), "is_uploaded": bool(metadata.get("is_uploaded")),
        })
    return documents


def get_document(document_id: str) -> dict[str, Any] | None:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM knowledge_documents WHERE id = ?", (document_id,)).fetchone()
        if not row:
            return None
        document = _decode_document(row_to_dict(row) or {})
        chunks = rows_to_dicts(conn.execute(
            """SELECT c.* FROM knowledge_chunks c JOIN knowledge_versions v ON v.id = c.version_id
               WHERE c.document_id = ? AND v.version_number = ? ORDER BY c.chunk_index""",
            (document_id, document["current_version"]),
        ).fetchall())
    document["chunks"] = chunks
    return document


def update_document(document_id: str, data: dict[str, Any]) -> dict[str, Any]:
    allowed = {"folder_id", "title", "subject", "course", "topic", "source", "difficulty", "scope", "permission", "review_status", "favorite"}
    updates = {key: value for key, value in data.items() if key in allowed}
    if "tags" in data:
        updates["tags_json"] = json.dumps(normalize_list(data["tags"]), ensure_ascii=False)
    if not updates:
        raise ValueError("没有可更新的资料字段")
    assignments = ", ".join(f"{key} = ?" for key in updates)
    with get_db() as conn:
        cursor = conn.execute(
            f"UPDATE knowledge_documents SET {assignments}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (*updates.values(), document_id),
        )
        if not cursor.rowcount:
            raise ValueError("资料不存在")
    return get_document(document_id) or {}


def list_versions(document_id: str) -> list[dict[str, Any]]:
    with get_db() as conn:
        return rows_to_dicts(conn.execute(
            "SELECT id, document_id, version_number, metadata_json, created_at FROM knowledge_versions WHERE document_id = ? ORDER BY version_number DESC",
            (document_id,),
        ).fetchall())


def add_document_version(document_id: str, path: Path) -> dict[str, Any]:
    document = get_document(document_id)
    if not document:
        raise ValueError("资料不存在")
    parsed = parse_document(path, document.get("topic") or path.stem)
    chunks = _chunk_blocks(parsed["blocks"], document.get("topic") or path.stem)
    if not chunks:
        raise ValueError("新版本未解析到有效正文")
    version_id = _new_id("version")
    with get_db() as conn:
        next_version = conn.execute(
            "SELECT COALESCE(MAX(version_number), 0) + 1 AS value FROM knowledge_versions WHERE document_id = ?",
            (document_id,),
        ).fetchone()["value"]
        version_meta = {key: parsed[key] for key in ("outline", "formulas", "code_blocks", "questions", "answers", "parse_method")}
        conn.execute(
            """INSERT INTO knowledge_versions
               (id, document_id, version_number, storage_path, content, metadata_json)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (version_id, document_id, next_version, str(path), parsed["full_text"], json.dumps(version_meta, ensure_ascii=False)),
        )
        for index, chunk in enumerate(chunks, start=1):
            keywords = tokenize(f"{document.get('topic', '')} {chunk['knowledge_point']} {chunk['content']}")[:18]
            conn.execute(
                """INSERT INTO knowledge_chunks
                   (id, document_id, version_id, chunk_index, knowledge_point, content,
                    page_number, line_start, line_end, keywords_json, embedding_json, metadata_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (_new_id("chunk"), document_id, version_id, index, chunk["knowledge_point"], chunk["content"],
                 chunk.get("page_number"), chunk.get("line_start"), chunk.get("line_end"),
                 json.dumps(keywords, ensure_ascii=False), json.dumps(local_embedding(chunk["content"])),
                 json.dumps({"parse_method": parsed["parse_method"]}, ensure_ascii=False)),
            )
        conn.execute(
            """UPDATE knowledge_documents SET current_version = ?, filename = ?, storage_path = ?,
               parse_status = '已分块', index_status = '已索引', updated_at = CURRENT_TIMESTAMP WHERE id = ?""",
            (next_version, path.name, str(path), document_id),
        )
    return {"success": True, "document_id": document_id, "version_number": next_version, "chunks": len(chunks)}


def rollback_version(document_id: str, version_number: int) -> dict[str, Any]:
    with get_db() as conn:
        exists = conn.execute(
            "SELECT id FROM knowledge_versions WHERE document_id = ? AND version_number = ?",
            (document_id, version_number),
        ).fetchone()
        if not exists:
            raise ValueError("指定历史版本不存在")
        conn.execute(
            "UPDATE knowledge_documents SET current_version = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (version_number, document_id),
        )
    return get_document(document_id) or {}


def reindex_document(document_id: str) -> dict[str, Any]:
    document = get_document(document_id)
    if not document:
        raise ValueError("资料不存在")
    with get_db() as conn:
        version = conn.execute(
            "SELECT * FROM knowledge_versions WHERE document_id = ? AND version_number = ?",
            (document_id, document["current_version"]),
        ).fetchone()
        if not version:
            raise ValueError("当前版本不存在")
        version_id = version["id"]
        conn.execute("DELETE FROM knowledge_chunks WHERE version_id = ?", (version_id,))
        blocks = [{"text": part, "heading": document["topic"]} for part in re.split(r"\n\s*\n", version["content"]) if part.strip()]
        chunks = _chunk_blocks(blocks, document["topic"])
        for index, chunk in enumerate(chunks, start=1):
            keywords = tokenize(f"{document['topic']} {chunk['knowledge_point']} {chunk['content']}")[:18]
            conn.execute(
                """INSERT INTO knowledge_chunks
                   (id, document_id, version_id, chunk_index, knowledge_point, content, keywords_json, embedding_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (_new_id("chunk"), document_id, version_id, index, chunk["knowledge_point"], chunk["content"],
                 json.dumps(keywords, ensure_ascii=False), json.dumps(local_embedding(chunk["content"]))),
            )
        conn.execute(
            "UPDATE knowledge_documents SET parse_status = '已分块', index_status = '已索引', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (document_id,),
        )
    return {"success": True, "message": "索引已重建", "chunks": len(chunks)}


def _keyword_score(query: str, query_tokens: set[str], item: dict[str, Any]) -> float:
    haystack = f"{item.get('title', '')} {item.get('topic', '')} {item.get('knowledge_point', '')} {item.get('content', '')}".lower()
    document_tokens = set(tokenize(haystack))
    overlap = len(query_tokens & document_tokens)
    score = overlap / max(len(query_tokens), 1)
    if query.lower() in haystack:
        score += 0.35
    if item.get("topic") and str(item["topic"]).lower() in query.lower():
        score += 0.15
    return min(score, 1.0)


def _matches_filters(item: dict[str, Any], filters: dict[str, Any]) -> bool:
    for field in ("subject", "course", "topic", "scope", "folder_id"):
        expected = filters.get(field)
        if expected and expected != item.get(field):
            return False
    file_types = normalize_list(filters.get("file_types"))
    if file_types and item.get("file_type") not in file_types:
        return False
    scopes = normalize_list(filters.get("scopes"))
    if scopes and item.get("scope") not in scopes:
        return False
    tags = normalize_list(filters.get("tags"))
    if tags and not set(tags) & set(normalize_list(item.get("tags"))):
        return False
    return True


def search_knowledge(query: str, top_k: int = 5, filters: dict[str, Any] | None = None, mode: str = "hybrid") -> list[dict[str, Any]]:
    filters = filters or {}
    query_tokens = set(tokenize(query))
    query_vector = local_embedding(query)
    with get_db() as conn:
        rows = rows_to_dicts(conn.execute(
            """SELECT c.*, d.filename, d.title, d.subject, d.course, d.topic, d.file_type,
                      d.source, d.scope, d.folder_id, d.tags_json, d.current_version,
                      v.version_number
               FROM knowledge_chunks c
               JOIN knowledge_documents d ON d.id = c.document_id
               JOIN knowledge_versions v ON v.id = c.version_id
               WHERE v.version_number = d.current_version"""
        ).fetchall())
        legacy = rows_to_dicts(conn.execute("SELECT * FROM knowledge_docs").fetchall())
    results: list[dict[str, Any]] = []
    for row in rows:
        row["tags"] = normalize_list(row.get("tags_json"))
        if not _matches_filters(row, filters):
            continue
        keyword = _keyword_score(query, query_tokens, row)
        semantic = cosine_similarity(query_vector, row.get("embedding_json") or [])
        score = keyword if mode == "keyword" else semantic if mode == "semantic" else keyword * 0.58 + semantic * 0.42
        if score <= 0.02:
            continue
        page = row.get("page_number")
        line_start, line_end = row.get("line_start"), row.get("line_end")
        location = f"第 {page} 页" if page else (f"第 {line_start}-{line_end or line_start} 行" if line_start else f"片段 {row['chunk_index']}")
        content = row.get("content", "")
        results.append({
            "id": row["id"], "chunk_id": row["id"], "document_id": row["document_id"],
            "title": row["title"], "filename": row["filename"], "subject": row.get("subject", ""),
            "course": row.get("course", ""), "topic": row.get("topic", ""), "file_type": row.get("file_type", ""),
            "source": row.get("source", ""), "scope": row.get("scope", "private"),
            "knowledge_point": row.get("knowledge_point") or row.get("topic"),
            "page_number": page, "line_start": line_start, "line_end": line_end,
            "location": location, "location_url": f"/api/knowledge/documents/{row['document_id']}/source?chunk_id={row['id']}",
            "snippet": content[:260] + ("..." if len(content) > 260 else ""),
            "context": content, "content": content, "keywords": normalize_list(row.get("keywords_json")),
            "score": round(score, 3), "similarity": round(score, 3),
            "keyword_score": round(keyword, 3), "semantic_score": round(semantic, 3),
        })
    for doc in legacy:
        metadata = doc.get("metadata_json") or {}
        item = {**doc, "file_type": metadata.get("file_type", "sample"), "scope": "private"}
        if not _matches_filters(item, filters):
            continue
        keyword = _keyword_score(query, query_tokens, item)
        if keyword <= 0:
            continue
        content = doc.get("content", "")
        results.append({
            "id": f"legacy-{doc['id']}", "chunk_id": f"legacy-{doc['id']}", "document_id": doc["id"],
            "title": doc["title"], "filename": metadata.get("filename") or doc["title"],
            "subject": "", "course": "", "topic": doc["topic"], "file_type": item["file_type"],
            "source": doc["source"], "scope": "private", "knowledge_point": doc["topic"],
            "page_number": None, "line_start": None, "line_end": None,
            "location": metadata.get("location", "示例资料片段"), "location_url": "",
            "snippet": content[:260] + ("..." if len(content) > 260 else ""), "context": content,
            "content": content, "keywords": normalize_list(doc.get("keywords")),
            "score": round(keyword, 3), "similarity": round(keyword, 3), "keyword_score": round(keyword, 3), "semantic_score": 0.0,
        })
    return sorted(results, key=lambda item: item["score"], reverse=True)[:top_k]


def retrieve_for_learning(topic: str, subject: str = "", course: str = "", top_k: int = 6) -> list[dict[str, Any]]:
    """Prefer current subject/course/topic, then broaden safely when metadata is incomplete."""
    candidates = [
        {"subject": subject, "course": course, "topic": topic},
        {"course": course, "topic": topic},
        {"topic": topic},
        {},
    ]
    for raw_filters in candidates:
        filters = {key: value for key, value in raw_filters.items() if value}
        items = search_knowledge(f"{course} {topic}".strip(), top_k=top_k, filters=filters, mode="hybrid")
        if items:
            return items
    return []


def knowledge_stats() -> dict[str, Any]:
    with get_db() as conn:
        documents = conn.execute("SELECT COUNT(*) AS count FROM knowledge_documents").fetchone()["count"]
        chunks = conn.execute("SELECT COUNT(*) AS count FROM knowledge_chunks").fetchone()["count"]
        subjects = conn.execute("SELECT COUNT(DISTINCT subject) AS count FROM knowledge_documents WHERE subject <> ''").fetchone()["count"]
        indexed = conn.execute("SELECT COUNT(*) AS count FROM knowledge_documents WHERE index_status = '已索引'").fetchone()["count"]
        favorites = conn.execute("SELECT COUNT(*) AS count FROM knowledge_documents WHERE favorite = 1").fetchone()["count"]
        legacy = conn.execute("SELECT COUNT(*) AS count FROM knowledge_docs").fetchone()["count"]
    return {"documents": documents + legacy, "chunks": chunks + legacy, "subjects": subjects, "indexed": indexed + legacy, "favorites": favorites}


def delete_knowledge_document(document_id: str | int) -> dict[str, Any]:
    document_key = str(document_id)
    with get_db() as conn:
        row = conn.execute("SELECT * FROM knowledge_documents WHERE id = ?", (document_key,)).fetchone()
        if row:
            item = dict(row)
            if item.get("is_sample"):
                return {"success": False, "message": "示例资料不允许删除"}
            paths = [value["storage_path"] for value in conn.execute(
                "SELECT storage_path FROM knowledge_versions WHERE document_id = ?", (document_key,)
            ).fetchall() if value["storage_path"]]
            chunk_count = conn.execute("SELECT COUNT(*) AS count FROM knowledge_chunks WHERE document_id = ?", (document_key,)).fetchone()["count"]
            conn.execute("DELETE FROM knowledge_documents WHERE id = ?", (document_key,))
            for stored in set(paths):
                path = Path(stored)
                try:
                    if path.exists() and UPLOAD_DIR.resolve() in path.resolve().parents:
                        path.unlink()
                except OSError:
                    pass
            return {"success": True, "message": "资料、版本、知识片段和索引已同步删除", "deleted_chunks": chunk_count}

        try:
            legacy_id = int(document_id)
        except (TypeError, ValueError):
            return {"success": False, "message": "资料不存在或已删除"}
        legacy = conn.execute("SELECT * FROM knowledge_docs WHERE id = ?", (legacy_id,)).fetchone()
        if not legacy:
            return {"success": False, "message": "资料不存在或已删除"}
        metadata = json.loads(legacy["metadata_json"] or "{}")
        if not metadata.get("is_uploaded"):
            return {"success": False, "message": "示例资料不允许删除"}
        filename = metadata.get("filename")
        rows = conn.execute("SELECT id, metadata_json FROM knowledge_docs").fetchall()
        ids = [candidate["id"] for candidate in rows if json.loads(candidate["metadata_json"] or "{}").get("filename") == filename]
        conn.executemany("DELETE FROM knowledge_docs WHERE id = ?", [(item_id,) for item_id in ids])
    return {"success": True, "message": "资料及检索索引已删除", "deleted_chunks": len(ids)}


# Legacy helpers retained for older imports.
def split_chunks(text: str, size: int = 900, overlap: int = 120) -> list[str]:
    clean = re.sub(r"\s+", " ", text).strip()
    return [clean[index:index + size] for index in range(0, len(clean), max(1, size - overlap))] if clean else []


def add_document_chunks(filename: str, topic: str, source: str, text: str, keywords: list[str]) -> list[dict[str, Any]]:
    path = UPLOAD_DIR / Path(filename).name
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(text, encoding="utf-8")
    item = ingest_document(path, {"topic": topic, "source": source, "tags": keywords})
    return [item]
