from __future__ import annotations

import json
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from ..config import EXPORT_DIR
from ..schemas.common import ExportRequest
from ..services.session_service import read_session
from ..services.topic_service import build_content_pack, build_knowledge_graph, build_resource_package, infer_topic, normalize_topic

router = APIRouter()


def safe_name(title: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9\u4e00-\u9fff_-]+", "_", title).strip("_")
    return cleaned[:48] or "eduagent_export"


def write_file(title: str, suffix: str, data: bytes | str) -> tuple[Path, str]:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{safe_name(title)}_{uuid.uuid4().hex[:8]}{suffix}"
    path = EXPORT_DIR / filename
    if isinstance(data, bytes):
        path.write_bytes(data)
    else:
        path.write_text(data, encoding="utf-8")
    return path, filename


def response_payload(message: str, path: Path, filename: str) -> dict[str, str]:
    return {"message": message, "file": str(path), "filename": filename, "download_url": f"/api/export/download/{filename}"}


def normalize_content(content: Any) -> dict[str, Any]:
    if isinstance(content, dict):
        return content
    if isinstance(content, str):
        return {"content": content}
    return {"content": json.dumps(content, ensure_ascii=False, indent=2)}


def as_text_list(value: Any, fallback: list[str] | None = None) -> list[str]:
    """Normalize legacy values so export sections never iterate strings by character."""
    if isinstance(value, list):
        items = value
    elif isinstance(value, (tuple, set)):
        items = list(value)
    elif isinstance(value, str):
        items = re.split(r"[、,，;；\n]+", value)
    elif isinstance(value, dict):
        items = value.get("items") or value.get("values") or []
        if not items and value.get("value"):
            return as_text_list(value.get("value"), fallback)
    else:
        items = []
    normalized = [str(item).strip() for item in items if str(item).strip()]
    return normalized or list(fallback or [])


def clean_export_text(value: Any, limit: int = 180) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def is_generic_core_point(name: str, topic: str) -> bool:
    normalized = re.sub(r"\s+", "", name or "")
    generic = {"核心原理", "关键方法", "实践应用", "错题复盘", "基础概念", "学习方法", "综合应用"}
    return normalized in generic or normalized == re.sub(r"\s+", "", topic) + "基础概念"


def sanitize_graph(graph: Any, topic: str) -> dict[str, Any]:
    if not isinstance(graph, dict):
        return build_knowledge_graph(topic, {})

    nodes = []
    seen_ids = set()
    for index, node in enumerate(graph.get("nodes") or [], start=1):
        if not isinstance(node, dict):
            continue
        node_id = str(node.get("id") or f"node_{index}").strip()
        node_name = str(node.get("name") or "").strip()
        if not node_id or not node_name or node_id in seen_ids:
            continue
        seen_ids.add(node_id)
        nodes.append(node)

    if not nodes:
        return build_knowledge_graph(topic, {})

    node_ids = {str(node.get("id")) for node in nodes}
    edges = []
    for edge in graph.get("edges") or graph.get("links") or []:
        if not isinstance(edge, dict):
            continue
        source = str(edge.get("source") or "").strip()
        target = str(edge.get("target") or "").strip()
        if source in node_ids and target in node_ids and source != target:
            edges.append(edge)

    if not edges and len(nodes) > 1:
        center_id = "center" if "center" in node_ids else str(nodes[0].get("id"))
        for node in nodes:
            node_id = str(node.get("id"))
            if node_id != center_id:
                edges.append({"source": center_id, "target": node_id, "relation": "关联", "description": "自动修复的图谱关系。"})

    return {
        "topic": graph.get("topic") or topic,
        "nodes": nodes,
        "edges": edges,
        "summary": graph.get("summary") or f"{topic} 知识图谱。",
        "learning_suggestions": graph.get("learning_suggestions") or [],
    }


