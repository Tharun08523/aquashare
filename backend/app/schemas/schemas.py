"""Pydantic v2 request and response schemas with strict server-side validation."""

from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

DataType = Literal["actual", "sample", "simulated"]
ReportStatus = Literal["pending", "verified", "rejected", "duplicate", "resolved"]
ReviewDecision = Literal["verified", "rejected", "duplicate", "resolved"]
AllocationReviewDecision = Literal["accepted", "modified", "rejected"]


# --- Auth ---
class LoginRequest(BaseModel):
    username: str = Field(min_length=2, max_length=80)
    password: str = Field(min_length=4, max_length=128)


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    full_name: str
    role: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserSummary


# --- Data sources ---
class DataSourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    publisher: str
    url: Optional[str] = None
    licence: str
    observed_from: Optional[date] = None
    observed_to: Optional[date] = None
    downloaded_on: Optional[date] = None
    data_type: DataType
    spatial_coverage: Optional[str] = None
    crs: Optional[str] = None
    processing_steps: Optional[str] = None
    notes: Optional[str] = None
    is_withdrawn: bool = False


# --- Reports ---
class ReportCreate(BaseModel):
    area_text: str = Field(min_length=2, max_length=120)
    category: str = Field(default="Water scarcity", min_length=2, max_length=60)
    description: str = Field(min_length=10, max_length=1000)
    shortage_date: date
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    contact_info: Optional[str] = Field(default=None, max_length=160)

    @field_validator("area_text", "description", "category")
    @classmethod
    def strip_text(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @field_validator("shortage_date")
    @classmethod
    def no_future_date(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("Shortage date cannot be in the future.")
        return v

    @model_validator(mode="after")
    def coords_must_be_pair(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Both latitude and longitude must be provided together, or both omitted.")
        return self


class ReportCreateResponse(BaseModel):
    id: int
    tracking_code: str
    status: ReportStatus
    message: str


class ReportTrackRequest(BaseModel):
    tracking_code: str = Field(min_length=4, max_length=40)


class ReportTrackResponse(BaseModel):
    status: ReportStatus
    area_text: str
    category: str
    shortage_date: date
    submitted_at: datetime
    latest_note: Optional[str] = None


class PublicReportOut(BaseModel):
    """Publicly safe report view (BR-07): no tracking hash, no contact info, approximate coords."""
    id: int
    area_text: str
    category: str
    description: str
    shortage_date: date
    status: ReportStatus
    approx_latitude: Optional[float] = None
    approx_longitude: Optional[float] = None
    created_at: datetime


class AdminReportOut(BaseModel):
    id: int
    area_text: str
    category: str
    description: str
    shortage_date: date
    status: ReportStatus
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    contact_info: Optional[str] = None
    created_at: datetime
    reviews: List[Dict[str, Any]] = []


class ReportReviewUpdate(BaseModel):
    status: ReviewDecision
    note: str = Field(min_length=2, max_length=500)


# --- Drought calculation (SRS Section 9.2) ---
class DroughtCalculateRequest(BaseModel):
    area_label: str = Field(default="Villupuram District", min_length=2, max_length=120)
    period_start: date
    period_end: date
    # Meteorological inputs (optional so Insufficient data is returned honestly)
    actual_rainfall_mm: Optional[float] = Field(default=None, ge=0)
    normal_rainfall_mm: Optional[float] = Field(default=None, gt=0)
    # Agricultural inputs
    ndvi_current: Optional[float] = Field(default=None, ge=-1, le=1)
    ndvi_baseline: Optional[float] = Field(default=None, ge=-1, le=1)
    # Hydrological inputs
    water_area_current_ha: Optional[float] = Field(default=None, ge=0)
    water_area_baseline_ha: Optional[float] = Field(default=None, gt=0)
    groundwater_depth_current_mbgl: Optional[float] = Field(default=None, ge=0)
    groundwater_depth_baseline_mbgl: Optional[float] = Field(default=None, ge=0)
    save_result: bool = True

    @model_validator(mode="after")
    def validate_period(self):
        if self.period_end < self.period_start:
            raise ValueError("period_end must be on or after period_start.")
        return self


# --- Allocation (SRS Section 9.4) ---
class AllocationAreaInput(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    population: int = Field(ge=0)
    other_demand_litres: float = Field(default=0.0, ge=0)
    max_capacity_litres: Optional[float] = Field(default=None, ge=0)


class AllocationCreateRequest(BaseModel):
    title: str = Field(default="District Water Allocation Proposal", min_length=2, max_length=160)
    available_supply_litres: float = Field(ge=0)
    losses_litres: float = Field(default=0.0, ge=0)
    lpcd: float = Field(default=55.0, gt=0, le=500)
    days: int = Field(default=1, ge=1, le=365)
    areas: List[AllocationAreaInput] = Field(min_length=1, max_length=100)


class AllocationReviewRequest(BaseModel):
    decision: AllocationReviewDecision
    review_note: str = Field(min_length=3, max_length=1000)
