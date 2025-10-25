"""Streamlit UI for interacting with the DeckMate chatbot."""

from __future__ import annotations

from pathlib import Path
import sys
from typing import List, Dict

import streamlit as st

# Ensure the src directory is importable when running `streamlit run`
PROJECT_ROOT = Path(__file__).resolve().parents[3]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from deckmate.chatbot.rag_pipeline import RagChatbot
from deckmate.config.loader import Settings


def _get_chatbot() -> RagChatbot:
    if "deckmate_chatbot" not in st.session_state:
        settings = Settings.from_file()
        st.session_state.deckmate_chatbot = RagChatbot(settings=settings)
    return st.session_state.deckmate_chatbot


def _get_history() -> List[Dict[str, str]]:
    if "deckmate_history" not in st.session_state:
        st.session_state.deckmate_history = []
    return st.session_state.deckmate_history


def main() -> None:
    st.set_page_config(page_title="DeckMate", page_icon="🗂️")
    st.title("DeckMate - Presentation Q&A")
    st.caption("Ask questions about your indexed PPTX/PDF decks.")

    chatbot = _get_chatbot()
    history = _get_history()

    if not chatbot.vector_dir.exists():
        st.warning(
            "Vector store not found at "
            f"`{chatbot.vector_dir}`. Run the ingestion + chunk + vector build scripts first.",
            icon="⚠️",
        )
        return

    for message in history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Ask about your presentations...")
    if prompt:
        history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Searching decks..."):
                response = chatbot.answer(prompt)
                st.markdown(response)
        history.append({"role": "assistant", "content": response})


if __name__ == "__main__":
    main()
