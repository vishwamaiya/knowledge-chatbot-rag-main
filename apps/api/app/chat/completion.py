"""The answer from the OpenAI chat API (OPENAI_API_KEY)."""

import json
import logging
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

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


def read_object(reply: str) -> dict[str, Any]:
    """The JSON object in a reply; a model may wrap it in a code fence."""
    try:
        data: dict[str, Any] = json.loads(reply[reply.index("{") : reply.rindex("}") + 1])
    except ValueError as err:
        log.error("completion returned no JSON object")
        raise CompletionError("unreadable reply") from err
    return data


async def complete(
    system: str,
    user: str,
    transport: httpx.AsyncBaseTransport | None = None,
    json_mode: bool = False,
    history: Sequence[tuple[str, str]] = (),
) -> Completion:
    """`history` is earlier turns as (role, text), oldest first. Tests replace this function: no network."""
    key = EmbeddingSettings().openai_api_key.strip()
    if not key:
        log.error("OPENAI_API_KEY is not set")
        raise CompletionError("OPENAI_API_KEY is not set")
    turns = [*history, ("user", user)]
    messages = [{"role": "system", "content": system}, *({"role": role, "content": text} for role, text in turns)]
    payload: dict[str, Any] = {"model": MODEL, "messages": messages}
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS, transport=transport) as client:
            response = await client.post(URL, headers={"Authorization": f"Bearer {key}"}, json=payload)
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
