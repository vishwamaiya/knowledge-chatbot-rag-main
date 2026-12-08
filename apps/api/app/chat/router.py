"""Public chat routes: no sign-in, the deployment is named by its embed key. Messages are rate limited per session."""

from fastapi import APIRouter, Depends, FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from app.chat import service
from app.chat.cors import ChatCORSMiddleware
from app.chat.schemas import AnswerOut, FeedbackIn, MessageIn, SessionIn, SessionOut
from app.db.session import get_session

router = APIRouter(prefix="/chat/sessions", tags=["chat"])


@router.post("", status_code=201, response_model=SessionOut)
async def start_session(body: SessionIn, session: AsyncSession = Depends(get_session)) -> SessionOut:
    return await service.start_session(session, body.embed_key)


@router.post(
    "/{session_id}/messages",
    response_model=AnswerOut,
    responses={429: {"description": "The session reached its message limit"}},
)
async def send_message(session_id: str, body: MessageIn, session: AsyncSession = Depends(get_session)) -> AnswerOut:
    return await service.answer(session, session_id, body.embed_key, body.text)


@router.post("/{session_id}/messages/{message_id}/feedback", status_code=204)
async def rate_message(
    session_id: str, message_id: str, body: FeedbackIn, session: AsyncSession = Depends(get_session)
) -> None:
    await service.rate(session, session_id, message_id, body.embed_key, body.feedback)


def mount(app: FastAPI) -> None:
    """Registered in the routes glue."""
    app.include_router(router)
    # added after the app's own CORS middleware, so it is outside it and answers the preflight for these routes
    app.add_middleware(ChatCORSMiddleware)
