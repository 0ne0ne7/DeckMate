#!/usr/bin/env python3
"""Splits normalized deck text into overlapping chunks."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from deckmate.config.loader import Settings
from deckmate.processing.chunker import Chunker


def main() -> None:
    settings = Settings.from_file()
    chunker = Chunker(settings=settings)
    chunker.run()


if __name__ == "__main__":
    main()
