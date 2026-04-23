from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class DigitalTwin(Base):
    __tablename__ = "digital_twins"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    patient_id: Mapped[str] = mapped_column(String(36), ForeignKey("patient_profiles.id"), unique=True, index=True)

    twin_state: Mapped[dict] = mapped_column(JSON)
    risk_history: Mapped[list] = mapped_column(JSON, default=list)
    last_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    simulation_horizon: Mapped[int] = mapped_column(Integer, default=0)

    patient: Mapped["PatientProfile"] = relationship("PatientProfile", back_populates="digital_twin")
