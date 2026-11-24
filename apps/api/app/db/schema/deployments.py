# knm-generated: db-design table=deployments hash=458ae702771bec44; generated from the DB design, edit the design and regenerate
from typing import Optional
from sqlalchemy import ForeignKey, Integer, Text, text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class Deployments(Base):
    __tablename__ = "deployments"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    company_id: Mapped[str] = mapped_column(Text, ForeignKey("companies.id"), nullable=False, index=True)
    persona_name: Mapped[str] = mapped_column(Text, nullable=False)  # not mapped: non-empty
    persona_system_prompt: Mapped[str] = mapped_column(Text, nullable=False)  # not mapped: non-empty
    embed_key: Mapped[str] = mapped_column(Text, nullable=False, unique=True, index=True)  # not mapped: generated, never client input
    max_history_turns: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("10"))  # not mapped: >= 1
    rate_limit_per_minute: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("10"))  # not mapped: >= 1
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("CURRENT_TIMESTAMP"))
    deleted_at: Mapped[Optional[str]] = mapped_column(Text, server_default=text("NULL"))
