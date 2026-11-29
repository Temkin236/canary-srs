import uuid

from fastapi.testclient import TestClient

from app.db.session import SessionLocal
from app.main import app
from app.models.user import User

client = TestClient(app)


def register_user(email: str, name: str, password: str = "TestPass1234!") -> dict:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": password},
    )
    assert res.status_code == 201
    return res.json()


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_auth_registration_and_login_workflow():
    email = f"user_{uuid.uuid4().hex[:6]}@example.com"
    reg_data = register_user(email, "Test User")
    assert "access_token" in reg_data
    assert reg_data["user"]["email"] == email

    # Duplicate registration fails
    dup_res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Test User", "password": "TestPass1234!"},
    )
    assert dup_res.status_code == 400

    # Login succeeds
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "TestPass1234!"},
    )
    assert login_res.status_code == 200
    assert "access_token" in login_res.json()

    # Login with wrong password fails
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # Protected me endpoint
    me_res = client.get("/api/v1/auth/me", headers=auth_header(reg_data["access_token"]))
    assert me_res.status_code == 200
    assert me_res.json()["email"] == email


def test_organization_crud_and_membership_lifecycle():
    owner = register_user(f"owner_{uuid.uuid4().hex[:6]}@example.com", "Owner One")
    headers = auth_header(owner["access_token"])

    # 1. Create organization
    create_res = client.post(
        "/api/v1/organizations",
        json={"name": "Sentinel Research", "description": "AI safety datasets"},
        headers=headers,
    )
    assert create_res.status_code == 201
    org = create_res.json()
    org_id = org["id"]
    assert org["name"] == "Sentinel Research"
    assert org["current_user_role"] == "owner"
    assert org["members_count"] == 1

    # 2. List organizations
    list_res = client.get("/api/v1/organizations", headers=headers)
    assert list_res.status_code == 200
    orgs = list_res.json()
    assert any(o["id"] == org_id for o in orgs)

    # 3. Update organization
    update_res = client.patch(
        f"/api/v1/organizations/{org_id}",
        json={"name": "Sentinel SRS Lab", "description": "Updated description"},
        headers=headers,
    )
    assert update_res.status_code == 200
    assert update_res.json()["name"] == "Sentinel SRS Lab"

    # 4. Invite member as reviewer
    invitee_email = f"reviewer_{uuid.uuid4().hex[:6]}@example.com"
    invite_res = client.post(
        f"/api/v1/organizations/{org_id}/invitations",
        json={"email": invitee_email, "role": "reviewer"},
        headers=headers,
    )
    assert invite_res.status_code == 201
    inv_data = invite_res.json()
    assert inv_data["invited_email"] == invitee_email
    assert inv_data["role"] == "reviewer"
    assert inv_data["raw_invitation_url"] is not None

    raw_token = inv_data["raw_invitation_url"].split("token=")[-1]

    # Verify invitation info preview
    info_res = client.get(f"/api/v1/invitations/{raw_token}/info")
    assert info_res.status_code == 200
    assert info_res.json()["invited_email"] == invitee_email
    assert info_res.json()["organization_name"] == "Sentinel SRS Lab"

    # 5. Invitee registers and accepts
    invitee = register_user(invitee_email, "Reviewer User")
    invitee_headers = auth_header(invitee["access_token"])

    accept_res = client.post(
        f"/api/v1/invitations/{raw_token}/accept",
        headers=invitee_headers,
    )
    assert accept_res.status_code == 200
    membership = accept_res.json()
    assert membership["role"] == "reviewer"
    membership_id = membership["id"]

    # 6. List members
    members_res = client.get(f"/api/v1/organizations/{org_id}/members", headers=headers)
    assert members_res.status_code == 200
    members = members_res.json()
    assert len(members) == 2

    # 7. Role management: Owner promotes Reviewer to Admin
    role_update_res = client.patch(
        f"/api/v1/organizations/{org_id}/members/{membership_id}",
        json={"role": "admin"},
        headers=headers,
    )
    assert role_update_res.status_code == 200
    assert role_update_res.json()["role"] == "admin"

    # 8. Protection: Admin CANNOT demote or remove the Owner
    owner_membership = next(m for m in members if m["role"] == "owner")
    demote_owner_res = client.patch(
        f"/api/v1/organizations/{org_id}/members/{owner_membership['id']}",
        json={"role": "reviewer"},
        headers=invitee_headers,  # admin headers
    )
    assert demote_owner_res.status_code == 403

    remove_owner_res = client.delete(
        f"/api/v1/organizations/{org_id}/members/{owner_membership['id']}",
        headers=invitee_headers,
    )
    assert remove_owner_res.status_code == 403

    # 9. Protection: Last owner CANNOT demote themselves
    self_demote_res = client.patch(
        f"/api/v1/organizations/{org_id}/members/{owner_membership['id']}",
        json={"role": "admin"},
        headers=headers,  # owner headers
    )
    assert self_demote_res.status_code == 400
    assert "last owner" in self_demote_res.json()["detail"].lower()

    # 10. Ownership Transfer
    transfer_res = client.post(
        f"/api/v1/organizations/{org_id}/transfer-ownership",
        json={"target_user_id": invitee["user"]["id"]},
        headers=headers,
    )
    assert transfer_res.status_code == 200

    # Verify new ownership roles
    new_members_res = client.get(f"/api/v1/organizations/{org_id}/members", headers=headers)
    new_members = new_members_res.json()
    new_owner_entry = next(m for m in new_members if m["user_id"] == invitee["user"]["id"])
    old_owner_entry = next(m for m in new_members if m["user_id"] == owner["user"]["id"])
    assert new_owner_entry["role"] == "owner"
    assert old_owner_entry["role"] == "admin"

    # 11. Organization Audit Logs
    audit_logs_res = client.get(
        f"/api/v1/organizations/{org_id}/audit-logs",
        headers=invitee_headers,  # new owner
    )
    assert audit_logs_res.status_code == 200
    logs = audit_logs_res.json()
    assert logs["total"] >= 4
    actions = [item["action"] for item in logs["items"]]
    assert "organization.created" in actions
    assert "member.invited" in actions
    assert "invitation.accepted" in actions
    assert "ownership.transferred" in actions

    # Verify no raw password or secret token was logged in audit log metadata
    for item in logs["items"]:
        meta = item["metadata_json"]
        assert "password" not in meta
        assert "raw_token" not in meta

    # 12. Non-owner cannot delete organization
    delete_forbidden = client.delete(
        f"/api/v1/organizations/{org_id}",
        headers=headers,  # old owner is now admin
    )
    assert delete_forbidden.status_code == 403

    # New owner deletes organization
    delete_success = client.delete(
        f"/api/v1/organizations/{org_id}",
        headers=invitee_headers,  # new owner
    )
    assert delete_success.status_code == 204

    # Verify user accounts still exist (users are not cascade-deleted)
    db = SessionLocal()
    assert db.query(User).filter(User.id == owner["user"]["id"]).first() is not None
    assert db.query(User).filter(User.id == invitee["user"]["id"]).first() is not None
