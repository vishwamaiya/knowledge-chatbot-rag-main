"""Upload and re-upload of documents (REQ-023, REQ-024).

Embeddings are created before anything is written, so no transaction is open while OpenAI is called. A rejected or
failed re-upload removes the document's chunks and keeps its record.
"""

import uuid

from fastapi import HTTPException
from sqlalchemy import ColumnElement, delete, exists, func, insert, literal, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.firebase import AuthClaims
from app.db.schema.chunks import Chunks
from app.db.schema.companies import Companies
from app.db.schema.deployments import Deployments
from app.db.schema.documents import Documents
from app.deployments.service import company_id_for
from app.documents import embeddings
from app.documents.chunking import split_text
from app.documents.schemas import DocumentOut

MAX_BYTES = 10_240
MAX_DOCUMENTS = 100
TYPES = ("txt", "md")

_NOT_USED = " {name} is not used for answers until it is successfully re-uploaded."


class Rejected(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def _type_error() -> Rejected:
    return Rejected(415, "unsupported-type", "Only .txt and .md files are accepted.")


def _name_taken() -> Rejected:
    return Rejected(409, "name-taken", "Another document already has this file name.")


def _limit_reached() -> Rejected:
    return Rejected(409, "document-limit", f"The limit of {MAX_DOCUMENTS} documents per deployment is reached.")


def _changed() -> Rejected:
    return Rejected(409, "document-changed", "The document was changed by another upload. Try again.")


def _read(filename: str, content: bytes) -> tuple[str, str]:
    """(type, text) of an acceptable file. content may be cut off just past the size limit."""
    _, dot, extension = filename.rpartition(".")
    if not dot or extension.lower() not in TYPES:
        raise _type_error()
    if len(content) > MAX_BYTES:
        raise Rejected(413, "file-too-large", "The file is larger than the 10 KB limit.")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise Rejected(422, "not-utf8", "The file is not UTF-8 text.") from None
    if not text.strip() or "\x00" in text:
        raise Rejected(422, "no-text", "The file has no readable text.")
    return extension.lower(), text


async def _embed_chunks(text: str) -> list[tuple[str, bytes]]:
    parts = split_text(text)
    try:
        vectors = await embeddings.embed(parts)
    except embeddings.EmbeddingError:
        raise Rejected(502, "embedding-failed", "The file could not be indexed. Try again later.") from None
    return list(zip(parts, vectors, strict=True))


async def owned_deployment(session: AsyncSession, auth: AuthClaims, deployment_id: str) -> None:
    """404 for a deployment that is missing, deleted or another company's."""
    row = (
        await session.execute(
            select(Companies.deleted_at)
            .join(Deployments, Deployments.company_id == Companies.id)
            .where(
                Deployments.id == deployment_id,
                Deployments.company_id == company_id_for(auth.user_id),
                Deployments.deleted_at.is_(None),
            )
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="not-found")
    if row.deleted_at is not None:
        raise HTTPException(status_code=403, detail="company-deleted")


def _live(deployment_id: str) -> tuple[ColumnElement[bool], ColumnElement[bool]]:
    return Documents.deployment_id == deployment_id, Documents.deleted_at.is_(None)


async def _find(session: AsyncSession, deployment_id: str, condition: ColumnElement[bool]) -> Documents | None:
    query = select(Documents).where(*_live(deployment_id), condition).execution_options(populate_existing=True)
    return (await session.scalars(query)).first()


async def _count(session: AsyncSession, deployment_id: str) -> int:
    return await session.scalar(select(func.count()).select_from(Documents).where(*_live(deployment_id))) or 0


def _out(document: Documents, indexed: bool) -> DocumentOut:
    return DocumentOut(
        id=document.id,
        filename=document.filename,
        type=document.type,
        version=document.version,
        uploaded_at=document.uploaded_at,
        indexed=indexed,
    )


async def list_documents(session: AsyncSession, deployment_id: str) -> list[DocumentOut]:
    indexed = exists().where(Chunks.document_id == Documents.id, Chunks.deployment_id == deployment_id)
    query = select(Documents, indexed).where(*_live(deployment_id)).order_by(func.lower(Documents.filename))
    return [_out(document, bool(has_chunks)) for document, has_chunks in await session.execute(query)]


async def _add_chunks(
    session: AsyncSession, deployment_id: str, document_id: str, version: int, parts: list[tuple[str, bytes]]
) -> None:
    await session.execute(
        insert(Chunks),
        [
            {
                "id": str(uuid.uuid4()),
                "deployment_id": deployment_id,
                "document_id": document_id,
                "document_version": version,
                "text": text,
                "embedding_vector": vector,
            }
            for text, vector in parts
        ],
    )


async def _create(session: AsyncSession, deployment_id: str, filename: str, content: bytes) -> DocumentOut:
    kind, text = _read(filename, content)
    if await _count(session, deployment_id) >= MAX_DOCUMENTS:  # refused before paying for embeddings
        raise _limit_reached()
    await session.commit()
    parts = await _embed_chunks(text)

    document_id = str(uuid.uuid4())
    values = {"id": document_id, "deployment_id": deployment_id, "filename": filename, "type": kind, "raw_text": text}
    # The limit and the name are checked by the insert itself, so uploads that arrive together cannot both pass.
    count = select(func.count()).select_from(Documents).where(*_live(deployment_id)).scalar_subquery()
    same_name = exists().where(*_live(deployment_id), Documents.filename == filename).correlate(None)
    row = select(*(literal(value) for value in values.values())).where(count < MAX_DOCUMENTS, ~same_name)
    inserted = await session.execute(insert(Documents).from_select(list(values), row))
    if inserted.rowcount != 1:  # type: ignore[attr-defined]
        full = await _count(session, deployment_id) >= MAX_DOCUMENTS
        await session.rollback()
        raise _limit_reached() if full else _changed()
    await _add_chunks(session, deployment_id, document_id, 1, parts)
    document = await _find(session, deployment_id, Documents.id == document_id)
    assert document is not None
    result = _out(document, True)
    await session.commit()
    return result


async def _drop_chunks(session: AsyncSession, deployment_id: str, document_id: str, version: int) -> None:
    """Only the chunks of the version this request saw: a re-upload that succeeded meanwhile keeps its own."""
    await session.execute(
        delete(Chunks).where(
            Chunks.deployment_id == deployment_id,
            Chunks.document_id == document_id,
            Chunks.document_version == version,
        )
    )
    await session.commit()  # the request still ends in an error, so this cannot wait for the end of the request


async def _reupload(session: AsyncSession, document: Documents, filename: str, content: bytes) -> DocumentOut:
    deployment_id, document_id = document.deployment_id, document.id
    version, old_name = document.version, document.filename
    other_with_name = (Documents.id != document_id, Documents.filename == filename)
    try:
        kind, text = _read(filename, content)
        if await _find(session, deployment_id, other_with_name[0] & other_with_name[1]):
            raise _name_taken()
        await session.commit()
        parts = await _embed_chunks(text)

        others = select(Documents.id).where(*_live(deployment_id), *other_with_name).correlate(None)
        updated = await session.execute(
            update(Documents)
            .where(Documents.id == document_id, Documents.version == version, ~others.exists())
            .values(
                filename=filename,
                type=kind,
                raw_text=text,
                uploaded_at=func.current_timestamp(),
                version=version + 1,
            )
            .execution_options(synchronize_session=False)
        )
        if updated.rowcount != 1:  # type: ignore[attr-defined]
            taken = await _find(session, deployment_id, other_with_name[0] & other_with_name[1])
            await session.rollback()
            raise _name_taken() if taken else _changed()
    except Rejected as rejected:
        if rejected.code == "document-changed":
            raise
        await _drop_chunks(session, deployment_id, document_id, version)
        message = rejected.message + _NOT_USED.format(name=old_name)
        raise Rejected(rejected.status, rejected.code, message) from None

    await session.execute(
        delete(Chunks).where(Chunks.deployment_id == deployment_id, Chunks.document_id == document_id)
    )
    await _add_chunks(session, deployment_id, document_id, version + 1, parts)
    fresh = await _find(session, deployment_id, Documents.id == document_id)
    assert fresh is not None
    result = _out(fresh, True)
    await session.commit()
    return result


async def upload(session: AsyncSession, deployment_id: str, filename: str, content: bytes) -> tuple[DocumentOut, bool]:
    """(document, created). A file named like an existing document of this deployment re-uploads it."""
    existing = await _find(session, deployment_id, Documents.filename == filename)
    if existing is not None:
        return await _reupload(session, existing, filename, content), False
    return await _create(session, deployment_id, filename, content), True


async def replace(
    session: AsyncSession, deployment_id: str, document_id: str, filename: str, content: bytes
) -> DocumentOut:
    document = await _find(session, deployment_id, Documents.id == document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="not-found")
    return await _reupload(session, document, filename, content)
