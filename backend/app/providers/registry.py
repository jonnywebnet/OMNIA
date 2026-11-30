from __future__ import annotations

from collections.abc import Mapping

from ..provider_catalog import ProviderSpec, get_provider
from .base import ProviderAdapter


# Importados aqui para manter o registro explícito e evitar fallback entre provedores.
from .cloudflare import CloudflareAdapter
from .cohere import CohereAdapter
from .gemini import GeminiAdapter
from .groq import GroqAdapter
from .nvidia import NvidiaAdapter
from .openrouter import OpenRouterAdapter
from .sambanova import SambaNovaAdapter


ADAPTERS: dict[str, type[ProviderAdapter]] = {
    "gemini": GeminiAdapter,
    "groq": GroqAdapter,
    "openrouter": OpenRouterAdapter,
    "cohere": CohereAdapter,
    "cloudflare": CloudflareAdapter,
    "nvidia": NvidiaAdapter,
    "sambanova": SambaNovaAdapter,
}


def create_adapter(provider_id: str, credentials: Mapping[str, str]) -> ProviderAdapter:
    spec: ProviderSpec = get_provider(provider_id)
    try:
        adapter_type = ADAPTERS[provider_id]
    except KeyError as exc:
        raise ValueError(f"Adaptador não implementado: {provider_id}") from exc
    return adapter_type(spec, credentials)
