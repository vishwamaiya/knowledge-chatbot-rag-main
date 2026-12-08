"""Embeddings from the OpenAI API (OPENAI_API_KEY), stored as little-endian float32 bytes."""

import logging
import struct

import httpx
from pydantic_settings import BaseSettings, SettingsConfigDict

URL = "https://api.openai.com/v1/embeddings"
MODEL = "text-embedding-3-small"
TIMEOUT_SECONDS = 30.0

log = logging.getLogger("app")


class EmbeddingError(Exception):
    """No embeddings could be created. The message is logged, never sent to the client."""


class EmbeddingSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: str = ""  # OPENAI_API_KEY


def to_bytes(vector: list[float]) -> bytes:
    return struct.pack(f"<{len(vector)}f", *vector)


async def embed(texts: list[str], transport: httpx.AsyncBaseTransport | None = None) -> list[bytes]:
    """One vector per text, in order. Tests replace this function so nothing goes over the network."""
    vectors, _ = await embed_with_usage(texts, transport)
    return vectors


async def embed_with_usage(
    texts: list[str], transport: httpx.AsyncBaseTransport | None = None
) -> tuple[list[bytes], int]:
    """The vectors and the number of tokens billed for them."""
    key = EmbeddingSettings().openai_api_key.strip()
    if not key:
        log.error("OPENAI_API_KEY is not set")
        raise EmbeddingError("OPENAI_API_KEY is not set")
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS, transport=transport) as client:
            response = await client.post(
                URL, headers={"Authorization": f"Bearer {key}"}, json={"model": MODEL, "input": texts}
            )
        response.raise_for_status()
        body = response.json()
        data = sorted(body["data"], key=lambda item: item["index"])
        tokens = int(body.get("usage", {}).get("total_tokens", 0))
        vectors = [to_bytes(item["embedding"]) for item in data]
    except (httpx.HTTPError, ValueError, KeyError, TypeError, struct.error) as err:
        log.error("embedding request failed: %s", type(err).__name__)
        raise EmbeddingError("embedding request failed") from err
    if len(vectors) != len(texts):
        log.error("embedding request returned %d vectors for %d texts", len(vectors), len(texts))
        raise EmbeddingError("unexpected number of embeddings")
    return vectors, tokens
