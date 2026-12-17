from datetime import date, datetime, timedelta, timezone
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)


class FieldLocation(Payload):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy_m: float | None = Field(None, ge=0, le=100000)


class CropProfileInput(Payload):
    field_location: FieldLocation | None = None
    field_id: str | None = Field(None, max_length=100)
    variety: str | None = Field(None, max_length=100)
    planting_date: date | None = None
    age_days: int | None = Field(None, ge=0, le=36500)
    stage: str | None = Field(None, max_length=120)
    growth_sign: str | None = Field(None, max_length=30)
    symptoms: str | None = Field(None, max_length=4000)

    @model_validator(mode="after")
    def check_age(self):
        if self.planting_date:
            age = (date.today() - self.planting_date).days
            if age < 0 or age > 36500 or self.age_days not in (None, age):
                raise ValueError("Planting date and age must agree.")
            self.age_days = age
        return self


class CropInput(Payload):
    profile: CropProfileInput | None = None
    name: str = Field(min_length=1, max_length=100)
    crop_type: str = Field(min_length=1, max_length=80)


class CaseInput(Payload):
    crop_type: str | None = Field(default=None, min_length=1, max_length=80)
    symptoms: str | None = Field(default=None, max_length=4000)
    duration_days: int | None = Field(default=None, ge=0, le=36500)
    spreading: bool | None = None
    other_leaves_affected: bool | None = None
    previous_treatment: str | None = Field(default=None, max_length=4000)
    observations: str | None = Field(default=None, max_length=4000)
    consent_for_training: bool = False

    @field_validator("consent_for_training", mode="before")
    @classmethod
    def explicit_consent(cls, value):
        if type(value) is not bool:
            raise ValueError("Use an explicit Boolean value for training consent.")
        return value


class CaseUpdate(CaseInput):
    revision: int = Field(ge=1)


class ReviewInput(Payload):
    revision: int = Field(ge=1)
    status: Literal["Under Expert Review", "Verified", "Unusable Image", "Insufficient Information"]
    comments: str = Field(min_length=1, max_length=4000)
    label: str | None = Field(default=None, max_length=164)
    training_suitable: bool = False


class CaptureInput(Payload):
    field_id: str | None = Field(None,max_length=100)
    variety: str | None = Field(None,max_length=100)
    age_days: int | None = Field(None,ge=0,le=36500)
    planting_date: str | None = Field(None,max_length=10)
    growth_sign: Literal["shoots","swollen","headOut","pollen","tassel","silk","softGrain"] | None = None

    @field_validator("planting_date")
    @classmethod
    def valid_date(cls,value):
        from datetime import date
        if value and date.fromisoformat(value)>date.today():
            raise ValueError("Future planting date")
        return value

    weather_celsius: float | None = Field(None,ge=-100,le=70)
    weather_time: str | None = Field(None,max_length=50)
    stage: str | None = Field(None,max_length=120)
    irrigation: str | None = Field(None,max_length=400)
    fertilizer: str | None = Field(None,max_length=400)
    soil_notes: str | None = Field(None,max_length=400)
    recent_weather: str | None = Field(None,max_length=400)
    excess_nitrogen: bool | None = None
    symptoms: str | None = Field(None, max_length=4000)
    previous_treatment: str | None = Field(None, max_length=4000)
    observations: str | None = Field(None, max_length=4000)
    duration_days: int | None = Field(None, ge=0, le=36500)
    spreading: bool | None = None
    other_leaves_affected: bool | None = None
    wet_leaves: bool | None = None
    waterlogged: bool | None = None
    captured_at: datetime | None = None
    leaf_tag: str | None = Field(default=None, max_length=100)
    view: Literal["face_on", "oblique"] | None = None
    leaf_side: Literal["upper", "lower"] | None = None
    lighting: Literal["indirect_daylight", "direct_sun", "artificial"] | None = None
    distance_cm: float | None = Field(default=None, gt=0, le=10000)

    @field_validator("captured_at")
    @classmethod
    def timezone_aware_capture_time(cls, value):
        if value is not None and (value.tzinfo is None or value > datetime.now(timezone.utc) + timedelta(minutes=5)):
            raise ValueError("Capture time must include a timezone and cannot be in the future.")
        return value


class WeeklyCheckInput(Payload):
    week_start: date
    new_plant_id: UUID | None = None
    gps: FieldLocation | None = None
    capture_mode: Literal["fixed_burst", "manual"] = "manual"
    captures: list[CaptureInput] = Field(min_length=2, max_length=5)

    @field_validator("week_start")
    @classmethod
    def monday_not_in_future(cls, value):
        if value.weekday() != 0:
            raise ValueError("The weekly check date must be a Monday.")
        if value > datetime.now(timezone.utc).date() + timedelta(days=1):
            raise ValueError("The weekly check date cannot be in the future.")
        return value

    @model_validator(mode="after")
    def comparable_photos_are_tagged(self):
        required = ("leaf_tag",) if self.capture_mode == "fixed_burst" else ("leaf_tag", "view", "leaf_side", "lighting", "distance_cm")
        tags = []
        for capture in self.captures:
            if any(getattr(capture, field) is None for field in required):
                raise ValueError("Each photo needs a leaf tag, angle, side, lighting, and distance.")
            tags.append(capture.leaf_tag.casefold())
        if len(tags) != len(set(tags)):
            raise ValueError("Each photo needs a different leaf tag.")
        return self
