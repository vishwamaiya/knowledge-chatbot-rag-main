# knm-generated: db-design table=companies hash=9df484f8ca1d91d0; generated from the DB design, edit the design and regenerate
from typing import Optional
from sqlalchemy import Text, text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class Companies(Base):
    __tablename__ = "companies"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)  # not mapped: non-empty
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("CURRENT_TIMESTAMP"))
    deleted_at: Mapped[Optional[str]] = mapped_column(Text, server_default=text("NULL"))
