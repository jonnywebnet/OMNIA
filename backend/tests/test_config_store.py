from pathlib import Path

import pytest

from app.config_store import ConfigStore
from app.provider_catalog import get_provider


def test_store_writes_only_allowlisted_values(tmp_path: Path) -> None:
    store = ConfigStore(str(tmp_path / ".env"))

    import asyncio

    with pytest.raises(ValueError, match="campos não permitidos"):
        asyncio.run(store.save("gemini", {"GEMINI_API_KEY": "fixture-key", "NOT_ALLOWED": "nope"}))
    assert not (tmp_path / ".env").exists()


def test_store_persists_and_never_returns_secret(tmp_path: Path) -> None:
    path = tmp_path / ".env"
    store = ConfigStore(str(path))

    import asyncio

    asyncio.run(store.save("gemini", {"GEMINI_API_KEY": "fixture-key"}))
    assert path.read_text(encoding="utf-8") == 'GEMINI_API_KEY="fixture-key"\n'
    assert store.credentials_for("gemini") == {"GEMINI_API_KEY": "fixture-key"}
    public = store.public_status(get_provider("gemini"))
    assert public["configured"] is True
    assert "fixture-key" not in str(public)

    restarted = ConfigStore(str(path))
    assert restarted.configured(get_provider("gemini")) is True
    assert restarted.public_status(get_provider("gemini"))["fields"][0]["has_value"] is True
