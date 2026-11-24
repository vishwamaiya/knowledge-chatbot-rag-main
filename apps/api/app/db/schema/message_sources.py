# knm-generated: db-design table=message_sources hash=6adabc1161b3ab83; generated from the DB design, edit the design and regenerate
from typing import Optional
from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class MessageSources(Base):
    __tablename__ = "message_sources"

    message_id: Mapped[str] = mapped_column(Text, ForeignKey("messages.id"), primary_key=True, autoincrement=False)  # not mapped: assistant messages only (app-enforced)
    document_id: Mapped[str] = mapped_column(Text, ForeignKey("documents.id"), primary_key=True, autoincrement=False, index=True)
