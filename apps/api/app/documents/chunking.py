"""Splits a document into overlapping chunks, preferring to break between paragraphs, lines or words."""

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150
_SEPARATORS = ("\n\n", "\n", " ")


def _cut(text: str, start: int) -> int:
    """Where the chunk beginning at start ends: the last good break in its second half, else a hard cut."""
    limit = start + CHUNK_SIZE
    if limit >= len(text):
        return len(text)
    for separator in _SEPARATORS:
        found = text.rfind(separator, start + CHUNK_SIZE // 2, limit)
        if found != -1:
            return found + len(separator)
    return limit


def split_text(text: str) -> list[str]:
    text = text.replace("\r\n", "\n")
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = _cut(text, start)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = end - CHUNK_OVERLAP  # end is at least half a chunk past start, so this always moves forward
    return chunks
