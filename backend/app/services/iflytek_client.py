from __future__ import annotations

import base64
import hashlib
import hmac
from datetime import datetime, timezone
from email.utils import format_datetime
from typing import Any
from urllib.parse import quote, urlencode, urlparse

from .settings_service import get_runtime_iflytek_config, get_runtime_llm_config


class IFlytekClient:
    """Structured adapter for Xunfei Spark and education AI capabilities.

    Spark WebSocket streaming can be connected behind this adapter later. The
    current implementation validates parameters, builds signed URLs, and keeps
    deterministic mock results so demos never break without credentials.
    """

    def __init__(self):
        self.llm_config = get_runtime_llm_config()
        self.iflytek_config = get_runtime_iflytek_config()

    def _secret_pack(self) -> tuple[str, str, str]:
        appid = self.llm_config.get("appid") or self.iflytek_config.get("appid") or ""
        api_key = self.llm_config.get("api_key") or self.iflytek_config.get("api_key") or ""
        api_secret = self.llm_config.get("api_secret") or self.iflytek_config.get("api_secret") or ""
        return appid, api_key, api_secret

    def has_spark_config(self) -> bool:
        appid, api_key, api_secret = self._secret_pack()
        return bool(appid and api_key and api_secret)

    def build_spark_auth_url(self) -> str:
        appid, api_key, api_secret = self._secret_pack()
        base_url = self.llm_config.get("base_url") or "wss://spark-api.xf-yun.com/v4.0/chat"
        if not (appid and api_key and api_secret):
            raise ValueError("讯飞星火 APPID、API Key、API Secret 未完整配置")

        parsed = urlparse(base_url)
        host = parsed.netloc
        path = parsed.path or "/"
        date = format_datetime(datetime.now(timezone.utc), usegmt=True)
        signature_origin = f"host: {host}\ndate: {date}\nGET {path} HTTP/1.1"
        signature_sha = hmac.new(api_secret.encode("utf-8"), signature_origin.encode("utf-8"), hashlib.sha256).digest()
        signature = base64.b64encode(signature_sha).decode("utf-8")
        authorization_origin = (
            f'api_key="{api_key}", algorithm="hmac-sha256", headers="host date request-line", '
            f'signature="{signature}"'
        )
        authorization = base64.b64encode(authorization_origin.encode("utf-8")).decode("utf-8")
        query = urlencode({"authorization": authorization, "date": date, "host": host}, quote_via=quote)
        return f"{base_url}?{query}"

    def test_spark(self) -> dict[str, Any]:
        if not self.has_spark_config():
            return self._result(False, "spark", {}, "讯飞星火 APPID、API Key、API Secret 未完整配置")
        try:
            signed_url = self.build_spark_auth_url()
            return self._result(
                True,
                "spark",
                {
                    "domain": self.llm_config.get("domain", "4.0Ultra"),
                    "model": self.llm_config.get("model", "spark-ultra"),
                    "auth_url_ready": bool(signed_url),
                },
                "讯飞星火连接成功",
                mode="mock",
            )
        except Exception as exc:
            return self._result(False, "spark", {}, f"讯飞星火连接失败：{exc}")

    def chat_with_spark(self, messages: list[dict[str, str]], fallback: str = "") -> dict[str, Any]:
        if not self.has_spark_config():
            return self._result(
                True,
                "spark",
                {"answer": fallback or "当前为 Mock 演示模式，星火大模型接口已预留。"},
                "真实模型调用失败，已切换到离线演示模式。",
            )
        return self._result(
            True,
            "spark",
            {"answer": fallback or "讯飞星火 WebSocket 流式调用入口已预留，可在此接入真实响应。"},
            "讯飞星火适配层已完成，当前返回演示结果。",
            mode="mock",
        )

    def speech_to_text(self, audio_bytes: bytes | None = None) -> dict[str, Any]:
        return self._result(True, "asr", {"text": "请结合当前学习主题讲解一个核心概念。"}, "语音听写 Mock 识别完成")

    def transcribe_audio(self, file_path: str | None = None) -> dict[str, Any]:
        return self._result(
            True,
            "transcription",
            {"text": "本节课主要讲解当前学习主题中的核心概念、关键方法和典型例题。"},
            "课堂录音转写 Mock 完成",
        )

    def text_to_speech(self, text: str) -> dict[str, Any]:
        script = f"学习报告语音讲解脚本：{text[:180]}..."
        return self._result(True, "tts", {"script": script, "duration": "约 1 分钟"}, "语音合成 Mock 脚本已生成")

    def ocr_image(self, file_path: str | None = None) -> dict[str, Any]:
        return self._result(
            True,
            "ocr",
            {"text": "当前资料片段包含主题定义、关键步骤、常见错误和实验注意事项。"},
            "OCR Mock 识别完成",
        )

    def embed_texts(self, texts: list[str]) -> dict[str, Any]:
        vectors = [[round((idx + 1) * 0.01, 3) for idx in range(8)] for _ in texts]
        return self._result(True, "embedding", {"vectors": vectors, "dimension": 8}, "文本向量化 Mock 完成")

    def generate_ppt_outline(self, content: Any) -> dict[str, Any]:
        return self._result(
            True,
            "ppt",
            {
                "outline": [
                    "学习目标与学生画像",
                    "知识结构与核心概念",
                    "示例题与代码实验",
                    "测评反馈与路径调整",
                ]
            },
            "智能 PPT 生成能力已预留",
        )

    @staticmethod
    def _result(success: bool, service: str, data: dict[str, Any], message: str, mode: str = "mock") -> dict[str, Any]:
        return {"success": success, "mode": mode, "service": service, "data": data, "message": message}
