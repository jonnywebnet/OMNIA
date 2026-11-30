from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


Role = Literal["user", "assistant", "system"]


class ChatMessage(BaseModel):
    role: Role
    content: str = Field(min_length=1, max_length=30000)


class ChatRequest(BaseModel):
    model: str | None = Field(default=None, max_length=200)
    messages: list[ChatMessage] = Field(min_length=1, max_length=50)
    temperature: float = Field(default=0.7, ge=0, le=2)
    max_tokens: int | None = Field(default=None, ge=1, le=32768)

    @field_validator("model")
    @classmethod
    def normalize_model(cls, value: str | None) -> str | None:
        return value.strip() if value else value


class ProviderConfigRequest(BaseModel):
    values: dict[str, str] = Field(default_factory=dict, max_length=8)

    @field_validator("values")
    @classmethod
    def validate_values(cls, values: dict[str, str]) -> dict[str, str]:
        return {str(key): str(value).strip() for key, value in values.items()}


class ProviderConfigResponse(BaseModel):
    provider: str
    configured: bool
    message: str


class ChatResponse(BaseModel):
    provider: str
    model: str
    content: str
    request_id: str | None = None


class ErrorResponse(BaseModel):
    code: str
    message: str
    retryable: bool = False


class ModelInfo(BaseModel):
    id: str
    label: str | None = None
    source: Literal["provider", "fallback"]


class ModelsResponse(BaseModel):
    provider: str
    models: list[ModelInfo]
    dynamic: bool
