# Architecture Overview

1. **Ingestion**: `DeckIngestor` converts PPTX and PDF slide decks into normalized plain text stored in `data/processed/text`.
2. **Processing**: `Chunker` slices slides into overlapping passages and serializes JSONL to `data/processed/chunks`.
3. **Embeddings + Vector Store**: `VectorStoreBuilder` calls OpenAI embeddings and writes the vectors/documents into a persistent Chroma collection.
4. **Chatbot/UI**: `RagChatbot` retrieves from Chroma, feeds the top passages to ChatGPT, and presents the answers via CLI (`scripts/run_chatbot.py`) or Streamlit (`scripts/run_ui.py`).

Swap any layer (splitter, embedder, store, LLM) by implementing a new class under `src/deckmate/` and wiring it via the config.
