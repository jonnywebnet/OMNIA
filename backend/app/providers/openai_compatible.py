from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import httpx

from ..provider_catalog import ProviderSpec
from ..schemas import ChatMessage
from .base import ProviderAdapter, ProviderFailure, ProviderResult


class OpenAICompatibleAdapter(ProviderAdapter):
    base_url: str = ""
    api_key_name: str = ""
    extra_headers: Mapping[str, str] = {}

    def _headers(self) -> dict[str, str]:
        key = self.credentials.get(self.api_key_name, "")
        return {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            **self.extra_headers,
        }

    async def list_models(self) -> list[str] | None:
        timeout = httpx.Timeout(15.0, connect=8.0)
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.get(f"{self.base_url}/models", headers=self._headers())
            if not response.is_success:
                raise self.extract_error(response, self.spec.name)
            payload = response.json()
            data = payload.get("data") if isinstance(payload, dict) else None
            if not isinstance(data, list):
                return None
            return [str(item["id"]) for item in data if isinstance(item, dict) and item.get("id")]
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
            "messages": [message.model_dump() for message in messages],
            "temperature": temperature,
        }
        if max_tokens is not None:
            body["max_tokens"] = max_tokens
        timeout = httpx.Timeout(120.0, connect=10.0)
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=self._headers(),
                    json=body,
                )
            if not response.is_success:
                raise self.extract_error(response, self.spec.name)
            payload = response.json()
            return ProviderResult(
                content=self.get_text(payload),
                model=str(payload.get("model", model)) if isinstance(payload, dict) else model,
                request_id=str(payload.get("id")) if isinstance(payload, dict) and payload.get("id") else None,
            )
        except ProviderFailure:
            raise
        except Exception as exc:
            raise self.request_failure(exc, self.spec.name) from exc
