# knm-generated: db-design table=chunks hash=b9f15325baba49e4; generated from the DB design, edit the design and regenerate
from typing import Optional
from sqlalchemy import ForeignKey, Integer, LargeBinary, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class Chunks(Base):
    __tablename__ = "chunks"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    deployment_id: Mapped[str] = mapped_column(Text, ForeignKey("deployments.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id: Mapped[str] = mapped_column(Text, ForeignKey("documents.id"), nullable=False, index=True)  # not mapped: see above
    document_version: Mapped[int] = mapped_column(Integer, nullable=False)  # not mapped: >= 1
    text: Mapped[str] = mapped_column(Text, nullable=False)
    embedding_vector: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
