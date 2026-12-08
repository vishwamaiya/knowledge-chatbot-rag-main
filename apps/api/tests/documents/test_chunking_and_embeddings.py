import json
import struct

import httpx
import pytest

from app.documents import embeddings
from app.documents.chunking import CHUNK_SIZE, split_text


def test_short_text_is_one_chunk_and_blank_text_none():
    assert split_text("  hello \r\n world ") == ["hello \n world"]
    assert split_text("   ") == []


def test_long_text_is_covered_by_overlapping_chunks():
    words = [f"word{i}" for i in range(1500)]
    chunks = split_text(" ".join(words))
    assert len(chunks) > 5 and all(len(c) <= CHUNK_SIZE for c in chunks)
    assert set(words) <= {w for c in chunks for w in c.split()}
    assert chunks[0].split()[-1] in chunks[1]


def test_text_without_breaks_is_cut_hard():
    chunks = split_text("a" * 2500)
    assert len(chunks) == 3 and len(chunks[0]) == CHUNK_SIZE


def answering(handler):
    return httpx.MockTransport(handler)


async def test_vectors_come_back_in_input_order_as_float32(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    def handler(request):
        assert request.headers["authorization"] == "Bearer test-key"
        assert json.loads(request.content) == {"model": "text-embedding-3-small", "input": ["a", "b"]}
        data = [{"index": 1, "embedding": [2.0]}, {"index": 0, "embedding": [1.0]}]
        return httpx.Response(200, json={"data": data})

    vectors = await embeddings.embed(["a", "b"], transport=answering(handler))
    assert vectors == [struct.pack("<f", 1.0), struct.pack("<f", 2.0)]


@pytest.mark.parametrize(
    "response",
    [httpx.Response(500), httpx.Response(200, json={}), httpx.Response(200, json={"data": []})],
)
async def test_a_bad_answer_is_an_embedding_error(monkeypatch, response):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    with pytest.raises(embeddings.EmbeddingError):
        await embeddings.embed(["a"], transport=answering(lambda _request: response))


async def test_a_missing_key_fails_without_a_request(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "")
    with pytest.raises(embeddings.EmbeddingError):
        await embeddings.embed(["a"], transport=answering(lambda _request: pytest.fail("called")))
