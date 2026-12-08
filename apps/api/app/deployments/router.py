"""Deployment routes."""

from fastapi import APIRouter, Depends, FastAPI, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.firebase import AuthClaims
from app.auth.middleware import require_auth
from app.db.session import get_session
from app.deployments import service
from app.deployments.schemas import DeploymentCreate, DeploymentOut, DeploymentSummary

router = APIRouter(prefix="/deployments", tags=["deployments"])


@router.post("", status_code=201, response_model=DeploymentOut)
async def create_deployment(
    body: DeploymentCreate,
    auth: AuthClaims = Depends(require_auth),
    session: AsyncSession = Depends(get_session),
) -> DeploymentOut:
    return await service.create_deployment(session, auth, body)


@router.get("", response_model=list[DeploymentSummary])
async def list_deployments(
    response: Response,
    auth: AuthClaims = Depends(require_auth),
    session: AsyncSession = Depends(get_session),
) -> list[DeploymentSummary]:
    response.headers["Cache-Control"] = "no-store"  # or a new deployment would be missing for a while
    return await service.list_deployments(session, auth)


def mount(app: FastAPI) -> None:
    """Registered in the routes glue."""
    app.include_router(router)
