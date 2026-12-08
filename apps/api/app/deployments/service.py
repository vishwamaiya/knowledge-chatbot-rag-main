"""Creates deployments. One signed-in Firebase user is one company, created with its first deployment."""

import secrets
import uuid

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.firebase import AuthClaims
from app.db.schema.companies import Companies
from app.db.schema.deployments import Deployments
from app.deployments.schemas import DeploymentCreate, DeploymentOut, DeploymentSummary

DEFAULT_MAX_HISTORY_TURNS = 10
DEFAULT_RATE_LIMIT_PER_MINUTE = 10
EMBED_KEY_ATTEMPTS = 5
_COMPANY_NAMESPACE = uuid.uuid5(uuid.NAMESPACE_URL, "https://securetoken.google.com/")


def company_id_for(user_id: str) -> str:
    """The same Firebase uid always gives the same company id."""
    return str(uuid.uuid5(_COMPANY_NAMESPACE, user_id))


def new_embed_key() -> str:
    return "emb_" + secrets.token_urlsafe(24)


def _company_name(auth: AuthClaims) -> str:
    for claim in ("name", "email"):
        value = auth.claims.get(claim)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return auth.user_id


async def _ensure_company(session: AsyncSession, auth: AuthClaims) -> str:
    """Inserting first, and ignoring an existing row, is safe when a company's first requests arrive together."""
    company_id = company_id_for(auth.user_id)
    await session.execute(
        insert(Companies).values(id=company_id, name=_company_name(auth)).on_conflict_do_nothing(index_elements=["id"])
    )
    deleted_at = await session.scalar(select(Companies.deleted_at).where(Companies.id == company_id))
    if deleted_at is not None:
        raise HTTPException(status_code=403, detail="company-deleted")
    return company_id


async def list_deployments(session: AsyncSession, auth: AuthClaims) -> list[DeploymentSummary]:
    """The caller's live deployments, newest first. A user without a company has none."""
    company_id = company_id_for(auth.user_id)
    if await session.scalar(select(Companies.deleted_at).where(Companies.id == company_id)) is not None:
        raise HTTPException(status_code=403, detail="company-deleted")
    query = (
        select(Deployments.id, Deployments.persona_name, Deployments.created_at)
        .where(Deployments.company_id == company_id, Deployments.deleted_at.is_(None))
        .order_by(Deployments.created_at.desc(), Deployments.persona_name)
    )
    return [DeploymentSummary(**row._mapping) for row in await session.execute(query)]


async def create_deployment(session: AsyncSession, auth: AuthClaims, body: DeploymentCreate) -> DeploymentOut:
    """The company (when new) and the deployment are committed together, before the response is sent."""
    company_id = await _ensure_company(session, auth)
    deployment_id = str(uuid.uuid4())
    for _ in range(EMBED_KEY_ATTEMPTS):
        embed_key = new_embed_key()
        created_at = await session.scalar(
            insert(Deployments)
            .values(
                id=deployment_id,
                company_id=company_id,
                persona_name=body.persona_name,
                persona_system_prompt=body.persona_system_prompt,
                embed_key=embed_key,
                max_history_turns=DEFAULT_MAX_HISTORY_TURNS,
                rate_limit_per_minute=DEFAULT_RATE_LIMIT_PER_MINUTE,
            )
            .on_conflict_do_nothing(index_elements=["embed_key"])
            .returning(Deployments.created_at)
        )
        if created_at is not None:
            await session.commit()
            return DeploymentOut(
                id=deployment_id,
                persona_name=body.persona_name,
                persona_system_prompt=body.persona_system_prompt,
                embed_key=embed_key,
                max_history_turns=DEFAULT_MAX_HISTORY_TURNS,
                rate_limit_per_minute=DEFAULT_RATE_LIMIT_PER_MINUTE,
                created_at=created_at,
            )
    raise RuntimeError("could not generate a unique embed key")
