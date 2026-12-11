from app.models.provenance import ProvenanceEvent
from app.services.provenance import (
    create_initial_provenance_and_version,
    record_provenance_event,
    verify_event_chain,
)


def test_intact_event_chain_verifies(db_session):
    records = [{"task_id": "T1", "worker_id": "W1", "prompt": "P1", "answer": "Answer 1"}]
    prov = create_initial_provenance_and_version(
        db=db_session,
        filename="test_dataset.csv",
        content_bytes=b"dummy bytes",
        parsed_records=records,
        source_type="csv_upload",
    )
    db_session.commit()

    # Append two additional events
    record_provenance_event(
        db=db_session,
        provenance_id=prov.id,
        event_type="dataset.analysis_started",
        payload={"stage": "start"},
    )
    record_provenance_event(
        db=db_session,
        provenance_id=prov.id,
        event_type="dataset.analysis_completed",
        payload={"stage": "finish", "findings": 0},
    )
    db_session.commit()

    res = verify_event_chain(db_session, prov.id)
    assert res.chain_valid is True
    assert res.dataset_hash_valid is True
    assert res.version_hashes_valid is True
    assert res.status == "verified"
    assert res.verified_events == 5  # uploaded, validated, version_created, started, completed
    assert res.total_events == 5
    assert res.earliest_inconsistency is None


def test_tampered_payload_fails_verification(db_session):
    records = [{"task_id": "T1", "worker_id": "W1", "prompt": "P1", "answer": "Answer 1"}]
    prov = create_initial_provenance_and_version(
        db=db_session,
        filename="tampered_test.csv",
        content_bytes=b"content",
        parsed_records=records,
    )
    db_session.commit()

    # Tamper with event #2 payload in database directly
    ev2 = (
        db_session.query(ProvenanceEvent)
        .filter(ProvenanceEvent.provenance_id == prov.id, ProvenanceEvent.event_sequence == 2)
        .first()
    )
    assert ev2 is not None
    ev2.payload_json = {"malicious_tamper": True}
    db_session.commit()

    res = verify_event_chain(db_session, prov.id)
    assert res.chain_valid is False
    assert res.status == "integrity_failed"
    assert "Payload altered at seq 2" in res.earliest_inconsistency


def test_deleted_event_breaks_sequence(db_session):
    records = [{"task_id": "T1", "worker_id": "W1", "prompt": "P1", "answer": "Answer 1"}]
    prov = create_initial_provenance_and_version(
        db=db_session,
        filename="deleted_event.csv",
        content_bytes=b"content",
        parsed_records=records,
    )
    # Add an extra event
    record_provenance_event(
        db=db_session,
        provenance_id=prov.id,
        event_type="dataset.analysis_started",
        payload={"msg": "test"},
    )
    db_session.commit()

    # Delete event #2
    ev2 = (
        db_session.query(ProvenanceEvent)
        .filter(ProvenanceEvent.provenance_id == prov.id, ProvenanceEvent.event_sequence == 2)
        .first()
    )
    db_session.delete(ev2)
    db_session.commit()

    res = verify_event_chain(db_session, prov.id)
    assert res.chain_valid is False
    assert res.status == "integrity_failed"
    assert "Sequence mismatch at index 2" in res.earliest_inconsistency


def test_broken_previous_hash_link_detected(db_session):
    records = [{"task_id": "T1", "worker_id": "W1", "prompt": "P1", "answer": "Answer 1"}]
    prov = create_initial_provenance_and_version(
        db=db_session,
        filename="broken_hash.csv",
        content_bytes=b"content",
        parsed_records=records,
    )
    db_session.commit()

    # Alter previous_event_hash of event #3
    ev3 = (
        db_session.query(ProvenanceEvent)
        .filter(ProvenanceEvent.provenance_id == prov.id, ProvenanceEvent.event_sequence == 3)
        .first()
    )
    ev3.previous_event_hash = "f" * 64
    db_session.commit()

    res = verify_event_chain(db_session, prov.id)
    assert res.chain_valid is False
    assert res.status == "integrity_failed"
    assert "Previous hash broken at sequence 3" in res.earliest_inconsistency


def test_nonexistent_provenance_returns_error(db_session):
    res = verify_event_chain(db_session, "nonexistent-uuid")
    assert res.status == "verification_failed"
    assert res.chain_valid is False


