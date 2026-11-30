from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import httpx

from ..provider_catalog import ProviderSpec
from ..schemas import ChatMessage
from .base import ProviderAdapter, ProviderFailure, ProviderResult


class GeminiAdapter(ProviderAdapter):
    api_root = "https://generativelanguage.googleapis.com/v1beta"
    api_key_name = "GEMINI_API_KEY"

    def _headers(self) -> dict[str, str]:
        return {
            "x-goog-api-key": self.credentials[self.api_key_name],
            "Content-Type": "application/json",
        }

    async def list_models(self) -> list[str] | None:
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=8.0)) as client:
                response = await client.get(f"{self.api_root}/models", headers=self._headers(), params={"pageSize": "1000"})
            if not response.is_success:
                raise self.extract_error(response, self.spec.name)
            data = response.json().get("models", [])
            return [
                str(item["name"]).removeprefix("models/")
                for item in data
                if isinstance(item, dict)
                and item.get("name")
                and "generateContent" in item.get("supportedGenerationMethods", [])
            ]
        except ProviderFailure:
            raise
        except Exception as exc:
            raise self.request_failure(exc, self.spec.name) from exc

    async def chat(
        self,
        messages: Sequence[ChatMessage],
        model: str,
        temperature: float,
        max_tokens: int | None,
    ) -> ProviderResult:
        contents: list[dict[str, Any]] = []
        system_parts: list[dict[str, str]] = []
        for message in messages:
            if message.role == "system":
                system_parts.append({"text": message.content})
                continue
            role = "model" if message.role == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": message.content}]})
        body: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {"temperature": temperature},
        }
        if system_parts:
            body["systemInstruction"] = {"parts": system_parts}
        if max_tokens is not None:
            body["generationConfig"]["maxOutputTokens"] = max_tokens
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=10.0)) as client:
                response = await client.post(
                    f"{self.api_root}/models/{model}:generateContent",
                    headers=self._headers(),
                    json=body,
                )
            if not response.is_success:
                raise self.extract_error(response, self.spec.name)
            payload = response.json()
            candidates = payload.get("candidates", [])
            if not candidates or not isinstance(candidates[0], dict):
                raise ProviderFailure("empty_response", "O Gemini não retornou conteúdo para esta solicitação.")
            parts = candidates[0].get("content", {}).get("parts", [])
            text = "".join(str(part.get("text", "")) for part in parts if isinstance(part, dict))
            if not text:
                raise ProviderFailure("empty_response", "O Gemini não retornou texto para esta solicitação.")
            return ProviderResult(content=text, model=model)
        except ProviderFailure:
            raise
        except Exception as exc:
            raise self.request_failure(exc, self.spec.name) from exc
