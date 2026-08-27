from __future__ import annotations

import re
from typing import Any

from ..rag.knowledge_base import search_knowledge
from .llm_client import get_llm_client
from .profile_service import ensure_profile
from .session_service import read_session, update_session
from .topic_service import build_content_pack, infer_topic


ROLE_NAMES = {
    "explainer": "讲解导师",
    "examiner": "质疑考官",
    "analyst": "错题分析师",
    "planner": "学习规划师",
    "companion": "心理陪伴师",
}


def detect_question_type(question: str) -> str:
    text = question.lower()
    if any(word in question for word in ["区别", "不同", "对比", "相比"]):
        return "compare"
    if any(word in question for word in ["公式", "推导", "证明", "怎么算", "怎么求", "求"]):
        return "formula"
    if any(word in question for word in ["代码", "python", "实验", "仿真", "实现", "怎么做"]):
        return "experiment"
    if any(word in question for word in ["错", "为什么错", "错题", "诊断"]):
        return "diagnosis"
    if any(word in question for word in ["为什么", "原理"]):
        return "why"
    if any(word in question for word in ["是什么", "什么是", "概念"]):
        return "concept"
    if "laplace" in text or "拉普拉斯" in question:
        return "compare"
    return "concept"


def table(headers: list[str], rows: list[list[str]]) -> str:
    return "\n".join([
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
        *["| " + " | ".join(row) + " |" for row in rows],
    ])


def first_formula(content: dict[str, Any]) -> str:
    formulas = content.get("formulas") or []
    if not formulas:
        return "本主题更侧重概念结构和方法步骤，建议把关键步骤写成可复查清单。"
    return "\n".join([f"- **{item.get('name')}**：`{item.get('formula')}`。{item.get('explain')}" for item in formulas[:3]])


def answer_compare(topic: str, question: str, content: dict[str, Any]) -> str:
    if "傅里叶" in question and "拉普拉斯" in question:
        rows = [
            ["变量形式", "通常在虚轴上使用 jω", "使用复变量 s=σ+jω"],
            ["关注重点", "频率成分、幅度谱、相位谱", "收敛域、稳定性、暂态过程"],
            ["收敛条件", "要求信号满足一定可积或广义函数条件", "通过收敛域描述更广的信号范围"],
            ["典型应用", "频谱分析、滤波、通信调制", "系统稳定性、控制系统、微分方程求解"],
            ["关系", "可看作拉普拉斯变换在虚轴上的特殊情况", "比傅里叶变换保留更多收敛信息"],
        ]
        return f"""### 直接回答
傅里叶变换和拉普拉斯变换都把时域信号转换到变换域，但傅里叶变换主要观察信号由哪些频率成分组成，拉普拉斯变换还引入实部 σ，用来分析收敛性、稳定性和暂态过程。

{table(["维度", "傅里叶变换", "拉普拉斯变换"], rows)}

### 例子
对 `e^(-at)u(t)`，傅里叶变换得到 `1/(a+jω)`；拉普拉斯变换得到 `1/(s+a)`，并且会说明收敛域 `Re(s)>-a`。

### 什么时候用
- 做频谱、滤波、通信调制分析时，优先用傅里叶变换。
- 做系统稳定性、暂态过程、微分方程求解时，优先用拉普拉斯变换。

### 小练习
试说明为什么“傅里叶变换可以看作拉普拉斯变换在虚轴上的特殊情况”需要满足收敛条件。"""

    rows = [
        ["核心对象", topic, "相近概念或方法"],
        ["学习重点", "定义、条件、公式或结构", "适用场景和边界"],
        ["易错点", "只背结论，不看适用条件", "把两个概念的输入输出关系混淆"],
    ]
    return f"""### 直接回答
这个问题的关键不是记住两个名词，而是看它们解决的问题、输入输出、适用条件和典型例题是否不同。

{table(["维度", "当前主题", "对比对象"], rows)}

### 结合 {topic}
{content.get("definition", "")}

### 小练习
请用“解决什么问题、怎么做、什么时候不用”三个角度，重新比较这两个概念。"""


def answer_formula(topic: str, question: str, content: dict[str, Any]) -> str:
    example = content.get("example") or {}
    return f"""### 先回答问题
如果题目问的是公式、推导或“怎么求”，不要先背结论，建议按“写定义 → 代入条件 → 化简计算 → 检查适用条件”四步完成。

### 关键公式
{first_formula(content)}

### 典型例题
**题目**：{example.get("problem", f"给定一个与{topic}有关的典型任务，写出求解步骤。")}

**推导/解析**：{example.get("solution", "先明确变量和条件，再代入核心公式或方法步骤，最后解释结果含义。")}

### 易错提醒
- 公式中的变量含义要写清楚。
- 不能忽略适用条件、收敛条件或边界条件。
- 计算题要写出中间步骤，便于定位错误。"""