def build_learning_package(title: str, content: Any) -> dict[str, Any]:
    payload = normalize_content(content)
    session = read_session()
    resource_package = payload if payload.get("learning_objectives") and payload.get("core_points") else None
    if not resource_package:
        resource_package = payload.get("resource_package") or session.get("resource_package") or {}
    topic = normalize_topic(payload.get("topic") or resource_package.get("topic") or session.get("topic") or title)
    if not resource_package or resource_package.get("topic") != topic:
        profile = session.get("profile") or {}
        resource_package = build_resource_package(topic, profile)
    blueprint = infer_topic(resource_package.get("topic") or topic)
    content_pack = resource_package.get("content_pack") or build_content_pack(resource_package.get("topic") or topic, blueprint)
    graph = payload.get("knowledge_graph") or resource_package.get("knowledge_graph") or session.get("knowledge_graph")
    if not graph or graph.get("topic") != resource_package.get("topic"):
        graph = build_knowledge_graph(resource_package.get("topic") or topic, session.get("profile") or {})
    graph = sanitize_graph(graph, resource_package.get("topic") or topic)
    sources = resource_package.get("sources") or payload.get("sources") or ["课程知识库", "系统内置示例资料", "RAG 检索依据"]
    profile_summary = resource_package.get("profile_summary") or {}
    core_points_payload = resource_package.get("core_points") or []
    core_points: list[tuple[str, str]] = []
    for item in core_points_payload:
        if isinstance(item, dict):
            core_points.append((item.get("title", "核心知识点"), item.get("description", "")))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            core_points.append((str(item[0]), str(item[1])))
    graph_core_points = [
        (str(node.get("name")), str(node.get("description")))
        for node in (graph.get("nodes") or [])
        if isinstance(node, dict)
        and node.get("id") != "center"
        and node.get("name")
        and node.get("description")
        and "专业知识点，需要理解它的定义" not in str(node.get("description"))
        and "与其他节点的关系" not in str(node.get("description"))
    ]
    content_core_points: list[tuple[str, str]] = []
    if content_pack.get("definition"):
        content_core_points.append((resource_package["topic"], content_pack["definition"]))
    for formula in content_pack.get("formulas", [])[:4]:
        content_core_points.append((
            str(formula.get("name") or "核心公式"),
            f"{formula.get('explain', '')} 公式：{formula.get('formula', '')}",
        ))
    for table_data in content_pack.get("tables", [])[:2]:
        for row in table_data.get("rows", [])[:5]:
            if isinstance(row, (list, tuple)) and len(row) >= 2:
                row_name = f"{table_data.get('title', '知识对照')}：{row[0]}"
                content_core_points.append((row_name, "；".join(str(cell) for cell in row[1:])))
    for prop in as_text_list(content_pack.get("properties"), [])[:5]:
        content_core_points.append((prop, f"{prop}是{resource_package['topic']}中的关键性质或方法，需要结合适用条件、公式和例题理解。"))

    candidates = [*core_points, *blueprint.get("core_points", []), *content_core_points, *graph_core_points]
    core_points = []
    seen_core_names: set[str] = set()
    for name, description in candidates:
        name = clean_export_text(name, 48)
        description = clean_export_text(description, 260)
        if not name or not description or name in seen_core_names or is_generic_core_point(name, resource_package["topic"]):
            continue
        seen_core_names.add(name)
        core_points.append((name, description))
        if len(core_points) >= 8:
            break
    if not core_points:
        core_points = [
            (resource_package["topic"], content_pack.get("definition") or f"{resource_package['topic']}的基本概念、作用和知识边界。"),
            (f"{resource_package['topic']}关键方法", content_pack.get("intuition") or f"理解{resource_package['topic']}的输入条件、方法步骤和结果验证。"),
        ]

    path_payload = resource_package.get("learning_path") or []
    path = []
    for stage in path_payload[:5]:
        path.append(
            (
                stage.get("name", "阶段学习"),
                stage.get("goal", f"学习{resource_package['topic']}"),
                "、".join(stage.get("resources", [])) if isinstance(stage.get("resources"), list) else str(stage.get("resources", "讲义、练习、实践")),
                stage.get("check", "阶段检测"),
                stage.get("duration", "1天"),
                f"达到 {round(float(stage.get('mastery', 0.7)) * 100)}%" if stage.get("mastery") else "达到阶段要求",
            )
        )
    if not path:
        path = [(name, f"围绕{resource_package['topic']}完成{name}", f"{resource_package['topic']}讲义、专项练习", "阶段检测", "1天", "达到阶段要求") for name in blueprint["stages"][:5]]

    exercises = resource_package.get("exercises") or content_pack.get("exercises") or []
    choices = []
    for item in [q for q in exercises if q.get("type") == "choice"][:3]:
        choices.append((item.get("question", f"{resource_package['topic']}选择题"), " / ".join(item.get("options", [])), f"答案：{item.get('answer', '')}。{item.get('analysis', '')}"))
    while len(choices) < 3:
        idx = len(choices) + 1
        point_name, point_desc = core_points[(idx - 1) % len(core_points)]
        choices.append((
            f"关于“{point_name}”的理解，以下哪项更准确？",
            f"A. {clean_export_text(point_desc, 72)} / B. 只需记忆名称，不必关注适用条件 / C. 与{resource_package['topic']}没有直接关系 / D. 只能通过背诵掌握",
            f"答案：A。解析：{clean_export_text(point_desc, 120)}",
        ))

    experiment = ""
    if content_pack.get("experiment"):
        experiment = content_pack["experiment"].get("content", "")
    elif resource_package.get("experiments"):
        experiment = resource_package["experiments"][0].get("content", "")
    if not experiment:
        experiment = blueprint["experiment"]
    topic_name = resource_package["topic"]
    comparison = []
    first_table = next((item for item in content_pack.get("tables", []) if item.get("rows")), None)
    if first_table:
        for row in first_table.get("rows", [])[:5]:
            values = [clean_export_text(cell, 70) for cell in row]
            comparison.append((values[0], values[1] if len(values) > 1 else "-", values[2] if len(values) > 2 else "知识辨析", f"结合{topic_name}例题判断适用条件"))
    if not comparison:
        comparison = [
            ("概念边界", f"{topic_name}核心概念", "解释定义、条件与作用", "先判断适用条件，再选择方法"),
            ("关键方法", "公式 / 结构 / 操作步骤", "解决典型题或完成实践任务", "每一步都说明依据和验证方式"),
            ("常见误区", "易混概念与操作细节", "定位计算、设计或实验偏差", "用反例和错题归因逐项复盘"),
        ]
    judges = [(q.get("question"), q.get("answer"), q.get("analysis")) for q in exercises if q.get("type") == "judge"][:2]
    while len(judges) < 2:
        point_name, point_desc = core_points[len(judges) % len(core_points)]
        judges.append((f"{point_name}只需要记住术语，不需要理解其作用和适用条件。", "错误", f"解析：{clean_export_text(point_desc, 120)}"))
    short_answers = [(q.get("question"), f"答案要点：{q.get('answer')}。{q.get('analysis')}") for q in exercises if q.get("type") in {"short", "calculation"}][:2]
    while len(short_answers) < 2:
        short_answers.append((f"简述{topic_name}的核心原理。", f"答案要点：先说明{topic_name}要解决的问题，再解释关键概念、方法步骤和适用场景。"))
    practice_source = next((q for q in exercises if q.get("type") == "experiment"), None)
    practice_question = {
        "question": practice_source.get("question") if practice_source else f"围绕{topic_name}设计一个实验 / 实操任务，并说明结果如何评价。",
        "answer": practice_source.get("answer") if practice_source else f"答案要点：明确任务目标，列出输入条件、操作步骤、输出结果和评价指标；最后结合{topic_name}的薄弱点写出改进建议。",
    }
    typical_example = content_pack.get("example") or {
        "title": f"{topic_name}典型例题",
        "problem": f"给定一个与{topic_name}相关的课程任务，请说明应该先分析哪些基础概念，再选择何种方法完成求解或实验。",
        "solution": f"解题思路：先识别{topic_name}中的核心对象和约束条件；再套用关键方法或实验流程；最后验证结论。",
    }
    goals = []
    for goal in [
        *as_text_list(resource_package.get("learning_objectives"), []),
        *as_text_list(blueprint.get("objectives"), []),
    ]:
        if goal not in goals:
            goals.append(goal)

    return {
        "title": f"{resource_package['topic']}个性化学习资源包",
        "topic": resource_package["topic"],
        "target": profile_summary.get("专业", "高校学生"),
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "system": "EduAgent 智能学习平台",
        "source_title": title,
        "summary": payload.get("summary") or f"围绕{resource_package['topic']}生成可学习、可练习、可实践、可评估的多模态资源包。",
        "knowledge_graph": graph,
        "content_pack": content_pack,
        "definition": content_pack.get("definition", ""),
        "intuition": content_pack.get("intuition", ""),
        "formulas": content_pack.get("formulas", []),
        "tables": content_pack.get("tables", []),
        "properties": as_text_list(content_pack.get("properties"), []),
        "pitfalls": as_text_list(content_pack.get("pitfalls"), []),
        "applications": as_text_list(content_pack.get("applications"), []),
        "code": content_pack.get("code", ""),
        "visual_flow": as_text_list(content_pack.get("visual_flow"), []),
        "goals": goals[:7] or [f"理解{resource_package['topic']}的核心概念、方法和应用条件。"],
        "profile": profile_summary,
        "structure": as_text_list(resource_package.get("knowledge_structure"), as_text_list(blueprint.get("structure"), [])),
        "core_points": core_points,
        "path": path,
        "choices": choices,
        "judges": judges,
        "short_answers": short_answers,
        "practice_question": practice_question,
        "typical_example": typical_example,
        "comparison": comparison,
        "experiment": experiment,
        "project": as_text_list(resource_package.get("practice_projects"), [blueprint["project"]])[0],
        "multimodal": as_text_list(resource_package.get("multimodal_resources"), ["PPT 讲解材料", "思维导图", "微课视频脚本", "动画演示建议", "语音讲解脚本", "实验代码材料"]),
        "evaluation": {
            "测评得分": str((session.get("exam_result") or {}).get("score_percent", 72)) + " 分",
            "掌握较好": resource_package["topic"],
            "薄弱知识点": profile_summary.get("薄弱知识点", "待测评"),
            "错题分布": "基础概念、关键方法和实践迁移题需要重点复盘",
            "下一步建议": f"围绕{resource_package['topic']}薄弱点增加专项练习。",
        },
        "advice": as_text_list(resource_package.get("recommendations"), [f"围绕{resource_package['topic']}完成专项练习。"]),
        "sources": as_text_list(sources, ["课程知识库", "系统内置示例资料", "RAG 检索依据"]),
        "raw_content": payload.get("content", ""),
    }


