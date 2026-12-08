"""Document routes. One file per request, sent as multipart field "file"."""

from typing import Any

from fastapi import APIRouter, Depends, FastAPI, File, Response, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.firebase import AuthClaims
from app.auth.middleware import require_auth
from app.db.session import get_session
from app.documents import service
from app.documents.schemas import DocumentOut, UploadError

router = APIRouter(prefix="/deployments/{deployment_id}/documents", tags=["documents"])

_ERRORS: dict[int | str, dict[str, Any]] = {status: {"model": UploadError} for status in (409, 413, 415, 502)}


async def _file(file: UploadFile) -> tuple[str, bytes]:
    name = (file.filename or "").replace("\\", "/").rsplit("/", 1)[-1]
    return name, await file.read(service.MAX_BYTES + 1)  # one byte over is enough to know it is too large


def _rejection(rejected: service.Rejected) -> JSONResponse:
    return JSONResponse({"error": rejected.code, "message": rejected.message}, status_code=rejected.status)


@router.get("", response_model=list[DocumentOut])
async def list_documents(
    deployment_id: str,
    response: Response,
    auth: AuthClaims = Depends(require_auth),
    session: AsyncSession = Depends(get_session),
) -> list[DocumentOut]:
    await service.owned_deployment(session, auth, deployment_id)
    response.headers["Cache-Control"] = "no-store"  # or the list would be stale right after an upload
    return await service.list_documents(session, deployment_id)


@router.post(
    "",
    status_code=201,
    response_model=DocumentOut,
    responses={200: {"model": DocumentOut, "description": "An existing document was re-uploaded"}, **_ERRORS},
)
async def upload_document(
    deployment_id: str,
    response: Response,
    file: UploadFile = File(...),
    auth: AuthClaims = Depends(require_auth),
    session: AsyncSession = Depends(get_session),
) -> DocumentOut | JSONResponse:
    await service.owned_deployment(session, auth, deployment_id)
    try:
        document, created = await service.upload(session, deployment_id, *await _file(file))
    except service.Rejected as rejected:
        return _rejection(rejected)
    response.status_code = 201 if created else 200
    return document


@router.put("/{document_id}", response_model=DocumentOut, responses=_ERRORS)
async def replace_document(
    deployment_id: str,
    document_id: str,
    file: UploadFile = File(...),
    auth: AuthClaims = Depends(require_auth),
    session: AsyncSession = Depends(get_session),
) -> DocumentOut | JSONResponse:
    await service.owned_deployment(session, auth, deployment_id)
    try:
        return await service.replace(session, deployment_id, document_id, *await _file(file))
    except service.Rejected as rejected:
        return _rejection(rejected)


def mount(app: FastAPI) -> None:
    """Registered in the routes glue."""
    app.include_router(router)