def answer_experiment(topic: str, question: str, content: dict[str, Any]) -> str:
    experiment = content.get("experiment") or {}
    code = content.get("code") or ""
    code_block = f"\n```python\n{code}\n```" if code else ""
    return f"""### 先回答问题
这个问题属于实验/实践类。建议先明确输入、操作步骤、输出结果和评价指标，再解释结果为什么能验证 {topic}。

### 实验任务
{experiment.get("content", f"围绕{topic}完成一个可复现实验或实践任务，并记录输入、过程、输出和结论。")}

### 可参考代码或操作骨架
{code_block or "- 写出实验环境\n- 准备输入数据或条件\n- 按步骤执行\n- 记录结果并解释现象"}

### 结果分析
实验报告中至少要回答：结果是否符合预期？如果不符合，是概念、步骤、参数还是数据的问题？"""


def answer_concept(topic: str, question: str, content: dict[str, Any]) -> str:
    core = content.get("core_points") or []
    core_text = "\n".join([f"- **{name}**：{desc}" for name, desc in core[:4]]) if core else content.get("definition", "")
    return f"""### 先回答问题
{content.get("definition", f'{topic} 是当前学习主题的核心概念。')}

### 通俗解释
{content.get("intuition", f'可以把 {topic} 理解为一套把问题拆成概念、方法、例题和实践任务的学习框架。')}

### 关键知识点
{core_text}

### 例子
{(content.get("example") or {}).get("problem", f'请找一个与 {topic} 有关的例题，并说明用到了哪些关键知识点。')}

### 小练习
{(content.get("exercises") or [{}])[0].get("question", f'用自己的话解释 {topic} 的核心思想。')}"""


def role_wrap(role: str, topic: str, body: str, weak_points: list[str]) -> str:
    role_name = ROLE_NAMES.get(role, "讲解导师")
    weak = "、".join(weak_points[:3]) if weak_points else topic
    if role == "examiner":
        return f"""## {role_name}
我先不给你完整结论，而是用追问帮助你检查理解：

1. 你能不能用一句话说明这个问题问的核心对象？
2. 这里最容易混淆的条件是什么？
3. 如果换一个例题，你还能判断该用哪个公式或方法吗？

下面是必要提示：

{body}

### 追问
请你再回答：这个问题和“{weak}”之间有什么关系？"""
    if role == "analyst":
        return f"""## {role_name}
先定位错误来源，再补救。

### 可能错因
- 概念边界不清：{weak}
- 公式或步骤只记结论，没有写出适用条件。
- 例题迁移时没有检查输入输出关系。

{body}

### 补救任务
针对最薄弱的一个知识点，补做 2 道同类题，并写出错因。"""
    if role == "planner":
        return f"""## {role_name}
我会先给简洁解答，再安排学习动作。

{body}

### 下一步计划
1. 10 分钟复盘概念和公式。
2. 20 分钟完成例题。
3. 15 分钟做专项练习。
4. 根据正确率决定是否进入综合任务。"""
    if role == "companion":
        return f"""## {role_name}
这个问题本身有一定抽象性，先不要急着一次全部掌握。我们把它拆成一个小台阶。

{body}

### 鼓励反馈
你现在只需要先抓住核心差异或核心公式，再用一个例题验证。能说清楚“为什么这样做”，就已经进入真正理解了。"""
    return f"## {role_name}\n{body}"


def mock_answer(mode: str, topic: str, question: str, weak_points: list[str], role: str = "explainer", multi_agent: bool = False) -> str:
    blueprint = infer_topic(topic)
    content = build_content_pack(topic, blueprint)
    weak = weak_points or blueprint["weak_points"]
    qtype = detect_question_type(question)

    if mode == "socratic" and role == "explainer":
        role = "examiner"
    if mode == "diagnosis" and role == "explainer":
        role = "analyst"

    if qtype == "compare":
        body = answer_compare(topic, question, content)
    elif qtype == "formula":
        body = answer_formula(topic, question, content)
    elif qtype == "experiment":
        body = answer_experiment(topic, question, content)
    elif qtype == "diagnosis":
        body = role_wrap("analyst", topic, answer_concept(topic, question, content), weak)
        return body
    else:
        body = answer_concept(topic, question, content)

    if multi_agent:
        return "\n\n".join([
            role_wrap("explainer", topic, body, weak),
            role_wrap("examiner", topic, body, weak),
            role_wrap("analyst", topic, body, weak),
        ])
    return role_wrap(role, topic, body, weak)


