# DeckMate

DeckMate is a presentation-aware retrieval-augmented generation (RAG) scaffold that ingests PowerPoint or PDF slide decks, builds a vectorized knowledge base, and exposes a CLI chatbot for quick Q&A. The layout separates ingestion, processing, embeddings, vector stores, and conversational layers so each can evolve independently.

```
DeckMate/
├── configs/            # Environment + logging templates
├── data/               # Raw/processed PowerPoint and derivative assets
├── docs/               # High-level design notes, API references, diagrams
├── notebooks/          # Experiment and exploration notebooks
├── scripts/            # CLI entrypoints for ingestion, indexing, and chat
├── src/deckmate/       # Python package housing application code
└── tests/              # Unit/integration tests
```

## Quickstart
1. Install dependencies: `pip install -e ".[ui]"` (drop `ui` if you only need the CLI).
2. Put `OPENAI_API_KEY=sk-...` inside a `.env` file or export it in your shell (DeckMate automatically loads `.env` via python-dotenv).
3. Drop source `.pptx` or `.pdf` decks into `data/raw/pptx/`.
4. Copy `configs/settings.example.yaml` to `configs/settings.yaml` and tweak parameters if needed.
5. Run `python scripts/ingest_decks.py` to extract/clean slide text.
6. Run `python scripts/chunk_texts.py` to create overlapping passages.
7. Run `python scripts/build_vectorstore.py` to embed into Chroma.
8. Start the chatbot via `python scripts/run_chatbot.py`.
9. (Optional) Launch the Streamlit UI with `python scripts/run_ui.py`.

Each script is deliberately thin; all logic belongs inside the `deckmate` package so the chatbot can be reused programmatically.

## Performance tuning & observability
- Use `processing.max_workers` in `configs/settings.yaml` to cap the number of concurrent chunking threads (defaults to an auto-detected value).
- Chunking logs per-file throughput; large PDFs may take longer because the script creates overlapping passages for every slide/page.
- All scripts log both to stdout and to `logs/deckmate.log` (configurable in `configs/logging.yaml`), making it easy to inspect runs after the fact.

## Web UI
- Ensure you have run ingestion, chunking, and `build_vectorstore` so the Chroma DB exists.
- Start the app with `python scripts/run_ui.py`, then open the Streamlit URL (default `http://localhost:8501`) to chat in a browser.

## API keys & configuration
- DeckMate relies on OpenAI for both embeddings and ChatGPT responses. Set `OPENAI_API_KEY` in your shell or `.env` (or update `api_key_env` in `configs/settings.yaml` if you prefer a different variable name).
- Chroma persists inside `vectorstore/`. Delete that directory to rebuild from scratch.
- Tune retrieval depth with `llm.retrieval_k` and adjust response style via `llm.temperature`.
