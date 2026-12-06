from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class TenderAnalysis(Base):
    __tablename__ = "tender_analyses"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    analysis_id: Mapped[str] = mapped_column(
        String(36),
        unique=True,
        index=True,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    boq_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    corrigendum_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    original_tender_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    report_json: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
