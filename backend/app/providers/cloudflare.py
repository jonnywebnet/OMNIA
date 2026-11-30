from __future__ import annotations

import re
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

    @staticmethod
    def _error_code(value: Any) -> str:
        text = str(value or "unknown").strip()
        normalized = re.sub(r"[^A-Za-z0-9_.-]", "_", text)
        return normalized or "unknown"

    @classmethod
    def _cloudflare_error(cls, response: httpx.Response, payload: Any = None) -> ProviderFailure:
        """Mantém status HTTP, código Cloudflare e mensagem original sem incluir credenciais."""
        errors = payload.get("errors", []) if isinstance(payload, dict) else []
        if not isinstance(errors, list):
            errors = [errors]
        first_error = errors[0] if errors else {}
        if isinstance(first_error, dict):
            api_code = first_error.get("code", "unknown")
            api_message = first_error.get("message")
        else:
            api_code = "unknown"
            api_message = str(first_error) if first_error else None

        if not api_message and isinstance(payload, dict):
            error = payload.get("error")
            if isinstance(error, dict):
                api_code = error.get("code", api_code)
                api_message = error.get("message")
            elif isinstance(error, str):
                api_message = error

        if not api_message:
            api_message = response.text.strip() or "A Cloudflare não forneceu uma mensagem de erro."

        safe_code = cls._error_code(api_code)
        status = response.status_code
        retryable = status in {408, 425, 429} or status >= 500
        return ProviderFailure(
            code=f"cloudflare_{safe_code}",
            message=f"Cloudflare retornou HTTP {status} (código de erro {api_code}): {api_message}",
            status_code=status,
            retryable=retryable,
            details=str(api_message),
        )

    @classmethod
    def _payload_or_raise(cls, response: httpx.Response) -> dict[str, Any]:
        try:
            payload: Any = response.json()
        except ValueError:
            payload = {}

        if not response.is_success:
            raise cls._cloudflare_error(response, payload)
        if not isinstance(payload, dict):
            raise ProviderFailure(
                code="cloudflare_invalid_response",
                message="A Cloudflare retornou um corpo de resposta inválido.",
                status_code=response.status_code,
            )
        if payload.get("success") is False or payload.get("errors"):
            raise cls._cloudflare_error(response, payload)
        return payload

    @staticmethod
    def _response_text(result: Any) -> str:
        if isinstance(result, dict):
            direct = result.get("response")
            if isinstance(direct, str) and direct.strip():
                return direct

            choices = result.get("choices")
            if isinstance(choices, list) and choices and isinstance(choices[0], dict):
                message = choices[0].get("message")
                if isinstance(message, dict):
                    content = message.get("content")
                    if isinstance(content, str) and content.strip():
                        return content
                    if isinstance(content, list):
                        return "".join(
                            str(part.get("text", ""))
                            for part in content
                            if isinstance(part, dict) and isinstance(part.get("text"), str)
                        )
        raise ProviderFailure(
            code="cloudflare_invalid_response",
            message="A Cloudflare respondeu sem result.response ou result.choices[0].message.content.",
        )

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
            payload = self._payload_or_raise(response)
            result = payload.get("result", [])
            if not isinstance(result, list):
                return None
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
            payload = self._payload_or_raise(response)
            result = payload.get("result")
            text = self._response_text(result)
            return ProviderResult(content=text, model=model)
        except ProviderFailure:
            raise
        except Exception as exc:
            raise self.request_failure(exc, self.spec.name) from exc
