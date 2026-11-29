import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import (
    get_current_membership,
    get_current_user,
    require_permission,
)
from app.core.config import settings
from app.core.security import hash_secret_token
from app.db.session import get_db
from app.models.organization import (
    Organization,
    OrganizationAuditLog,
    OrganizationInvitation,
    OrganizationMembership,
)
from app.models.user import User
from app.schemas.organization import (
    InvitationCreateRequest,
    InvitationResponse,
    MembershipResponse,
    MembershipUpdateRequest,
    OrganizationCreateRequest,
    OrganizationResponse,
    OrganizationUpdateRequest,
    PaginatedAuditLogsResponse,
    TransferOwnershipRequest,
)
from app.services import organization as org_service
from app.services.rbac import Permission

router = APIRouter(tags=["Organizations"])


@router.get("/organizations", response_model=List[OrganizationResponse])
def list_my_organizations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    memberships = (
        db.query(OrganizationMembership)
        .join(Organization, OrganizationMembership.organization_id == Organization.id)
        .filter(
            OrganizationMembership.user_id == current_user.id,
            OrganizationMembership.status == "active",
            Organization.status == "active",
        )
        .all()
    )

    results = []
    for m in memberships:
        org = m.organization
        member_count = (
            db.query(OrganizationMembership)
            .filter(
                OrganizationMembership.organization_id == org.id,
                OrganizationMembership.status == "active",
            )
            .count()
        )
        results.append(
            OrganizationResponse(
                id=org.id,
                name=org.name,
                slug=org.slug,
                description=org.description,
                status=org.status,
                settings=org.settings or {},
                created_at=org.created_at,
                updated_at=org.updated_at,
                current_user_role=m.role,
                members_count=member_count,
            )
        )
    return results


@router.post(
    "/organizations",
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_new_organization(
    data: OrganizationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org = org_service.create_organization(data, current_user, db)
    return OrganizationResponse(
        id=org.id,
        name=org.name,
        slug=org.slug,
        description=org.description,
        status=org.status,
        settings=org.settings or {},
        created_at=org.created_at,
        updated_at=org.updated_at,
        current_user_role="owner",
        members_count=1,
    )


@router.get(
    "/organizations/{organization_id}",
    response_model=OrganizationResponse,
    dependencies=[Depends(require_permission(Permission.ORGANIZATION_READ))],
)
def get_organization_detail(
    organization_id: str,
    membership: OrganizationMembership = Depends(get_current_membership),
    db: Session = Depends(get_db),
):
    org = membership.organization
    member_count = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.organization_id == org.id,
            OrganizationMembership.status == "active",
        )
        .count()
    )
    return OrganizationResponse(
        id=org.id,
        name=org.name,
        slug=org.slug,
        description=org.description,
        status=org.status,
        settings=org.settings or {},
        created_at=org.created_at,
        updated_at=org.updated_at,
        current_user_role=membership.role,
        members_count=member_count,
    )


@router.patch(
    "/organizations/{organization_id}",
    response_model=OrganizationResponse,
    dependencies=[Depends(require_permission(Permission.ORGANIZATION_UPDATE))],
)
def update_organization_settings(
    organization_id: str,
    data: OrganizationUpdateRequest,
    current_user: User = Depends(get_current_user),
    membership: OrganizationMembership = Depends(get_current_membership),
    db: Session = Depends(get_db),
):
    org = membership.organization
    updated_org = org_service.update_organization(org, data, current_user, db)
    member_count = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.organization_id == updated_org.id,
            OrganizationMembership.status == "active",
        )
        .count()
    )
    return OrganizationResponse(
        id=updated_org.id,
        name=updated_org.name,
        slug=updated_org.slug,
        description=updated_org.description,
        status=updated_org.status,
        settings=updated_org.settings or {},
        created_at=updated_org.created_at,
        updated_at=updated_org.updated_at,
        current_user_role=membership.role,
        members_count=member_count,
    )


@router.delete(
    "/organizations/{organization_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_permission(Permission.ORGANIZATION_DELETE))],
)
def delete_organization_endpoint(
    organization_id: str,
    current_user: User = Depends(get_current_user),
    membership: OrganizationMembership = Depends(get_current_membership),
    db: Session = Depends(get_db),
):
    org = membership.organization
    org_service.delete_organization(org, current_user, db)
    return None


@router.post(
    "/organizations/{organization_id}/transfer-ownership",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_permission(Permission.ORGANIZATION_TRANSFER_OWNERSHIP))],
)
def transfer_ownership_endpoint(
    organization_id: str,
    data: TransferOwnershipRequest,
    current_user: User = Depends(get_current_user),
    membership: OrganizationMembership = Depends(get_current_membership),
    db: Session = Depends(get_db),
):
    org = membership.organization
    org_service.transfer_organization_ownership(org, data.target_user_id, current_user, db)
    return {"message": "Organization ownership transferred successfully"}


@router.get(
    "/organizations/{organization_id}/members",
    response_model=List[MembershipResponse],
    dependencies=[Depends(require_permission(Permission.MEMBERS_READ))],
)
def list_organization_members(
    organization_id: str,
    db: Session = Depends(get_db),
):
    memberships = (
        db.query(OrganizationMembership)
        .join(User, OrganizationMembership.user_id == User.id)
        .filter(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.status == "active",
        )
        .order_by(OrganizationMembership.joined_at.asc())
        .all()
    )

    return [
        MembershipResponse(
            id=m.id,
            organization_id=m.organization_id,
            user_id=m.user_id,
            role=m.role,
            status=m.status,
            joined_at=m.joined_at,
            created_at=m.created_at,
            user_email=m.user.email if m.user else None,
            user_name=m.user.full_name if m.user else None,
        )
        for m in memberships
    ]


