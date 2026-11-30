from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


ProviderId = Literal[
    "gemini",
    "groq",
    "openrouter",
    "cohere",
    "cloudflare",
    "nvidia",
    "sambanova",
]


@dataclass(frozen=True)
class ProviderField:
    key: str
    label: str
    secret: bool = True
    required: bool = True
    placeholder: str = ""
    help_text: str = ""


@dataclass(frozen=True)
class ProviderSpec:
    id: ProviderId
    name: str
    short_name: str
    official_url: str
    docs_url: str
    description: str
    fields: tuple[ProviderField, ...]
    default_models: tuple[str, ...]
    supports_abort: bool = True


PROVIDERS: tuple[ProviderSpec, ...] = (
    ProviderSpec(
        id="gemini",
        name="Google Gemini API",
        short_name="Gemini",
        official_url="https://aistudio.google.com/",
        docs_url="https://ai.google.dev/gemini-api/docs",
        description="Modelos generativos da API Gemini.",
        fields=(ProviderField("GEMINI_API_KEY", "API Key", placeholder="Cole a chave do Gemini"),),
        default_models=("gemini-2.5-flash-lite", "gemini-2.5-flash", "gemini-2.5-pro"),
    ),
    ProviderSpec(
        id="groq",
        name="GroqCloud",
        short_name="Groq",
        official_url="https://console.groq.com/",
        docs_url="https://console.groq.com/docs",
        description="Inferência de baixa latência pela API compatível com chat completions.",
        fields=(ProviderField("GROQ_API_KEY", "API Key", placeholder="Cole a chave do Groq"),),
        default_models=("openai/gpt-oss-20b", "openai/gpt-oss-120b", "llama-3.3-70b-versatile"),
    ),
    ProviderSpec(
        id="openrouter",
        name="OpenRouter",
        short_name="OpenRouter",
        official_url="https://openrouter.ai/",
        docs_url="https://openrouter.ai/docs",
        description="Gateway com catálogo de modelos de diferentes laboratórios.",
        fields=(ProviderField("OPENROUTER_API_KEY", "API Key", placeholder="Cole a chave do OpenRouter"),),
        default_models=("openrouter/free", "google/gemma-4-26b-a4b-it:free", "nvidia/nemotron-3.5-lightning:free"),
    ),
    ProviderSpec(
        id="cohere",
        name="Cohere",
        short_name="Cohere",
        official_url="https://dashboard.cohere.com/",
        docs_url="https://docs.cohere.com/",
        description="API de geração conversacional e modelos Command.",
        fields=(ProviderField("COHERE_API_KEY", "API Key", placeholder="co_…"),),
        default_models=("command-r7b-12-2024", "command-a-plus-05-2026"),
    ),
    ProviderSpec(
        id="cloudflare",
        name="Cloudflare Workers AI",
        short_name="Cloudflare",
        official_url="https://dash.cloudflare.com/",
        docs_url="https://developers.cloudflare.com/workers-ai/",
        description="Inferência de modelos hospedados na conta Cloudflare.",
        fields=(
            ProviderField("CLOUDFLARE_API_TOKEN", "API Token", placeholder="eyJ…"),
            ProviderField(
                "CLOUDFLARE_ACCOUNT_ID",
                "Account ID",
                secret=False,
                placeholder="32 caracteres hexadecimais",
                help_text="Encontrado no painel da conta Cloudflare.",
            ),
        ),
        default_models=("@cf/meta/llama-3.1-8b-instruct-fp8", "@cf/meta/llama-3.2-1b-instruct", "@cf/meta/llama-3.2-3b-instruct"),
    ),
    ProviderSpec(
        id="nvidia",
        name="NVIDIA NIM",
        short_name="NVIDIA",
        official_url="https://build.nvidia.com/",
        docs_url="https://docs.api.nvidia.com/",
        description="Endpoints de inferência NIM compatíveis com chat completions.",
        fields=(ProviderField("NVIDIA_API_KEY", "API Key", placeholder="nvapi-…"),),
        default_models=("openai/gpt-oss-20b", "nvidia/llama-3.1-70b-instruct"),
    ),
    ProviderSpec(
        id="sambanova",
        name="SambaNova Cloud",
        short_name="SambaNova",
        official_url="https://cloud.sambanova.ai/",
        docs_url="https://docs.sambanova.ai/",
        description="Inferência hospedada na API SambaNova Cloud.",
        fields=(ProviderField("SAMBANOVA_API_KEY", "API Key", placeholder="…"),),
        default_models=("gpt-oss-120b", "MiniMax-M3.1-Flash", "gemma-4-31B-it", "GLM-5.3"),
    ),
)


PROVIDER_BY_ID = {provider.id: provider for provider in PROVIDERS}


def get_provider(provider_id: str) -> ProviderSpec:
    try:
        return PROVIDER_BY_ID[provider_id]  # type: ignore[index]
    except KeyError as exc:
        raise ValueError(f"Provedor desconhecido: {provider_id}") from exc
