"""Load slide decks (PPTX/PDF) and persist clean text chunks."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator, List

import pdfplumber
from pptx import Presentation  # type: ignore

from deckmate.config.loader import Settings
from deckmate.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class SlideChunk:
    deck: str
    slide: int
    text: str


class DeckIngestor:
    """Extracts slide text (and optionally notes) from PPTX/PDF decks."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.output_dir = Path("data/processed/text")
        self.glob_pattern = settings.get("documents", "glob_pattern", default="data/raw/pptx/**/*")
        extensions = settings.get("documents", "include_extensions", default=[".pptx"])
        self.extensions = {ext.lower() for ext in extensions}
        self.include_notes = settings.get("documents", "slide_notes", default=True)

    def run(self) -> None:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        files = list(self._iter_files())
        if not files:
            logger.warning("No documents found under %s", self.glob_pattern)
        for deck_file in files:
            chunks = list(self._extract_chunks(deck_file))
            if not chunks:
                logger.info("Skipping %s (no readable text)", deck_file.name)
                continue
            output_file = self.output_dir / f"{deck_file.stem}.txt"
            logger.info("Writing %s chunks to %s", deck_file.name, output_file)
            with output_file.open("w", encoding="utf-8") as handle:
                for chunk in chunks:
                    handle.write(f"[Slide {chunk.slide}]\n{chunk.text}\n\n")

    def _iter_files(self) -> Iterator[Path]:
        for path in Path().glob(self.glob_pattern):
            if path.is_file() and path.suffix.lower() in self.extensions:
                yield path

    def _extract_chunks(self, deck_file: Path) -> Iterable[SlideChunk]:
        suffix = deck_file.suffix.lower()
        if suffix == ".pptx":
            yield from self._extract_pptx(deck_file)
        elif suffix == ".pdf":
            yield from self._extract_pdf(deck_file)
        else:
            logger.warning("Unsupported file type %s", deck_file)

    def _extract_pptx(self, deck_file: Path) -> Iterable[SlideChunk]:
        presentation = Presentation(deck_file)
        for idx, slide in enumerate(presentation.slides, start=1):
            text_runs: List[str] = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text:
                    text_runs.append(shape.text.strip())
            if self.include_notes and getattr(slide, "notes_slide", None):
                notes = getattr(slide.notes_slide, "notes_text_frame", None)
                if notes and notes.text:
                    text_runs.append(notes.text.strip())
            combined = "\n".join(run for run in text_runs if run)
            if combined:
                yield SlideChunk(deck=deck_file.stem, slide=idx, text=combined)

    def _extract_pdf(self, deck_file: Path) -> Iterable[SlideChunk]:
        with pdfplumber.open(deck_file) as pdf:
            for idx, page in enumerate(pdf.pages, start=1):
                text = (page.extract_text() or "").strip()
                if text:
                    yield SlideChunk(deck=deck_file.stem, slide=idx, text=text)
