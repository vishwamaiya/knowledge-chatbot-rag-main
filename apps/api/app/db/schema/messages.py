# knm-generated: db-design table=messages hash=3405a74e44d41da2; generated from the DB design, edit the design and regenerate
from typing import Optional
from sqlalchemy import Float, ForeignKey, Text, text as sql_text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class Messages(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    session_id: Mapped[str] = mapped_column(Text, ForeignKey("chat_sessions.id"), nullable=False, index=True)
    role: Mapped[str] = mapped_column(Text, nullable=False)  # not mapped: CHECK in ('user','assistant')
    text: Mapped[str] = mapped_column(Text, nullable=False)
    cost: Mapped[Optional[float]] = mapped_column(Float, server_default=sql_text("NULL"))  # not mapped: >= 0; not mapped: assistant only
    feedback: Mapped[Optional[str]] = mapped_column(Text, server_default=sql_text("NULL"))  # not mapped: CHECK in ('up','down') or NULL; not mapped: assistant only
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=sql_text("CURRENT_TIMESTAMP"))
