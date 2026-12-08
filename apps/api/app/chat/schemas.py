"""Request and response bodies of the chat API."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.chat.config import MAX_QUESTION_CHARS


class SessionIn(BaseModel):
    embed_key: str


class SessionOut(BaseModel):
    session_id: str
    persona_name: str
    opening_message: str


class MessageIn(BaseModel):
    embed_key: str
    text: str = Field(max_length=MAX_QUESTION_CHARS)

    @field_validator("text")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        return value.strip()


class FeedbackIn(BaseModel):
    embed_key: str
    feedback: Literal["up", "down"]


class AnswerOut(BaseModel):
    message_id: str
    answer: str
    sources: list[str]  # file names; empty when the bot does not know
