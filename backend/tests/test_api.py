from fastapi.testclient import TestClient

from app.main import app
from app.providers.registry import ADAPTERS


def test_health_is_public() -> None:
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_provider_catalog_never_contains_secret_values() -> None:
    with TestClient(app) as client:
        response = client.get("/api/providers")
    assert response.status_code == 200
    payload = response.json()
    assert len(payload["providers"]) == 7
    assert all("fixture-key" not in str(provider) for provider in payload["providers"])
    assert all("GEMINI_API_KEY" in {field["key"] for field in provider["fields"]} if provider["id"] == "gemini" else True for provider in payload["providers"])


def test_all_seven_provider_adapters_are_explicitly_registered() -> None:
    assert set(ADAPTERS) == {"gemini", "groq", "openrouter", "cohere", "cloudflare", "nvidia", "sambanova"}
    assert len({adapter.__name__ for adapter in ADAPTERS.values()}) == 7
