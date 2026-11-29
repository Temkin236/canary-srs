import datetime
import hashlib
import io
import json
import logging
import os
import re
import time
import unicodedata
import uuid
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.core.security import sanitize_csv_field
from app.models.provenance import (
    DatasetProvenance,
    DatasetVersion,
    ProcessingSnapshot,
    ProvenanceEvent,
)
from app.schemas.provenance import (
    LineageEdge,
    LineageGraphResponse,
    LineageNode,
    ProvenanceVerificationResponse,
)

logger = logging.getLogger(__name__)

GENESIS_PREVIOUS_HASH = "0" * 64
CANONICAL_ALGORITHM = "canary-canonical-v1"
ENGINE_VERSION = "0.2.0"
HEX_64_PATTERN = re.compile(r"^[0-9a-fA-F]{64}$")


def get_utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def compute_content_sha256(content_bytes: bytes) -> str:
    """Computes exact bitwise SHA-256 hex digest of raw content bytes."""
    return hashlib.sha256(content_bytes).hexdigest()


def normalize_key(k: Any) -> str:
    """Normalizes record key names removing UTF-8 BOM, boundary whitespace, and applying NFC."""
    s = unicodedata.normalize("NFC", str(k)).strip()
    return s.lstrip("\ufeff").strip()


def normalize_record_value(val: Any) -> Any:
    """Normalizes record values to ensure deterministic canonicalization."""
    if val is None:
        return None
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return val
    s = str(val)
    # Strip UTF-8 BOM if present, normalize to Unicode NFC and trim boundary whitespace
    clean_s = s.lstrip("\ufeff")
    return unicodedata.normalize("NFC", clean_s).strip()