def package_to_markdown(package: dict[str, Any]) -> str:
    graph = package.get("knowledge_graph") or {}
    graph_nodes = graph.get("nodes") or []
    graph_edges = graph.get("edges") or []
    mermaid_lines = ["```mermaid", "flowchart LR"]
    node_names = {}
    for node in graph_nodes[:16]:
        if not isinstance(node, dict):
            continue
        node_id = node.get("id")
        node_name = node.get("name")
        if node_id and node_name:
            node_names[str(node_id)] = str(node_name)
    for node_id, node_name in node_names.items():
        mermaid_lines.append(f'  {node_id}["{node_name}"]')
    for edge in graph_edges[:24]:
        if not isinstance(edge, dict):
            continue
        source = edge.get("source")
        target = edge.get("target")
        if source in node_names and target in node_names:
            mermaid_lines.append(f'  {source} -->|{edge.get("relation", "关联")}| {target}')
    mermaid_lines.append("```")
    lines = [
        f"# {package['title']}",
        "",
        f"- 学习主题：{package['topic']}",
        f"- 适用对象：{package['target']}",
        f"- 生成时间：{package['generated_at']}",
        f"- 系统名称：{package['system']}",
        "",
        "## 学习目标",
        *[f"- {item}" for item in package["goals"]],
        "",
        "## 学情画像摘要",
        *[f"- {k}：{v}" for k, v in package["profile"].items()],
        "",
        "## 知识结构",
        " → ".join(package["structure"]),
        "",
        "## 主题定义与直观解释",
        package.get("definition", ""),
        "",
        package.get("intuition", ""),
        "",
        "## 基本公式",
    ]
    if package.get("formulas"):
        for formula in package["formulas"]:
            lines += [f"### {formula.get('name', '公式')}", f"`{formula.get('formula', '')}`", formula.get("explain", ""), ""]
    else:
        lines += [f"- 本主题暂无固定公式，重点掌握{package['topic']}的概念、步骤和实践任务。", ""]
    lines += [
        "## 常用表格",
    ]
    for table in package.get("tables", []):
        headers = table.get("headers", [])
        rows = table.get("rows", [])
        lines += [f"### {table.get('title', '学习表格')}", "| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
        for row in rows:
            lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
        lines.append("")
    lines += [
        "## 知识图谱摘要",
        graph.get("summary", f"{package['topic']}图谱包含基础概念、核心知识、易错点、应用场景和练习反馈。"),
        "",
        *mermaid_lines,
        "",
        "### 图谱节点说明",
        "| 节点 | 类型 | 说明 |",
        "|---|---|---|",
        *[f"| {node.get('name')} | {node.get('type')} | {node.get('description')} |" for node in graph_nodes[:12]],
        "",
        "## 核心知识点",
    ]
    for name, desc in package["core_points"]:
        lines += [f"### {name}", desc, ""]
    if package.get("properties"):
        lines += ["## 核心性质 / 关键步骤", *[f"- {item}" for item in package["properties"]], ""]
    lines += ["## 关键概念对比"]
    lines += ["| 维度 | 概念 / 方法 | 作用 | 学习提示 |", "|---|---|---|---|"]
    for row in package["comparison"]:
        lines.append(f"| {row[0]} | {row[1]} | {row[2]} | {row[3]} |")
    lines += ["", "## 典型例题与解析", f"### {package['typical_example']['title']}", f"**题目：** {package['typical_example']['problem']}", f"**解析：** {package['typical_example']['solution']}", ""]
    lines += ["## 个性化学习路径"]
    for name, goal, resources, check, duration, mastery in package["path"]:
        lines += [f"### {name}", f"- 学习目标：{goal}", f"- 推荐资源：{resources}", f"- 检测任务：{check}", f"- 预计用时：{duration}", f"- 掌握度要求：{mastery}", ""]
    lines += ["## 小练习与答案解析", "### 选择题"]
    for q, opts, answer in package["choices"]:
        lines += [f"- {q}", f"  - {opts}", f"  - {answer}"]
    lines += ["", "### 判断题"]
    for q, answer, analysis in package["judges"]:
        lines += [f"- {q}", f"  - 答案：{answer}", f"  - {analysis}"]
    lines += ["", "### 简答题"]
    for q, answer in package["short_answers"]:
        lines += [f"- {q}", f"  - {answer}"]
    lines += ["", "### 实验 / 实操题", f"- {package['practice_question']['question']}", f"  - {package['practice_question']['answer']}"]
    lines += ["", "## 实验 / 实操任务", "```text", package["experiment"], "```", "", f"### 实践项目任务\n{package['project']}", "", "## 错题与易错点提醒", "- 先定位错题对应知识点，再复盘概念、方法、计算或操作步骤。", "- 对每个薄弱点补充一道同类题和一个实践验证任务。", "- 测评正确率低于 60% 的节点建议回退到专项练习阶段。", "", "## 多模态资源设计", *[f"- {item}" for item in package["multimodal"]]]
    if package.get("code"):
        lines += ["", "## 实验代码 / 操作示例", "```python", package["code"], "```"]
    if package.get("applications"):
        lines += ["", "## 应用场景", *[f"- {item}" for item in package["applications"]]]
    lines += ["", "## 学习效果评估"]
    lines += [f"- {k}：{v}" for k, v in package["evaluation"].items()]
    lines += ["", "## 学习建议", *[f"- {item}" for item in package["advice"]], "", "## 参考来源 / 知识库依据", *[f"- {item}" for item in package["sources"]]]
    if package.get("raw_content"):
        lines += ["", "## 生成资源原文摘录", str(package["raw_content"])[:2000]]
    return "\n".join(lines) + "\n"


def package_to_narration(package: dict[str, Any]) -> str:
    weak = package["evaluation"].get("薄弱知识点", "当前薄弱点")
    core = package["core_points"][:4]
    lines = [
        f"# {package['topic']}学习报告语音讲解稿",
        "",
        f"大家好，下面为你讲解本次“{package['topic']}”学习报告。本讲解稿可直接用于复习朗读、课堂汇报，也可以作为后续语音合成的文本素材。",
        "",
        "## 第一部分，学习主题概述",
        f"本次学习主题是“{package['topic']}”。系统根据你的学习画像、课程目标、测评结果和资源偏好，生成了包含讲义、知识图谱、练习题、实验任务和学习建议的资源包。",
        "",
        "## 第二部分，当前掌握情况",
        f"从测评和学习行为看，当前总体表现为：{package['evaluation'].get('测评得分', '待测评')}。掌握较好的部分是：{package['evaluation'].get('掌握较好', package['topic'])}。",
        "",
        "## 第三部分，薄弱知识点分析",
        f"需要重点关注的薄弱点包括：{weak}。这些薄弱点会影响后续例题求解、实验操作或项目实践，因此建议先完成专项练习，再进入综合任务。",
        "",
        "## 第四部分，核心知识点讲解",
    ]
    for index, (name, desc) in enumerate(core, start=1):
        lines += [f"{index}. {name}：{desc}"]
    lines += [
        "",
        "## 第五部分，小练习提醒",
        f"建议完成至少 3 道选择题、2 道判断题、2 道简答题和 1 个实验 / 实操任务。练习后不要只看答案，要记录错误原因，并把错题归因到具体知识点。",
        "",
        "## 第六部分，后续学习建议",
    ]
    for item in package["advice"][:5]:
        lines.append(f"- {item}")
    lines += [
        "",
        "## 结束语",
        f"以上就是“{package['topic']}”学习报告的讲解。下一步建议按照学习路径完成专项练习和实践任务，并在测评后重新生成资源包，让系统继续根据你的表现调整学习计划。",
    ]
    return "\n".join(lines) + "\n"


@router.post("/markdown")
def export_markdown(payload: ExportRequest):
    package = build_learning_package(payload.title, payload.content)
    path, filename = write_file(package["title"], ".md", package_to_markdown(package))
    return response_payload("Markdown 导出成功", path, filename)


@router.post("/report")
def export_report(payload: ExportRequest):
    return export_markdown(payload)


@router.post("/narration")
def export_narration(payload: ExportRequest):
    package = build_learning_package(payload.title, payload.content)
    filename_title = f"{package['topic']}_语音讲解稿"
    path, filename = write_file(filename_title, ".md", package_to_narration(package))
    return response_payload("讲解稿已生成，可用于课堂汇报、复习朗读或后续语音合成。", path, filename)


@router.post("/audio")
def export_audio(payload: ExportRequest):
    package = build_learning_package(payload.title, payload.content)
    filename_title = f"{package['topic']}_语音讲解稿"
    path, filename = write_file(filename_title, ".md", package_to_narration(package))
    data = response_payload("当前未配置语音合成服务，已生成可下载的讲解稿。配置讯飞 TTS 后可在此扩展 MP3/WAV 音频生成。", path, filename)
    data["mode"] = "narration_fallback"
    data["audio_available"] = "false"
    return data


@router.post("/ppt-outline")
def export_ppt_outline(payload: ExportRequest):
    package = build_learning_package(payload.title + "_PPT大纲", payload.content)
    path, filename = write_file(payload.title + "_PPT大纲", ".md", package_to_markdown(package))
    return response_payload("PPT 大纲导出成功", path, filename)


def add_bullets(slide, title: str, bullets: list[str], subtitle: str | None = None):
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE
    from pptx.util import Inches, Pt

    add_visual_header(slide, title, subtitle)
    items = [clean_export_text(item, 170) for item in as_text_list(bullets, []) if clean_export_text(item)]
    items = items[:7] or ["当前主题内容正在整理，请重新生成资源包后导出。"]
    count = len(items)
    top = 1.42
    available_height = 5.55
    gap = 0.12
    row_height = (available_height - gap * (count - 1)) / count
    font_size = 14 if count <= 4 else 12.5 if count <= 6 else 11.5

    for index, item in enumerate(items, start=1):
        y = top + (index - 1) * (row_height + gap)
        card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Inches(0.72),
            Inches(y),
            Inches(11.9),
            Inches(row_height),
        )
        card.fill.solid()
        card.fill.fore_color.rgb = RGBColor(255, 255, 255)
        card.line.color.rgb = RGBColor(221, 229, 242)

        badge = slide.shapes.add_shape(
            MSO_SHAPE.OVAL,
            Inches(0.92),
            Inches(y + max(0.08, (row_height - 0.42) / 2)),
            Inches(0.42),
            Inches(0.42),
        )
        badge.fill.solid()
        badge.fill.fore_color.rgb = RGBColor(79, 107, 237)
        badge.line.color.rgb = RGBColor(79, 107, 237)
        badge.text_frame.clear()
        badge.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        bp = badge.text_frame.paragraphs[0]
        bp.text = str(index)
        bp.alignment = 1
        bp.font.name = "Microsoft YaHei"
        bp.font.bold = True
        bp.font.size = Pt(10)
        bp.font.color.rgb = RGBColor(255, 255, 255)

        box = slide.shapes.add_textbox(
            Inches(1.55),
            Inches(y + 0.06),
            Inches(10.65),
            Inches(max(0.48, row_height - 0.12)),
        )
        tf = box.text_frame
        tf.clear()
        tf.word_wrap = True
        tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
        tf.margin_left = tf.margin_right = Inches(0.04)
        tf.margin_top = tf.margin_bottom = Inches(0.02)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.text = item
        p.font.name = "Microsoft YaHei"
        p.font.size = Pt(font_size)
        p.font.color.rgb = RGBColor(30, 41, 59)


