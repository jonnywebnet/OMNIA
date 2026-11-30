from __future__ import annotations

from .openai_compatible import OpenAICompatibleAdapter


class OpenRouterAdapter(OpenAICompatibleAdapter):
    base_url = "https://openrouter.ai/api/v1"
    api_key_name = "OPENROUTER_API_KEY"
    extra_headers = {"X-Title": "Local Multi-Model Chatbox"}
