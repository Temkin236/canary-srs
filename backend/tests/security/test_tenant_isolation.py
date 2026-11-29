import datetime
import uuid

from fastapi.testclient import TestClient

from app.db.session import SessionLocal
from app.main import app
from app.models.audit import Audit, Finding
from app.models.benchmark import BenchmarkDataset, BenchmarkRun, BenchmarkSuite

client = TestClient(app)


def register_user(email: str, name: str) -> dict:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123!"},
    )
    assert res.status_code == 201
    return res.json()


def auth_headers(token: str, org_id: str = None) -> dict:
    h = {"Authorization": f"Bearer {token}"}
    if org_id:
        h["X-Organization-Id"] = org_id
    return h


def test_strict_multi_tenant_isolation():
    # Setup Organization Alpha
    user_alpha = register_user(f"alpha_owner_{uuid.uuid4().hex[:6]}@alpha.com", "Alpha Owner")
    token_alpha = user_alpha["access_token"]

    create_org_alpha = client.post(
        "/api/v1/organizations",
        json={"name": "Org Alpha"},
        headers=auth_headers(token_alpha),
    )
    assert create_org_alpha.status_code == 201
    org_alpha_id = create_org_alpha.json()["id"]

    # Setup Organization Beta
    user_beta = register_user(f"beta_owner_{uuid.uuid4().hex[:6]}@beta.com", "Beta Owner")
    token_beta = user_beta["access_token"]

    create_org_beta = client.post(
        "/api/v1/organizations",
        json={"name": "Org Beta"},
        headers=auth_headers(token_beta),
    )
    assert create_org_beta.status_code == 201
    org_beta_id = create_org_beta.json()["id"]

    # 1. Create resources owned by Org Alpha
    db = SessionLocal()
    now_utc = datetime.datetime.now(datetime.timezone.utc)

    # Org Alpha Audit & Finding
    alpha_audit = Audit(
        id=str(uuid.uuid4()),
        token_hash=f"alpha_token_{uuid.uuid4().hex}",
        organization_id=org_alpha_id,
        dataset_name="alpha_secret_dataset.csv",
        status="completed",
        answers_count=100,
        workers_count=10,
        flagged_workers_count=1,
        created_at=now_utc,
        expires_at=now_utc + datetime.timedelta(days=7),
    )
    db.add(alpha_audit)

    alpha_finding = Finding(
        id=str(uuid.uuid4()),
        audit_id=alpha_audit.id,
        answer_id="ans-alpha-1",
        task_id="t1",
        worker_id="w-alpha",
        check_identifier="similarity",
        finding_type="model_similarity_peer_outlier",
        evidence_confidence="High",
        explanation="Secret Alpha Finding",
        review_status="pending_review",
        created_at=now_utc,
    )
    db.add(alpha_finding)

    # Org Alpha Benchmark Suite, Dataset, and Run
    alpha_suite = BenchmarkSuite(
        id=str(uuid.uuid4()),
        organization_id=org_alpha_id,
        name="Alpha Private Suite",
        description="Confidential benchmark suite",
        created_at=now_utc,
    )
    db.add(alpha_suite)

    alpha_dataset = BenchmarkDataset(
        id=str(uuid.uuid4()),
        suite_id=alpha_suite.id,
        name="Alpha Benchmark Dataset v1",
        version="v1.0",
        source_type="synthetic",
        content_hash="alpha_content_hash",
        sample_size=50,
        category_distribution={"clean": 50},
        records_json=[],
        generator_config={},
        created_at=now_utc,
    )
    db.add(alpha_dataset)

    dummy_ci = {
        "value": 1.0,
        "numerator": 10,
        "denominator": 10,
        "ci_lower": 0.7,
        "ci_upper": 1.0,
        "ci_method": "wilson",
        "confidence_level": 0.95,
    }
    dummy_cm = {
        "true_positives": 10,
        "false_positives": 0,
        "true_negatives": 10,
        "false_negatives": 0,
        "total_positives": 10,
        "total_negatives": 10,
        "total_samples": 20,
    }
    alpha_run = BenchmarkRun(
        id=str(uuid.uuid4()),
        suite_id=alpha_suite.id,
        dataset_id=alpha_dataset.id,
        name="Alpha Private Run",
        engine_version="0.2.0",
        status="completed",
        threshold_config={},
        summary_metrics={
            "sample_size": 20,
            "confusion_matrix": dummy_cm,
            "accuracy": dummy_ci,
            "precision": dummy_ci,
            "recall": dummy_ci,
            "specificity": dummy_ci,
            "f1": dummy_ci,
            "tpr": dummy_ci,
            "fpr": {
                "value": 0.0,
                "numerator": 0,
                "denominator": 10,
                "ci_lower": 0.0,
                "ci_upper": 0.3,
                "ci_method": "wilson",
                "confidence_level": 0.95,
            },
            "npv": dummy_ci,
        },
        per_detector_metrics={},
        failure_samples=[],
        calibration_results={
            "roc_points": [],
            "pr_points": [],
            "threshold_table": [],
            "notice": "Threshold recommendations are advisory only; human oversight required.",
        },
        execution_time_ms=120,
        created_at=now_utc,
    )
    db.add(alpha_run)
    db.commit()

    # =========================================================================
    # TENANT ISOLATION TESTS: Beta cannot access Alpha's private resources
    # Every violation must return non-disclosing 404 (or 403 where membership checked)
    # =========================================================================

    headers_beta = auth_headers(token_beta, org_beta_id)

    # 1. Organization settings & detail
    res = client.get(f"/api/v1/organizations/{org_alpha_id}", headers=headers_beta)
    assert res.status_code == 404
    res = client.patch(
        f"/api/v1/organizations/{org_alpha_id}", json={"name": "Hacked"}, headers=headers_beta
    )
    assert res.status_code == 404
    res = client.delete(f"/api/v1/organizations/{org_alpha_id}", headers=headers_beta)
    assert res.status_code == 404

    # 2. Members & invitations
    res = client.get(f"/api/v1/organizations/{org_alpha_id}/members", headers=headers_beta)
    assert res.status_code == 404
    res = client.get(f"/api/v1/organizations/{org_alpha_id}/invitations", headers=headers_beta)
    assert res.status_code == 404
    res = client.get(f"/api/v1/organizations/{org_alpha_id}/audit-logs", headers=headers_beta)
    assert res.status_code == 404

    # 3. Dashboard isolation
    dash_audits = client.get(
        f"/api/v1/dashboard/audits?organization_id={org_alpha_id}", headers=headers_beta
    )
    assert dash_audits.status_code == 404

    dash_stats = client.get(
        f"/api/v1/dashboard/stats?organization_id={org_alpha_id}", headers=headers_beta
    )
    assert dash_stats.status_code == 404

    # 4. Investigation & Findings isolation
    inv_res = client.get(f"/api/v1/audits/{alpha_audit.id}/investigate", headers=headers_beta)
    assert inv_res.status_code == 404

    finding_history = client.get(
        f"/api/v1/findings/{alpha_finding.id}/history", headers=headers_beta
    )
    assert finding_history.status_code == 404

    finding_patch = client.patch(
        f"/api/v1/findings/{alpha_finding.id}/review",
        json={"review_status": "dismissed", "dismissal_reason": "Malicious attempt"},
        headers=headers_beta,
    )
    assert finding_patch.status_code == 404

    # 5. Benchmark suites, datasets, runs isolation
    suite_list = client.get(
        f"/api/v1/benchmarks?organization_id={org_alpha_id}", headers=headers_beta
    )
    assert suite_list.status_code == 404

    suite_get = client.get(f"/api/v1/benchmarks/{alpha_suite.id}", headers=headers_beta)
    assert suite_get.status_code == 404

    suite_del = client.delete(f"/api/v1/benchmarks/{alpha_suite.id}", headers=headers_beta)
    assert suite_del.status_code == 404

    dataset_get = client.get(
        f"/api/v1/benchmarks/{alpha_suite.id}/datasets/{alpha_dataset.id}",
        headers=headers_beta,
    )
    assert dataset_get.status_code == 404

    dataset_exp = client.get(
        f"/api/v1/benchmarks/{alpha_suite.id}/datasets/{alpha_dataset.id}/export",
        headers=headers_beta,
    )
    assert dataset_exp.status_code == 404

    run_get = client.get(f"/api/v1/benchmarks/runs/{alpha_run.id}", headers=headers_beta)
    assert run_get.status_code == 404

    run_exp = client.get(f"/api/v1/benchmarks/runs/{alpha_run.id}/export", headers=headers_beta)
    assert run_exp.status_code == 404

    # 6. UUID guessing on non-existent resource returns 404 without leaking info
    fake_uuid = str(uuid.uuid4())
    res = client.get(f"/api/v1/organizations/{fake_uuid}", headers=headers_beta)
    assert res.status_code == 404
    res = client.get(f"/api/v1/audits/{fake_uuid}/investigate", headers=headers_beta)
    assert res.status_code == 404
    res = client.get(f"/api/v1/benchmarks/{fake_uuid}", headers=headers_beta)
    assert res.status_code == 404

    # 7. Verification: Org Alpha OWNER CAN access all their resources
    headers_alpha = auth_headers(token_alpha, org_alpha_id)
    res = client.get(f"/api/v1/organizations/{org_alpha_id}", headers=headers_alpha)
    assert res.status_code == 200
    res = client.get(f"/api/v1/organizations/{org_alpha_id}/members", headers=headers_alpha)
    assert res.status_code == 200
    res = client.get(f"/api/v1/audits/{alpha_audit.id}/investigate", headers=headers_alpha)
    assert res.status_code == 200
    res = client.get(f"/api/v1/benchmarks/{alpha_suite.id}", headers=headers_alpha)
    assert res.status_code == 200
    res = client.get(f"/api/v1/benchmarks/runs/{alpha_run.id}", headers=headers_alpha)
    assert res.status_code == 200