def add_visual_header(slide, title: str, subtitle: str | None = None):
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt

    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = RGBColor(247, 249, 252)
    title_box = slide.shapes.add_textbox(Inches(0.55), Inches(0.32), Inches(12.2), Inches(0.6))
    p = title_box.text_frame.paragraphs[0]
    p.text = title
    p.font.name = "Microsoft YaHei"
    p.font.bold = True
    p.font.size = Pt(27)
    p.font.color.rgb = RGBColor(31, 41, 55)
    if subtitle:
        sub = slide.shapes.add_textbox(Inches(0.58), Inches(0.92), Inches(11.8), Inches(0.36))
        sp = sub.text_frame.paragraphs[0]
        sp.text = subtitle
        sp.font.name = "Microsoft YaHei"
        sp.font.size = Pt(12)
        sp.font.color.rgb = RGBColor(100, 116, 139)


def add_card(slide, left, top, width, height, title: str, body: str, fill=(255, 255, 255)):
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_AUTO_SIZE
    from pptx.util import Inches, Pt

    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor(*fill)
    shape.line.color.rgb = RGBColor(221, 229, 242)
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    tf.margin_left = tf.margin_right = Inches(0.12)
    tf.margin_top = tf.margin_bottom = Inches(0.08)
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = "Microsoft YaHei"
    p.font.bold = True
    p.font.size = Pt(15)
    p.font.color.rgb = RGBColor(31, 41, 55)
    body_p = tf.add_paragraph()
    body_p.text = body
    body_p.font.name = "Microsoft YaHei"
    body_p.font.size = Pt(11.5)
    body_p.font.color.rgb = RGBColor(71, 85, 105)
    return shape


