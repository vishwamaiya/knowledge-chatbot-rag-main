# knm-generated: db-design table=accepted_messages hash=3f3905c6482deabf; generated from the DB design, edit the design and regenerate
from typing import Optional
from sqlalchemy import ForeignKey, Text, text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class AcceptedMessages(Base):
    __tablename__ = "accepted_messages"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    session_id: Mapped[str] = mapped_column(Text, ForeignKey("chat_sessions.id"), nullable=False, index=True)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("CURRENT_TIMESTAMP"))
