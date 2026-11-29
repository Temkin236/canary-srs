import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class DatasetVersionResponse(BaseModel):
    id: str
    provenance_id: str
    version_number: int
    parent_version_id: Optional[str] = None
    content_sha256: str
    canonical_content_sha256: Optional[str] = None
    schema_fingerprint: str
    record_count: int = 0
    file_size_bytes: int = 0
    transformation_summary: Optional[str] = None
    created_by: Optional[str] = None
    created_at: datetime.datetime
    processing_metadata: Dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(from_attributes=True)


class ProvenanceEventResponse(BaseModel):
    id: str
    organization_id: Optional[str] = None
    provenance_id: str
    dataset_version_id: Optional[str] = None
    actor_user_id: Optional[str] = None
    event_type: str
    event_timestamp: datetime.datetime
    event_sequence: int
    previous_event_hash: str
    event_hash: str
    payload_json: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


class ProcessingSnapshotResponse(BaseModel):
    id: str
    provenance_id: Optional[str] = None
    dataset_version_id: Optional[str] = None
    audit_id: Optional[str] = None
    benchmark_run_id: Optional[str] = None
    execution_type: str
    engine_version: str
    app_version: str
    git_commit: Optional[str] = None
    dataset_content_hash: str
    detector_configurations: Dict[str, Any] = Field(default_factory=dict)
    threshold_snapshot: Dict[str, Any] = Field(default_factory=dict)
    summary_metrics: Dict[str, Any] = Field(default_factory=dict)
    execution_duration_ms: int = 0
    status: str
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


class DatasetProvenanceResponse(BaseModel):
    id: str
    organization_id: Optional[str] = None
    audit_id: Optional[str] = None
    dataset_name: str
    original_filename: str
    source_type: str
    source_description: Optional[str] = None
    submitted_by: Optional[str] = None
    created_at: datetime.datetime
    original_content_sha256: str
    canonical_content_sha256: Optional[str] = None
    canonical_algorithm: str = "canary-canonical-v1"
    current_version_number: int = 1
    record_count: int = 0
    file_size_bytes: int = 0
    detected_format: str = "csv"
    retention_expires_at: Optional[datetime.datetime] = None
    status: str = "verified"
    metadata_json: Dict[str, Any] = Field(default_factory=dict)
    latest_verification: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)


class ProvenanceListResponse(BaseModel):
    items: List[DatasetProvenanceResponse]
    total: int
    page: int = 1
    page_size: int = 20


class ProvenanceVerificationResponse(BaseModel):
    provenance_id: str
    status: str
    total_events: int
    verified_events: int
    dataset_hash_valid: bool
    version_hashes_valid: bool
    chain_valid: bool
    earliest_inconsistency: Optional[str] = None
    verified_at: datetime.datetime
    details: Dict[str, Any] = Field(default_factory=dict)


class LineageNode(BaseModel):
    id: str
    label: str
    type: str  # origin, ingestion, validation, version, detection, review, export
    timestamp: datetime.datetime
    actor: Optional[str] = None
    status: str = "completed"
    details: Dict[str, Any] = Field(default_factory=dict)


class LineageEdge(BaseModel):
    source: str
    target: str
    relationship: str


class LineageGraphResponse(BaseModel):
    provenance_id: str
    nodes: List[LineageNode]
    edges: List[LineageEdge]
