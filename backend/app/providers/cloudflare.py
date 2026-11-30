from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import httpx

from ..schemas import ChatMessage
from .base import ProviderAdapter, ProviderFailure, ProviderResult


class CloudflareAdapter(ProviderAdapter):
    api_root = "https://api.cloudflare.com/client/v4/accounts"
    token_name = "CLOUDFLARE_API_TOKEN"
    account_name = "CLOUDFLARE_ACCOUNT_ID"

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.credentials[self.token_name]}",
            "Content-Type": "application/json",
        }

    async def list_models(self) -> list[str] | None:
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(20.0, connect=8.0)) as client:
                response = await client.get(
                    f"{self.api_root}/{self.credentials[self.account_name]}/ai/models/search",
                    headers=self._headers(),
                    params={
                        "per_page": "100",
                        "hide_experimental": "true",
                        "include_deprecated": "false",
                    },
                )
            if not response.is_success:
                raise self.extract_error(response, self.spec.name)
            payload = response.json()
            result = payload.get("result", []) if isinstance(payload, dict) else []
            models: list[str] = []
            for item in result:
                if not isinstance(item, dict) or not item.get("name"):
                    continue
                task = item.get("task")
                task_name = task.get("name") if isinstance(task, dict) else str(task or "")
                if not task_name or "text generation" in task_name.lower():
                    models.append(str(item["name"]))
            return models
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
            "messages": [message.model_dump() for message in messages],
            "stream": False,
            "temperature": temperature,
        }
        if max_tokens is not None:
            body["max_tokens"] = max_tokens
        account = self.credentials[self.account_name]
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=10.0)) as client:
                response = await client.post(
                    f"{self.api_root}/{account}/ai/run/{model}",
                    headers=self._headers(),
                    json=body,
                )
            if not response.is_success:
                raise self.extract_error(response, self.spec.name)
            payload = response.json()
            result = payload.get("result", {}) if isinstance(payload, dict) else {}
            text = result.get("response") if isinstance(result, dict) else None
            if not isinstance(text, str) or not text:
                text = self.get_text(result)
            return ProviderResult(content=text, model=model)
        except ProviderFailure:
            raise
        except Exception as exc:
            raise self.request_failure(exc, self.spec.name) from exc
