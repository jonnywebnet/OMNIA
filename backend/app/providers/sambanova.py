from __future__ import annotations

from .openai_compatible import OpenAICompatibleAdapter


class SambaNovaAdapter(OpenAICompatibleAdapter):
    base_url = "https://api.sambanova.ai/v1"
    api_key_name = "SAMBANOVA_API_KEY"
