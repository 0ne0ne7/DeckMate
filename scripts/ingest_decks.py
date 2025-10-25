#!/usr/bin/env python3
"""CLI entrypoint for extracting slide text from PPTX/PDF decks."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from deckmate.ingest.deck_loader import DeckIngestor
from deckmate.config.loader import Settings


def main() -> None:
    settings = Settings.from_file()
    ingestor = DeckIngestor(settings=settings)
    ingestor.run()


if __name__ == "__main__":
    main()
