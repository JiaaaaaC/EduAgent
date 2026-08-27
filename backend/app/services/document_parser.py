from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Any


CODE_SUFFIXES = {
    ".py", ".js", ".ts", ".vue", ".java", ".c", ".cpp", ".h", ".hpp",
    ".cs", ".go", ".rs", ".sql", ".html", ".css", ".json", ".xml", ".yaml", ".yml",
}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff"}


def parse_method_for_file(filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix in {".txt", ".md", *CODE_SUFFIXES}:
        return "代码解析" if suffix in CODE_SUFFIXES else "文本解析"
    if suffix == ".pdf":
        return "PDF 解析"
    if suffix == ".docx":
        return "Word 解析"
    if suffix == ".pptx":
        return "PPT 解析"
    if suffix in {".xlsx", ".csv"}:
        return "Excel 解析"
    if suffix in IMAGE_SUFFIXES:
        return "OCR Mock"
    if suffix in {".wav", ".mp3", ".m4a"}:
        return "音频转写 Mock"
    return "文本解析"


def _text_block(text: str, *, page: int | None = None, line_start: int | None = None, line_end: int | None = None, heading: str = "") -> dict[str, Any]:
    return {
        "text": text.strip(),
        "page_number": page,
        "line_start": line_start,
        "line_end": line_end,
        "heading": heading.strip(),
    }


def _plain_text_blocks(text: str) -> list[dict[str, Any]]:
    lines = text.splitlines()
    blocks: list[dict[str, Any]] = []
    current: list[str] = []
    start = 1
    heading = ""
    in_code = False

    def flush(end_line: int):
        nonlocal current, start
        content = "\n".join(current).strip()
        if content:
            blocks.append(_text_block(content, line_start=start, line_end=end_line, heading=heading))
        current = []

    for index, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
        is_heading = bool(re.match(r"^#{1,6}\s+", stripped)) or bool(re.match(r"^[一二三四五六七八九十]+[、.]", stripped))
        if is_heading and current and not in_code:
            flush(index - 1)
            start = index
        if is_heading:
            heading = re.sub(r"^#{1,6}\s+", "", stripped)
        if not stripped and current and not in_code:
            flush(index - 1)
            start = index + 1
        elif stripped or in_code:
            if not current:
                start = index
            current.append(line)
    flush(len(lines))
    return blocks


def parse_document(path: Path, topic: str = "课程资料") -> dict[str, Any]:
    suffix = path.suffix.lower()
    blocks: list[dict[str, Any]] = []
    title = path.stem
    outline: list[str] = []

    if suffix in {".txt", ".md", *CODE_SUFFIXES}:
        text = path.read_text(encoding="utf-8", errors="ignore")
        blocks = _plain_text_blocks(text)
    elif suffix == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        for page_index, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text() or ""
            for block in _plain_text_blocks(page_text):
                block["page_number"] = page_index
                blocks.append(block)
    elif suffix == ".docx":
        from docx import Document

        document = Document(str(path))
        line_number = 0
        for paragraph in document.paragraphs:
            line_number += 1
            text = paragraph.text.strip()
            if not text:
                continue
            style_name = paragraph.style.name if paragraph.style else ""
            heading = text if "Heading" in style_name or "标题" in style_name else ""
            if heading:
                outline.append(heading)
            blocks.append(_text_block(text, line_start=line_number, line_end=line_number, heading=heading))
        for table_index, table in enumerate(document.tables, start=1):
            rows = [" | ".join(cell.text.strip() for cell in row.cells) for row in table.rows]
            blocks.append(_text_block("\n".join(rows), heading=f"表格 {table_index}"))
    elif suffix == ".pptx":
        from pptx import Presentation

        presentation = Presentation(str(path))
        for slide_index, slide in enumerate(presentation.slides, start=1):
            texts = [shape.text.strip() for shape in slide.shapes if hasattr(shape, "text") and shape.text.strip()]
            if texts:
                slide_title = texts[0]
                outline.append(slide_title)
                blocks.append(_text_block("\n".join(texts), page=slide_index, heading=slide_title))
    elif suffix == ".xlsx":
        from openpyxl import load_workbook

        workbook = load_workbook(path, read_only=True, data_only=True)
        for sheet in workbook.worksheets:
            outline.append(sheet.title)
            rows = []
            for row_index, row in enumerate(sheet.iter_rows(values_only=True), start=1):
                values = [str(value) if value is not None else "" for value in row]
                if any(values):
                    rows.append(f"第 {row_index} 行 | " + " | ".join(values))
            if rows:
                blocks.append(_text_block("\n".join(rows), line_start=1, line_end=len(rows), heading=sheet.title))
    elif suffix == ".csv":
        with path.open("r", encoding="utf-8-sig", errors="ignore", newline="") as stream:
            rows = [" | ".join(row) for row in csv.reader(stream)]
        blocks = [_text_block("\n".join(rows), line_start=1, line_end=len(rows), heading=path.stem)]
    elif suffix in IMAGE_SUFFIXES:
        blocks = [_text_block(f"{topic}图片 OCR Mock 结果：图片资料包含与{topic}相关的概念、公式或图示。配置讯飞 OCR 后可替换为真实识别文本。", page=1, heading="图片 OCR")]
    elif suffix in {".wav", ".mp3", ".m4a"}:
        blocks = [_text_block(f"{topic}课堂录音转写 Mock：本节内容围绕{topic}的核心概念、方法步骤和典型例题展开。", heading="课堂录音转写")]
    elif suffix in {".ppt", ".xls", ".doc"}:
        raise ValueError("暂不直接解析旧版 Office 二进制格式，请另存为 DOCX、PPTX 或 XLSX 后上传。")
    else:
        raise ValueError(f"暂不支持 {suffix or '未知'} 文件格式")

    blocks = [block for block in blocks if block.get("text")]
    if not blocks:
        raise ValueError("未解析到有效正文")
    first_heading = next((block.get("heading") for block in blocks if block.get("heading")), "")
    if first_heading:
        title = first_heading[:100]
    full_text = "\n\n".join(block["text"] for block in blocks)
    formulas = re.findall(r"(?:[A-Za-z][A-Za-z0-9_]*(?:\([^\n]{1,40}\))?\s*=\s*[^\n。；;]{2,120}|∫[^\n]{2,120}|Σ[^\n]{2,120})", full_text)
    code_blocks = re.findall(r"```[A-Za-z0-9_+-]*\n(.*?)```", full_text, re.S)
    questions = re.findall(r"(?:题目|问题|Q\d+)[：:]?\s*([^\n]{4,180})", full_text)
    answers = re.findall(r"(?:答案|解析)[：:]?\s*([^\n]{2,240})", full_text)
    return {
        "title": title,
        "outline": outline[:50],
        "blocks": blocks,
        "full_text": full_text,
        "formulas": formulas[:50],
        "code_blocks": code_blocks[:30],
        "questions": questions[:100],
        "answers": answers[:100],
        "parse_method": parse_method_for_file(path.name),
    }
