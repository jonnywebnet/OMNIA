from __future__ import annotations

from dataclasses import dataclass
from typing import Any, AsyncIterator, Mapping, Sequence

import httpx

from ..provider_catalog import ProviderSpec
from ..schemas import ChatMessage


@dataclass
class ProviderFailure(Exception):
    code: str
    message: str
    status_code: int | None = None
    retryable: bool = False
    details: str | None = None


@dataclass
class ProviderResult:
    content: str
    model: str
    request_id: str | None = None


class ProviderAdapter:
    spec: ProviderSpec

    def __init__(self, spec: ProviderSpec, credentials: Mapping[str, str]) -> None:
        self.spec = spec
        self.credentials = credentials

    async def list_models(self) -> list[str] | None:
        return None

    async def chat(
        self,
        messages: Sequence[ChatMessage],
        model: str,
        temperature: float,
        max_tokens: int | None,
    ) -> ProviderResult:
        raise NotImplementedError

    async def test_connection(self, model: str | None = None) -> str:
        selected = model or self.spec.default_models[0]
        result = await self.chat(
            messages=[ChatMessage(role="user", content="Responda somente: conexão OK")],
            model=selected,
            temperature=0,
            max_tokens=16,
        )
        return result.model

    @staticmethod
    def extract_error(response: httpx.Response, provider_name: str) -> ProviderFailure:
        status = response.status_code
        try:
            payload: Any = response.json()
        except ValueError:
            payload = None

        detail = ""
        if isinstance(payload, dict):
            for key in ("message", "error", "detail", "title"):
                value = payload.get(key)
                if isinstance(value, str):
                    detail = value
                    break
                if isinstance(value, dict) and isinstance(value.get("message"), str):
                    detail = value["message"]
                    break
        if not detail:
            detail = response.text[:500].strip()

        if status in (401, 403):
            return ProviderFailure(
                code="authentication_error",
                message=f"A credencial do {provider_name} foi rejeitada. Verifique a chave e as permissões.",
                status_code=status,
                details=detail,
            )
        if status == 404:
            return ProviderFailure(
                code="model_not_found",
                message=f"O endpoint ou modelo solicitado não está disponível no {provider_name}.",
                status_code=status,
                details=detail,
            )
        if status == 408 or status == 504:
            return ProviderFailure(
                code="timeout",
                message=f"O {provider_name} demorou demais para responder. Tente novamente.",
                status_code=status,
                retryable=True,
                details=detail,
            )
        if status == 429:
            return ProviderFailure(
                code="rate_limited",
                message=f"O limite de requisições do {provider_name} foi atingido. Aguarde e tente novamente.",
                status_code=status,
                retryable=True,
                details=detail,
            )
        if status >= 500:
            return ProviderFailure(
                code="provider_unavailable",
                message=f"O serviço do {provider_name} está temporariamente indisponível.",
                status_code=status,
                retryable=True,
                details=detail,
            )
        return ProviderFailure(
            code="provider_error",
            message=f"O {provider_name} recusou a solicitação.",
            status_code=status,
            details=detail,
        )

    @staticmethod
    def request_failure(exc: Exception, provider_name: str) -> ProviderFailure:
        if isinstance(exc, httpx.TimeoutException):
            return ProviderFailure(
                code="timeout",
                message=f"A conexão com {provider_name} expirou. Tente novamente.",
                retryable=True,
            )
        if isinstance(exc, httpx.RequestError):
            return ProviderFailure(
                code="connection_error",
                message=f"Não foi possível conectar ao {provider_name}. Verifique a rede e tente novamente.",
                retryable=True,
            )
        return ProviderFailure(
            code="unexpected_error",
            message=f"Ocorreu um erro inesperado ao consultar {provider_name}.",
        )

    @staticmethod
    def get_text(payload: Any) -> str:
        if isinstance(payload, dict):
            if isinstance(payload.get("text"), str):
                return payload["text"]
            if isinstance(payload.get("content"), str):
                return payload["content"]
            choices = payload.get("choices")
            if isinstance(choices, list) and choices:
                first = choices[0]
                if isinstance(first, dict):
                    message = first.get("message")
                    if isinstance(message, dict) and isinstance(message.get("content"), str):
                        return message["content"]
                    if isinstance(first.get("text"), str):
                        return first["text"]
        raise ProviderFailure(
            code="invalid_provider_response",
            message="O provedor respondeu em um formato que não pôde ser interpretado.",
        )
