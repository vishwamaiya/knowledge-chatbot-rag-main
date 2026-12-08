"""The answer from the OpenAI chat API (OPENAI_API_KEY)."""

import logging
from dataclasses import dataclass

import httpx

from app.documents.embeddings import EmbeddingSettings

URL = "https://api.openai.com/v1/chat/completions"
MODEL = "gpt-4o"
TIMEOUT_SECONDS = 60.0

log = logging.getLogger("app")


class CompletionError(Exception):
    """No answer could be created. The message is logged, never sent to the client."""


@dataclass(frozen=True)
class Completion:
    text: str
    input_tokens: int
    output_tokens: int


async def complete(system: str, user: str, transport: httpx.AsyncBaseTransport | None = None) -> Completion:
    """Tests replace this function so nothing goes over the network."""
    key = EmbeddingSettings().openai_api_key.strip()
    if not key:
        log.error("OPENAI_API_KEY is not set")
        raise CompletionError("OPENAI_API_KEY is not set")
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS, transport=transport) as client:
            response = await client.post(
                URL, headers={"Authorization": f"Bearer {key}"}, json={"model": MODEL, "messages": messages}
            )
        response.raise_for_status()
        body = response.json()
        text = body["choices"][0]["message"]["content"].strip()
        usage = body["usage"]
        result = Completion(text, int(usage["prompt_tokens"]), int(usage["completion_tokens"]))
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError, AttributeError) as err:
        log.error("completion request failed: %s", type(err).__name__)
        raise CompletionError("completion request failed") from err
    if not result.text:
        log.error("completion request returned no text")
        raise CompletionError("empty answer")
    return result
