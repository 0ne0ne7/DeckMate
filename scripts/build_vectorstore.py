#!/usr/bin/env python3
"""Embeds processed deck chunks and persists them into a vector store."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from deckmate.config.loader import Settings
from deckmate.embeddings.embedder import Embedder
from deckmate.vectorstore.store import VectorStoreBuilder


def main() -> None:
    settings = Settings.from_file()
    embedder = Embedder(settings=settings)
    builder = VectorStoreBuilder(settings=settings, embedder=embedder)
    builder.run()


if __name__ == "__main__":
    main()
