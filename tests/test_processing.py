from deckmate.processing.chunker import Chunk


def test_chunk_dataclass():
    chunk = Chunk(deck="deck", slide=2, text="sample")
    assert chunk.deck == "deck"
    assert chunk.slide == 2
    assert chunk.text == "sample"