def add_flow_visual_slide(prs, package: dict[str, Any]):
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.util import Inches, Pt

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_visual_header(slide, f"{package['topic']}：从问题到方法", "用流程图建立整体理解，避免只背术语和公式。")
    steps = package.get("visual_flow") or ["学习需求", "核心概念", "关键方法", "典型例题", "实验实践", "测评反馈"]
    steps = steps[:6]
    colors = [(232, 241, 252), (239, 247, 243), (246, 242, 252), (255, 248, 232), (238, 246, 255), (242, 248, 244)]
    x = 0.65
    for index, item in enumerate(steps):
        add_card(slide, x, 2.25, 1.75, 1.2, f"Step {index + 1}", item, colors[index % len(colors)])
        if index < len(steps) - 1:
            arrow = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 1.77), Inches(2.58), Inches(0.45), Inches(0.35))
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = RGBColor(127, 179, 213)
            arrow.line.color.rgb = RGBColor(127, 179, 213)
        x += 2.05
    add_card(slide, 0.75, 4.35, 5.95, 1.3, "学习提示", package.get("intuition") or package.get("definition") or f"先理解{package['topic']}解决的问题，再进入例题和实践。", (255, 255, 255))
    add_card(slide, 6.95, 4.35, 5.55, 1.3, "常见痛点", "公式会背但不会用、例题能看懂但不会迁移、实验结果缺少解释。资源包会把讲解、练习、实验和反馈串成闭环。", (255, 255, 255))


def add_formula_visual_slide(prs, package: dict[str, Any]):
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN
    from pptx.util import Inches, Pt

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_visual_header(slide, "基本公式与符号含义", "公式单独成框展示，便于课堂讲解和复习朗读。")
    formulas = package.get("formulas") or [{"name": "核心结构", "formula": f"{package['topic']} = 概念 + 方法 + 例题 + 实践", "explain": "该主题暂无固定数学公式，重点掌握结构、步骤和应用条件。"}]
    top = 1.35
    for item in formulas[:4]:
        card = add_card(slide, 0.85, top, 11.4, 1.05, item.get("name", "公式"), item.get("explain", ""), (255, 255, 255))
        tf = card.text_frame
        p = tf.add_paragraph()
        p.text = item.get("formula", "")
        p.font.name = "Cambria Math"
        p.font.size = Pt(18)
        p.font.bold = True
        p.font.color.rgb = RGBColor(31, 41, 55)
        p.alignment = PP_ALIGN.CENTER
        top += 1.25


def add_table_visual_slide(prs, table: dict[str, Any], title_prefix: str = "关键表格"):
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN
    from pptx.util import Inches, Pt

    headers = table.get("headers") or []
    rows = table.get("rows") or []
    if not headers or not rows:
        return
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_visual_header(slide, f"{title_prefix}：{table.get('title', '知识对照')}", "用表格把易混概念、公式和应用场景放在一起比较。")
    row_count = min(len(rows), 7) + 1
    col_count = len(headers)
    shape = slide.shapes.add_table(row_count, col_count, Inches(0.65), Inches(1.35), Inches(12.0), Inches(4.8))
    ppt_table = shape.table
    for col, header in enumerate(headers):
        cell = ppt_table.cell(0, col)
        cell.text = str(header)
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor(232, 241, 252)
        cell.text_frame.paragraphs[0].font.bold = True
        cell.text_frame.paragraphs[0].font.name = "Microsoft YaHei"
        cell.text_frame.paragraphs[0].font.size = Pt(12)
        cell.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
    for row_index, row in enumerate(rows[:7], start=1):
        for col, value in enumerate(row[:col_count]):
            cell = ppt_table.cell(row_index, col)
            cell.text = str(value)
            cell.text_frame.word_wrap = True
            for paragraph in cell.text_frame.paragraphs:
                paragraph.font.name = "Microsoft YaHei"
                paragraph.font.size = Pt(10.5)
                paragraph.font.color.rgb = RGBColor(31, 41, 55)


