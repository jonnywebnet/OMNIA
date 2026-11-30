from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config_store import ConfigStore
from .provider_catalog import PROVIDERS, get_provider
from .providers import ProviderFailure, create_adapter
from .schemas import (
    ChatRequest,
    ChatResponse,
    ErrorResponse,
    ModelInfo,
    ModelsResponse,
    ProviderConfigRequest,
    ProviderConfigResponse,
)


store = ConfigStore()


@asynccontextmanager
async def lifespan(_: FastAPI):
    store.reload()
    yield


app = FastAPI(
    title="Multi-Model Chatbox API",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url=None,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(ProviderFailure)
async def provider_failure_handler(_: Request, exc: ProviderFailure) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code if exc.status_code and 400 <= exc.status_code < 600 else 502,
        content=ErrorResponse(code=exc.code, message=exc.message, retryable=exc.retryable).model_dump(),
    )


@app.get("/health", include_in_schema=False)
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/providers")
async def providers() -> dict[str, Any]:
    return {
        "providers": [store.public_status(provider) for provider in PROVIDERS],
        "configured_count": sum(store.configured(provider) for provider in PROVIDERS),
    }


def _require_configured(provider_id: str):
    provider = get_provider(provider_id)
    if not store.configured(provider):
        raise HTTPException(
            status_code=400,
            detail={
                "code": "missing_credentials",
                "message": f"Configure as credenciais de {provider.name} antes de continuar.",
                "retryable": False,
            },
        )
    return provider


@app.post("/api/providers/{provider_id}/config", response_model=ProviderConfigResponse)
async def save_provider_config(provider_id: str, request: ProviderConfigRequest) -> ProviderConfigResponse:
    provider = get_provider(provider_id)
    await store.save(provider_id, request.values)
    return ProviderConfigResponse(
        provider=provider.id,
        configured=store.configured(provider),
        message="Configuração salva com segurança no armazenamento local.",
    )


@app.post("/api/providers/{provider_id}/test")
async def test_provider(provider_id: str) -> dict[str, str | bool]:
    provider = _require_configured(provider_id)
    adapter = create_adapter(provider.id, store.credentials_for(provider.id))
    model = await adapter.test_connection()
    return {"provider": provider.id, "ok": True, "model": model}


@app.get("/api/providers/{provider_id}/models", response_model=ModelsResponse)
async def provider_models(provider_id: str) -> ModelsResponse:
    provider = _require_configured(provider_id)
    adapter = create_adapter(provider.id, store.credentials_for(provider.id))
    dynamic_models = await adapter.list_models()
    if dynamic_models:
        models = [ModelInfo(id=model, source="provider") for model in dynamic_models]
        return ModelsResponse(provider=provider.id, models=models, dynamic=True)
    return ModelsResponse(
        provider=provider.id,
        models=[ModelInfo(id=model, source="fallback") for model in provider.default_models],
        dynamic=False,
    )


@app.post("/api/providers/{provider_id}/chat", response_model=ChatResponse)
async def chat(provider_id: str, request: ChatRequest) -> ChatResponse:
    provider = _require_configured(provider_id)
    adapter = create_adapter(provider.id, store.credentials_for(provider.id))
    model = request.model or provider.default_models[0]
    result = await adapter.chat(
        messages=request.messages,
        model=model,
        temperature=request.temperature,
        max_tokens=request.max_tokens,
    )
    return ChatResponse(
        provider=provider.id,
        model=result.model,
        content=result.content,
        request_id=result.request_id,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        log_level="info",
    )
