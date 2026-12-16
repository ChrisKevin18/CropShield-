from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from database.database import Base


def new_id():
    return uuid4().hex


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


class Farmer(Base):
    __tablename__ = "farmers"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    handle: Mapped[str] = mapped_column(String(64), unique=True)
    role: Mapped[str] = mapped_column(String(16))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[str] = mapped_column(String(40), default=utc_now)


class Crop(Base):
    __tablename__ = "crops"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    farmer_id: Mapped[str] = mapped_column(ForeignKey("farmers.id"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    crop_type: Mapped[str] = mapped_column(String(80))
    baseline_image_id: Mapped[str | None] = mapped_column(ForeignKey("uploaded_images.id"))
    created_at: Mapped[str] = mapped_column(String(40), default=utc_now)


class RemovedCrop(Base):
    __tablename__ = "removed_crops"
    crop_id: Mapped[str] = mapped_column(ForeignKey("crops.id"), primary_key=True)


class CropProfile(Base):
    __tablename__ = "crop_profiles"
    crop_id: Mapped[str] = mapped_column(ForeignKey("crops.id"), primary_key=True)
    details: Mapped[dict] = mapped_column(JSON)


class UploadedImage(Base):
    __tablename__ = "uploaded_images"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    farmer_id: Mapped[str] = mapped_column(ForeignKey("farmers.id"), index=True)
    path: Mapped[str] = mapped_column(String(96), unique=True)
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    format: Mapped[str] = mapped_column(String(8))
    uploaded_at: Mapped[str] = mapped_column(String(40), default=utc_now)


class DiseasePrediction(Base):
    __tablename__ = "disease_predictions"
    image_id: Mapped[str] = mapped_column(ForeignKey("uploaded_images.id"), primary_key=True)
    outcome: Mapped[dict] = mapped_column(JSON)
    internal_candidates: Mapped[dict] = mapped_column(JSON)


class SeverityRecord(Base):
    __tablename__ = "severity_records"
    image_id: Mapped[str] = mapped_column(ForeignKey("uploaded_images.id"), primary_key=True)
    outcome: Mapped[dict] = mapped_column(JSON)


class DailyMonitoring(Base):
    __tablename__ = "daily_monitoring"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    crop_id: Mapped[str] = mapped_column(ForeignKey("crops.id"), index=True)
    image_id: Mapped[str] = mapped_column(ForeignKey("uploaded_images.id"), unique=True)
    captured_at: Mapped[str] = mapped_column(String(40), index=True)
    capture: Mapped[dict] = mapped_column(JSON)


class WeeklyCheck(Base):
    __tablename__ = "weekly_checks"
    __table_args__ = (UniqueConstraint("crop_id", "week_start"),)
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    crop_id: Mapped[str] = mapped_column(ForeignKey("crops.id"), index=True)
    week_start: Mapped[str] = mapped_column(String(10), index=True)
    created_at: Mapped[str] = mapped_column(String(40), default=utc_now)
    report: Mapped[dict] = mapped_column(JSON)
    photo_ids: Mapped[list[str]] = mapped_column(JSON)
    photo_hashes: Mapped[list[str]] = mapped_column(JSON)


class TrainingLabel(Base):
    __tablename__ = "training_labels"
    id: Mapped[str] = mapped_column(String(164), primary_key=True)
    details: Mapped[dict] = mapped_column(JSON)


class UnknownDiseaseCase(Base):
    __tablename__ = "unknown_disease_cases"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    farmer_id: Mapped[str] = mapped_column(ForeignKey("farmers.id"), index=True)
    image_id: Mapped[str] = mapped_column(ForeignKey("uploaded_images.id"), unique=True)
    crop_type: Mapped[str | None] = mapped_column(String(80))
    symptoms: Mapped[str | None] = mapped_column(Text)
    duration_days: Mapped[int | None] = mapped_column(Integer)
    spreading: Mapped[bool | None] = mapped_column(Boolean)
    other_leaves_affected: Mapped[bool | None] = mapped_column(Boolean)
    previous_treatment: Mapped[str | None] = mapped_column(Text)
    observations: Mapped[str | None] = mapped_column(Text)
    consent_for_training: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_at: Mapped[str | None] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(32), default="Pending Review", index=True)
    verified_label_id: Mapped[str | None] = mapped_column(ForeignKey("training_labels.id"))
    expert_comments: Mapped[str | None] = mapped_column(Text)
    training_suitable: Mapped[bool] = mapped_column(Boolean, default=False)
    revision: Mapped[int] = mapped_column(Integer, default=0)
    uploaded_at: Mapped[str] = mapped_column(String(40), default=utc_now)

    __mapper_args__ = {"version_id_col": revision}


class AdditionalCaseImage(Base):
    __tablename__ = "additional_case_images"
    case_id: Mapped[str] = mapped_column(ForeignKey("unknown_disease_cases.id"), primary_key=True)
    image_id: Mapped[str] = mapped_column(ForeignKey("uploaded_images.id"), primary_key=True)


class ExpertReview(Base):
    __tablename__ = "expert_reviews"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    case_id: Mapped[str] = mapped_column(ForeignKey("unknown_disease_cases.id"), index=True)
    expert_id: Mapped[str] = mapped_column(ForeignKey("farmers.id"))
    action: Mapped[str] = mapped_column(String(32))
    label_id: Mapped[str | None] = mapped_column(ForeignKey("training_labels.id"))
    comments: Mapped[str] = mapped_column(Text)
    training_suitable: Mapped[bool] = mapped_column(Boolean)
    reviewed_at: Mapped[str] = mapped_column(String(40), default=utc_now)


class VerifiedTrainingImage(Base):
    __tablename__ = "verified_training_images"
    __table_args__ = (UniqueConstraint("case_id", "dataset_version"),)
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    case_id: Mapped[str] = mapped_column(ForeignKey("unknown_disease_cases.id"), index=True)
    label_id: Mapped[str] = mapped_column(ForeignKey("training_labels.id"))
    dataset_version: Mapped[str] = mapped_column(String(64), index=True)
    sha256: Mapped[str] = mapped_column(String(64))
    original_copy: Mapped[str] = mapped_column(Text)
    added_at: Mapped[str] = mapped_column(String(40), default=utc_now)


class ModelVersion(Base):
    __tablename__ = "model_versions"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    dataset_version: Mapped[str] = mapped_column(String(64))
    scope: Mapped[str] = mapped_column(String(64))
    backbone: Mapped[str] = mapped_column(String(32))
    evaluation: Mapped[dict] = mapped_column(JSON)
    registered_at: Mapped[str] = mapped_column(String(40), default=utc_now)
