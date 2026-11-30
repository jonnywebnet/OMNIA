import asyncio
from typing import Any

import pytest

from app.provider_catalog import get_provider
from app.providers.base import ProviderFailure
from app.providers.cloudflare import CloudflareAdapter


MODEL = "@cf/meta/llama-3.1-8b-fast-v2"
CREDENTIALS = {
    "CLOUDFLARE_API_TOKEN": "token-fixture",
    "CLOUDFLARE_ACCOUNT_ID": "account-fixture",
}


class FakeResponse:
    def __init__(self, status_code: int, payload: Any, text: str = "") -> None:
        self.status_code = status_code
        self._payload = payload
        self.text = text
        self.is_success = 200 <= status_code < 300

    def json(self) -> Any:
        return self._payload


class FakeAsyncClient:
    response: FakeResponse
    calls: list[dict[str, Any]] = []

    def __init__(self, **_: Any) -> None:
        self.calls = []
        type(self).calls = self.calls

    async def __aenter__(self) -> "FakeAsyncClient":
        return self

    async def __aexit__(self, *_: Any) -> None:
        return None

    async def post(self, url: str, **kwargs: Any) -> FakeResponse:
        self.calls.append({"method": "POST", "url": url, **kwargs})
        return self.response

    async def get(self, url: str, **kwargs: Any) -> FakeResponse:
        self.calls.append({"method": "GET", "url": url, **kwargs})
        return self.response


def adapter() -> CloudflareAdapter:
    return CloudflareAdapter(get_provider("cloudflare"), CREDENTIALS)


def patch_client(monkeypatch: pytest.MonkeyPatch, response: FakeResponse) -> type[FakeAsyncClient]:
    FakeAsyncClient.response = response
    monkeypatch.setattr("app.providers.cloudflare.httpx.AsyncClient", FakeAsyncClient)
    return FakeAsyncClient


def test_cloudflare_auth_account_and_native_response(monkeypatch: pytest.MonkeyPatch) -> None:
    client = patch_client(monkeypatch, FakeResponse(200, {"success": True, "result": {"response": "resposta nativa"}}))

    result = asyncio.run(adapter().chat([], MODEL, temperature=0.2, max_tokens=32))
    request = client.calls[0]

    assert result.content == "resposta nativa"
    assert result.model == MODEL
    assert request["url"] == f"https://api.cloudflare.com/client/v4/accounts/account-fixture/ai/run/{MODEL}"
    assert request["headers"] == {
        "Authorization": "Bearer token-fixture",
        "Content-Type": "application/json",
    }
    assert request["json"]["stream"] is False
    assert request["json"]["temperature"] == 0.2


def test_cloudflare_interprets_chat_completions_shape(monkeypatch: pytest.MonkeyPatch) -> None:
    patch_client(
        monkeypatch,
        FakeResponse(
            200,
            {
                "success": True,
                "result": {
                    "choices": [{"message": {"role": "assistant", "content": "resposta compatível"}}],
                },
            },
        ),
    )

    result = asyncio.run(adapter().chat([], MODEL, temperature=0, max_tokens=None))

    assert result.content == "resposta compatível"


def test_cloudflare_preserves_http_api_code_and_original_message(monkeypatch: pytest.MonkeyPatch) -> None:
    patch_client(
        monkeypatch,
        FakeResponse(
            400,
            {"success": False, "errors": [{"code": 3042, "message": "Model ID is invalid"}]},
            text="fallback body",
        ),
    )

    with pytest.raises(ProviderFailure) as captured:
        asyncio.run(adapter().chat([], MODEL, temperature=0, max_tokens=None))

    error = captured.value
    assert error.status_code == 400
    assert error.code == "cloudflare_3042"
    assert "HTTP 400" in error.message
    assert "3042" in error.message
    assert "Model ID is invalid" in error.message
    assert "token-fixture" not in error.message


def test_cloudflare_handles_api_error_envelope_with_http_200(monkeypatch: pytest.MonkeyPatch) -> None:
    patch_client(
        monkeypatch,
        FakeResponse(200, {"success": False, "errors": [{"code": 4290, "message": "Capacity exceeded"}]}),
    )

    with pytest.raises(ProviderFailure) as captured:
        asyncio.run(adapter().chat([], MODEL, temperature=0, max_tokens=None))

    assert captured.value.status_code == 200
    assert "4290" in captured.value.message
    assert "Capacity exceeded" in captured.value.message


def test_connection_executes_real_inference_path(monkeypatch: pytest.MonkeyPatch) -> None:
    client = patch_client(monkeypatch, FakeResponse(200, {"success": True, "result": {"response": "conexão OK"}}))

    selected_model = asyncio.run(adapter().test_connection())

    assert selected_model == MODEL
    assert len(client.calls) == 1
    assert client.calls[0]["method"] == "POST"
    assert client.calls[0]["json"]["messages"] == [{"role": "user", "content": "Responda somente: conexão OK"}]
