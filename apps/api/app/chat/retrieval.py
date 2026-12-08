"""The best-matching chunks of one deployment. Read from the database on every message: nothing is held between them."""

import math
import struct
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.schema.chunks import Chunks
from app.db.schema.documents import Documents


@dataclass(frozen=True)
class Match:
    score: float
    document_id: str
    filename: str
    text: str


def _floats(vector: bytes) -> tuple[float, ...]:
    return struct.unpack(f"<{len(vector) // 4}f", vector)


def _cosine(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    norms = math.hypot(*a) * math.hypot(*b)
    return sum(x * y for x, y in zip(a, b, strict=True)) / norms if norms else 0.0


async def best_chunks(session: AsyncSession, deployment_id: str, question: bytes, limit: int) -> list[Match]:
    query = (
        select(Chunks.document_id, Documents.filename, Chunks.text, Chunks.embedding_vector)
        .join(Documents, Documents.id == Chunks.document_id)
        # Tenant isolation: the filter belongs in the query itself, never in code after it.
        .where(Chunks.deployment_id == deployment_id, Documents.deleted_at.is_(None))
    )
    target = _floats(question)
    matches = [
        Match(_cosine(target, _floats(vector)), document_id, filename, text)
        for document_id, filename, text, vector in await session.execute(query)
    ]
    return sorted(matches, key=lambda match: match.score, reverse=True)[:limit]
