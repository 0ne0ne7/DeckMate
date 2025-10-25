"""Retrieval-augmented chatbot powered by Chroma + OpenAI."""

from __future__ import annotations

import os
from pathlib import Path
from typing import List, Sequence, Tuple

import chromadb
from chromadb.api.models.Collection import Collection
from openai import OpenAI

from deckmate.config.loader import Settings
from deckmate.embeddings.embedder import Embedder
from deckmate.utils.logger import get_logger

logger = get_logger(__name__)


class RagChatbot:
    """Embeds user questions, retrieves top chunks, and synthesizes answers with ChatGPT."""

    def __init__(
        self,
        settings: Settings,
        embedder: Embedder | None = None,
        llm_client: OpenAI | None = None,
        collection: Collection | None = None,
    ) -> None:
        self.settings = settings
        self.vector_dir = Path(settings.get("vectorstore", "persist_directory", default="vectorstore"))
        self.collection_name = settings.get("vectorstore", "collection_name", default="deckmate")
        self.retrieval_k = settings.get("llm", "retrieval_k", default=4)
        self.temperature = settings.get("llm", "temperature", default=0.2)
        self.llm_model = settings.get("llm", "model", default="gpt-4o-mini")
        self.llm_api_key_env = settings.get("llm", "api_key_env", default="OPENAI_API_KEY")
        self.embedder = embedder or Embedder(settings=settings)
        self.collection = collection or self._load_collection()
        self.llm_client = llm_client or self._init_llm_client()

    def run_cli(self) -> None:
        if not self.collection or self.collection.count() == 0:
            logger.warning(
                "Vector store collection empty. Run scripts/build_vectorstore.py after ingesting/chunking decks."
            )
            return
        print("deckmate CLI - type 'exit' to quit")
        while True:
            query = input("> ").strip()
            if query.lower() in {"exit", "quit"}:
                break
            response = self.answer(query)
            print(response)

    def answer(self, query: str) -> str:
        if not self.collection or self.collection.count() == 0:
            return "No knowledge base available yet. Please ingest decks and rebuild the vector store."
        contexts = self._retrieve_context(query)
        if not contexts:
            return "I couldn't find relevant information in the vector store."
        return self._synthesize_response(query, contexts)

    def _retrieve_context(self, query: str) -> List[Tuple[str, dict]]:
        embedding = self.embedder.embed_query(query)
        if not embedding:
            return []
        result = self.collection.query(query_embeddings=[embedding], n_results=self.retrieval_k)
        documents = result.get("documents") or []
        metadatas = result.get("metadatas") or []
        if not documents or not documents[0]:
            return []
        contexts: List[Tuple[str, dict]] = []
        for doc, meta in zip(documents[0], metadatas[0]):
            contexts.append((doc, meta or {}))
        return contexts

    def _synthesize_response(self, query: str, contexts: Sequence[Tuple[str, dict]]) -> str:
        context_block = "\n\n".join(
            f"Deck: {meta.get('deck', 'unknown')} | Slide: {meta.get('slide', '?')}\n{doc}"
            for doc, meta in contexts
        )
        system_prompt = (
            "You are DeckMate, an assistant that answers questions using slide decks supplied in the context. "
            "Cite the deck name and slide number when helpful. "
            "If the context is insufficient, say you don't know rather than guessing."
        )
        user_prompt = (
            f"Context:\n{context_block}\n\n"
            f"Question: {query}\n\n"
            "Respond with a concise answer grounded in the context."
        )
        try:
            completion = self.llm_client.chat.completions.create(
                model=self.llm_model,
                temperature=self.temperature,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            answer = (completion.choices[0].message.content or "").strip()
        except Exception as exc:  # pragma: no cover - rely on logging
            logger.exception("LLM response failed: %s", exc)
            answer = "I hit an issue while generating the answer, but here are the most relevant passages:\n\n"
            answer += context_block
        references = self._format_references(contexts)
        if references:
            answer += "\n\n**References**\n" + "\n".join(references)
        return answer

    def _format_references(self, contexts: Sequence[Tuple[str, dict]]) -> List[str]:
        seen = set()
        refs: List[str] = []
        for _, meta in contexts:
            deck = meta.get("deck")
            slide = meta.get("slide")
            if not deck:
                continue
            key = (deck, slide)
            if key in seen:
                continue
            seen.add(key)
            label = f"- {deck}"
            if slide is not None:
                label += f" (slide {slide})"
            refs.append(label)
        return refs

    def _load_collection(self) -> Collection | None:
        if not self.vector_dir.exists():
            logger.warning("Vector store directory %s not found.", self.vector_dir)
            return None
        client = chromadb.PersistentClient(path=str(self.vector_dir))
        return client.get_or_create_collection(name=self.collection_name, metadata={"hnsw:space": "cosine"})

    def _init_llm_client(self) -> OpenAI:
        api_key = os.getenv(self.llm_api_key_env)
        if not api_key:
            raise RuntimeError(
                f"Missing OpenAI API key. Set the {self.llm_api_key_env} environment variable before running the chatbot."
            )
        return OpenAI(api_key=api_key)