def add_example_visual_slide(prs, package: dict[str, Any]):
    example = package.get("typical_example") or {}
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_visual_header(slide, f"典型例题：{example.get('title', package['topic'])}", "按“问题-方法-步骤-结论”拆解，帮助学生迁移到同类题。")
    add_card(slide, 0.75, 1.3, 5.7, 1.45, "题目", example.get("problem", f"围绕{package['topic']}完成一道典型例题。"), (255, 255, 255))
    solution = example.get("solution", "")
    if package["topic"] == "傅里叶变换":
        steps = [
            "Step 1：写出定义 X(jω)=∫x(t)e^{-jωt}dt",
            "Step 2：代入 x(t)=e^{-at}u(t)，积分区间变为 0 到 ∞",
            "Step 3：合并指数项 ∫_0^∞ e^{-(a+jω)t}dt",
            "Step 4：利用 a>0 得到 X(jω)=1/(a+jω)",
        ]
    else:
        steps = [part.strip() for part in re.split(r"[。；;]", solution) if part.strip()][:4] or [solution]
    top = 1.3
    for index, step in enumerate(steps[:4]):
        add_card(slide, 6.75, top, 5.55, 0.82, f"步骤 {index + 1}", step, (248, 250, 255))
        top += 0.98
    add_card(slide, 0.75, 3.05, 5.7, 2.25, "解析要点", solution or "先定位条件和目标，再选择公式、结构或实验流程，最后验证结果。", (248, 250, 255))


