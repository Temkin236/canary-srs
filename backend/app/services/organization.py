import datetime
import re
import uuid
from typing import Any, Dict, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import generate_invitation_token
from app.core.security import hash_secret_token
from app.models.organization import (
    Organization,
    OrganizationAuditLog,
    OrganizationInvitation,
    OrganizationMembership,
)
from app.models.user import User
from app.schemas.organization import (
    OrganizationCreateRequest,
    OrganizationUpdateRequest,
)
from app.services.rbac import Role


def get_utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def generate_unique_slug(name: str, db: Session) -> str:
    base_slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not base_slug:
        base_slug = "org"
    slug = base_slug
    counter = 1
    while db.query(Organization).filter(Organization.slug == slug).first() is not None:
        slug = f"{base_slug}-{counter}"
        counter += 1
    return slug


def log_organization_action(
    db: Session,
    organization_id: str,
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    actor_user_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> OrganizationAuditLog:
    """
    Safely records an administrative organization event.
    Guarantees no raw tokens, passwords, or private worker answers are stored.
    """
    safe_metadata = dict(metadata or {})
    # Strip any potential sensitive keys
    for dangerous in ("password", "raw_token", "token", "hashed_password", "answers"):
        safe_metadata.pop(dangerous, None)

    audit_entry = OrganizationAuditLog(
        id=str(uuid.uuid4()),
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        metadata_json=safe_metadata,
        created_at=get_utc_now(),
    )
    db.add(audit_entry)
    db.flush()
    return audit_entry


def create_organization(
    data: OrganizationCreateRequest,
    creator_user: User,
    db: Session,
) -> Organization:
    slug = data.slug.strip().lower() if data.slug else generate_unique_slug(data.name, db)
    existing = db.query(Organization).filter(Organization.slug == slug).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Organization slug '{slug}' is already taken",
        )

    org = Organization(
        id=str(uuid.uuid4()),
        name=data.name.strip(),
        slug=slug,
        description=data.description,
        status="active",
        settings=data.settings or {},
        created_by=creator_user.id,
        created_at=get_utc_now(),
        updated_at=get_utc_now(),
    )
    db.add(org)
    db.flush()

    # Creator automatically becomes the Owner
    membership = OrganizationMembership(
        id=str(uuid.uuid4()),
        organization_id=org.id,
        user_id=creator_user.id,
        role=Role.OWNER.value,
        status="active",
        joined_at=get_utc_now(),
        created_at=get_utc_now(),
        updated_at=get_utc_now(),
    )
    db.add(membership)

    log_organization_action(
        db=db,
        organization_id=org.id,
        action="organization.created",
        resource_type="organization",
        resource_id=org.id,
        actor_user_id=creator_user.id,
        metadata={"name": org.name, "slug": org.slug},
    )

    db.commit()
    db.refresh(org)
    return org


def update_organization(
    org: Organization,
    data: OrganizationUpdateRequest,
    actor_user: User,
    db: Session,
) -> Organization:
    changes: Dict[str, Any] = {}
    if data.name is not None and data.name.strip() != org.name:
        changes["name_old"] = org.name
        changes["name_new"] = data.name.strip()
        org.name = data.name.strip()

    if data.description is not None and data.description != org.description:
        changes["description_updated"] = True
        org.description = data.description

    if data.settings is not None:
        changes["settings_updated"] = True
        merged_settings = dict(org.settings or {})
        merged_settings.update(data.settings)
        org.settings = merged_settings

    if changes:
        org.updated_at = get_utc_now()
        log_organization_action(
            db=db,
            organization_id=org.id,
            action="organization.updated",
            resource_type="organization",
            resource_id=org.id,
            actor_user_id=actor_user.id,
            metadata=changes,
        )
        db.commit()
        db.refresh(org)

    return org


