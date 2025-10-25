"""Shared logging helper."""

from __future__ import annotations

import logging
import logging.config
from pathlib import Path

import yaml


def get_logger(name: str) -> logging.Logger:
    """Return configured logger, defaulting to console output."""
    logging_config = Path("configs/logging.yaml")
    if logging_config.exists():
        with logging_config.open("r", encoding="utf-8") as handle:
            config = yaml.safe_load(handle)
        logging.config.dictConfig(config)  # type: ignore[attr-defined]
    return logging.getLogger(name)
