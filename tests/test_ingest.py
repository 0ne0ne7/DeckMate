from deckmate.ingest.deck_loader import SlideChunk


def test_slide_chunk_repr():
    chunk = SlideChunk(deck="deck", slide=1, text="hello")
    assert chunk.deck == "deck"
    assert chunk.slide == 1
    assert chunk.text == "hello"
