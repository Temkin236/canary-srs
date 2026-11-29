import datetime

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.db.session import Base


def get_utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


class BenchmarkSuite(Base):
    __tablename__ = "benchmark_suites"

    id = Column(String(36), primary_key=True, index=True)
    organization_id = Column(
        String(36),
        ForeignKey("organizations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    name = Column(String(128), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=get_utc_now, nullable=False)

    organization = relationship("Organization", back_populates="benchmark_suites")
    datasets = relationship(
        "BenchmarkDataset",
        back_populates="suite",
        cascade="all, delete-orphan",
        order_by="BenchmarkDataset.created_at.desc()",
    )
    runs = relationship(
        "BenchmarkRun",
        back_populates="suite",
        cascade="all, delete-orphan",
        order_by="BenchmarkRun.created_at.desc()",
    )


class BenchmarkDataset(Base):
    __tablename__ = "benchmark_datasets"

    id = Column(String(36), primary_key=True, index=True)
    suite_id = Column(
        String(36),
        ForeignKey("benchmark_suites.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = Column(String(128), nullable=False)
    version = Column(String(32), default="v1.0", nullable=False)
    source_type = Column(
        String(32), default="synthetic", nullable=False
    )  # synthetic, custom_upload
    content_hash = Column(String(64), nullable=False, index=True)
    sample_size = Column(Integer, default=0, nullable=False)
    category_distribution = Column(JSON, default=dict, nullable=False)
    records_json = Column(JSON, default=list, nullable=False)
    generator_config = Column(JSON, default=dict, nullable=False)
    created_at = Column(DateTime, default=get_utc_now, nullable=False)

    suite = relationship("BenchmarkSuite", back_populates="datasets")
    runs = relationship(
        "BenchmarkRun",
        back_populates="dataset",
        cascade="all, delete-orphan",
        order_by="BenchmarkRun.created_at.desc()",
    )

    __table_args__ = (Index("ix_benchmark_dataset_suite_version", "suite_id", "version"),)


class BenchmarkRun(Base):
    __tablename__ = "benchmark_runs"

    id = Column(String(36), primary_key=True, index=True)
    suite_id = Column(
        String(36),
        ForeignKey("benchmark_suites.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    dataset_id = Column(
        String(36),
        ForeignKey("benchmark_datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = Column(String(128), nullable=False)
    engine_version = Column(String(32), default="0.2.0", nullable=False)
    status = Column(
        String(32), default="completed", nullable=False, index=True
    )  # queued, running, completed, failed
    threshold_config = Column(JSON, default=dict, nullable=False)
    summary_metrics = Column(JSON, default=dict, nullable=False)
    per_detector_metrics = Column(JSON, default=dict, nullable=False)
    failure_samples = Column(JSON, default=list, nullable=False)
    calibration_results = Column(JSON, default=dict, nullable=False)
    error_message = Column(Text, nullable=True)
    execution_time_ms = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=get_utc_now, nullable=False)
    completed_at = Column(DateTime, nullable=True)

    suite = relationship("BenchmarkSuite", back_populates="runs")
    dataset = relationship("BenchmarkDataset", back_populates="runs")

    __table_args__ = (
        Index("ix_benchmark_run_status", "status"),
        Index("ix_benchmark_run_suite_dataset", "suite_id", "dataset_id"),
    )
