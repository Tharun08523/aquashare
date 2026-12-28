"""SQLAlchemy ORM models implementing SRS Section 16 (Database Design).

All 13 entities, check constraints, unique constraints, and indexes are defined here.
Geometry is stored as GeoJSON text while using SQLite and converts cleanly to
PostGIS geometry columns during PostgreSQL migration.
"""

from datetime import date, datetime, timezone
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('admin', 'analyst')", name="ck_users_role"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="analyst")
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    reviews: Mapped[List["ReportReview"]] = relationship(back_populates="reviewer")
    scenarios: Mapped[List["AllocationScenario"]] = relationship(
        back_populates="creator", foreign_keys="AllocationScenario.created_by"
    )
    audit_logs: Mapped[List["AuditLog"]] = relationship(back_populates="user")


class DataSource(Base):
    __tablename__ = "data_sources"
    __table_args__ = (
        CheckConstraint(
            "data_type IN ('actual', 'sample', 'simulated')",
            name="ck_data_sources_data_type",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    publisher: Mapped[str] = mapped_column(String(160), nullable=False)
    url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    licence: Mapped[str] = mapped_column(String(160), nullable=False, default="Unspecified")
    observed_from: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    observed_to: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    downloaded_on: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    data_type: Mapped[str] = mapped_column(String(20), nullable=False, default="sample")
    spatial_coverage: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    crs: Mapped[Optional[str]] = mapped_column(String(60), nullable=True, default="EPSG:4326")
    processing_steps: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_withdrawn: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class Area(Base):
    __tablename__ = "areas"
    __table_args__ = (
        CheckConstraint(
            "level IN ('district', 'block', 'taluk', 'village', 'ward')",
            name="ck_areas_level",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    level: Mapped[str] = mapped_column(String(30), nullable=False, default="block")
    parent_id: Mapped[Optional[int]] = mapped_column(ForeignKey("areas.id"), nullable=True)
    geometry: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # GeoJSON text
    population: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    population_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id"), nullable=False, index=True)

    source: Mapped["DataSource"] = relationship()


class Waterbody(Base):
    __tablename__ = "waterbodies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_feature_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False, default="Unnamed", index=True)
    type: Mapped[str] = mapped_column(String(60), nullable=False, default="tank", index=True)
    area_ha: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    geometry: Mapped[str] = mapped_column(Text, nullable=False)  # GeoJSON geometry object text
    area_id: Mapped[Optional[int]] = mapped_column(ForeignKey("areas.id"), nullable=True, index=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id"), nullable=False, index=True)
    observed_on: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    area: Mapped[Optional["Area"]] = relationship()
    source: Mapped["DataSource"] = relationship()
    satellite_observations: Mapped[List["SatelliteObservation"]] = relationship(
        back_populates="waterbody", cascade="all, delete-orphan"
    )


class Station(Base):
    __tablename__ = "stations"
    __table_args__ = (
        CheckConstraint(
            "station_type IN ('rainfall', 'groundwater', 'both')",
            name="ck_stations_type",
        ),
        CheckConstraint("latitude >= -90 AND latitude <= 90", name="ck_stations_lat"),
        CheckConstraint("longitude >= -180 AND longitude <= 180", name="ck_stations_lon"),
        UniqueConstraint("code", "source_id", name="uq_station_code_source"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    station_type: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    area_id: Mapped[Optional[int]] = mapped_column(ForeignKey("areas.id"), nullable=True, index=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id"), nullable=False, index=True)

    area: Mapped[Optional["Area"]] = relationship()
    source: Mapped["DataSource"] = relationship()


class RainfallObservation(Base):
    __tablename__ = "rainfall_observations"
    __table_args__ = (
        CheckConstraint("rainfall_mm IS NULL OR rainfall_mm >= 0", name="ck_rainfall_non_negative"),
        CheckConstraint("normal_mm IS NULL OR normal_mm >= 0", name="ck_normal_non_negative"),
        UniqueConstraint("station_id", "observed_on", "source_id", name="uq_rainfall_station_date_source"),
        Index("ix_rainfall_observed_on", "observed_on"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    station_id: Mapped[int] = mapped_column(ForeignKey("stations.id"), nullable=False, index=True)
    observed_on: Mapped[date] = mapped_column(Date, nullable=False)
    rainfall_mm: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # Unknown is null, never 0
    normal_mm: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    unit: Mapped[str] = mapped_column(String(20), nullable=False, default="mm")
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id"), nullable=False, index=True)

    station: Mapped["Station"] = relationship()
    source: Mapped["DataSource"] = relationship()


class GroundwaterObservation(Base):
    __tablename__ = "groundwater_observations"
    __table_args__ = (
        CheckConstraint("depth_mbgl IS NULL OR depth_mbgl >= 0", name="ck_gw_depth_non_negative"),
        UniqueConstraint("station_id", "observed_on", "source_id", name="uq_gw_station_date_source"),
        Index("ix_groundwater_observed_on", "observed_on"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    station_id: Mapped[int] = mapped_column(ForeignKey("stations.id"), nullable=False, index=True)
    observed_on: Mapped[date] = mapped_column(Date, nullable=False)
    depth_mbgl: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    unit: Mapped[str] = mapped_column(String(20), nullable=False, default="mbgl")
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id"), nullable=False, index=True)

    station: Mapped["Station"] = relationship()
    source: Mapped["DataSource"] = relationship()


class SatelliteObservation(Base):
    __tablename__ = "satellite_observations"
    __table_args__ = (
        CheckConstraint("water_area_ha IS NULL OR water_area_ha >= 0", name="ck_sat_area_non_negative"),
        CheckConstraint("cloud_percent IS NULL OR (cloud_percent >= 0 AND cloud_percent <= 100)", name="ck_sat_cloud_range"),
        Index("ix_satellite_acquired_on", "acquired_on"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    waterbody_id: Mapped[int] = mapped_column(ForeignKey("waterbodies.id"), nullable=False, index=True)
    acquired_on: Mapped[date] = mapped_column(Date, nullable=False)
    sensor: Mapped[str] = mapped_column(String(80), nullable=False)
    resolution_m: Mapped[float] = mapped_column(Float, nullable=False)
    cloud_percent: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    water_area_ha: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    method: Mapped[str] = mapped_column(String(80), nullable=False, default="NDWI")
    quality_flag: Mapped[str] = mapped_column(String(40), nullable=False, default="clear")
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id"), nullable=False, index=True)

    waterbody: Mapped["Waterbody"] = relationship(back_populates="satellite_observations")
    source: Mapped["DataSource"] = relationship()


class ShortageReport(Base):
    __tablename__ = "shortage_reports"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'verified', 'rejected', 'duplicate', 'resolved')",
            name="ck_reports_status",
        ),
        CheckConstraint(
            "(latitude IS NULL AND longitude IS NULL) OR (latitude IS NOT NULL AND longitude IS NOT NULL)",
            name="ck_reports_coords_pair",
        ),
        CheckConstraint(
            "latitude IS NULL OR (latitude >= -90 AND latitude <= 90)",
            name="ck_reports_lat_range",
        ),
        CheckConstraint(
            "longitude IS NULL OR (longitude >= -180 AND longitude <= 180)",
            name="ck_reports_lon_range",
        ),
        Index("ix_shortage_reports_status", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    area_id: Mapped[Optional[int]] = mapped_column(ForeignKey("areas.id"), nullable=True, index=True)
    area_text: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(60), nullable=False, default="Water scarcity")
    description: Mapped[str] = mapped_column(Text, nullable=False)
    shortage_date: Mapped[date] = mapped_column(Date, nullable=False)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    contact_info: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)  # Admin-only (BR-07)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    tracking_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    area: Mapped[Optional["Area"]] = relationship()
    reviews: Mapped[List["ReportReview"]] = relationship(
        back_populates="report", cascade="all, delete-orphan", order_by="ReportReview.reviewed_at.desc()"
    )


class ReportReview(Base):
    __tablename__ = "report_reviews"
    __table_args__ = (
        CheckConstraint(
            "decision IN ('pending', 'verified', 'rejected', 'duplicate', 'resolved')",
            name="ck_report_reviews_decision",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("shortage_reports.id"), nullable=False, index=True)
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    decision: Mapped[str] = mapped_column(String(20), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    report: Mapped["ShortageReport"] = relationship(back_populates="reviews")
    reviewer: Mapped["User"] = relationship(back_populates="reviews")


class DroughtResult(Base):
    __tablename__ = "drought_results"
    __table_args__ = (
        CheckConstraint(
            "type IN ('meteorological', 'agricultural', 'hydrological')",
            name="ck_drought_type",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    area_id: Mapped[Optional[int]] = mapped_column(ForeignKey("areas.id"), nullable=True, index=True)
    area_label: Mapped[str] = mapped_column(String(120), nullable=False, default="Villupuram District")
    type: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    method_version: Mapped[str] = mapped_column(String(40), nullable=False, default="srs-1.0")
    inputs_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class AllocationScenario(Base):
    __tablename__ = "allocation_scenarios"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending_review', 'accepted', 'modified', 'rejected')",
            name="ck_allocation_status",
        ),
        CheckConstraint("supply >= 0", name="ck_allocation_supply_non_negative"),
        CheckConstraint("losses >= 0", name="ck_allocation_losses_non_negative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False, default="Allocation Scenario")
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    supply: Mapped[float] = mapped_column(Float, nullable=False)
    losses: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    unit: Mapped[str] = mapped_column(String(30), nullable=False, default="litres")
    inputs_json: Mapped[str] = mapped_column(Text, nullable=False)
    result_json: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending_review")
    review_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    creator: Mapped["User"] = relationship(back_populates="scenarios", foreign_keys=[created_by])


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    entity: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user: Mapped[Optional["User"]] = relationship(back_populates="audit_logs")
