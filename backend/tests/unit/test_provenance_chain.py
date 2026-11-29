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
