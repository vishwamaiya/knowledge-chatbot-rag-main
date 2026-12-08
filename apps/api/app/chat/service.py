"""Chat sessions, answers and their ratings (REQ-024, REQ-025, REQ-027, REQ-030, REQ-031).

The model is given at most the deployment's last `max_history_turns` pairs of the session.

No transaction is open while OpenAI is called, and a message is stored only once it has been answered.
"""

import uuid
from typing import Any, cast

from fastapi import HTTPException
from sqlalchemy import CursorResult, func, insert, literal, literal_column, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.chat import answering, completion, config, extraction, retrieval, rewrite
from app.chat.schemas import AnswerOut, SessionOut
from app.db.schema.accepted_messages import AcceptedMessages
from app.db.schema.chat_sessions import ChatSessions
from app.db.schema.companies import Companies
from app.db.schema.deployments import Deployments
from app.db.schema.message_sources import MessageSources
from app.db.schema.messages import Messages
from app.documents import embeddings


async def _deployment(session: AsyncSession, embed_key: str) -> tuple[str, str, str, int, int]:
    """(id, persona name, persona prompt, history cap, rate limit) of a live deployment; 404 otherwise."""
    row = (
        await session.execute(
            select(
                Deployments.id,
                Deployments.persona_name,
                Deployments.persona_system_prompt,
                Deployments.max_history_turns,
                Deployments.rate_limit_per_minute,
            )
            .join(Companies, Companies.id == Deployments.company_id)
            .where(
                Deployments.embed_key == embed_key,
                Deployments.deleted_at.is_(None),
                Companies.deleted_at.is_(None),
            )
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="not-found")
    return (
        row.id,
        row.persona_name,
        row.persona_system_prompt,
        row.max_history_turns,
        row.rate_limit_per_minute,
    )


async def _history(session: AsyncSession, session_id: str, pairs: int) -> list[tuple[str, str]]:
    """The session's newest `pairs` question and reply pairs as (role, text), oldest first."""
    newest = await session.execute(
        select(Messages.role, Messages.text)
        .where(Messages.session_id == session_id)
        # both messages of a pair are stored in the same second, so insertion order breaks the tie
        .order_by(Messages.created_at.desc(), literal_column("messages.rowid").desc())
        .limit(2 * pairs)
    )
    return [(row.role, row.text) for row in reversed(newest.all())]


def _chat_cost(input_tokens: int, output_tokens: int) -> float:
    return (input_tokens * config.CHAT_INPUT_PRICE + output_tokens * config.CHAT_OUTPUT_PRICE) / 1_000_000


async def _accept(session: AsyncSession, session_id: str, limit: int) -> None:
    """Counts one message against the session's limit; 429, and nothing stored, when the limit is reached.

    One statement counts and inserts, so parallel requests, on any instance, cannot both take the last place.
    The database's clock is used, with milliseconds, so instances agree on the time.
    """
    layout = "%Y-%m-%d %H:%M:%f"
    recent = (
        select(func.count())
        .select_from(AcceptedMessages)
        .where(
            AcceptedMessages.session_id == session_id,
            AcceptedMessages.created_at > func.strftime(layout, "now", f"-{config.RATE_WINDOW_SECONDS} seconds"),
        )
        .scalar_subquery()
    )
    row = select(literal(str(uuid.uuid4())), literal(session_id), func.strftime(layout, "now")).where(recent < limit)
    statement = insert(AcceptedMessages).from_select(["id", "session_id", "created_at"], row)
    added = cast(CursorResult[Any], await session.execute(statement))
    await session.commit()
    if added.rowcount != 1:
        raise HTTPException(status_code=429, detail="rate-limited")


async def start_session(session: AsyncSession, embed_key: str) -> SessionOut:
    deployment_id, persona_name, *_ = await _deployment(session, embed_key)
    session_id = str(uuid.uuid4())
    session.add(ChatSessions(id=session_id, deployment_id=deployment_id))
    await session.commit()
    opening = config.OPENING_MESSAGE.format(persona_name=persona_name)
    return SessionOut(session_id=session_id, persona_name=persona_name, opening_message=opening)


async def _chat(session: AsyncSession, session_id: str, deployment_id: str) -> ChatSessions:
    """The deployment's own session; 404 otherwise."""
    chat = await session.get(ChatSessions, session_id)
    if chat is None or chat.deployment_id != deployment_id:
        raise HTTPException(status_code=404, detail="not-found")
    return chat


async def rate(session: AsyncSession, session_id: str, message_id: str, embed_key: str, feedback: str) -> None:
    """Saves the rating of an assistant message of this session; a new value replaces the old one."""
    deployment_id, *_ = await _deployment(session, embed_key)
    await _chat(session, session_id, deployment_id)
    message = await session.get(Messages, message_id)
    if message is None or message.session_id != session_id or message.role != "assistant":
        raise HTTPException(status_code=404, detail="not-found")
    message.feedback = feedback
    await session.commit()


async def answer(session: AsyncSession, session_id: str, embed_key: str, question: str) -> AnswerOut:
    deployment_id, persona_name, persona_prompt, pairs, limit = await _deployment(session, embed_key)
    chat = await _chat(session, session_id, deployment_id)
    await session.commit()  # so the write below does not start from an older read
    await _accept(session, session_id, limit)
    history = await _history(session, session_id, pairs)
    await session.commit()

    try:
        cost, name, query = 0.0, None, question
        if not history:
            found = await extraction.extract(question)
            cost = _chat_cost(found.input_tokens, found.output_tokens)
            name = found.name
            # a name with no question is greeted; a message with neither is treated as a question
            query = found.question or "" if name else question
        text, sources = config.NAME_ONLY_REPLY.format(name=name), {}
        if query:
            search = query
            if history:
                rewritten = await rewrite.rewrite(question, history)
                cost += _chat_cost(rewritten.input_tokens, rewritten.output_tokens)
                search = rewritten.question
            [vector], embedding_tokens = await embeddings.embed_with_usage([search])
            matches = await retrieval.best_chunks(session, deployment_id, vector, config.TOP_CHUNKS)
            await session.commit()
            cost += embedding_tokens * config.EMBEDDING_PRICE / 1_000_000
            text = config.FALLBACK_ANSWER
            if matches and matches[0].score >= config.MIN_RELEVANCE_SCORE:
                persona = f"Your name is {persona_name}.\n{persona_prompt}"
                result = await answering.answer(persona, query, matches, history)
                cost += _chat_cost(result.input_tokens, result.output_tokens)
                text = result.text
                sources = {match.document_id: match.filename for match in result.used}
    except (embeddings.EmbeddingError, completion.CompletionError):
        raise HTTPException(status_code=502, detail="answer-failed") from None

    if name:
        chat.visitor_name = name
    message_id = str(uuid.uuid4())
    session.add(Messages(id=str(uuid.uuid4()), session_id=session_id, role="user", text=question))
    await session.flush()
    session.add(Messages(id=message_id, session_id=session_id, role="assistant", text=text, cost=cost))
    await session.flush()
    session.add_all(MessageSources(message_id=message_id, document_id=document_id) for document_id in sources)
    await session.commit()
    return AnswerOut(message_id=message_id, answer=text, sources=sorted(sources.values()))
