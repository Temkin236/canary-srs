import io

from app.models.provenance import DatasetProvenance


def test_audit_upload_creates_provenance_and_events(client, db_session):
    csv_content = (
        b"task_id,worker_id,prompt,answer\nt1,w1,prompt 1,answer 1\nt2,w2,prompt 2,answer 2\n"
    )
    files = {"file": ("test_provenance_dataset.csv", io.BytesIO(csv_content), "text/csv")}

    resp = client.post("/api/v1/audits", files=files)
    assert resp.status_code == 200
    data = resp.json()
    audit_id = data["audit_id"]

    prov = (
        db_session.query(DatasetProvenance).filter(DatasetProvenance.audit_id == audit_id).first()
    )
    assert prov is not None
    assert prov.dataset_name == "test_provenance_dataset.csv"
    assert prov.record_count == 2
    assert len(prov.original_content_sha256) == 64
    assert len(prov.canonical_content_sha256) == 64
    assert prov.current_version_number == 1

    # Verify provenance detail endpoint
    detail_resp = client.get(f"/api/v1/provenance/{prov.id}")
    assert detail_resp.status_code == 200
    detail_data = detail_resp.json()
    assert detail_data["id"] == prov.id
    assert detail_data["status"] == "verified"
    assert detail_data["latest_verification"]["chain_valid"] is True

    # Verify versions endpoint
    versions_resp = client.get(f"/api/v1/provenance/{prov.id}/versions")
    assert versions_resp.status_code == 200
    versions_data = versions_resp.json()
    assert len(versions_data) == 1
    assert versions_data[0]["version_number"] == 1

    # Verify events endpoint
    events_resp = client.get(f"/api/v1/provenance/{prov.id}/events")
    assert events_resp.status_code == 200
    events_data = events_resp.json()
    assert len(events_data) >= 3
    event_types = [e["event_type"] for e in events_data]
    assert "dataset.uploaded" in event_types
    assert "dataset.validated" in event_types
    assert "dataset.version_created" in event_types

    # Verify lineage endpoint
    lineage_resp = client.get(f"/api/v1/provenance/{prov.id}/lineage")
    assert lineage_resp.status_code == 200
    lineage_data = lineage_resp.json()
    assert len(lineage_data["nodes"]) >= 4
    assert len(lineage_data["edges"]) >= 3

    # Verify verification endpoint
    verify_resp = client.post(f"/api/v1/provenance/{prov.id}/verify")
    assert verify_resp.status_code == 200
    verify_data = verify_resp.json()
    assert verify_data["chain_valid"] is True
    assert verify_data["status"] == "verified"

    # Verify CSV export
    csv_resp = client.get(f"/api/v1/provenance/{prov.id}/export?format=csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert "Sequence,Timestamp" in csv_resp.text

    # Verify Markdown report
    report_resp = client.get(f"/api/v1/provenance/{prov.id}/report")
    assert report_resp.status_code == 200
    assert "text/markdown" in report_resp.headers["content-type"]
    assert "# Dataset Provenance & Audit History Report" in report_resp.text
