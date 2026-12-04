"""Deployment routes."""

from fastapi import APIRouter, Depends, FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.firebase import AuthClaims
from app.auth.middleware import require_auth
from app.db.session import get_session
from app.deployments import service
from app.deployments.schemas import DeploymentCreate, DeploymentOut

router = APIRouter(prefix="/deployments", tags=["deployments"])


@router.post("", status_code=201, response_model=DeploymentOut)
async def create_deployment(
    body: DeploymentCreate,
    auth: AuthClaims = Depends(require_auth),
    session: AsyncSession = Depends(get_session),
) -> DeploymentOut:
    return await service.create_deployment(session, auth, body)


def mount(app: FastAPI) -> None:
    """Registered in the routes glue."""
    app.include_router(router)
