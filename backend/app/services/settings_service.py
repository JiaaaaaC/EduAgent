from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from ..config import RUNTIME_IFLYTEK_CONFIG, RUNTIME_LLM_CONFIG, get_settings


SUPPORTED_PROVIDERS = {"mock", "spark", "deepseek", "qwen"}

DEFAULT_LLM_CONFIG: dict[str, Any] = {
    "provider": "mock",
    "appid": "",
    "api_key": "",
    "api_secret": "",
    "base_url": "wss://spark-api.xf-yun.com/v4.0/chat",
    "domain": "4.0Ultra",
    "model": "spark-ultra",
}

DEFAULT_IFLYTEK_CONFIG: dict[str, Any] = {
    "appid": "",
    "api_key": "",
    "api_secret": "",
    "enabled_services": {
        "spark": True,
        "asr": False,
        "tts": False,
        "ocr": False,
        "embedding": False,
        "ppt": False,
    },
}


def read_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        return deepcopy(default)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {**deepcopy(default), **data}
    except Exception:
        return deepcopy(default)


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def mask_secret(value: str | None) -> str:
    if not value:
        return ""
    if len(value) <= 8:
        return value[:2] + "***"
    return value[:4] + "***" + value[-4:]


def sanitize_llm_config(config: dict[str, Any]) -> dict[str, Any]:
    data = {**DEFAULT_LLM_CONFIG, **config}
    return {
        "provider": data.get("provider", "mock"),
        "appid": mask_secret(data.get("appid")),
        "api_key": mask_secret(data.get("api_key")),
        "api_secret": mask_secret(data.get("api_secret")),
        "base_url": data.get("base_url") or "",
        "domain": data.get("domain") or "",
        "model": data.get("model") or "",
        "has_appid": bool(data.get("appid")),
        "has_api_key": bool(data.get("api_key")),
        "has_api_secret": bool(data.get("api_secret")),
    }


def sanitize_iflytek_config(config: dict[str, Any]) -> dict[str, Any]:
    data = {**DEFAULT_IFLYTEK_CONFIG, **config}
    return {
        "appid": mask_secret(data.get("appid")),
        "api_key": mask_secret(data.get("api_key")),
        "api_secret": mask_secret(data.get("api_secret")),
        "has_appid": bool(data.get("appid")),
        "has_api_key": bool(data.get("api_key")),
        "has_api_secret": bool(data.get("api_secret")),
        "enabled_services": data.get("enabled_services", DEFAULT_IFLYTEK_CONFIG["enabled_services"]),
    }


def env_llm_config() -> dict[str, Any]:
    settings = get_settings()
    provider = (settings.llm_provider or "mock").lower()
    base = deepcopy(DEFAULT_LLM_CONFIG)
    base["provider"] = provider if provider in SUPPORTED_PROVIDERS else "mock"
    base["api_key"] = settings.llm_api_key or ""
    base["base_url"] = settings.llm_base_url or ""
    base["model"] = settings.llm_model or ""

    if base["provider"] == "spark":
        base["appid"] = settings.xfyun_appid or ""
        base["api_key"] = settings.xfyun_api_key or base["api_key"]
        base["api_secret"] = settings.xfyun_api_secret or ""
        base["base_url"] = settings.xfyun_spark_url or base["base_url"] or DEFAULT_LLM_CONFIG["base_url"]
        base["domain"] = settings.xfyun_spark_domain or DEFAULT_LLM_CONFIG["domain"]
        base["model"] = settings.llm_model or DEFAULT_LLM_CONFIG["model"]
    elif base["provider"] == "deepseek":
        base["api_key"] = settings.deepseek_api_key or base["api_key"]
        base["base_url"] = base["base_url"] or "https://api.deepseek.com/v1"
        base["model"] = base["model"] or "deepseek-chat"
    elif base["provider"] == "qwen":
        base["api_key"] = settings.qwen_api_key or base["api_key"]
        base["base_url"] = base["base_url"] or "https://dashscope.aliyuncs.com/compatible-mode/v1"
        base["model"] = base["model"] or "qwen-plus"

    return base


def get_runtime_llm_config() -> dict[str, Any]:
    runtime = read_json(RUNTIME_LLM_CONFIG, {})
    if runtime:
        merged = {**DEFAULT_LLM_CONFIG, **runtime}
    else:
        merged = env_llm_config()
    provider = (merged.get("provider") or "mock").lower()
    merged["provider"] = provider if provider in SUPPORTED_PROVIDERS else "mock"
    if merged["provider"] == "spark":
        merged["base_url"] = merged.get("base_url") or DEFAULT_LLM_CONFIG["base_url"]
        merged["domain"] = merged.get("domain") or DEFAULT_LLM_CONFIG["domain"]
        merged["model"] = merged.get("model") or DEFAULT_LLM_CONFIG["model"]
    return merged


def save_runtime_llm_config(payload: dict[str, Any]) -> dict[str, Any]:
    config = {**get_runtime_llm_config(), **payload}
    provider = (config.get("provider") or "mock").lower()
    config["provider"] = provider if provider in SUPPORTED_PROVIDERS else "mock"
    if config["provider"] == "spark":
        config["base_url"] = config.get("base_url") or DEFAULT_LLM_CONFIG["base_url"]
        config["domain"] = config.get("domain") or DEFAULT_LLM_CONFIG["domain"]
        config["model"] = config.get("model") or DEFAULT_LLM_CONFIG["model"]
    write_json(RUNTIME_LLM_CONFIG, config)
    return config


def get_runtime_iflytek_config() -> dict[str, Any]:
    data = read_json(RUNTIME_IFLYTEK_CONFIG, DEFAULT_IFLYTEK_CONFIG)
    llm = get_runtime_llm_config()
    for key in ("appid", "api_key", "api_secret"):
        data[key] = data.get(key) or llm.get(key, "")
    data["enabled_services"] = {
        **DEFAULT_IFLYTEK_CONFIG["enabled_services"],
        **(data.get("enabled_services") or {}),
    }
    return data


def save_runtime_iflytek_config(payload: dict[str, Any]) -> dict[str, Any]:
    config = {**get_runtime_iflytek_config(), **payload}
    config["enabled_services"] = {
        **DEFAULT_IFLYTEK_CONFIG["enabled_services"],
        **(payload.get("enabled_services") or config.get("enabled_services") or {}),
    }
    write_json(RUNTIME_IFLYTEK_CONFIG, config)
    return config
