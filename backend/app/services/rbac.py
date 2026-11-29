from enum import Enum
from typing import Set


class Role(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    REVIEWER = "reviewer"
    ANALYST = "analyst"


class Permission(str, Enum):
    # Organization
    ORGANIZATION_READ = "organization:read"
    ORGANIZATION_UPDATE = "organization:update"
    ORGANIZATION_DELETE = "organization:delete"
    ORGANIZATION_TRANSFER_OWNERSHIP = "organization:transfer_ownership"

    # Members & Invitations
    MEMBERS_READ = "members:read"
    MEMBERS_INVITE = "members:invite"
    MEMBERS_UPDATE = "members:update"
    MEMBERS_REMOVE = "members:remove"
    INVITATIONS_MANAGE = "invitations:manage"

    # Organization Audit Logs
    AUDIT_LOGS_READ = "audit_logs:read"

    # Audits
    AUDIT_READ = "audit:read"
    AUDIT_CREATE = "audit:create"
    AUDIT_DELETE = "audit:delete"

    # Investigations
    INVESTIGATION_READ = "investigation:read"
    INVESTIGATION_REVIEW = "investigation:review"

    # Benchmarks
    BENCHMARK_READ = "benchmark:read"
    BENCHMARK_CREATE = "benchmark:create"
    BENCHMARK_DELETE = "benchmark:delete"

    # Analytics & Dashboards
    ANALYTICS_READ = "analytics:read"

    # Provenance
    PROVENANCE_READ = "provenance:read"
    PROVENANCE_VERIFY = "provenance:verify"
    PROVENANCE_EXPORT = "provenance:export"


ROLE_PERMISSIONS: dict[Role, Set[Permission]] = {
    Role.OWNER: {
        Permission.ORGANIZATION_READ,
        Permission.ORGANIZATION_UPDATE,
        Permission.ORGANIZATION_DELETE,
        Permission.ORGANIZATION_TRANSFER_OWNERSHIP,
        Permission.MEMBERS_READ,
        Permission.MEMBERS_INVITE,
        Permission.MEMBERS_UPDATE,
        Permission.MEMBERS_REMOVE,
        Permission.INVITATIONS_MANAGE,
        Permission.AUDIT_LOGS_READ,
        Permission.AUDIT_READ,
        Permission.AUDIT_CREATE,
        Permission.AUDIT_DELETE,
        Permission.INVESTIGATION_READ,
        Permission.INVESTIGATION_REVIEW,
        Permission.BENCHMARK_READ,
        Permission.BENCHMARK_CREATE,
        Permission.BENCHMARK_DELETE,
        Permission.ANALYTICS_READ,
        Permission.PROVENANCE_READ,
        Permission.PROVENANCE_VERIFY,
        Permission.PROVENANCE_EXPORT,
    },
    Role.ADMIN: {
        Permission.ORGANIZATION_READ,
        Permission.ORGANIZATION_UPDATE,
        Permission.MEMBERS_READ,
        Permission.MEMBERS_INVITE,
        Permission.MEMBERS_UPDATE,
        Permission.MEMBERS_REMOVE,
        Permission.INVITATIONS_MANAGE,
        Permission.AUDIT_LOGS_READ,
        Permission.AUDIT_READ,
        Permission.AUDIT_CREATE,
        Permission.AUDIT_DELETE,
        Permission.INVESTIGATION_READ,
        Permission.INVESTIGATION_REVIEW,
        Permission.BENCHMARK_READ,
        Permission.BENCHMARK_CREATE,
        Permission.BENCHMARK_DELETE,
        Permission.ANALYTICS_READ,
        Permission.PROVENANCE_READ,
        Permission.PROVENANCE_VERIFY,
        Permission.PROVENANCE_EXPORT,
    },
    Role.REVIEWER: {
        Permission.ORGANIZATION_READ,
        Permission.MEMBERS_READ,
        Permission.AUDIT_READ,
        Permission.AUDIT_CREATE,
        Permission.INVESTIGATION_READ,
        Permission.INVESTIGATION_REVIEW,
        Permission.BENCHMARK_READ,
        Permission.BENCHMARK_CREATE,
        Permission.ANALYTICS_READ,
        Permission.PROVENANCE_READ,
        Permission.PROVENANCE_VERIFY,
        Permission.PROVENANCE_EXPORT,
    },
    Role.ANALYST: {
        Permission.ORGANIZATION_READ,
        Permission.MEMBERS_READ,
        Permission.AUDIT_READ,
        Permission.INVESTIGATION_READ,
        Permission.BENCHMARK_READ,
        Permission.ANALYTICS_READ,
        Permission.PROVENANCE_READ,
        Permission.PROVENANCE_VERIFY,
        Permission.PROVENANCE_EXPORT,
    },
}


ROLE_HIERARCHY: dict[Role, int] = {
    Role.OWNER: 40,
    Role.ADMIN: 30,
    Role.REVIEWER: 20,
    Role.ANALYST: 10,
}


def has_permission(role: str, permission: Permission) -> bool:
    try:
        role_enum = Role(role.lower())
        return permission in ROLE_PERMISSIONS.get(role_enum, set())
    except (ValueError, AttributeError):
        return False


def is_role_at_least(role: str, minimum_role: Role) -> bool:
    try:
        role_enum = Role(role.lower())
        return ROLE_HIERARCHY.get(role_enum, 0) >= ROLE_HIERARCHY.get(minimum_role, 0)
    except (ValueError, AttributeError):
        return False
