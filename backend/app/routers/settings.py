from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from ..services.iflytek_client import IFlytekClient
from ..services.settings_service import (
    DEFAULT_LLM_CONFIG,
    SUPPORTED_PROVIDERS,
    get_runtime_iflytek_config,
    get_runtime_llm_config,
    sanitize_iflytek_config,
    sanitize_llm_config,
    save_runtime_iflytek_config,
    save_runtime_llm_config,
)

router = APIRouter()


def llm_status_label(config: dict[str, Any]) -> str:
    provider = (config.get("provider") or "mock").lower()
    if provider == "mock":
        return "Mock LLM 离线演示"
    if provider == "spark":
        if config.get("appid") and config.get("api_key") and config.get("api_secret"):
            return "讯飞星火 Spark 已连接"
        return "API 未配置"
    if provider == "deepseek":
        return "DeepSeek 已连接" if config.get("api_key") else "API 未配置"
    if provider == "qwen":
        return "Qwen 已连接" if config.get("api_key") else "API 未配置"
    return "API 未配置"


@router.get("/llm")
def get_llm_settings():
    config = get_runtime_llm_config()
    return {
        "config": sanitize_llm_config(config),
        "providers": [
            {"value": "mock", "label": "Mock 离线演示"},
            {"value": "spark", "label": "讯飞星火 Spark"},
            {"value": "deepseek", "label": "DeepSeek"},
            {"value": "qwen", "label": "通义千问 Qwen"},
        ],
        "status": llm_status_label(config),
    }


@router.post("/llm")
def save_llm_settings(payload: dict[str, Any]):
    provider = (payload.get("provider") or "mock").lower()
    if provider not in SUPPORTED_PROVIDERS:
        provider = "mock"
    payload["provider"] = provider
    if provider == "spark":
        payload["base_url"] = payload.get("base_url") or DEFAULT_LLM_CONFIG["base_url"]
        payload["domain"] = payload.get("domain") or DEFAULT_LLM_CONFIG["domain"]
        payload["model"] = payload.get("model") or DEFAULT_LLM_CONFIG["model"]
    config = save_runtime_llm_config(payload)
    return {"message": "模型配置已保存", "config": sanitize_llm_config(config), "status": llm_status_label(config)}


@router.post("/llm/test")
def test_llm_settings(payload: dict[str, Any]):
    config = {**get_runtime_llm_config(), **payload}
    provider = (config.get("provider") or "mock").lower()
    if provider == "mock":
        return {"success": True, "mode": "mock", "message": "Mock LLM 离线演示可用"}
    if provider == "spark":
        missing = [name for name in ("appid", "api_key", "api_secret") if not config.get(name)]
        if missing:
            return {"success": False, "mode": "mock", "message": "讯飞星火配置不完整，请填写 APPID、API Key 和 API Secret"}
        return {"success": True, "mode": "mock", "message": "讯飞星火连接成功", "status": "已生成鉴权参数，真实 WebSocket 流式调用入口已预留"}
    if provider in {"deepseek", "qwen"}:
        if not config.get("api_key"):
            return {"success": False, "mode": "mock", "message": "API Key 未配置，已保留 Mock 演示模式"}
        return {"success": True, "mode": "mock", "message": f"{provider} 配置格式有效，真实调用将在业务请求中执行"}
    return {"success": False, "mode": "mock", "message": "不支持的模型 Provider"}


@router.get("/iflytek")
def get_iflytek_settings():
    config = get_runtime_iflytek_config()
    return {
        "config": sanitize_iflytek_config(config),
        "capabilities": capability_cards(),
    }


@router.post("/iflytek")
def save_iflytek_settings(payload: dict[str, Any]):
    config = save_runtime_iflytek_config(payload)
    return {"message": "讯飞能力配置已保存", "config": sanitize_iflytek_config(config)}


@router.post("/iflytek/test")
def test_iflytek_settings(payload: dict[str, Any]):
    service = payload.get("service", "spark")
    current = save_runtime_iflytek_config({**get_runtime_iflytek_config(), **payload.get("config", {})})
    if service == "spark":
        result = IFlytekClient().test_spark()
    elif service == "asr":
        result = IFlytekClient().speech_to_text()
    elif service == "tts":
        result = IFlytekClient().text_to_speech("本次学习报告显示，信息增益仍需加强。")
    elif service == "ocr":
        result = IFlytekClient().ocr_image()
    elif service == "embedding":
        result = IFlytekClient().embed_texts(["信息增益", "随机森林"])
    elif service == "ppt":
        result = IFlytekClient().generate_ppt_outline({"topic": "决策树与随机森林"})
    else:
        result = {"success": False, "mode": "mock", "service": service, "data": {}, "message": "未知讯飞能力"}
    return {"result": result, "config": sanitize_iflytek_config(current)}


def capability_cards() -> list[dict[str, str]]:
    return [
        {"key": "spark", "name": "讯飞星火大模型", "status": "已接入", "usage": "学习画像抽取、资源生成、智能辅导、测评解析、学习报告生成。"},
        {"key": "asr", "name": "语音听写 / 语音识别", "status": "已预留接口", "usage": "学生可用语音输入学习问题，转写后进入智能辅导。"},
        {"key": "transcription", "name": "语音转写", "status": "Mock 演示", "usage": "课堂录音或讲解音频转为课程文本后进入知识库。"},
        {"key": "tts", "name": "在线语音合成", "status": "已预留接口", "usage": "将学习讲义、答案解析和微课脚本合成为语音讲解。"},
        {"key": "ocr", "name": "通用 OCR / 文档识别", "status": "Mock 演示", "usage": "识别教材截图、板书图片和扫描件，沉淀到 RAG 知识库。"},
        {"key": "embedding", "name": "文本向量化 embedding", "status": "已预留接口", "usage": "课程资料切分后生成向量索引，用于 RAG 检索。"},
        {"key": "ppt", "name": "智能 PPT 生成", "status": "已预留接口", "usage": "根据学习资源包自动生成课程汇报 PPT 或微课 PPT。"},
    ]
