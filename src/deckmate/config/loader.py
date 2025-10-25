"""Configuration helpers for deckmate."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict

import yaml
from dotenv import load_dotenv


DEFAULT_SETTINGS_PATH = Path("configs/settings.yaml")
ENV_LOADED = False


@dataclass
class Settings:
    """Thin wrapper around the nested YAML configuration."""

    raw: Dict[str, Any]

    @classmethod
    def from_file(cls, path: Path | None = None) -> "Settings":
        """Load settings from disk, defaulting to configs/settings.yaml."""
        _maybe_load_env()
        settings_path = path or DEFAULT_SETTINGS_PATH
        if not settings_path.exists():
            # Allow bootstrapping before copying real settings by falling back to example file
            settings_path = Path("configs/settings.example.yaml")
        with settings_path.open("r", encoding="utf-8") as handle:
            data = yaml.safe_load(handle) or {}
        return cls(raw=data)

    def get(self, *keys: str, default: Any | None = None) -> Any:
        """Fetch nested configuration values using dotted access semantics."""
        cursor: Any = self.raw
        for key in keys:
            if isinstance(cursor, dict) and key in cursor:
                cursor = cursor[key]
            else:
                return default
        return cursor


def _maybe_load_env() -> None:
    global ENV_LOADED
    if ENV_LOADED:
        return
    load_dotenv()
    ENV_LOADED = True