def add_application_visual_slide(prs, package: dict[str, Any]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_visual_header(slide, "应用场景与实践任务", "把知识点落到课程作业、实验报告和项目实践中。")
    apps = package.get("applications") or [f"{package['topic']}课程作业", "实验报告", "项目实践", "综合测评"]
    positions = [(0.75, 1.35), (4.85, 1.35), (8.95, 1.35), (0.75, 3.25), (4.85, 3.25), (8.95, 3.25)]
    for index, item in enumerate(apps[:6]):
        x, y = positions[index]
        add_card(slide, x, y, 3.45, 1.35, item, f"说明 {package['topic']} 在该场景中的作用、输入条件、输出结果和评价指标。", (255, 255, 255))
    add_card(slide, 0.75, 5.2, 11.65, 0.75, "实践任务", package.get("project", "完成一个与当前主题相关的课程实践任务，并提交过程、结果与反思。"), (239, 247, 243))


@router.post("/pptx")
def export_pptx(payload: ExportRequest):
    try:
        from pptx import Presentation
        from pptx.dml.color import RGBColor
        from pptx.enum.text import PP_ALIGN
        from pptx.util import Inches, Pt
    except Exception as exc:
        raise HTTPException(status_code=500, detail="缺少 python-pptx 依赖，请重新安装后端 requirements.txt") from exc

    package = build_learning_package(payload.title, payload.content)
    prs = Presentation()
    prs.core_properties.title = package["title"]
    prs.slide_width = 12192000
    prs.slide_height = 6858000

    cover = prs.slides.add_slide(prs.slide_layouts[6])
    cover.background.fill.solid()
    cover.background.fill.fore_color.rgb = RGBColor(15, 23, 42)
    title_box = cover.shapes.add_textbox(Inches(0.9), Inches(1.65), Inches(11.55), Inches(1.45))
    title_frame = title_box.text_frame
    title_frame.word_wrap = True
    title_p = title_frame.paragraphs[0]
    title_p.text = package["title"]
    title_p.alignment = PP_ALIGN.CENTER
    title_p.font.name = "Microsoft YaHei"
    title_p.font.bold = True
    title_p.font.color.rgb = RGBColor(255, 255, 255)
    title_p.font.size = Pt(34)
    meta_box = cover.shapes.add_textbox(Inches(2.2), Inches(3.35), Inches(8.95), Inches(1.8))
    meta_frame = meta_box.text_frame
    meta_frame.clear()
    meta_frame.word_wrap = True
    for index, text in enumerate([
        f"学习主题：{package['topic']}",
        f"适用对象：{package['target']}",
        f"生成时间：{package['generated_at']}  |  {package['system']}",
    ]):
        paragraph = meta_frame.paragraphs[0] if index == 0 else meta_frame.add_paragraph()
        paragraph.text = text
        paragraph.alignment = PP_ALIGN.CENTER
        paragraph.font.name = "Microsoft YaHei"
        paragraph.font.color.rgb = RGBColor(219, 234, 254)
        paragraph.font.size = Pt(16 if index < 2 else 12)

    add_flow_visual_slide(prs, package)
    add_formula_visual_slide(prs, package)
    for table in (package.get("tables") or [])[:2]:
        add_table_visual_slide(prs, table)
    add_example_visual_slide(prs, package)
    add_application_visual_slide(prs, package)

    cp = package["core_points"]
    graph = package.get("knowledge_graph") or {}
    graph_node_names = {node.get("id"): node.get("name") for node in graph.get("nodes", []) if isinstance(node, dict)}
    graph_bullets = [
        f"{graph_node_names.get(edge.get('source'), edge.get('source'))} → {graph_node_names.get(edge.get('target'), edge.get('target'))}：{edge.get('relation')}"
        for edge in (graph.get("edges") or [])[:8] if isinstance(edge, dict)
    ] or [graph.get("summary", f"{package['topic']}知识图谱用于展示前置、核心、易错和实践关系。")]
    graph_explanation_bullets = [
        f"{node.get('name')}：{node.get('description')}"
        for node in (graph.get("nodes") or [])
        if isinstance(node, dict) and node.get("id") != "center" and node.get("name") and node.get("description")
    ][:8]
    if not graph_explanation_bullets:
        graph_explanation_bullets = [f"{name}：{desc}" for name, desc in cp[:8]]
    definition_bullets = [
        f"主题定义：{package.get('definition') or package['topic'] + '是本次学习资源包的中心主题。'}",
        f"直观理解：{package.get('intuition') or '先理解问题背景，再掌握关键方法，最后通过例题和实践完成迁移。'}",
        "学习方式：按照“概念解释 → 公式/结构 → 例题 → 实验/实践 → 测评反馈”的顺序推进。",
    ]
    formula_bullets = [
        f"{item.get('name', '公式')}：{item.get('formula', '')}；{item.get('explain', '')}"
        for item in package.get("formulas", [])[:5]
    ] or [f"{package['topic']}暂无固定公式，重点掌握概念边界、方法步骤和实践验证。"]
    table_bullets = []
    for table in package.get("tables", [])[:2]:
        table_bullets.append(f"表格：{table.get('title', '关键表格')}")
        for row in table.get("rows", [])[:5]:
            table_bullets.append(" / ".join(str(cell) for cell in row))
    if not table_bullets:
        table_bullets = [f"围绕{package['topic']}建立“概念、作用、例题、易错点”对照表，辅助复习。"]
    property_bullets = package.get("properties", [])[:7] or [
        f"梳理{package['topic']}的关键步骤。",
        "把每一步对应到例题或实验任务。",
        "用错题归因检查概念是否真正掌握。",
    ]
    application_bullets = package.get("applications", [])[:7] or [
        f"课程作业中的{package['topic']}典型题。",
        "实验报告和项目实践中的迁移应用。",
        "综合测评后的路径调整。",
    ]
    flow_bullets = [" → ".join(package.get("visual_flow", [])[:6])] if package.get("visual_flow") else [
        "学习需求 → 知识讲解 → 例题练习 → 实验实践 → 测评反馈 → 路径调整"
    ]
    code_bullets = []
    if package.get("code"):
        code_lines = [line.strip() for line in package["code"].splitlines() if line.strip()]
        code_bullets = code_lines[:7]
    else:
        code_bullets = [package["experiment"], package["project"]]
    comparison_bullets = [f"{row[0]}：{row[1]}；作用：{row[2]}；提示：{row[3]}" for row in package["comparison"]]
    exercise_bullets = [f"选择题：{q} {answer}" for q, _, answer in package["choices"][:3]]
    exercise_bullets += [f"判断题：{q} 答案：{answer}。{analysis}" for q, answer, analysis in package["judges"]]
    exercise_bullets += [f"简答题：{q} {answer}" for q, answer in package["short_answers"][:1]]
    core_group_one = [f"{name}：{desc}" for name, desc in cp[:4]]
    core_group_two = [f"{name}：{desc}" for name, desc in cp[4:8]]
    if not core_group_two:
        core_group_two = graph_explanation_bullets[4:8] or property_bullets
    slides = [
        ("学习目标与先修要求", package["goals"][:6], f"围绕“{package['topic']}”明确本次需要真正理解和会用的知识。"),
        (f"{package['topic']}：定义与知识边界", definition_bullets, "先回答它是什么、解决什么问题、在什么条件下使用。"),
        ("学生画像与个性化需求", [f"{k}：{v}" for k, v in package["profile"].items()], "资源难度、表达方式和练习顺序均来自当前画像。"),
        ("知识图谱：关键关系", [graph.get("summary", f"围绕{package['topic']}建立知识图谱。"), *graph_bullets[:6]], "从前置知识、核心结构到应用与检测建立联系。"),
        ("知识点讲解（一）", core_group_one, "每个知识点给出定义、作用和理解重点，不只罗列名称。"),
        ("知识点讲解（二）", core_group_two, "继续解释关键性质、结构、方法和应用条件。"),
        ("核心性质与设计方法", property_bullets, "把公式、规则或设计流程落实到可执行步骤。"),
        ("易错点与概念辨析", package.get("pitfalls") or comparison_bullets, "结合反例说明常见混淆、适用条件和检查方法。"),
        ("小练习与答案解析", exercise_bullets, "练习覆盖概念、方法、计算或实验分析，并给出答案依据。"),
        ("学习路径与检测要求", [f"{name}：{goal}；{duration}；要求 {mastery}" for name, goal, _, _, duration, mastery in package["path"]], "按照知识依赖关系逐步推进，而不是重复生成空泛计划。"),
        ("学习效果评估与下一步建议", [*[f"{k}：{v}" for k, v in package["evaluation"].items()], *package["advice"][:3]], "测评结果用于定位薄弱知识点并调整后续学习顺序。"),
    ]
    for title, bullets, subtitle in slides:
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        add_bullets(slide, title, bullets[:7], subtitle)

    path, filename = write_file(package["title"], ".pptx", b"")
    prs.save(path)
    return response_payload("PPTX 导出成功", path, filename)


@router.post("/pdf")
def export_pdf(payload: ExportRequest):
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.enums import TA_CENTER
        from reportlab.lib.units import mm
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.cidfonts import UnicodeCIDFont
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.platypus import KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
        from xml.sax.saxutils import escape
    except Exception as exc:
        raise HTTPException(status_code=500, detail="缺少 reportlab 依赖，请重新安装后端 requirements.txt") from exc

    package = build_learning_package(payload.title, payload.content)
    path, filename = write_file(package["title"], ".pdf", b"")

    font_name = "EduAgent-CN"
    yahei_path = Path("C:/Windows/Fonts/msyh.ttc")
    try:
        if yahei_path.exists():
            pdfmetrics.registerFont(TTFont(font_name, str(yahei_path), subfontIndex=0))
        else:
            raise FileNotFoundError
    except Exception:
        font_name = "STSong-Light"
        try:
            pdfmetrics.registerFont(UnicodeCIDFont(font_name))
        except Exception:
            font_name = "Helvetica"

    base_styles = getSampleStyleSheet()
    title_style = ParagraphStyle("EduTitle", parent=base_styles["Title"], fontName=font_name, fontSize=24, leading=34, textColor=colors.HexColor("#172033"), alignment=TA_CENTER, spaceAfter=8 * mm)
    subtitle_style = ParagraphStyle("EduSubtitle", parent=base_styles["BodyText"], fontName=font_name, fontSize=11, leading=18, textColor=colors.HexColor("#526077"), alignment=TA_CENTER)
    h1 = ParagraphStyle("EduH1", parent=base_styles["Heading1"], fontName=font_name, fontSize=17, leading=24, textColor=colors.HexColor("#274690"), spaceBefore=4 * mm, spaceAfter=3 * mm)
    h2 = ParagraphStyle("EduH2", parent=base_styles["Heading2"], fontName=font_name, fontSize=13, leading=19, textColor=colors.HexColor("#1F2937"), spaceBefore=2 * mm, spaceAfter=1.5 * mm)
    body = ParagraphStyle("EduBody", parent=base_styles["BodyText"], fontName=font_name, fontSize=10.5, leading=17, textColor=colors.HexColor("#334155"), spaceAfter=2 * mm)
    bullet = ParagraphStyle("EduBullet", parent=body, leftIndent=5 * mm, firstLineIndent=-3 * mm, spaceAfter=1.5 * mm)
    formula_style = ParagraphStyle("EduFormula", parent=body, fontName=font_name, fontSize=12, leading=19, textColor=colors.HexColor("#172033"), alignment=TA_CENTER, spaceAfter=0)
    small = ParagraphStyle("EduSmall", parent=body, fontSize=8.5, leading=13, textColor=colors.HexColor("#64748B"))

    def p(value: Any, style=body):
        return Paragraph(escape(clean_export_text(value, 1200)), style)

    def bullet_items(values: Any):
        return [Paragraph(f"· {escape(clean_export_text(item, 300))}", bullet) for item in as_text_list(values, [])]

    def styled_table(rows: list[list[Any]], widths=None, header=True):
        converted = [[p(cell, small if len(rows) > 5 else body) for cell in row] for row in rows]
        table = Table(converted, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
        commands = [
            ("FONTNAME", (0, 0), (-1, -1), font_name),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DDE5F2")),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("ROWBACKGROUNDS", (0, 1 if header else 0), (-1, -1), [colors.white, colors.HexColor("#F7F9FC")]),
        ]
        if header:
            commands.extend([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8F1FC")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1F3A68")),
            ])
        table.setStyle(TableStyle(commands))
        return table

    def page_footer(pdf_canvas, doc):
        pdf_canvas.saveState()
        pdf_canvas.setFont(font_name, 8)
        pdf_canvas.setFillColor(colors.HexColor("#7A879B"))
        pdf_canvas.drawString(18 * mm, 10 * mm, package["system"])
        pdf_canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"第 {doc.page} 页")
        pdf_canvas.restoreState()

    doc = SimpleDocTemplate(str(path), pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm, topMargin=17 * mm, bottomMargin=18 * mm, title=package["title"], author=package["system"])
    story = [
        Spacer(1, 35 * mm),
        p(package["title"], title_style),
        p(f"学习主题：{package['topic']}", subtitle_style),
        p(f"适用对象：{package['target']}", subtitle_style),
        p(f"生成时间：{package['generated_at']}", subtitle_style),
        Spacer(1, 10 * mm),
        p(package.get("summary"), subtitle_style),
        PageBreak(),
        p("学习目标与学情画像", h1),
        *bullet_items(package["goals"]),
        Spacer(1, 3 * mm),
        styled_table([["画像维度", "当前信息"], *[[key, value] for key, value in package["profile"].items()]], [38 * mm, 117 * mm]),
        PageBreak(),
        p(f"{package['topic']}知识讲解", h1),
        p("主题定义", h2),
        p(package.get("definition") or f"{package['topic']}的基本概念与知识边界。"),
        p("直观理解", h2),
        p(package.get("intuition") or f"从问题背景、关键方法、典型例题和实践验证四个层面理解{package['topic']}。"),
    ]

    if package.get("formulas"):
        story.append(p("核心公式或结构", h2))
        formula_rows = [["名称", "公式 / 结构", "含义与适用条件"]]
        for item in package["formulas"][:6]:
            formula_rows.append([item.get("name", "公式"), item.get("formula", ""), item.get("explain", "")])
        story.append(styled_table(formula_rows, [30 * mm, 55 * mm, 70 * mm]))

    for table_data in package.get("tables", [])[:2]:
        headers = table_data.get("headers") or []
        rows = table_data.get("rows") or []
        if headers and rows:
            story.extend([p(table_data.get("title", "知识对照表"), h2), styled_table([headers, *rows[:8]])])

    story.extend([PageBreak(), p("核心知识点逐项讲解", h1)])
    for name, description in package["core_points"]:
        story.append(KeepTogether([p(name, h2), p(description)]))

    story.extend([
        PageBreak(),
        p("典型例题与练习解析", h1),
        p(package["typical_example"].get("title", "典型例题"), h2),
        p(f"题目：{package['typical_example'].get('problem', '')}"),
        p(f"解析：{package['typical_example'].get('solution', '')}"),
        p("选择题", h2),
    ])
    for question, options, answer in package["choices"][:3]:
        story.extend([p(f"题目：{question}"), p(f"选项：{options}", small), p(answer, small)])
    story.append(p("简答与分析题", h2))
    for question, answer in package["short_answers"][:2]:
        story.extend([p(f"题目：{question}"), p(answer, small)])

    story.extend([
        PageBreak(),
        p("实验实践、易错点与后续建议", h1),
        p("实验 / 实操任务", h2),
        p(package["experiment"]),
        p("实践项目", h2),
        p(package["project"]),
        p("常见易错点", h2),
        *bullet_items(package.get("pitfalls") or ["先判断适用条件，再选择公式、结构或操作步骤。"]),
        p("应用场景", h2),
        *bullet_items(package.get("applications")),
        p("学习建议", h2),
        *bullet_items(package["advice"]),
        p("参考来源", h2),
        *bullet_items(package["sources"]),
    ])

    doc.build(story, onFirstPage=page_footer, onLaterPages=page_footer)
    return response_payload("PDF 导出成功", path, filename)


@router.get("/download/{filename}")
def download(filename: str):
    safe = Path(filename).name
    path = EXPORT_DIR / safe
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="导出文件不存在")
    return FileResponse(path, filename=safe)