def compute_canonical_sha256(
    records: List[Dict[str, Any]],
) -> Tuple[str, str]:
    """
    Computes a deterministic canonical SHA-256 hash and schema fingerprint.
    Distinguishes byte-level file hash from logical-content hash:
    - Normalizes keys and string values to NFC Unicode and trims boundary whitespace.
    - Strips UTF-8 BOM sequences from headers and content.
    - Standardizes key names and sorts keys lexicographically.
    - Sorts records deterministically by (task_id, worker_id, answer, tie_breaker).
    - Serializes with compact UTF-8 JSON (no whitespace after separators).
    Returns (canonical_content_sha256, schema_fingerprint).
    """
    if not records:
        empty_json = b"[]"
        return hashlib.sha256(empty_json).hexdigest(), hashlib.sha256(b"empty").hexdigest()

    # 1. Determine schema fingerprint from sorted all seen normalized keys
    all_keys = sorted({normalize_key(k) for r in records for k in r.keys()})
    schema_fingerprint = hashlib.sha256(
        json.dumps(all_keys, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    # 2. Normalize records
    normalized_records = []
    for r in records:
        norm_r = {normalize_key(k): normalize_record_value(v) for k, v in r.items()}
        normalized_records.append(norm_r)

    # 3. Deterministic sort key
    def sort_key(item: Dict[str, Any]) -> Tuple[str, str, str, str]:
        t_id = "" if item.get("task_id") is None else str(item.get("task_id"))
        w_id = "" if item.get("worker_id") is None else str(item.get("worker_id"))
        ans = "" if item.get("answer") is None else str(item.get("answer"))
        tie_breaker = json.dumps(item, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return (t_id, w_id, ans, tie_breaker)

    sorted_records = sorted(normalized_records, key=sort_key)

    # 4. Canonical serialization
    canonical_bytes = json.dumps(
        sorted_records,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")

    canonical_hash = hashlib.sha256(canonical_bytes).hexdigest()
    return canonical_hash, schema_fingerprint


def compute_event_hash(
    sequence: int,
    previous_hash: str,
    provenance_id: str,
    event_type: str,
    timestamp: datetime.datetime,
    payload: Dict[str, Any],
    actor_user_id: Optional[str] = None,
    dataset_version_id: Optional[str] = None,
) -> str:
    """
    Generates deterministic SHA-256 digest for an event in the tamper-evident chain.
    """
    ts_str = (
        timestamp.replace(tzinfo=datetime.timezone.utc).isoformat()
        if timestamp.tzinfo is None
        else timestamp.isoformat()
    )

    canonical_dict = {
        "actor": actor_user_id,
        "event_type": event_type,
        "payload": payload,
        "previous_hash": previous_hash,
        "provenance_id": provenance_id,
        "sequence": sequence,
        "timestamp": ts_str,
        "version_id": dataset_version_id,
    }

    canonical_bytes = json.dumps(
        canonical_dict,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")

    return hashlib.sha256(canonical_bytes).hexdigest()


def record_provenance_event(
    db: Session,
    provenance_id: str,
    event_type: str,
    payload: Dict[str, Any],
    actor_user_id: Optional[str] = None,
    dataset_version_id: Optional[str] = None,
    organization_id: Optional[str] = None,
    timestamp: Optional[datetime.datetime] = None,
    max_retries: int = 3,
) -> ProvenanceEvent:
    """
    Appends an event to the hash-linked provenance chain in a transaction-safe manner.
    Uses pessimistic row-locking on the parent DatasetProvenance record where supported,
    along with savepoint isolation and optimistic retries on sequence collision.
    Guarantees no duplicate sequence numbers, no broken links, and atomic rollback.
    """
    now_utc = timestamp or get_utc_now()

    # Attempt row-locking parent DatasetProvenance if supported by the DB dialect
    try:
        db.query(DatasetProvenance).filter(
            DatasetProvenance.id == provenance_id
        ).with_for_update().first()
    except Exception:
        # SQLite or non-supporting dialect passes through to savepoint retry loop
        pass

    for attempt in range(max_retries):
        sp = db.begin_nested()
        try:
            # Query the latest event in the sequence for this provenance
            last_event = (
                db.query(ProvenanceEvent)
                .filter(ProvenanceEvent.provenance_id == provenance_id)
                .order_by(ProvenanceEvent.event_sequence.desc())
                .first()
            )

            next_sequence = (last_event.event_sequence + 1) if last_event else 1
            previous_hash = last_event.event_hash if last_event else GENESIS_PREVIOUS_HASH

            event_hash = compute_event_hash(
                sequence=next_sequence,
                previous_hash=previous_hash,
                provenance_id=provenance_id,
                event_type=event_type,
                timestamp=now_utc,
                payload=payload,
                actor_user_id=actor_user_id,
                dataset_version_id=dataset_version_id,
            )

            event = ProvenanceEvent(
                id=str(uuid.uuid4()),
                organization_id=organization_id,
                provenance_id=provenance_id,
                dataset_version_id=dataset_version_id,
                actor_user_id=actor_user_id,
                event_type=event_type,
                event_timestamp=now_utc,
                event_sequence=next_sequence,
                previous_event_hash=previous_hash,
                event_hash=event_hash,
                payload_json=payload,
                created_at=now_utc,
            )
            db.add(event)
            db.flush()
            sp.commit()
            return event
        except (IntegrityError, OperationalError) as exc:
            sp.rollback()
            if attempt == max_retries - 1:
                logger.error(
                    "Exhausted %d retries appending event to provenance %s: %s",
                    max_retries,
                    provenance_id,
                    exc,
                )
                raise
            time.sleep(0.02 * (2**attempt))

    raise RuntimeError(f"Failed to record event for provenance {provenance_id}")


def verify_event_chain(
    db: Session,
    provenance_id: str,
) -> ProvenanceVerificationResponse:
    """
    Verifies the tamper-evident hash chain and content integrity of a dataset provenance.
    Detects reordered, modified, inserted, or deleted events.
    Checks stored hash format, version hash consistency, and performs independent content
    rehashing when original source bytes are available on disk.
    Returns structured verification results without mutating historical data.
    """
    provenance = db.query(DatasetProvenance).filter(DatasetProvenance.id == provenance_id).first()
    if not provenance:
        return ProvenanceVerificationResponse(
            provenance_id=provenance_id,
            status="verification_failed",
            total_events=0,
            verified_events=0,
            dataset_hash_valid=False,
            version_hashes_valid=False,
            chain_valid=False,
            earliest_inconsistency="Dataset provenance record not found",
            verified_at=get_utc_now(),
            details={"error": "Record not found"},
        )

    # Check stored hash format
    stored_hash_format_valid = bool(
        provenance.original_content_sha256
        and HEX_64_PATTERN.match(provenance.original_content_sha256)
    )
    if provenance.canonical_content_sha256:
        stored_hash_format_valid = stored_hash_format_valid and bool(
            HEX_64_PATTERN.match(provenance.canonical_content_sha256)
        )

    events = (
        db.query(ProvenanceEvent)
        .filter(ProvenanceEvent.provenance_id == provenance_id)
        .order_by(ProvenanceEvent.event_sequence.asc())
        .all()
    )

    total_events = len(events)
    if total_events == 0:
        return ProvenanceVerificationResponse(
            provenance_id=provenance_id,
            status="legacy_unverified",
            total_events=0,
            verified_events=0,
            dataset_hash_valid=stored_hash_format_valid,
            version_hashes_valid=True,
            chain_valid=True,
            earliest_inconsistency=None,
            verified_at=get_utc_now(),
            details={
                "message": "No append-only events recorded for legacy dataset",
                "content_rehash_status": "source_bytes_unavailable",
                "stored_hash_format_valid": stored_hash_format_valid,
                "rehashing_note": "Legacy record without recorded append-only event chain.",
            },
        )

    verified_events = 0
    expected_prev_hash = GENESIS_PREVIOUS_HASH
    earliest_inconsistency: Optional[str] = None
    chain_valid = True

    for idx, ev in enumerate(events, start=1):
        # 1. Verify sequence order
        if ev.event_sequence != idx:
            earliest_inconsistency = (
                f"Sequence mismatch at index {idx}: expected {idx}, found {ev.event_sequence}"
            )
            chain_valid = False
            break

        # 2. Verify previous hash chaining
        if ev.previous_event_hash != expected_prev_hash:
            earliest_inconsistency = (
                f"Previous hash broken at sequence {ev.event_sequence}: "
                f"expected {expected_prev_hash[:16]}..., found {ev.previous_event_hash[:16]}..."
            )
            chain_valid = False
            break

        # 3. Verify event hash computation
        recomputed_hash = compute_event_hash(
            sequence=ev.event_sequence,
            previous_hash=ev.previous_event_hash,
            provenance_id=ev.provenance_id,
            event_type=ev.event_type,
            timestamp=ev.event_timestamp,
            payload=ev.payload_json,
            actor_user_id=ev.actor_user_id,
            dataset_version_id=ev.dataset_version_id,
        )

        if ev.event_hash != recomputed_hash:
            earliest_inconsistency = (
                f"Payload altered at seq {ev.event_sequence} ({ev.event_type}): "
                f"hash {ev.event_hash[:16]}... != computed {recomputed_hash[:16]}..."
            )
            chain_valid = False
            break

        expected_prev_hash = ev.event_hash
        verified_events += 1

    # 4. Check stored hash format first
    if not stored_hash_format_valid and not earliest_inconsistency:
        earliest_inconsistency = (
            "Stored original_content_sha256 or canonical_content_sha256 has invalid hex format"
        )

    # 5. Check versions integrity
    versions = (
        db.query(DatasetVersion)
        .filter(DatasetVersion.provenance_id == provenance_id)
        .order_by(DatasetVersion.version_number.asc())
        .all()
    )
    version_hashes_valid = True
    if versions:
        # Check that version 1 matches original content hash
        v1 = versions[0]
        if v1.content_sha256 != provenance.original_content_sha256:
            version_hashes_valid = False
            if not earliest_inconsistency:
                earliest_inconsistency = (
                    f"Version 1 content hash ({v1.content_sha256[:16]}...) does not match "
                    f"provenance original ({provenance.original_content_sha256[:16]}...)"
                )
        # Check that all version hashes are valid 64-char hex
        for ver in versions:
            if not HEX_64_PATTERN.match(ver.content_sha256):
                version_hashes_valid = False
                if not earliest_inconsistency:
                    earliest_inconsistency = (
                        f"Version {ver.version_number} has invalid content_sha256 format"
                    )
                break
            if ver.canonical_content_sha256 and not HEX_64_PATTERN.match(
                ver.canonical_content_sha256
            ):
                version_hashes_valid = False
                if not earliest_inconsistency:
                    earliest_inconsistency = (
                        f"Version {ver.version_number} has invalid canonical_content_sha256 format"
                    )
                break

    # 6. Independent content rehashing if raw bytes are available on disk
    content_rehash_status = "source_bytes_unavailable"
    rehashing_note = (
        "Original source bytes are not retained on disk (purged or unavailable). "
        "Verification validates stored hash format, version consistency, and tamper-evident "
        "event chain, but cannot independently rehash missing source bytes."
    )
    dataset_hash_valid = stored_hash_format_valid

    storage_path = None
    if provenance.metadata_json and isinstance(provenance.metadata_json, dict):
        storage_path = provenance.metadata_json.get("storage_path")

    if storage_path and os.path.exists(storage_path):
        try:
            with open(storage_path, "rb") as f:
                file_bytes = f.read()
            recomputed_file_hash = compute_content_sha256(file_bytes)
            if recomputed_file_hash == provenance.original_content_sha256:
                content_rehash_status = "verified_match"
                rehashing_note = (
                    "Original file bytes on disk independently rehashed and verified "
                    "matching original_content_sha256."
                )
                dataset_hash_valid = True
            else:
                content_rehash_status = "hash_mismatch"
                rehashing_note = (
                    "Original file bytes on disk do NOT match recorded original_content_sha256."
                )
                dataset_hash_valid = False
                if not earliest_inconsistency:
                    earliest_inconsistency = (
                        "Disk source file hash does not match original_content_sha256 "
                        "recorded at ingestion"
                    )
        except Exception as e:
            logger.warning("Error reading dataset storage_path %s: %s", storage_path, e)

    # Determine status
    if provenance.status == "legacy_unverified":
        status = "legacy_unverified"
    elif not chain_valid or not version_hashes_valid or not dataset_hash_valid:
        status = "integrity_failed"
    elif verified_events == total_events and total_events > 0:
        status = "verified"
    elif total_events > 0:
        status = "partially_verified"
    else:
        status = "legacy_unverified"

    return ProvenanceVerificationResponse(
        provenance_id=provenance_id,
        status=status,
        total_events=total_events,
        verified_events=verified_events,
        dataset_hash_valid=dataset_hash_valid,
        version_hashes_valid=version_hashes_valid,
        chain_valid=chain_valid,
        earliest_inconsistency=earliest_inconsistency,
        verified_at=get_utc_now(),
        details={
            "chain_status": "intact" if chain_valid else "corrupted",
            "algorithm": CANONICAL_ALGORITHM,
            "version_count": len(versions),
            "stored_hash_format_valid": stored_hash_format_valid,
            "content_rehash_status": content_rehash_status,
            "rehashing_note": rehashing_note,
        },
    )


def create_initial_provenance_and_version(
    db: Session,
    filename: str,
    content_bytes: bytes,
    parsed_records: List[Dict[str, Any]],
    organization_id: Optional[str] = None,
    audit_id: Optional[str] = None,
    actor_user_id: Optional[str] = None,
    source_type: str = "csv_upload",
    source_description: Optional[str] = None,
    retention_expires_at: Optional[datetime.datetime] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> DatasetProvenance:
    """
    Initializes a DatasetProvenance record with Version 1 and emits initial provenance events.
    """
    orig_sha256 = compute_content_sha256(content_bytes)
    canon_sha256, schema_fp = compute_canonical_sha256(parsed_records)
    now_utc = get_utc_now()
    file_size = len(content_bytes)
    record_count = len(parsed_records)
    detected_format = "jsonl" if filename.lower().endswith(".jsonl") else "csv"

    prov_id = str(uuid.uuid4())
    provenance = DatasetProvenance(
        id=prov_id,
        organization_id=organization_id,
        audit_id=audit_id,
        dataset_name=filename,
        original_filename=filename,
        source_type=source_type,
        source_description=source_description,
        submitted_by=actor_user_id,
        created_at=now_utc,
        original_content_sha256=orig_sha256,
        canonical_content_sha256=canon_sha256,
        canonical_algorithm=CANONICAL_ALGORITHM,
        current_version_number=1,
        record_count=record_count,
        file_size_bytes=file_size,
        detected_format=detected_format,
        retention_expires_at=retention_expires_at,
        status="verified",
        metadata_json=metadata or {},
    )
    db.add(provenance)
    db.flush()

    # Create DatasetVersion 1
    v1_id = str(uuid.uuid4())
    version1 = DatasetVersion(
        id=v1_id,
        provenance_id=prov_id,
        version_number=1,
        parent_version_id=None,
        content_sha256=orig_sha256,
        canonical_content_sha256=canon_sha256,
        schema_fingerprint=schema_fp,
        record_count=record_count,
        file_size_bytes=file_size,
        transformation_summary="Initial dataset upload and schema normalization",
        created_by=actor_user_id,
        created_at=now_utc,
        processing_metadata={
            "detected_format": detected_format,
            "canonical_algorithm": CANONICAL_ALGORITHM,
        },
    )
    db.add(version1)
    db.flush()

    # Event 1: dataset.uploaded
    record_provenance_event(
        db=db,
        provenance_id=prov_id,
        event_type="dataset.uploaded",
        payload={
            "filename": filename,
            "file_size_bytes": file_size,
            "original_content_sha256": orig_sha256,
            "source_type": source_type,
        },
        actor_user_id=actor_user_id,
        dataset_version_id=None,
        organization_id=organization_id,
        timestamp=now_utc,
    )

    # Event 2: dataset.validated
    record_provenance_event(
        db=db,
        provenance_id=prov_id,
        event_type="dataset.validated",
        payload={
            "record_count": record_count,
            "schema_fingerprint": schema_fp,
            "detected_format": detected_format,
            "status": "valid",
        },
        actor_user_id=actor_user_id,
        dataset_version_id=None,
        organization_id=organization_id,
        timestamp=now_utc,
    )

    # Event 3: dataset.version_created
    record_provenance_event(
        db=db,
        provenance_id=prov_id,
        event_type="dataset.version_created",
        payload={
            "version_number": 1,
            "content_sha256": orig_sha256,
            "canonical_content_sha256": canon_sha256,
            "record_count": record_count,
        },
        actor_user_id=actor_user_id,
        dataset_version_id=v1_id,
        organization_id=organization_id,
        timestamp=now_utc,
    )

    return provenance


def record_processing_snapshot(
    db: Session,
    provenance_id: str,
    execution_type: str,
    dataset_content_hash: str,
    detector_configurations: Dict[str, Any],
    threshold_snapshot: Dict[str, Any],
    summary_metrics: Dict[str, Any],
    execution_duration_ms: int,
    status: str = "completed",
    audit_id: Optional[str] = None,
    benchmark_run_id: Optional[str] = None,
    dataset_version_id: Optional[str] = None,
    actor_user_id: Optional[str] = None,
    organization_id: Optional[str] = None,
) -> ProcessingSnapshot:
    """
    Captures an immutable processing snapshot of detection or benchmark evaluation execution.
    """
    now_utc = get_utc_now()
    snapshot = ProcessingSnapshot(
        id=str(uuid.uuid4()),
        provenance_id=provenance_id,
        dataset_version_id=dataset_version_id,
        audit_id=audit_id,
        benchmark_run_id=benchmark_run_id,
        execution_type=execution_type,
        engine_version=ENGINE_VERSION,
        app_version=ENGINE_VERSION,
        git_commit="HEAD",
        dataset_content_hash=dataset_content_hash,
        detector_configurations=detector_configurations,
        threshold_snapshot=threshold_snapshot,
        summary_metrics=summary_metrics,
        execution_duration_ms=execution_duration_ms,
        status=status,
        created_at=now_utc,
    )
    db.add(snapshot)
    db.flush()

    # Append event to chain
    event_type = (
        "dataset.analysis_completed" if status == "completed" else "dataset.analysis_failed"
    )
    record_provenance_event(
        db=db,
        provenance_id=provenance_id,
        event_type=event_type,
        payload={
            "snapshot_id": snapshot.id,
            "execution_type": execution_type,
            "engine_version": ENGINE_VERSION,
            "execution_duration_ms": execution_duration_ms,
            "status": status,
            "flagged_count": summary_metrics.get("flagged_workers_count", 0),
        },
        actor_user_id=actor_user_id,
        dataset_version_id=dataset_version_id,
        organization_id=organization_id,
        timestamp=now_utc,
    )

    return snapshot


def build_lineage_graph(db: Session, provenance_id: str) -> LineageGraphResponse:
    """
    Builds a lineage DAG representation containing lifecycle milestones, versions, and events.
    """
    provenance = db.query(DatasetProvenance).filter(DatasetProvenance.id == provenance_id).first()
    if not provenance:
        return LineageGraphResponse(provenance_id=provenance_id, nodes=[], edges=[])

    events = (
        db.query(ProvenanceEvent)
        .filter(ProvenanceEvent.provenance_id == provenance_id)
        .order_by(ProvenanceEvent.event_sequence.asc())
        .all()
    )

    nodes: List[LineageNode] = []
    edges: List[LineageEdge] = []

    # Node 1: Origin
    origin_id = f"origin_{provenance.id}"
    nodes.append(
        LineageNode(
            id=origin_id,
            label=f"Origin: {provenance.source_type}",
            type="origin",
            timestamp=provenance.created_at,
            actor=provenance.submitted_by,
            status="completed",
            details={
                "source_type": provenance.source_type,
                "description": provenance.source_description or "User provided dataset",
            },
        )
    )

    prev_node_id = origin_id

    for ev in events:
        node_id = f"event_{ev.id}"
        node_type = "event"
        if "upload" in ev.event_type:
            node_type = "ingestion"
        elif "valid" in ev.event_type:
            node_type = "validation"
        elif "version" in ev.event_type:
            node_type = "version"
        elif "analysis" in ev.event_type:
            node_type = "detection"
        elif "review" in ev.event_type:
            node_type = "review"
        elif "export" in ev.event_type:
            node_type = "export"

        nodes.append(
            LineageNode(
                id=node_id,
                label=ev.event_type.replace(".", " ").title(),
                type=node_type,
                timestamp=ev.event_timestamp,
                actor=ev.actor_user_id,
                status="completed",
                details={
                    "sequence": ev.event_sequence,
                    "event_hash": ev.event_hash[:16] + "...",
                    **ev.payload_json,
                },
            )
        )

        edges.append(
            LineageEdge(
                source=prev_node_id,
                target=node_id,
                relationship="followed_by",
            )
        )
        prev_node_id = node_id

    return LineageGraphResponse(
        provenance_id=provenance_id,
        nodes=nodes,
        edges=edges,
    )


def export_provenance_csv(
    provenance: DatasetProvenance,
    events: List[ProvenanceEvent],
    versions: List[DatasetVersion],
) -> str:
    """
    Exports provenance event trail as formula-injection-safe CSV.
    All text values prefixed if starting with formula triggers (=, +, -, @, \t, \r).
    """
    output = io.StringIO()

    output.write(
        "Sequence,Timestamp (UTC),Event Type,Actor,Event Hash,Previous Hash,Version,Payload\n"
    )
    for ev in events:
        seq = str(ev.event_sequence)
        ts = ev.event_timestamp.strftime("%Y-%m-%d %H:%M:%S")
        etype = sanitize_csv_field(ev.event_type)
        actor = sanitize_csv_field(ev.actor_user_id or "system")
        ehash = sanitize_csv_field(ev.event_hash)
        prev_hash = sanitize_csv_field(ev.previous_event_hash)
        v_num = str(ev.dataset_version_id or "")
        payload_str = sanitize_csv_field(json.dumps(ev.payload_json, sort_keys=True))

        row = [
            f'"{seq}"',
            f'"{ts}"',
            f'"{etype}"',
            f'"{actor}"',
            f'"{ehash}"',
            f'"{prev_hash}"',
            f'"{v_num}"',
            f'"{payload_str}"',
        ]
        output.write(",".join(row) + "\n")

    return output.getvalue()


def export_provenance_markdown_report(
    provenance: DatasetProvenance,
    events: List[ProvenanceEvent],
    versions: List[DatasetVersion],
    snapshots: List[ProcessingSnapshot],
    verification: ProvenanceVerificationResponse,
) -> str:
    """
    Generates a human-readable, professional Provenance and Lineage Audit Report.
    """
    md = [
        "# Dataset Provenance & Audit History Report",
        f"**Dataset Name:** `{provenance.dataset_name}`  ",
        f"**Provenance ID:** `{provenance.id}`  ",
        f"**Status:** `{provenance.status.upper()}` (Chain: `{verification.status}`)  ",
        f"**Generated:** {get_utc_now().strftime('%Y-%m-%d %H:%M:%S UTC')}  ",
        "\n---\n",
        "## 1. Dataset Origin & Content Integrity",
        f"- **Original Filename:** `{provenance.original_filename}`",
        f"- **Source Type:** `{provenance.source_type}`",
        f"- **Submitted By:** `{provenance.submitted_by or 'Unknown / Anonymous'}`",
        f"- **Record Count:** {provenance.record_count}",
        f"- **File Size:** {provenance.file_size_bytes} bytes",
        f"- **Original Content SHA-256:** `{provenance.original_content_sha256}`",
        f"- **Canonical Content SHA-256:** `{provenance.canonical_content_sha256 or 'N/A'}`",
        f"- **Canonical Algorithm:** `{provenance.canonical_algorithm}`",
        "\n> **Non-Negotiable Invariant:** A cryptographic content hash proves exact bitwise or\n"
        "> canonical reproduction of data. It does NOT claim or prove authorship, worker guilt,\n"
        "> or veracity.\n",
        "\n## 2. Cryptographic Chain Verification",
        f"- **Chain Status:** `{'PASSED' if verification.chain_valid else 'CORRUPTED'}`",
        f"- **Verified Events:** {verification.verified_events} / {verification.total_events}",
        f"- **Earliest Inconsistency:** {verification.earliest_inconsistency or 'None'}",
        f"\n## 3. Dataset Versions ({len(versions)})",
    ]

    for v in versions:
        md.append(
            f"- **Version {v.version_number}:** `{v.content_sha256}` | "
            f"Records: {v.record_count} | Fingerprint: `{v.schema_fingerprint[:16]}...` | "
            f"Summary: {v.transformation_summary or 'None'}"
        )

    md.append(f"\n## 4. Processing Snapshots ({len(snapshots)})")
    if not snapshots:
        md.append("- *No processing snapshots recorded.*")
    for s in snapshots:
        md.append(
            f"- **Execution:** `{s.execution_type}` | Engine: `{s.engine_version}` | "
            f"Duration: {s.execution_duration_ms}ms | Status: `{s.status}` | "
            f"Dataset Hash: `{s.dataset_content_hash[:16]}...`"
        )

    md.append(f"\n## 5. Event History Trail ({len(events)} events)")
    md.append("| Seq | Timestamp (UTC) | Event Type | Actor | Event Hash (Truncated) |")
    md.append("|---|---|---|---|---|")
    for ev in events:
        ts = ev.event_timestamp.strftime("%Y-%m-%d %H:%M:%S")
        actor = ev.actor_user_id or "system"
        h = f"`{ev.event_hash[:16]}...`"
        md.append(f"| {ev.event_sequence} | {ts} | `{ev.event_type}` | {actor} | {h} |")

    md.append("\n---\n*Report compiled by Canary SRS Provenance Engine. Evidence, Not Verdict.*")
    return "\n".join(md)
