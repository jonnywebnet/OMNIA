from __future__ import annotations

from .openai_compatible import OpenAICompatibleAdapter


class GroqAdapter(OpenAICompatibleAdapter):
    base_url = "https://api.groq.com/openai/v1"
    api_key_name = "GROQ_API_KEY"
