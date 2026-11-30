from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import httpx

from ..schemas import ChatMessage
from .base import ProviderAdapter, ProviderFailure, ProviderResult


class CohereAdapter(ProviderAdapter):
    base_url = "https://api.cohere.com"
    api_key_name = "COHERE_API_KEY"

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.credentials[self.api_key_name]}",
            "Content-Type": "application/json",
        }

    async def list_models(self) -> list[str] | None:
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=8.0)) as client:
                response = await client.get(
                    f"{self.base_url}/v1/models",
                    headers=self._headers(),
                    params={"page_size": "100", "endpoint": "chat"},
                )
            if not response.is_success:
                raise self.extract_error(response, self.spec.name)
            payload = response.json()
            models = payload.get("models", []) if isinstance(payload, dict) else []
            return [str(item["name"]) for item in models if isinstance(item, dict) and item.get("name")]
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
        body: dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": message.role, "content": message.content}
                for message in messages
            ],
            "stream": False,
            "temperature": temperature,
        }
        if max_tokens is not None:
            body["max_tokens"] = max_tokens
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=10.0)) as client:
                response = await client.post(
                    f"{self.base_url}/v2/chat",
                    headers=self._headers(),
                    json=body,
                )
            if not response.is_success:
                raise self.extract_error(response, self.spec.name)
            payload = response.json()
            message = payload.get("message", {})
            content = message.get("content", []) if isinstance(message, dict) else []
            if isinstance(content, list):
                text = "".join(
                    str(part.get("text", ""))
                    for part in content
                    if isinstance(part, dict) and part.get("type") == "text"
                )
            else:
                text = str(content) if content else ""
            if not text:
                raise ProviderFailure("empty_response", "A Cohere não retornou texto para esta solicitação.")
            return ProviderResult(
                content=text,
                model=str(payload.get("model", model)),
                request_id=str(payload.get("id")) if payload.get("id") else None,
            )
        except ProviderFailure:
            raise
        except Exception as exc:
            raise self.request_failure(exc, self.spec.name) from exc
