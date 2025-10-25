#!/usr/bin/env python3
"""Starts an interactive CLI chatbot backed by the processed deck knowledge base."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from deckmate.config.loader import Settings
from deckmate.chatbot.rag_pipeline import RagChatbot


def main() -> None:
    settings = Settings.from_file()
    chatbot = RagChatbot(settings=settings)
    chatbot.run_cli()


if __name__ == "__main__":
    main()
