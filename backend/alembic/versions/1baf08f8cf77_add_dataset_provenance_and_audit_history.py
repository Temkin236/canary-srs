"""add_dataset_provenance_and_audit_history

Revision ID: 1baf08f8cf77
Revises: 66c6c2828ddf
Create Date: 2026-11-29 21:08:06.387231

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "1baf08f8cf77"
down_revision: Union[str, Sequence[str], None] = "66c6c2828ddf"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. dataset_provenance
    op.create_table(
        "dataset_provenance",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=True),
        sa.Column("audit_id", sa.String(length=36), nullable=True),
        sa.Column("dataset_name", sa.String(length=256), nullable=False),
        sa.Column("original_filename", sa.String(length=256), nullable=False),
        sa.Column("source_type", sa.String(length=64), nullable=False),
        sa.Column("source_description", sa.Text(), nullable=True),
        sa.Column("submitted_by", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("original_content_sha256", sa.String(length=64), nullable=False),
        sa.Column("canonical_content_sha256", sa.String(length=64), nullable=True),
        sa.Column("canonical_algorithm", sa.String(length=32), nullable=False),
        sa.Column("current_version_number", sa.Integer(), nullable=False),
        sa.Column("record_count", sa.Integer(), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("detected_format", sa.String(length=32), nullable=False),
        sa.Column("retention_expires_at", sa.DateTime(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["audit_id"], ["audits.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_dataset_provenance_id"), "dataset_provenance", ["id"], unique=False
    )
    op.create_index(
        op.f("ix_dataset_provenance_org_id"), "dataset_provenance", ["organization_id"], unique=False
    )
    op.create_index(
        op.f("ix_dataset_provenance_audit_id"), "dataset_provenance", ["audit_id"], unique=False
    )
    op.create_index(
        op.f("ix_dataset_provenance_orig_hash"),
        "dataset_provenance",
        ["original_content_sha256"],
        unique=False,
    )
    op.create_index(
        op.f("ix_dataset_provenance_status"), "dataset_provenance", ["status"], unique=False
    )

    # 2. dataset_versions
    op.create_table(
        "dataset_versions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("provenance_id", sa.String(length=36), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("parent_version_id", sa.String(length=36), nullable=True),
        sa.Column("content_sha256", sa.String(length=64), nullable=False),
        sa.Column("canonical_content_sha256", sa.String(length=64), nullable=True),
        sa.Column("schema_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("record_count", sa.Integer(), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("transformation_summary", sa.Text(), nullable=True),
        sa.Column("created_by", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("processing_metadata", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(
            ["parent_version_id"], ["dataset_versions.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["provenance_id"], ["dataset_provenance.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provenance_id", "version_number", name="uq_provenance_version_num"),
    )
    op.create_index(op.f("ix_dataset_versions_id"), "dataset_versions", ["id"], unique=False)
    op.create_index(
        op.f("ix_dataset_versions_prov_id"), "dataset_versions", ["provenance_id"], unique=False
    )
    op.create_index(
        op.f("ix_dataset_versions_hash"), "dataset_versions", ["content_sha256"], unique=False
    )

    # 3. provenance_events
    op.create_table(
        "provenance_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=True),
        sa.Column("provenance_id", sa.String(length=36), nullable=False),
        sa.Column("dataset_version_id", sa.String(length=36), nullable=True),
        sa.Column("actor_user_id", sa.String(length=128), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("event_timestamp", sa.DateTime(), nullable=False),
        sa.Column("event_sequence", sa.Integer(), nullable=False),
        sa.Column("previous_event_hash", sa.String(length=64), nullable=False),
        sa.Column("event_hash", sa.String(length=64), nullable=False),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["dataset_version_id"], ["dataset_versions.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["provenance_id"], ["dataset_provenance.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provenance_id", "event_sequence", name="uq_provenance_event_seq"),
    )
    op.create_index(op.f("ix_provenance_events_id"), "provenance_events", ["id"], unique=False)
    op.create_index(
        op.f("ix_provenance_events_prov_id"), "provenance_events", ["provenance_id"], unique=False
    )
    op.create_index(
        "ix_provenance_events_seq", "provenance_events", ["provenance_id", "event_sequence"], unique=False
    )
    op.create_index(
        op.f("ix_provenance_events_type"), "provenance_events", ["event_type"], unique=False
    )
    op.create_index(
        op.f("ix_provenance_events_hash"), "provenance_events", ["event_hash"], unique=False
    )

    # 4. processing_snapshots
    op.create_table(
        "processing_snapshots",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("provenance_id", sa.String(length=36), nullable=True),
        sa.Column("dataset_version_id", sa.String(length=36), nullable=True),
        sa.Column("audit_id", sa.String(length=36), nullable=True),
        sa.Column("benchmark_run_id", sa.String(length=36), nullable=True),
        sa.Column("execution_type", sa.String(length=32), nullable=False),
        sa.Column("engine_version", sa.String(length=32), nullable=False),
        sa.Column("app_version", sa.String(length=32), nullable=False),
        sa.Column("git_commit", sa.String(length=40), nullable=True),
        sa.Column("dataset_content_hash", sa.String(length=64), nullable=False),
        sa.Column("detector_configurations", sa.JSON(), nullable=False),
        sa.Column("threshold_snapshot", sa.JSON(), nullable=False),
        sa.Column("summary_metrics", sa.JSON(), nullable=False),
        sa.Column("execution_duration_ms", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["audit_id"], ["audits.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["benchmark_run_id"], ["benchmark_runs.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["dataset_version_id"], ["dataset_versions.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["provenance_id"], ["dataset_provenance.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_processing_snapshots_id"), "processing_snapshots", ["id"], unique=False
    )
    op.create_index(
        op.f("ix_processing_snapshots_prov_id"),
        "processing_snapshots",
        ["provenance_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_processing_snapshots_audit_id"),
        "processing_snapshots",
        ["audit_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_processing_snapshots_bench_id"),
        "processing_snapshots",
        ["benchmark_run_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("processing_snapshots")
    op.drop_table("provenance_events")
    op.drop_table("dataset_versions")
    op.drop_table("dataset_provenance")