def transfer_organization_ownership(
    org: Organization,
    target_user_id: str,
    current_owner: User,
    db: Session,
) -> None:
    if target_user_id == current_owner.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot transfer ownership to yourself",
        )

    target_membership = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.organization_id == org.id,
            OrganizationMembership.user_id == target_user_id,
            OrganizationMembership.status == "active",
        )
        .first()
    )
    if not target_membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Target user is not an active member of this organization",
        )

    sender_membership = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.organization_id == org.id,
            OrganizationMembership.user_id == current_owner.id,
            OrganizationMembership.status == "active",
        )
        .first()
    )
    if not sender_membership or sender_membership.role != Role.OWNER.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only an active Owner can transfer organization ownership",
        )

    target_membership.role = Role.OWNER.value
    target_membership.updated_at = get_utc_now()

    # Old owner steps down to Admin
    sender_membership.role = Role.ADMIN.value
    sender_membership.updated_at = get_utc_now()

    log_organization_action(
        db=db,
        organization_id=org.id,
        action="ownership.transferred",
        resource_type="organization",
        resource_id=org.id,
        actor_user_id=current_owner.id,
        metadata={
            "previous_owner_id": current_owner.id,
            "new_owner_id": target_user_id,
        },
    )

    db.commit()


def delete_organization(
    org: Organization,
    actor_user: User,
    db: Session,
) -> None:
    log_organization_action(
        db=db,
        organization_id=org.id,
        action="organization.deleted",
        resource_type="organization",
        resource_id=org.id,
        actor_user_id=actor_user.id,
        metadata={"name": org.name, "slug": org.slug},
    )
    db.delete(org)
    db.commit()


def update_member_role(
    org_id: str,
    membership_id: str,
    new_role: str,
    actor_membership: OrganizationMembership,
    db: Session,
) -> OrganizationMembership:
    target_membership = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.id == membership_id,
            OrganizationMembership.organization_id == org_id,
        )
        .first()
    )
    if not target_membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Membership record not found",
        )

    # Invariant: Admin cannot modify or demote an Owner
    if target_membership.role == Role.OWNER.value and actor_membership.role != Role.OWNER.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admins cannot demote or modify an Owner",
        )

    # Invariant: Admin cannot promote anyone to Owner
    if new_role == Role.OWNER.value and actor_membership.role != Role.OWNER.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Owners can grant the Owner role",
        )

    # Invariant: At least one active Owner must exist at all times
    if target_membership.role == Role.OWNER.value and new_role != Role.OWNER.value:
        owners_count = (
            db.query(OrganizationMembership)
            .filter(
                OrganizationMembership.organization_id == org_id,
                OrganizationMembership.role == Role.OWNER.value,
                OrganizationMembership.status == "active",
            )
            .count()
        )
        if owners_count <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot demote the last Owner of the organization",
            )

    old_role = target_membership.role
    target_membership.role = new_role
    target_membership.updated_at = get_utc_now()

    log_organization_action(
        db=db,
        organization_id=org_id,
        action="member.role_updated",
        resource_type="membership",
        resource_id=target_membership.id,
        actor_user_id=actor_membership.user_id,
        metadata={
            "target_user_id": target_membership.user_id,
            "old_role": old_role,
            "new_role": new_role,
        },
    )

    db.commit()
    db.refresh(target_membership)
    return target_membership


def remove_member(
    org_id: str,
    membership_id: str,
    actor_membership: OrganizationMembership,
    db: Session,
) -> None:
    target_membership = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.id == membership_id,
            OrganizationMembership.organization_id == org_id,
        )
        .first()
    )
    if not target_membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Membership record not found",
        )

    # Invariant: Admin cannot remove an Owner
    if target_membership.role == Role.OWNER.value and actor_membership.role != Role.OWNER.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admins cannot remove an Owner",
        )

    # Invariant: The last active Owner cannot be removed
    if target_membership.role == Role.OWNER.value:
        owners_count = (
            db.query(OrganizationMembership)
            .filter(
                OrganizationMembership.organization_id == org_id,
                OrganizationMembership.role == Role.OWNER.value,
                OrganizationMembership.status == "active",
            )
            .count()
        )
        if owners_count <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot remove the last Owner of the organization",
            )

    target_user_id = target_membership.user_id
    target_role = target_membership.role
    db.delete(target_membership)

    log_organization_action(
        db=db,
        organization_id=org_id,
        action="member.removed",
        resource_type="membership",
        resource_id=membership_id,
        actor_user_id=actor_membership.user_id,
        metadata={"removed_user_id": target_user_id, "role": target_role},
    )

    db.commit()


