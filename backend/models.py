"""SQLAlchemy models and session setup.

Uses PostgreSQL when DATABASE_URL is set (see docker-compose.yml at the repo
root); falls back to a local SQLite file for zero-setup development.
"""

import os
from datetime import datetime, timezone

from sqlalchemy import ForeignKey, String, Text, create_engine, func
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
    sessionmaker,
)

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///clausefinder.db")

engine = create_engine(DATABASE_URL, future=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False, future=True)


class Base(DeclarativeBase):
    pass


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    uploaded_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc), nullable=False
    )

    clauses: Mapped[list["Clause"]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "filename": self.filename,
            "uploaded_at": self.uploaded_at.isoformat(),
            "clause_count": len(self.clauses),
        }


class Clause(Base):
    __tablename__ = "clauses"

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    clause_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    confidence: Mapped[float] = mapped_column(nullable=False)

    document: Mapped[Document] = relationship(back_populates="clauses")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "document_id": self.document_id,
            "document_filename": self.document.filename,
            "position": self.position,
            "text": self.text,
            "clause_type": self.clause_type,
            "confidence": round(self.confidence, 3),
        }


def init_db() -> None:
    Base.metadata.create_all(engine)


def clause_type_counts(session) -> dict[str, int]:
    rows = (
        session.query(Clause.clause_type, func.count(Clause.id))
        .group_by(Clause.clause_type)
        .all()
    )
    return {clause_type: count for clause_type, count in rows}
