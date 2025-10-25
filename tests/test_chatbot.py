from deckmate.chatbot.rag_pipeline import RagChatbot
from deckmate.config.loader import Settings


class DummyEmbedder:
    def embed_query(self, _text: str):
        return [0.0]


class DummyLLM:
    def __init__(self):
        class _Completions:
            def create(self, **_kwargs):
                class _Resp:
                    choices = [type("choice", (), {"message": type("msg", (), {"content": "ok"})()})]

                return _Resp()

        class _Chat:
            def __init__(self):
                self.completions = _Completions()

        self.chat = _Chat()


class DummyCollection:
    def count(self):
        return 0


def test_chatbot_no_data(tmp_path):
    settings = Settings(raw={"vectorstore": {"persist_directory": str(tmp_path)}})
    bot = RagChatbot(
        settings=settings,
        embedder=DummyEmbedder(),
        llm_client=DummyLLM(),
        collection=DummyCollection(),
    )
    assert bot.answer("hi").startswith("No knowledge")
