# knm-generated: db-design table=documents hash=f6ae2988acb97ac5; generated from the DB design, edit the design and regenerate
from typing import Optional
from sqlalchemy import ForeignKey, Integer, Text, text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class Documents(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    deployment_id: Mapped[str] = mapped_column(Text, ForeignKey("deployments.id"), nullable=False, index=True)  # not mapped: UQ (id, deployment_id)
    filename: Mapped[str] = mapped_column(Text, nullable=False)
    type: Mapped[str] = mapped_column(Text, nullable=False)  # not mapped: CHECK in ('txt','md')
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)  # not mapped: CHECK byte length <= 10240
    uploaded_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("CURRENT_TIMESTAMP"))
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))  # not mapped: >= 1
    deleted_at: Mapped[Optional[str]] = mapped_column(Text, server_default=text("NULL"))