async def answer_question(
    user_id: str,
    question: str,
    mode: str,
    stage: str,
    agent_role: str = "explainer",
    multi_agent: bool = False,
) -> dict[str, Any]:
    profile = ensure_profile(user_id)["profile"]
    session = read_session()
    topic = session.get("topic") or profile.get("topic") or stage
    docs = search_knowledge(f"{question} {topic} {stage}", top_k=4)
    sources = [f"{doc['source']}：{doc['title']}" for doc in docs] or ["当前知识库依据不足"]
    fallback = mock_answer(mode, topic, question, profile.get("weak_points", []), agent_role, multi_agent)

    messages = [
        {
            "role": "system",
            "content": (
                "你是高校课程智能助教。请先直接回答学生问题，再补充例题、练习和学习建议。"
                "不要把学习路径放在回答开头。根据学生画像、课程知识库和薄弱点个性化表达。"
            ),
        },
        {
            "role": "user",
            "content": (
                f"学生画像：{profile}\n当前主题：{topic}\n当前阶段：{stage}\n"
                f"问题：{question}\n辅导模式：{mode}\n智能体角色：{ROLE_NAMES.get(agent_role, agent_role)}\n"
                f"参考来源：{sources}"
            ),
        },
    ]
    llm_result = await get_llm_client().chat_stream_result(messages, fallback=fallback)
    risk = ""
    if not docs:
        risk = "当前知识库依据不足，以下内容包含离线推理结果，建议结合教材或教师意见复核。"
    if llm_result.error:
        risk = f"真实模型调用失败，已切换到离线演示模式。{risk}".strip()

    history = session.get("chat_history", [])
    history.append({"question": question, "mode": mode, "agent_role": agent_role, "topic": topic, "answer": llm_result.text[:500]})
    update_session(chat_history=history[-30:])
    return {
        "answer": llm_result.text,
        "mode": mode,
        "agent_role": agent_role,
        "multi_agent": multi_agent,
        "stage": stage,
        "sources": sources,
        "personalization": f"已结合画像：{profile.get('foundation_level')}基础，偏好{profile.get('learning_style')}，薄弱点为{'、'.join(profile.get('weak_points', []))}。",
        "confidence": 0.9 if docs else 0.62,
        "topic": topic,
        "recommended_exercise": f"围绕“{question[:18]}”补做 1 道解释题和 1 道应用题。",
        "next_step": f"如果仍不理解，建议回到 {topic} 的核心公式/结构节点，再做一道典型例题。",
        "risk_note": risk,
        "llm_provider": llm_result.provider,
        "used_mock": llm_result.used_mock,
    }


async def answer_question_stream(
    user_id: str,
    question: str,
    mode: str,
    stage: str,
    agent_role: str = "explainer",
    multi_agent: bool = False,
):
    profile = ensure_profile(user_id)["profile"]
    session = read_session()
    topic = session.get("topic") or profile.get("topic") or stage
    docs = search_knowledge(f"{question} {topic} {stage}", top_k=4)
    sources = [f"{doc['source']}：{doc['title']}" for doc in docs] or ["当前知识库依据不足"]
    fallback = mock_answer(mode, topic, question, profile.get("weak_points", []), agent_role, multi_agent)
    messages = [
        {
            "role": "system",
            "content": (
                "你是高校课程智能助教。请先直接回答学生问题，再补充例题、练习和学习建议。"
                "不要把学习路径放在回答开头。"
            ),
        },
        {
            "role": "user",
            "content": (
                f"学生画像：{profile}\n当前主题：{topic}\n当前阶段：{stage}\n"
                f"问题：{question}\n辅导模式：{mode}\n智能体角色：{ROLE_NAMES.get(agent_role, agent_role)}\n"
                f"参考来源：{sources}"
            ),
        },
    ]
    yield {"event": "status", "data": {"message": "正在调用模型并流式生成回答..."}}
    answer_parts: list[str] = []
    async for chunk in get_llm_client().chat_stream(messages, fallback=fallback):
        answer_parts.append(chunk)
        yield {"event": "chunk", "data": {"text": chunk}}
    answer = "".join(answer_parts) or fallback
    history = session.get("chat_history", [])
    history.append({"question": question, "mode": mode, "agent_role": agent_role, "topic": topic, "answer": answer[:500]})
    update_session(chat_history=history[-30:])
    yield {
        "event": "done",
        "data": {
            "mode": mode,
            "agent_role": agent_role,
            "multi_agent": multi_agent,
            "stage": stage,
            "sources": sources,
            "personalization": f"已结合当前主题“{topic}”、画像和知识库片段生成回答。",
            "confidence": 0.9 if docs else 0.62,
            "topic": topic,
            "recommended_exercise": f"围绕“{question[:18]}”补做 1 道解释题和 1 道应用题。",
            "next_step": f"如果仍不理解，建议回到 {topic} 的核心概念或公式节点，再做一道典型例题。",
            "risk_note": "" if docs else "当前知识库依据不足，已结合离线模板和模型回答。",
            "llm_provider": get_llm_client().provider,
            "used_mock": get_llm_client().provider == "mock",
        },
    }