def create_invitation(
    org_id: str,
    email: str,
    role: str,
    actor_membership: OrganizationMembership,
    db: Session,
) -> Tuple[OrganizationInvitation, str]:
    email_clean = email.strip().lower()

    if role == Role.OWNER.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot invite a member directly as Owner. Use ownership transfer instead.",
        )

    # Check if target email belongs to an existing user already in the organization
    existing_user = db.query(User).filter(User.email == email_clean).first()
    if existing_user:
        existing_membership = (
            db.query(OrganizationMembership)
            .filter(
                OrganizationMembership.organization_id == org_id,
                OrganizationMembership.user_id == existing_user.id,
                OrganizationMembership.status == "active",
            )
            .first()
        )
        if existing_membership:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email is already a member of this organization",
            )

    # Revoke any prior pending invitations for this email in this org
    prior_invitations = (
        db.query(OrganizationInvitation)
        .filter(
            OrganizationInvitation.organization_id == org_id,
            OrganizationInvitation.invited_email == email_clean,
            OrganizationInvitation.status == "pending",
        )
        .all()
    )
    for prior in prior_invitations:
        prior.status = "revoked"

    raw_token, token_hash = generate_invitation_token()
    expires_at = get_utc_now() + datetime.timedelta(days=7)

    invitation = OrganizationInvitation(
        id=str(uuid.uuid4()),
        organization_id=org_id,
        invited_email=email_clean,
        role=role,
        token_hash=token_hash,
        status="pending",
        invited_by=actor_membership.user_id,
        expires_at=expires_at,
        created_at=get_utc_now(),
    )
    db.add(invitation)

    log_organization_action(
        db=db,
        organization_id=org_id,
        action="member.invited",
        resource_type="invitation",
        resource_id=invitation.id,
        actor_user_id=actor_membership.user_id,
        metadata={"invited_email": email_clean, "role": role},
    )

    db.commit()
    db.refresh(invitation)
    return invitation, raw_token


def accept_invitation(
    raw_token: str,
    accepting_user: User,
    db: Session,
) -> OrganizationMembership:
    token_hash = hash_secret_token(raw_token)
    invitation = (
        db.query(OrganizationInvitation)
        .filter(OrganizationInvitation.token_hash == token_hash)
        .first()
    )
    if not invitation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid invitation token",
        )

    if invitation.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invitation has already been {invitation.status}",
        )

    now = get_utc_now()
    exp = invitation.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=datetime.timezone.utc)
    if exp < now:
        invitation.status = "expired"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invitation has expired",
        )

    # Security invariant: prevent accepting an invitation intended for another email address
    if accepting_user.email.strip().lower() != invitation.invited_email.strip().lower():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This invitation was issued to a different email address",
        )

    # Check if already a member
    existing_membership = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.organization_id == invitation.organization_id,
            OrganizationMembership.user_id == accepting_user.id,
        )
        .first()
    )
    if existing_membership:
        existing_membership.status = "active"
        existing_membership.role = invitation.role
        invitation.status = "accepted"
        invitation.accepted_at = now
        db.commit()
        db.refresh(existing_membership)
        return existing_membership

    # Create new membership
    membership = OrganizationMembership(
        id=str(uuid.uuid4()),
        organization_id=invitation.organization_id,
        user_id=accepting_user.id,
        role=invitation.role,
        status="active",
        joined_at=now,
        invited_by=invitation.invited_by,
        created_at=now,
        updated_at=now,
    )
    db.add(membership)
    invitation.status = "accepted"
    invitation.accepted_at = now

    log_organization_action(
        db=db,
        organization_id=invitation.organization_id,
        action="invitation.accepted",
        resource_type="invitation",
        resource_id=invitation.id,
        actor_user_id=accepting_user.id,
        metadata={"user_id": accepting_user.id, "role": invitation.role},
    )

    db.commit()
    db.refresh(membership)
    return membership


def revoke_invitation(
    org_id: str,
    invitation_id: str,
    actor_membership: OrganizationMembership,
    db: Session,
) -> OrganizationInvitation:
    invitation = (
        db.query(OrganizationInvitation)
        .filter(
            OrganizationInvitation.id == invitation_id,
            OrganizationInvitation.organization_id == org_id,
        )
        .first()
    )
    if not invitation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found",
        )

    if invitation.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot revoke an invitation with status '{invitation.status}'",
        )

    invitation.status = "revoked"
    log_organization_action(
        db=db,
        organization_id=org_id,
        action="invitation.revoked",
        resource_type="invitation",
        resource_id=invitation.id,
        actor_user_id=actor_membership.user_id,
        metadata={"invited_email": invitation.invited_email},
    )

    db.commit()
    db.refresh(invitation)
    return invitation
