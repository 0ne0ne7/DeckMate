"""OpenAI-based embedding helper."""

from __future__ import annotations

import os
from typing import Iterable, List, Sequence

from openai import OpenAI

from deckmate.config.loader import Settings
from deckmate.utils.logger import get_logger

logger = get_logger(__name__)


class Embedder:
    """Wraps OpenAI's embedding API with simple batching."""

    def __init__(self, settings: Settings, client: OpenAI | None = None) -> None:
        self.settings = settings
        self.model = settings.get("embeddings", "model", default="text-embedding-3-small")
        self.max_batch = settings.get("embeddings", "batch_size", default=64)
        api_key_env = settings.get("embeddings", "api_key_env", default="OPENAI_API_KEY")
        api_key = os.getenv(api_key_env)
        if client is None:
            if not api_key:
                raise RuntimeError(
                    f"Missing OpenAI API key. Set the {api_key_env} environment variable before running."
                )
            client = OpenAI(api_key=api_key)
        self.client = client

    def embed_texts(self, texts: Sequence[str]) -> List[List[float]]:
        """Return embeddings for a list of texts."""
        if not texts:
            return []
        vectors: List[List[float]] = []
        for batch in self._batched(texts, self.max_batch):
            response = self.client.embeddings.create(model=self.model, input=list(batch))
            payload = sorted(response.data, key=lambda item: item.index)
            vectors.extend([item.embedding for item in payload])
            logger.debug("Embedded batch of %s passages using %s", len(batch), self.model)
        return vectors

    def embed_query(self, text: str) -> List[float]:
        """Convenience helper for single text."""
        vectors = self.embed_texts([text])
        return vectors[0] if vectors else []

    @staticmethod
    def _batched(sequence: Sequence[str], size: int) -> Iterable[Sequence[str]]:
        for idx in range(0, len(sequence), size):
            yield sequence[idx : idx + size]
