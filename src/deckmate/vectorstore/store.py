"""Vector store persistence layer backed by Chroma."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List

import chromadb
from chromadb.api.models.Collection import Collection

from deckmate.config.loader import Settings
from deckmate.embeddings.embedder import Embedder
from deckmate.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class VectorStoreBuilder:
    settings: Settings
    embedder: Embedder

    def __post_init__(self) -> None:
        self.input_dir = Path("data/processed/chunks")
        self.persist_dir = Path(self.settings.get("vectorstore", "persist_directory", default="vectorstore"))
        self.collection_name = self.settings.get("vectorstore", "collection_name", default="deckmate")
        self.batch_size = self.settings.get("vectorstore", "batch_size", default=64)
        self.client = chromadb.PersistentClient(path=str(self.persist_dir))
        self.collection: Collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def run(self) -> None:
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        chunk_files = sorted(self.input_dir.glob("*.jsonl"))
        if not chunk_files:
            logger.warning("No chunk files found in %s. Run scripts/chunk_texts.py first.", self.input_dir)
            return
        for chunk_file in chunk_files:
            records = list(self._load_chunks(chunk_file))
            if not records:
                logger.info("Skipping %s (no records)", chunk_file.name)
                continue
            logger.info("Indexing %s (%s passages)", chunk_file.name, len(records))
            self._upsert_records(chunk_file.stem, records)

    def _load_chunks(self, chunk_file: Path) -> Iterable[dict]:
        with chunk_file.open("r", encoding="utf-8") as handle:
            for line in handle:
                yield json.loads(line)

    def _upsert_records(self, stem: str, records: List[dict]) -> None:
        for start in range(0, len(records), self.batch_size):
            batch = records[start : start + self.batch_size]
            texts = [record["text"] for record in batch]
            embeddings = self.embedder.embed_texts(texts)
            ids = [f"{stem}-{start + idx}" for idx in range(len(batch))]
            metadatas = [{"deck": record.get("deck"), "slide": record.get("slide")} for record in batch]
            self.collection.upsert(
                ids=ids,
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas,
            )
