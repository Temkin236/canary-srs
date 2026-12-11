import datetime
import uuid

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.db.session import Base


def get_utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


class DatasetProvenance(Base):
    __tablename__ = "dataset_provenance"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    organization_id = Column(
        String(36),
        ForeignKey("organizations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    audit_id = Column(
        String(36),
        ForeignKey("audits.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    dataset_name = Column(String(256), nullable=False)
    original_filename = Column(String(256), nullable=False)
    source_type = Column(
        String(64), default="csv_upload", nullable=False
    )  # csv_upload, jsonl_upload, synthetic_benchmark, internal_generated, imported
    source_description = Column(Text, nullable=True)
    submitted_by = Column(String(128), nullable=True)
    created_at = Column(DateTime, default=get_utc_now, nullable=False)
    original_content_sha256 = Column(String(64), nullable=False, index=True)
    canonical_content_sha256 = Column(String(64), nullable=True, index=True)
    canonical_algorithm = Column(String(32), default="canary-canonical-v1", nullable=False)
    current_version_number = Column(Integer, default=1, nullable=False)
    record_count = Column(Integer, default=0, nullable=False)
    file_size_bytes = Column(Integer, default=0, nullable=False)
    detected_format = Column(String(32), default="csv", nullable=False)
    retention_expires_at = Column(DateTime, nullable=True, index=True)
    # Statuses: verified, partial, legacy_unverified, integrity_warning, integrity_failed
    status = Column(String(32), default="verified", nullable=False, index=True)
    metadata_json = Column(JSON, default=dict, nullable=False)

    # Relationships
    organization = relationship("Organization", back_populates="dataset_provenances")
    audit = relationship("Audit", back_populates="dataset_provenance")
    versions = relationship(
        "DatasetVersion",
        back_populates="provenance",
        cascade="all, delete-orphan",
        order_by="DatasetVersion.version_number.asc()",
    )
    events = relationship(
        "ProvenanceEvent",
        back_populates="provenance",
        cascade="all, delete-orphan",
        order_by="ProvenanceEvent.event_sequence.asc()",
    )
    snapshots = relationship(
        "ProcessingSnapshot",
        back_populates="provenance",
        cascade="all, delete-orphan",
        order_by="ProcessingSnapshot.created_at.desc()",
    )


class DatasetVersion(Base):
    __tablename__ = "dataset_versions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    provenance_id = Column(
        String(36),
        ForeignKey("dataset_provenance.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_number = Column(Integer, nullable=False)
    parent_version_id = Column(
        String(36),
        ForeignKey("dataset_versions.id", ondelete="SET NULL"),
        nullable=True,
    )
    content_sha256 = Column(String(64), nullable=False, index=True)
    canonical_content_sha256 = Column(String(64), nullable=True, index=True)
    schema_fingerprint = Column(String(64), nullable=False)
    record_count = Column(Integer, default=0, nullable=False)
    file_size_bytes = Column(Integer, default=0, nullable=False)
    transformation_summary = Column(Text, nullable=True)
    created_by = Column(String(128), nullable=True)
    created_at = Column(DateTime, default=get_utc_now, nullable=False)
    processing_metadata = Column(JSON, default=dict, nullable=False)

    __table_args__ = (
        UniqueConstraint("provenance_id", "version_number", name="uq_provenance_version_num"),
    )

    provenance = relationship("DatasetProvenance", back_populates="versions")
    parent_version = relationship("DatasetVersion", remote_side=[id])


class ProvenanceEvent(Base):
    __tablename__ = "provenance_events"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    organization_id = Column(
        String(36),
        ForeignKey("organizations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    provenance_id = Column(
        String(36),
        ForeignKey("dataset_provenance.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    dataset_version_id = Column(
        String(36),
        ForeignKey("dataset_versions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    actor_user_id = Column(String(128), nullable=True)
    event_type = Column(String(64), nullable=False, index=True)
    event_timestamp = Column(DateTime, default=get_utc_now, nullable=False)
    event_sequence = Column(Integer, nullable=False)
    previous_event_hash = Column(String(64), nullable=False)
    event_hash = Column(String(64), nullable=False, index=True)
    payload_json = Column(JSON, default=dict, nullable=False)
    created_at = Column(DateTime, default=get_utc_now, nullable=False)

    __table_args__ = (
        UniqueConstraint("provenance_id", "event_sequence", name="uq_provenance_event_seq"),
        Index("ix_provenance_events_seq", "provenance_id", "event_sequence"),
    )

    provenance = relationship("DatasetProvenance", back_populates="events")


class ProcessingSnapshot(Base):
    __tablename__ = "processing_snapshots"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    provenance_id = Column(
        String(36),
        ForeignKey("dataset_provenance.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    dataset_version_id = Column(
        String(36),
        ForeignKey("dataset_versions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    audit_id = Column(
        String(36),
        ForeignKey("audits.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    benchmark_run_id = Column(
        String(36),
        ForeignKey("benchmark_runs.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    execution_type = Column(
        String(32), default="audit_detection", nullable=False
    )  # audit_detection, benchmark_evaluation
    engine_version = Column(String(32), default="0.2.0", nullable=False)
    app_version = Column(String(32), default="0.2.0", nullable=False)
    git_commit = Column(String(40), nullable=True)
    dataset_content_hash = Column(String(64), nullable=False)
    detector_configurations = Column(JSON, default=dict, nullable=False)
    threshold_snapshot = Column(JSON, default=dict, nullable=False)
    summary_metrics = Column(JSON, default=dict, nullable=False)
    execution_duration_ms = Column(Integer, default=0, nullable=False)
    status = Column(String(32), default="completed", nullable=False)
    created_at = Column(DateTime, default=get_utc_now, nullable=False)

    provenance = relationship("DatasetProvenance", back_populates="snapshots")
