from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable

from .config import DATA_DIR, SAMPLE_COURSE_DIR

DB_PATH = DATA_DIR / "eduagent.db"


@contextmanager
def get_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    item = dict(row)
    for key in (
        "profile_json", "resources_json", "path_json", "result_json", "metadata_json",
        "answer_json", "tags_json", "keywords_json", "embedding_json",
    ):
        if key in item and isinstance(item[key], str):
            item[key] = json.loads(item[key])
    return item


def rows_to_dicts(rows: Iterable[sqlite3.Row]) -> list[dict[str, Any]]:
    return [row_to_dict(row) for row in rows if row is not None]


def init_db() -> None:
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS student_profiles (
                user_id TEXT PRIMARY KEY,
                name TEXT,
                profile_json TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS knowledge_docs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                topic TEXT NOT NULL,
                source TEXT NOT NULL,
                content TEXT NOT NULL,
                keywords TEXT NOT NULL,
                metadata_json TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS knowledge_folders (
                id TEXT PRIMARY KEY,
                parent_id TEXT,
                name TEXT NOT NULL,
                level INTEGER NOT NULL DEFAULT 1,
                subject TEXT DEFAULT '',
                course TEXT DEFAULT '',
                category TEXT DEFAULT '资料',
                scope TEXT DEFAULT 'private',
                owner_id TEXT DEFAULT 'demo-student',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(parent_id) REFERENCES knowledge_folders(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS knowledge_documents (
                id TEXT PRIMARY KEY,
                folder_id TEXT,
                filename TEXT NOT NULL,
                title TEXT NOT NULL,
                subject TEXT DEFAULT '',
                course TEXT DEFAULT '',
                topic TEXT DEFAULT '',
                file_type TEXT DEFAULT 'text',
                source TEXT DEFAULT '用户上传资料',
                difficulty TEXT DEFAULT '中等',
                scope TEXT DEFAULT 'private',
                permission TEXT DEFAULT 'edit',
                owner_id TEXT DEFAULT 'demo-student',
                tags_json TEXT DEFAULT '[]',
                favorite INTEGER DEFAULT 0,
                review_status TEXT DEFAULT '待审核',
                parse_status TEXT DEFAULT '待解析',
                index_status TEXT DEFAULT '待处理',
                current_version INTEGER DEFAULT 1,
                storage_path TEXT DEFAULT '',
                is_sample INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(folder_id) REFERENCES knowledge_folders(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS knowledge_versions (
                id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                version_number INTEGER NOT NULL,
                storage_path TEXT DEFAULT '',
                content TEXT NOT NULL,
                metadata_json TEXT DEFAULT '{}',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(document_id) REFERENCES knowledge_documents(id) ON DELETE CASCADE,
                UNIQUE(document_id, version_number)
            );

            CREATE TABLE IF NOT EXISTS knowledge_chunks (
                id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                version_id TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                knowledge_point TEXT DEFAULT '',
                content TEXT NOT NULL,
                page_number INTEGER,
                line_start INTEGER,
                line_end INTEGER,
                keywords_json TEXT DEFAULT '[]',
                embedding_json TEXT DEFAULT '[]',
                metadata_json TEXT DEFAULT '{}',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(document_id) REFERENCES knowledge_documents(id) ON DELETE CASCADE,
                FOREIGN KEY(version_id) REFERENCES knowledge_versions(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_knowledge_documents_folder ON knowledge_documents(folder_id);
            CREATE INDEX IF NOT EXISTS idx_knowledge_documents_topic ON knowledge_documents(topic);
            CREATE INDEX IF NOT EXISTS idx_knowledge_documents_scope ON knowledge_documents(scope);
            CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_document ON knowledge_chunks(document_id);
            CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_version ON knowledge_chunks(version_id);

            CREATE TABLE IF NOT EXISTS generated_resources (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                topic TEXT NOT NULL,
                resources_json TEXT NOT NULL,
                agent_status_json TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS learning_paths (
                user_id TEXT PRIMARY KEY,
                path_json TEXT NOT NULL,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS exam_results (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                topic TEXT NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS agent_tasks (
                id TEXT PRIMARY KEY,
                status_json TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
    seed_knowledge()


def seed_knowledge() -> None:
    knowledge_path = SAMPLE_COURSE_DIR / "knowledge.json"
    if not knowledge_path.exists():
        return
    with get_db() as conn:
        count = conn.execute("SELECT COUNT(*) AS count FROM knowledge_docs").fetchone()["count"]
        if count:
            return
        docs = json.loads(knowledge_path.read_text(encoding="utf-8"))
        for doc in docs:
            conn.execute(
                """
                INSERT INTO knowledge_docs (title, topic, source, content, keywords, metadata_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    doc["title"],
                    doc["topic"],
                    doc.get("source", "机器学习示例知识库"),
                    doc["content"],
                    ",".join(doc.get("keywords", [])),
                    json.dumps(doc, ensure_ascii=False),
                ),
            )


def upsert_profile(user_id: str, name: str, profile: dict[str, Any]) -> dict[str, Any]:
    payload = json.dumps(profile, ensure_ascii=False)
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO student_profiles (user_id, name, profile_json)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                name = excluded.name,
                profile_json = excluded.profile_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (user_id, name, payload),
        )
    return {"user_id": user_id, "name": name, "profile": profile}


def get_profile(user_id: str) -> dict[str, Any] | None:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM student_profiles WHERE user_id = ?", (user_id,)).fetchone()
    return row_to_dict(row)


def default_user_id() -> str:
    return "demo-student"
