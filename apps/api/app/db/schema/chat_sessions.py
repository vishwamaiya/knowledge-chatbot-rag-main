# knm-generated: db-design table=chat_sessions hash=1f70f31101c2dcd9; generated from the DB design, edit the design and regenerate
from typing import Optional
from sqlalchemy import ForeignKey, Text, text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class ChatSessions(Base):
    __tablename__ = "chat_sessions"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    deployment_id: Mapped[str] = mapped_column(Text, ForeignKey("deployments.id"), nullable=False, index=True)
    visitor_name: Mapped[Optional[str]] = mapped_column(Text, server_default=text("NULL"))
    started_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("CURRENT_TIMESTAMP"))
    ended_at: Mapped[Optional[str]] = mapped_column(Text, server_default=text("NULL"))  # not mapped: >= started_at
