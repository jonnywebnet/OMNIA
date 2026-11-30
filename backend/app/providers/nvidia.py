from __future__ import annotations

from .openai_compatible import OpenAICompatibleAdapter


class NvidiaAdapter(OpenAICompatibleAdapter):
    base_url = "https://integrate.api.nvidia.com/v1"
    api_key_name = "NVIDIA_API_KEY"

    async def list_models(self) -> list[str] | None:
        # A documentação do endpoint hospedado confirma o chat, mas não confirma
        # GET /v1/models como catálogo público. O backend usa os defaults documentados.
        return None
