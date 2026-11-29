import datetime
import uuid

import pytest
from fastapi import HTTPException

from app.core.auth import hash_password
from app.db.session import SessionLocal
from app.models.organization import (
    Organization,
    OrganizationInvitation,
    OrganizationMembership,
)
from app.models.user import User
from app.services import organization as org_service


def create_test_user(db, email: str, name: str) -> User:
    user = User(
        id=str(uuid.uuid4()),
        email=email.lower(),
        full_name=name,
        hashed_password=hash_password("ValidPassword123!"),
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def create_test_org(db, user: User, name: str = "Acme Corp") -> Organization:
    from app.schemas.organization import OrganizationCreateRequest

    return org_service.create_organization(
        data=OrganizationCreateRequest(name=name),
        creator_user=user,
        db=db,
    )


def test_invitation_token_never_stored_in_plaintext():
    db = SessionLocal()
    owner = create_test_user(db, f"owner_{uuid.uuid4().hex[:6]}@example.com", "Owner User")
    org = create_test_org(db, owner)

    owner_membership = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.organization_id == org.id,
            OrganizationMembership.user_id == owner.id,
        )
        .first()
    )

    invitee_email = f"invitee_{uuid.uuid4().hex[:6]}@example.com"
    invitation, raw_token = org_service.create_invitation(
        org_id=org.id,
        email=invitee_email,
        role="reviewer",
        actor_membership=owner_membership,
        db=db,
    )

    # 1. Raw token is returned for sharing
    assert raw_token.startswith("cnry_inv_")

    # 2. Database contains ONLY the SHA-256 hash
    persisted = (
        db.query(OrganizationInvitation).filter(OrganizationInvitation.id == invitation.id).first()
    )
    assert persisted is not None
    assert persisted.token_hash != raw_token
    assert len(persisted.token_hash) == 64
    assert persisted.status == "pending"


def test_invitation_acceptance_wrong_email_rejected():
    db = SessionLocal()
    owner = create_test_user(db, f"owner_{uuid.uuid4().hex[:6]}@example.com", "Owner User")
    org = create_test_org(db, owner)
    owner_membership = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.organization_id == org.id)
        .first()
    )

    invitee_email = f"intended_{uuid.uuid4().hex[:6]}@example.com"
    invitation, raw_token = org_service.create_invitation(
        org_id=org.id,
        email=invitee_email,
        role="reviewer",
        actor_membership=owner_membership,
        db=db,
    )

    # Attacker tries to accept invitation intended for someone else
    attacker = create_test_user(db, f"attacker_{uuid.uuid4().hex[:6]}@example.com", "Attacker")

    with pytest.raises(HTTPException) as exc_info:
        org_service.accept_invitation(raw_token=raw_token, accepting_user=attacker, db=db)
    assert exc_info.value.status_code == 403
    assert "different email" in exc_info.value.detail.lower()


def test_expired_invitation_rejected():
    db = SessionLocal()
    owner = create_test_user(db, f"owner_{uuid.uuid4().hex[:6]}@example.com", "Owner User")
    org = create_test_org(db, owner)
    owner_membership = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.organization_id == org.id)
        .first()
    )

    invitee_email = f"expired_{uuid.uuid4().hex[:6]}@example.com"
    invitation, raw_token = org_service.create_invitation(
        org_id=org.id,
        email=invitee_email,
        role="reviewer",
        actor_membership=owner_membership,
        db=db,
    )

    # Artificially expire the invitation in the database
    invitation.expires_at = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(
        days=1
    )
    db.commit()

    intended_user = create_test_user(db, invitee_email, "Intended User")

    with pytest.raises(HTTPException) as exc_info:
        org_service.accept_invitation(raw_token=raw_token, accepting_user=intended_user, db=db)
    assert exc_info.value.status_code == 400
    assert "expired" in exc_info.value.detail.lower()


def test_revoked_invitation_rejected():
    db = SessionLocal()
    owner = create_test_user(db, f"owner_{uuid.uuid4().hex[:6]}@example.com", "Owner User")
    org = create_test_org(db, owner)
    owner_membership = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.organization_id == org.id)
        .first()
    )

    invitee_email = f"revoked_{uuid.uuid4().hex[:6]}@example.com"
    invitation, raw_token = org_service.create_invitation(
        org_id=org.id,
        email=invitee_email,
        role="reviewer",
        actor_membership=owner_membership,
        db=db,
    )

    # Revoke invitation
    org_service.revoke_invitation(org.id, invitation.id, owner_membership, db)

    intended_user = create_test_user(db, invitee_email, "Intended User")

    with pytest.raises(HTTPException) as exc_info:
        org_service.accept_invitation(raw_token=raw_token, accepting_user=intended_user, db=db)
    assert exc_info.value.status_code == 400
    assert "revoked" in exc_info.value.detail.lower()


def test_invitation_single_use_prevents_replay():
    db = SessionLocal()
    owner = create_test_user(db, f"owner_{uuid.uuid4().hex[:6]}@example.com", "Owner User")
    org = create_test_org(db, owner)
    owner_membership = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.organization_id == org.id)
        .first()
    )

    invitee_email = f"single_{uuid.uuid4().hex[:6]}@example.com"
    invitation, raw_token = org_service.create_invitation(
        org_id=org.id,
        email=invitee_email,
        role="analyst",
        actor_membership=owner_membership,
        db=db,
    )

    intended_user = create_test_user(db, invitee_email, "Intended User")

    # First acceptance succeeds
    mem = org_service.accept_invitation(raw_token=raw_token, accepting_user=intended_user, db=db)
    assert mem.role == "analyst"
    assert mem.status == "active"

    # Second acceptance fails (prevent invitation reuse)
    with pytest.raises(HTTPException) as exc_info:
        org_service.accept_invitation(raw_token=raw_token, accepting_user=intended_user, db=db)
    assert exc_info.value.status_code == 400
    assert "accepted" in exc_info.value.detail.lower()
