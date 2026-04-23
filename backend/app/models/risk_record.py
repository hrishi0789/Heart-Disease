from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from sqlalchemy import JSON, DateTime, Enum as SQLEnum, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class RiskLabel(str, Enum):
    low = "low"
    moderate = "moderate"
    high = "high"


class RiskRecord(Base):
    __tablename__ = "risk_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    patient_id: Mapped[str] = mapped_column(String(36), ForeignKey("patient_profiles.id"), index=True)
    predicted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    risk_score_raw: Mapped[float] = mapped_column(Float)
    risk_score_calibrated: Mapped[float] = mapped_column(Float)
    risk_label: Mapped[RiskLabel] = mapped_column(SQLEnum(RiskLabel))
    model_used: Mapped[str] = mapped_column(String(50))

    shap_values: Mapped[dict] = mapped_column(JSON)
    top_features: Mapped[list] = mapped_column(JSON)
    input_snapshot: Mapped[dict] = mapped_column(JSON)

    patient: Mapped["PatientProfile"] = relationship("PatientProfile", back_populates="risk_records")