@router.patch(
    "/organizations/{organization_id}/members/{membership_id}",
    response_model=MembershipResponse,
    dependencies=[Depends(require_permission(Permission.MEMBERS_UPDATE))],
)
def update_member_role_endpoint(
    organization_id: str,
    membership_id: str,
    data: MembershipUpdateRequest,
    membership: OrganizationMembership = Depends(get_current_membership),
    db: Session = Depends(get_db),
):
    updated = org_service.update_member_role(
        org_id=organization_id,
        membership_id=membership_id,
        new_role=data.role,
        actor_membership=membership,
        db=db,
    )
    return MembershipResponse(
        id=updated.id,
        organization_id=updated.organization_id,
        user_id=updated.user_id,
        role=updated.role,
        status=updated.status,
        joined_at=updated.joined_at,
        created_at=updated.created_at,
        user_email=updated.user.email if updated.user else None,
        user_name=updated.user.full_name if updated.user else None,
    )


@router.delete(
    "/organizations/{organization_id}/members/{membership_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_permission(Permission.MEMBERS_REMOVE))],
)
def remove_member_endpoint(
    organization_id: str,
    membership_id: str,
    membership: OrganizationMembership = Depends(get_current_membership),
    db: Session = Depends(get_db),
):
    org_service.remove_member(
        org_id=organization_id,
        membership_id=membership_id,
        actor_membership=membership,
        db=db,
    )
    return None


@router.get(
    "/organizations/{organization_id}/invitations",
    response_model=List[InvitationResponse],
    dependencies=[Depends(require_permission(Permission.INVITATIONS_MANAGE))],
)
def list_organization_invitations(
    organization_id: str,
    db: Session = Depends(get_db),
):
    invitations = (
        db.query(OrganizationInvitation)
        .filter(
            OrganizationInvitation.organization_id == organization_id,
            OrganizationInvitation.status == "pending",
        )
        .order_by(OrganizationInvitation.created_at.desc())
        .all()
    )

    return [
        InvitationResponse(
            id=inv.id,
            organization_id=inv.organization_id,
            invited_email=inv.invited_email,
            role=inv.role,
            status=inv.status,
            expires_at=inv.expires_at,
            accepted_at=inv.accepted_at,
            created_at=inv.created_at,
        )
        for inv in invitations
    ]


@router.post(
    "/organizations/{organization_id}/invitations",
    response_model=InvitationResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission(Permission.MEMBERS_INVITE))],
)
def create_organization_invitation(
    organization_id: str,
    data: InvitationCreateRequest,
    membership: OrganizationMembership = Depends(get_current_membership),
    db: Session = Depends(get_db),
):
    invitation, raw_token = org_service.create_invitation(
        org_id=organization_id,
        email=data.email,
        role=data.role,
        actor_membership=membership,
        db=db,
    )

    # Return invitation response including raw invitation url
    invite_url = f"{settings.FRONTEND_URL}/invitations/accept?token={raw_token}"
    resp = InvitationResponse.model_validate(invitation)
    resp.raw_invitation_url = invite_url
    return resp


@router.post(
    "/organizations/{organization_id}/invitations/{invitation_id}/revoke",
    response_model=InvitationResponse,
    dependencies=[Depends(require_permission(Permission.INVITATIONS_MANAGE))],
)
def revoke_invitation_endpoint(
    organization_id: str,
    invitation_id: str,
    membership: OrganizationMembership = Depends(get_current_membership),
    db: Session = Depends(get_db),
):
    revoked = org_service.revoke_invitation(
        org_id=organization_id,
        invitation_id=invitation_id,
        actor_membership=membership,
        db=db,
    )
    return InvitationResponse.model_validate(revoked)


@router.get(
    "/organizations/{organization_id}/audit-logs",
    response_model=PaginatedAuditLogsResponse,
    dependencies=[Depends(require_permission(Permission.AUDIT_LOGS_READ))],
)
def list_organization_audit_logs(
    organization_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = (
        db.query(OrganizationAuditLog)
        .filter(OrganizationAuditLog.organization_id == organization_id)
        .order_by(OrganizationAuditLog.created_at.desc())
    )
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()

    log_items = []
    for item in items:
        actor_email = item.actor.email if item.actor else None
        log_items.append(
            {
                "id": item.id,
                "organization_id": item.organization_id,
                "actor_user_id": item.actor_user_id,
                "actor_email": actor_email,
                "action": item.action,
                "resource_type": item.resource_type,
                "resource_id": item.resource_id,
                "metadata_json": item.metadata_json or {},
                "created_at": item.created_at,
            }
        )

    return PaginatedAuditLogsResponse(
        items=log_items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/invitations/{token}/info")
def get_invitation_info(
    token: str,
    db: Session = Depends(get_db),
):
    token_hash = hash_secret_token(token)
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

    exp = invitation.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=datetime.timezone.utc)
    org_name = invitation.organization.name if invitation.organization else "Organization"
    return {
        "organization_id": invitation.organization_id,
        "organization_name": org_name,
        "invited_email": invitation.invited_email,
        "role": invitation.role,
        "status": invitation.status,
        "is_expired": exp < org_service.get_utc_now(),
    }


@router.post("/invitations/{token}/accept", response_model=MembershipResponse)
def accept_invitation_endpoint(
    token: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    membership = org_service.accept_invitation(
        raw_token=token,
        accepting_user=current_user,
        db=db,
    )
    return MembershipResponse(
        id=membership.id,
        organization_id=membership.organization_id,
        user_id=membership.user_id,
        role=membership.role,
        status=membership.status,
        joined_at=membership.joined_at,
        created_at=membership.created_at,
        user_email=membership.user.email if membership.user else None,
        user_name=membership.user.full_name if membership.user else None,
    )
