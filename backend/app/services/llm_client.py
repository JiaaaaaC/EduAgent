from __future__ import annotations

import json
import inspect
from dataclasses import dataclass
from typing import Any, AsyncIterator, Callable

import httpx

from .iflytek_client import IFlytekClient
from .settings_service import get_runtime_llm_config


@dataclass
class LLMResult:
    text: str
    provider: str
    used_mock: bool
    error: str | None = None


class LLMClient:
    """Unified LLM client for Mock, Xunfei Spark, DeepSeek and Qwen."""

    def __init__(self):
        self.config = get_runtime_llm_config()

    @property
    def provider(self) -> str:
        return (self.config.get("provider") or "mock").lower()

    def _compatible_config(self) -> tuple[str, str, str] | None:
        provider = self.provider
        if provider == "deepseek":
            api_key = self.config.get("api_key") or ""
            base_url = self.config.get("base_url") or "https://api.deepseek.com/v1"
            model = self.config.get("model") or "deepseek-chat"
        elif provider == "qwen":
            api_key = self.config.get("api_key") or ""
            base_url = self.config.get("base_url") or "https://dashscope.aliyuncs.com/compatible-mode/v1"
            model = self.config.get("model") or "qwen-plus"
        else:
            return None

        if not api_key or not base_url or not model:
            return None
        return api_key, base_url.rstrip("/"), model

    async def chat(self, messages: list[dict[str, str]], fallback: str) -> LLMResult:
        provider = self.provider
        if provider == "mock":
            return LLMResult(text=fallback, provider="mock", used_mock=True)

        if provider == "spark":
            result = IFlytekClient().chat_with_spark(messages, fallback=fallback)
            return LLMResult(
                text=result.get("data", {}).get("answer", fallback),
                provider="spark",
                used_mock=result.get("mode") != "real",
                error=None if result.get("success") and result.get("mode") == "real" else result.get("message"),
            )

        config = self._compatible_config()
        if not config:
            return LLMResult(text=fallback, provider="mock", used_mock=True, error="API 配置不完整，已切换到离线演示模式。")

        api_key, base_url, model = config
        try:
            timeout = httpx.Timeout(30.0, connect=6.0, read=30.0, write=10.0)
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                    json={"model": model, "messages": messages, "temperature": 0.35, "max_tokens": 1200},
                )
                response.raise_for_status()
                data: dict[str, Any] = response.json()
                text = data["choices"][0]["message"]["content"]
                return LLMResult(text=text, provider=provider, used_mock=False)
        except Exception as exc:
            return LLMResult(text=fallback, provider=provider, used_mock=True, error=f"真实模型调用未完成，已使用离线模板补全。{exc}")

    async def chat_stream(self, messages: list[dict[str, str]], fallback: str) -> AsyncIterator[str]:
        provider = self.provider
        config = self._compatible_config()
        if provider in {"mock", "spark"} or not config:
            for index in range(0, len(fallback), 160):
                yield fallback[index:index + 160]
            return

        api_key, base_url, model = config
        try:
            timeout = httpx.Timeout(45.0, connect=6.0, read=45.0, write=10.0)
            async with httpx.AsyncClient(timeout=timeout) as client:
                async with client.stream(
                    "POST",
                    f"{base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                    json={"model": model, "messages": messages, "temperature": 0.35, "max_tokens": 1200, "stream": True},
                ) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        payload = line.replace("data:", "", 1).strip()
                        if payload == "[DONE]":
                            break
                        try:
                            data = json.loads(payload)
                            chunk = data.get("choices", [{}])[0].get("delta", {}).get("content") or ""
                        except Exception:
                            chunk = ""
                        if chunk:
                            yield chunk
        except Exception:
            for index in range(0, len(fallback), 160):
                yield fallback[index:index + 160]

    async def chat_stream_result(
        self,
        messages: list[dict[str, str]],
        fallback: str,
        on_chunk: Callable[[str], Any] | None = None,
    ) -> LLMResult:
        """Collect a streamed model response while exposing each received chunk."""
        provider = self.provider
        config = self._compatible_config()

        async def emit(text: str) -> None:
            if not text or not on_chunk:
                return
            result = on_chunk(text)
            if inspect.isawaitable(result):
                await result

        if provider == "mock":
            for index in range(0, len(fallback), 160):
                await emit(fallback[index:index + 160])
            return LLMResult(text=fallback, provider="mock", used_mock=True)

        if provider == "spark":
            result = await self.chat(messages, fallback)
            for index in range(0, len(result.text), 160):
                await emit(result.text[index:index + 160])
            return result

        if not config:
            return LLMResult(text=fallback, provider=provider, used_mock=True, error="API 配置不完整，已切换到离线演示模式。")

        api_key, base_url, model = config
        chunks: list[str] = []
        try:
            timeout = httpx.Timeout(45.0, connect=6.0, read=45.0, write=10.0)
            async with httpx.AsyncClient(timeout=timeout) as client:
                async with client.stream(
                    "POST",
                    f"{base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                    json={"model": model, "messages": messages, "temperature": 0.35, "max_tokens": 1800, "stream": True},
                ) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        payload = line.replace("data:", "", 1).strip()
                        if payload == "[DONE]":
                            break
                        try:
                            data = json.loads(payload)
                            chunk = data.get("choices", [{}])[0].get("delta", {}).get("content") or ""
                        except Exception:
                            chunk = ""
                        if chunk:
                            chunks.append(chunk)
                            await emit(chunk)
            text = "".join(chunks)
            if not text:
                raise ValueError("模型流式响应为空")
            return LLMResult(text=text, provider=provider, used_mock=False)
        except Exception as exc:
            for index in range(0, len(fallback), 160):
                await emit(fallback[index:index + 160])
            return LLMResult(
                text=fallback,
                provider=provider,
                used_mock=True,
                error=f"真实模型流式调用未完成，已使用离线模板补全。{exc}",
            )


def get_llm_client() -> LLMClient:
    return LLMClient()
