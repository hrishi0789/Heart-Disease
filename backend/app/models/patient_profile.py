from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PatientProfile(Base):
    __tablename__ = "patient_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), unique=True, index=True)

    age: Mapped[int] = mapped_column(Integer)
    sex: Mapped[int] = mapped_column(Integer)
    cp: Mapped[int] = mapped_column(Integer)
    trestbps: Mapped[float] = mapped_column(Float)
    chol: Mapped[float] = mapped_column(Float)
    fbs: Mapped[int] = mapped_column(Integer)
    restecg: Mapped[int] = mapped_column(Integer)
    thalach: Mapped[float] = mapped_column(Float)
    exang: Mapped[int] = mapped_column(Integer)
    oldpeak: Mapped[float] = mapped_column(Float)
    slope: Mapped[int] = mapped_column(Integer)
    ca: Mapped[int] = mapped_column(Integer)
    thal: Mapped[int] = mapped_column(Integer)

    height_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    bmi: Mapped[float | None] = mapped_column(Float, nullable=True)
    smoking: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    alcohol_intake: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    physical_activity: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    user: Mapped["User"] = relationship("User", back_populates="patient_profile")
    risk_records: Mapped[list["RiskRecord"]] = relationship("RiskRecord", back_populates="patient")
    digital_twin: Mapped["DigitalTwin"] = relationship("DigitalTwin", back_populates="patient", uselist=False)
    alerts: Mapped[list["Alert"]] = relationship("Alert", back_populates="patient")
    scenario_logs: Mapped[list["ScenarioLog"]] = relationship("ScenarioLog", back_populates="patient")
