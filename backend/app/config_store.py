from __future__ import annotations

import asyncio
import os
import tempfile
from pathlib import Path
from typing import Mapping

from dotenv import dotenv_values

from .provider_catalog import PROVIDERS, ProviderSpec, get_provider


class ConfigStore:
    """Persistência local de credenciais sem expor valores secretos na API."""

    def __init__(self, env_path: str | None = None) -> None:
        local_default = Path.cwd().parent / "data" / ".env"
        self.path = Path(env_path or os.getenv("CREDENTIALS_FILE", str(local_default)))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._values: dict[str, str] = {}
        self._lock = asyncio.Lock()
        self.reload()

    def reload(self) -> None:
        values = dotenv_values(self.path) if self.path.exists() else {}
        self._values = {
            str(key): str(value)
            for key, value in values.items()
            if key and value is not None
        }

    def has_value(self, key: str) -> bool:
        return bool(self._values.get(key, "").strip())

    def configured(self, provider: ProviderSpec) -> bool:
        return all(self.has_value(field.key) for field in provider.fields if field.required)

    def public_status(self, provider: ProviderSpec) -> dict[str, object]:
        return {
            "id": provider.id,
            "name": provider.name,
            "short_name": provider.short_name,
            "official_url": provider.official_url,
            "docs_url": provider.docs_url,
            "description": provider.description,
            "configured": self.configured(provider),
            "fields": [
                {
                    "key": field.key,
                    "label": field.label,
                    "secret": field.secret,
                    "required": field.required,
                    "placeholder": field.placeholder,
                    "help_text": field.help_text,
                    "has_value": self.has_value(field.key),
                }
                for field in provider.fields
            ],
            "default_models": list(provider.default_models),
            "supports_abort": provider.supports_abort,
        }

    def credentials_for(self, provider_id: str) -> dict[str, str]:
        provider = get_provider(provider_id)
        return {
            field.key: self._values[field.key]
            for field in provider.fields
            if self.has_value(field.key)
        }

    async def save(self, provider_id: str, submitted: Mapping[str, str]) -> None:
        provider = get_provider(provider_id)
        allowed = {field.key for field in provider.fields}
        unknown = set(submitted) - allowed
        if unknown:
            raise ValueError("A configuração contém campos não permitidos.")

        cleaned: dict[str, str] = {}
        for field in provider.fields:
            if field.key in submitted:
                value = submitted[field.key].strip()
                if value:
                    cleaned[field.key] = value
            elif self.has_value(field.key):
                cleaned[field.key] = self._values[field.key]
            elif field.required:
                raise ValueError(f"O campo obrigatório {field.label} não foi informado.")

        async with self._lock:
            merged = dict(self._values)
            merged.update(cleaned)
            self._write_allowlisted(merged)
            self._values = merged

    def _write_allowlisted(self, values: Mapping[str, str]) -> None:
        allowed = {
            field.key
            for provider in PROVIDERS
            for field in provider.fields
        }
        lines = [
            f'{key}="{values[key].replace(chr(92), chr(92) + chr(92)).replace(chr(34), chr(92) + chr(34))}"'
            for key in sorted(values)
            if key in allowed and values[key].strip()
        ]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=".env.", dir=self.path.parent, text=True)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write("\n".join(lines) + ("\n" if lines else ""))
                handle.flush()
                os.fsync(handle.fileno())
            os.chmod(temporary, 0o600)
            os.replace(temporary, self.path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
