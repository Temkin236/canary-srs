from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.audit import Audit
from app.models.benchmark import BenchmarkSuite
from app.models.organization import OrganizationMembership
from app.models.provenance import DatasetProvenance
from app.models.user import User
from app.services.rbac import Permission, has_permission


def get_user_membership(
    organization_id: str,
    user: Optional[User],
    db: Session,
) -> Optional[OrganizationMembership]:
    if not user:
        return None
    return (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == user.id,
            OrganizationMembership.status == "active",
        )
        .first()
    )


def verify_audit_access(
    audit: Audit,
    user: Optional[User],
    organization_id: Optional[str],
    db: Session,
    required_permission: Optional[Permission] = None,
) -> Optional[OrganizationMembership]:
    """
    Verifies tenant isolation and permission for an Audit.
    Returns HTTP 404 if the audit belongs to a different organization
    or the user does not have membership in the audit's organization.
    """
    if not audit.organization_id:
        # Unassociated / anonymous audit (e.g. from local tests or secret token)
        return None

    # Audit belongs to an organization
    # 1. If an explicit organization context was provided, verify it matches
    if organization_id and organization_id != audit.organization_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audit not found",
        )

    # 2. User must be authenticated and an active member of the organization
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required for organization audit",
        )

    membership = get_user_membership(audit.organization_id, user, db)
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audit not found",
        )

    # 3. Check permission
    if required_permission and not has_permission(membership.role, required_permission):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Insufficient permissions: requires {required_permission.value}",
        )

    return membership


def verify_benchmark_suite_access(
    suite: BenchmarkSuite,
    user: Optional[User],
    organization_id: Optional[str],
    db: Session,
    required_permission: Optional[Permission] = None,
) -> Optional[OrganizationMembership]:
    """
    Verifies tenant isolation and permission for a Benchmark Suite.
    Returns HTTP 404 if the suite belongs to a different organization
    or the user does not have membership in the suite's organization.
    """
    if not suite.organization_id:
        # Legacy/unassociated suite
        return None

    if organization_id and organization_id != suite.organization_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Benchmark suite not found",
        )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required for organization benchmark suite",
        )

    membership = get_user_membership(suite.organization_id, user, db)
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Benchmark suite not found",
        )

    if required_permission and not has_permission(membership.role, required_permission):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Insufficient permissions: requires {required_permission.value}",
        )

    return membership


def verify_provenance_access(
    provenance: "DatasetProvenance",
    user: Optional[User],
    organization_id: Optional[str],
    db: Session,
    required_permission: Optional[Permission] = None,
) -> Optional[OrganizationMembership]:
    """
    Verifies tenant isolation and permission for a DatasetProvenance record.
    Returns HTTP 404 if the provenance belongs to a different organization
    or the user does not have membership in the provenance's organization.
    """
    if not provenance.organization_id:
        # Legacy/unassociated provenance
        return None

    if organization_id and organization_id != provenance.organization_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset provenance not found",
        )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required for organization dataset provenance",
        )

    membership = get_user_membership(provenance.organization_id, user, db)
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset provenance not found",
        )

    if required_permission and not has_permission(membership.role, required_permission):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Insufficient permissions: requires {required_permission.value}",
        )

    return membership
