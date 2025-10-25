"""Convert processed slide text into RAG-friendly chunks."""

from __future__ import annotations

import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from itertools import chain
from pathlib import Path
from typing import Iterable, Tuple

from deckmate.config.loader import Settings
from deckmate.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class Chunk:
    deck: str
    slide: int
    text: str


class Chunker:
    """Split normalized deck text files into overlapping JSONL passages."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.chunk_size = settings.get("processing", "chunk_size", default=800)
        self.chunk_overlap = settings.get("processing", "chunk_overlap", default=200)
        self.max_workers = settings.get("processing", "max_workers", default=None)
        self.input_dir = Path("data/processed/text")
        self.output_dir = Path("data/processed/chunks")

    def run(self) -> None:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        text_files = sorted(self.input_dir.glob("*.txt"))
        if not text_files:
            logger.warning("No normalized text files found under %s", self.input_dir)
            return

        workers = self._resolve_workers()
        logger.info("Chunking %s files with %s workers", len(text_files), workers)
        start_time = time.perf_counter()

        with ThreadPoolExecutor(max_workers=workers) as executor:
            future_map = {executor.submit(self._chunk_file, text_file): text_file for text_file in text_files}
            for future in as_completed(future_map):
                text_file = future_map[future]
                try:
                    chunk_count, duration = future.result()
                except Exception as exc:  # pragma: no cover - logged for visibility
                    logger.exception("Failed to chunk %s: %s", text_file.name, exc)
                    continue
                logger.info("Chunked %-40s -> %4d chunks in %.2fs", text_file.name, chunk_count, duration)

        elapsed = time.perf_counter() - start_time
        logger.info("Finished chunking %s files in %.2fs", len(text_files), elapsed)

    def _resolve_workers(self) -> int:
        if isinstance(self.max_workers, int) and self.max_workers > 0:
            return self.max_workers
        cpu_count = os.cpu_count() or 1
        return min(32, cpu_count * 2)

    def _chunk_file(self, text_file: Path) -> Tuple[int, float]:
        t0 = time.perf_counter()
        chunk_iter = self._split_file(text_file)
        try:
            first_chunk = next(chunk_iter)
        except StopIteration:
            return 0, time.perf_counter() - t0

        chunk_count = 0
        output_file = self.output_dir / f"{text_file.stem}.jsonl"
        with output_file.open("w", encoding="utf-8") as handle:
            for chunk in chain((first_chunk,), chunk_iter):
                handle.write(self._format_chunk(chunk))
                chunk_count += 1

        return chunk_count, time.perf_counter() - t0

    def _split_file(self, text_file: Path) -> Iterable[Chunk]:
        deck = text_file.stem
        with text_file.open("r", encoding="utf-8") as handle:
            contents = handle.read()
        tokens = contents.splitlines()
        joined = " \n".join(tokens)
        start = 0
        text_length = len(joined)
        while start < text_length:
            end = min(start + self.chunk_size, text_length)
            yield Chunk(deck=deck, slide=0, text=joined[start:end])
            if end >= text_length:
                break
            start = max(end - self.chunk_overlap, 0)

    @staticmethod
    def _format_chunk(chunk: Chunk) -> str:
        payload = {"deck": chunk.deck, "slide": chunk.slide, "text": chunk.text}
        return json.dumps(payload, ensure_ascii=False) + "\n"
