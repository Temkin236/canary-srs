import uuid

from app.core.auth import create_access_token, hash_password
from app.models.organization import Organization, OrganizationMembership
from app.models.user import User
from app.services.provenance import create_initial_provenance_and_version


def test_cross_tenant_provenance_isolation(client, db_session):
    # 1. Create User A and Org A
    user_a = User(
        id=str(uuid.uuid4()),
        email="alice@orga.com",
        full_name="Alice A",
        hashed_password=hash_password("password123"),
        is_active=True,
    )
    org_a = Organization(
        id=str(uuid.uuid4()),
        name="Org Alpha",
        slug="org-alpha",
        status="active",
        settings={},
    )
    mem_a = OrganizationMembership(
        id=str(uuid.uuid4()),
        organization_id=org_a.id,
        user_id=user_a.id,
        role="owner",
        status="active",
    )
    db_session.add_all([user_a, org_a, mem_a])

    # 2. Create User B and Org B
    user_b = User(
        id=str(uuid.uuid4()),
        email="bob@orgb.com",
        full_name="Bob B",
        hashed_password=hash_password("password123"),
        is_active=True,
    )
    org_b = Organization(
        id=str(uuid.uuid4()),
        name="Org Beta",
        slug="org-beta",
        status="active",
        settings={},
    )
    mem_b = OrganizationMembership(
        id=str(uuid.uuid4()),
        organization_id=org_b.id,
        user_id=user_b.id,
        role="owner",
        status="active",
    )
    db_session.add_all([user_b, org_b, mem_b])
    db_session.commit()

    # 3. Create Provenance for Org A
    records_a = [{"task_id": "T1", "worker_id": "W1", "prompt": "P1", "answer": "Answer 1"}]
    prov_a = create_initial_provenance_and_version(
        db=db_session,
        filename="alpha_confidential.csv",
        content_bytes=b"task_id,worker_id,prompt,answer\nT1,W1,P1,Answer 1\n",
        parsed_records=records_a,
        organization_id=org_a.id,
        actor_user_id=user_a.id,
    )
    db_session.commit()

    token_a = create_access_token(user_a.id, user_a.email)
    token_b = create_access_token(user_b.id, user_b.email)

    headers_a = {
        "Authorization": f"Bearer {token_a}",
        "X-Organization-Id": org_a.id,
    }
    headers_b = {
        "Authorization": f"Bearer {token_b}",
        "X-Organization-Id": org_b.id,
    }

    # User A can read Org A provenance
    resp_a = client.get(f"/api/v1/provenance/{prov_a.id}", headers=headers_a)
    assert resp_a.status_code == 200

    # User B (Org B) receives 404 Not Found for Org A provenance (non-disclosing)
    resp_b_get = client.get(f"/api/v1/provenance/{prov_a.id}", headers=headers_b)
    assert resp_b_get.status_code == 404

    # User B cannot list Org A's provenance
    resp_b_list = client.get("/api/v1/provenance", headers=headers_b)
    assert resp_b_list.status_code == 200
    assert len(resp_b_list.json()["items"]) == 0

    # User B cannot verify Org A's provenance
    resp_b_verify = client.post(f"/api/v1/provenance/{prov_a.id}/verify", headers=headers_b)
    assert resp_b_verify.status_code == 404

    # User B cannot export Org A's provenance
    resp_b_export = client.get(f"/api/v1/provenance/{prov_a.id}/export", headers=headers_b)
    assert resp_b_export.status_code == 404

    # Unauthenticated request to Org A provenance is rejected (401)
    resp_unauth = client.get(
        f"/api/v1/provenance/{prov_a.id}",
        headers={"X-Organization-Id": org_a.id},
    )
    assert resp_unauth.status_code == 401


def test_provenance_rbac_analyst_permissions(client, db_session):
    # Create Org and Analyst user
    analyst_user = User(
        id=str(uuid.uuid4()),
        email="analyst@lab.com",
        full_name="Analyst User",
        hashed_password=hash_password("password123"),
        is_active=True,
    )
    org = Organization(
        id=str(uuid.uuid4()),
        name="Security Lab",
        slug="security-lab",
        status="active",
        settings={},
    )
    membership = OrganizationMembership(
        id=str(uuid.uuid4()),
        organization_id=org.id,
        user_id=analyst_user.id,
        role="analyst",  # Analyst has READ + EXPORT, but NOT VERIFY
        status="active",
    )
    db_session.add_all([analyst_user, org, membership])

    records = [{"task_id": "T1", "worker_id": "W1", "prompt": "P1", "answer": "Answer 1"}]
    prov = create_initial_provenance_and_version(
        db=db_session,
        filename="analyst_test.csv",
        content_bytes=b"dummy bytes",
        parsed_records=records,
        organization_id=org.id,
    )
    db_session.commit()

    token = create_access_token(analyst_user.id, analyst_user.email)
    headers = {
        "Authorization": f"Bearer {token}",
        "X-Organization-Id": org.id,
    }

    # 1. Analyst CAN read provenance detail (PROVENANCE_READ)
    resp_get = client.get(f"/api/v1/provenance/{prov.id}", headers=headers)
    assert resp_get.status_code == 200

    # 2. Analyst CAN export provenance CSV/JSON (PROVENANCE_EXPORT)
    resp_export = client.get(f"/api/v1/provenance/{prov.id}/export?format=json", headers=headers)
    assert resp_export.status_code == 200

    # 3. Analyst CAN export provenance report (PROVENANCE_EXPORT)
    resp_report = client.get(f"/api/v1/provenance/{prov.id}/report", headers=headers)
    assert resp_report.status_code == 200

    # 4. Analyst CANNOT trigger verification (PROVENANCE_VERIFY is denied -> 403 Forbidden)
    resp_verify = client.post(f"/api/v1/provenance/{prov.id}/verify", headers=headers)
    assert resp_verify.status_code == 403
    assert "Insufficient permissions" in resp_verify.json()["detail"]
