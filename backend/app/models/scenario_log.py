from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ScenarioLog(Base):
    __tablename__ = "scenario_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    patient_id: Mapped[str] = mapped_column(String(36), ForeignKey("patient_profiles.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    base_risk: Mapped[float] = mapped_column(Float)
    modified_risk: Mapped[float] = mapped_column(Float)
    risk_delta: Mapped[float] = mapped_column(Float)
    modifications: Mapped[dict] = mapped_column(JSON)
    shap_delta: Mapped[dict] = mapped_column(JSON)

    patient: Mapped["PatientProfile"] = relationship("PatientProfile", back_populates="scenario_logs")