def test_inconsistent_version_1_hash_detected(db_session):
    from app.models.provenance import DatasetVersion

    records = [{"task_id": "T1", "worker_id": "W1", "prompt": "P1", "answer": "Answer 1"}]
    prov = create_initial_provenance_and_version(
        db=db_session,
        filename="v1_mismatch.csv",
        content_bytes=b"content",
        parsed_records=records,
    )
    db_session.commit()

    # Corrupt version 1 content hash
    v1 = db_session.query(DatasetVersion).filter(DatasetVersion.provenance_id == prov.id).first()
    v1.content_sha256 = "a" * 64
    db_session.commit()

    res = verify_event_chain(db_session, prov.id)
    assert res.version_hashes_valid is False
    assert res.status == "integrity_failed"
    assert "Version 1 content hash" in res.earliest_inconsistency


def test_invalid_stored_hash_format_detected(db_session):
    records = [{"task_id": "T1", "worker_id": "W1", "prompt": "P1", "answer": "Answer 1"}]
    prov = create_initial_provenance_and_version(
        db=db_session,
        filename="invalid_hex.csv",
        content_bytes=b"content",
        parsed_records=records,
    )
    prov.original_content_sha256 = "not-a-valid-hex-hash"
    db_session.commit()

    res = verify_event_chain(db_session, prov.id)
    assert res.dataset_hash_valid is False
    assert res.status == "integrity_failed"
    assert "invalid hex format" in res.earliest_inconsistency.lower()


def test_legacy_record_verification(db_session):
    from app.models.provenance import DatasetProvenance

    prov = DatasetProvenance(
        dataset_name="legacy_data.csv",
        original_filename="legacy_data.csv",
        source_type="csv_upload",
        original_content_sha256="c" * 64,
        status="legacy_unverified",
    )
    db_session.add(prov)
    db_session.commit()

    res = verify_event_chain(db_session, prov.id)
    assert res.status == "legacy_unverified"
    assert res.total_events == 0
    assert res.details["content_rehash_status"] == "source_bytes_unavailable"


def test_unavailable_source_bytes_transparently_reported(db_session):
    records = [{"task_id": "T1", "worker_id": "W1", "prompt": "P1", "answer": "Answer 1"}]
    prov = create_initial_provenance_and_version(
        db=db_session,
        filename="no_disk_file.csv",
        content_bytes=b"bytes",
        parsed_records=records,
    )
    db_session.commit()

    res = verify_event_chain(db_session, prov.id)
    assert res.details["content_rehash_status"] == "source_bytes_unavailable"
    assert "not retained on disk" in res.details["rehashing_note"]


def test_disk_source_rehash_match_and_mismatch(db_session, tmp_path):
    import hashlib

    raw_data = b"task_id,worker_id,prompt,answer\nT1,W1,P1,Answer\n"
    expected_hash = hashlib.sha256(raw_data).hexdigest()

    file_path = tmp_path / "test_raw.csv"
    file_path.write_bytes(raw_data)

    records = [{"task_id": "T1", "worker_id": "W1", "prompt": "P1", "answer": "Answer"}]
    prov = create_initial_provenance_and_version(
        db=db_session,
        filename="disk_audit.csv",
        content_bytes=raw_data,
        parsed_records=records,
        metadata={"storage_path": str(file_path)},
    )
    db_session.commit()
    assert prov.original_content_sha256 == expected_hash

    # 1. Match check
    res_match = verify_event_chain(db_session, prov.id)
    assert res_match.details["content_rehash_status"] == "verified_match"
    assert res_match.dataset_hash_valid is True

    # 2. Corrupt disk file and verify mismatch detection
    file_path.write_bytes(b"tampered disk file contents")
    res_mismatch = verify_event_chain(db_session, prov.id)
    assert res_mismatch.details["content_rehash_status"] == "hash_mismatch"
    assert res_mismatch.dataset_hash_valid is False
    assert res_mismatch.status == "integrity_failed"


def test_concurrent_event_appends_preserve_chain(db_session):
    records = [{"task_id": "T1", "worker_id": "W1", "prompt": "P1", "answer": "Answer 1"}]
    prov = create_initial_provenance_and_version(
        db=db_session,
        filename="concurrent_test.csv",
        content_bytes=b"content",
        parsed_records=records,
    )
    db_session.commit()

    # Sequential simulated multi-append to ensure retry and sequence allocation work cleanly
    for i in range(5):
        record_provenance_event(
            db=db_session,
            provenance_id=prov.id,
            event_type="dataset.transformed",
            payload={"step": i},
        )
    db_session.commit()

    res = verify_event_chain(db_session, prov.id)
    assert res.chain_valid is True
    assert res.total_events == 8  # 3 initial + 5 added
    assert res.verified_events == 8
    assert res.status == "verified"
