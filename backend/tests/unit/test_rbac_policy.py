from app.services.rbac import (
    Permission,
    Role,
    has_permission,
    is_role_at_least,
)


def test_rbac_roles_exist():
    assert Role.OWNER.value == "owner"
    assert Role.ADMIN.value == "admin"
    assert Role.REVIEWER.value == "reviewer"
    assert Role.ANALYST.value == "analyst"


def test_owner_permissions():
    role = Role.OWNER.value
    # Owners have all permissions
    for perm in Permission:
        assert has_permission(role, perm) is True


def test_admin_permissions_and_restrictions():
    role = Role.ADMIN.value

    # Permitted
    assert has_permission(role, Permission.ORGANIZATION_READ) is True
    assert has_permission(role, Permission.ORGANIZATION_UPDATE) is True
    assert has_permission(role, Permission.MEMBERS_READ) is True
    assert has_permission(role, Permission.MEMBERS_INVITE) is True
    assert has_permission(role, Permission.MEMBERS_UPDATE) is True
    assert has_permission(role, Permission.MEMBERS_REMOVE) is True
    assert has_permission(role, Permission.INVITATIONS_MANAGE) is True
    assert has_permission(role, Permission.AUDIT_LOGS_READ) is True
    assert has_permission(role, Permission.AUDIT_READ) is True
    assert has_permission(role, Permission.AUDIT_CREATE) is True
    assert has_permission(role, Permission.AUDIT_DELETE) is True
    assert has_permission(role, Permission.INVESTIGATION_READ) is True
    assert has_permission(role, Permission.INVESTIGATION_REVIEW) is True
    assert has_permission(role, Permission.BENCHMARK_READ) is True
    assert has_permission(role, Permission.BENCHMARK_CREATE) is True
    assert has_permission(role, Permission.BENCHMARK_DELETE) is True
    assert has_permission(role, Permission.ANALYTICS_READ) is True

    # Denied: Admin cannot delete organization or transfer ownership
    assert has_permission(role, Permission.ORGANIZATION_DELETE) is False
    assert has_permission(role, Permission.ORGANIZATION_TRANSFER_OWNERSHIP) is False


def test_reviewer_permissions_and_restrictions():
    role = Role.REVIEWER.value

    # Permitted
    assert has_permission(role, Permission.ORGANIZATION_READ) is True
    assert has_permission(role, Permission.MEMBERS_READ) is True
    assert has_permission(role, Permission.AUDIT_READ) is True
    assert has_permission(role, Permission.AUDIT_CREATE) is True
    assert has_permission(role, Permission.INVESTIGATION_READ) is True
    assert has_permission(role, Permission.INVESTIGATION_REVIEW) is True
    assert has_permission(role, Permission.BENCHMARK_READ) is True
    assert has_permission(role, Permission.BENCHMARK_CREATE) is True
    assert has_permission(role, Permission.ANALYTICS_READ) is True

    # Denied
    assert has_permission(role, Permission.ORGANIZATION_UPDATE) is False
    assert has_permission(role, Permission.ORGANIZATION_DELETE) is False
    assert has_permission(role, Permission.ORGANIZATION_TRANSFER_OWNERSHIP) is False
    assert has_permission(role, Permission.MEMBERS_INVITE) is False
    assert has_permission(role, Permission.MEMBERS_UPDATE) is False
    assert has_permission(role, Permission.MEMBERS_REMOVE) is False
    assert has_permission(role, Permission.INVITATIONS_MANAGE) is False
    assert has_permission(role, Permission.AUDIT_LOGS_READ) is False
    assert has_permission(role, Permission.AUDIT_DELETE) is False
    assert has_permission(role, Permission.BENCHMARK_DELETE) is False


def test_analyst_permissions_and_restrictions():
    role = Role.ANALYST.value

    # Permitted
    assert has_permission(role, Permission.ORGANIZATION_READ) is True
    assert has_permission(role, Permission.MEMBERS_READ) is True
    assert has_permission(role, Permission.AUDIT_READ) is True
    assert has_permission(role, Permission.INVESTIGATION_READ) is True
    assert has_permission(role, Permission.BENCHMARK_READ) is True
    assert has_permission(role, Permission.ANALYTICS_READ) is True
    assert has_permission(role, Permission.PROVENANCE_READ) is True
    assert has_permission(role, Permission.PROVENANCE_EXPORT) is True

    # Denied
    assert has_permission(role, Permission.ORGANIZATION_UPDATE) is False
    assert has_permission(role, Permission.ORGANIZATION_DELETE) is False
    assert has_permission(role, Permission.MEMBERS_INVITE) is False
    assert has_permission(role, Permission.MEMBERS_UPDATE) is False
    assert has_permission(role, Permission.MEMBERS_REMOVE) is False
    assert has_permission(role, Permission.INVITATIONS_MANAGE) is False
    assert has_permission(role, Permission.AUDIT_LOGS_READ) is False
    assert has_permission(role, Permission.AUDIT_CREATE) is False
    assert has_permission(role, Permission.AUDIT_DELETE) is False
    assert has_permission(role, Permission.INVESTIGATION_REVIEW) is False
    assert has_permission(role, Permission.BENCHMARK_CREATE) is False
    assert has_permission(role, Permission.BENCHMARK_DELETE) is False
    assert has_permission(role, Permission.PROVENANCE_VERIFY) is False


def test_role_hierarchy():
    assert is_role_at_least(Role.OWNER.value, Role.OWNER) is True
    assert is_role_at_least(Role.OWNER.value, Role.ADMIN) is True
    assert is_role_at_least(Role.OWNER.value, Role.REVIEWER) is True
    assert is_role_at_least(Role.OWNER.value, Role.ANALYST) is True

    assert is_role_at_least(Role.ADMIN.value, Role.OWNER) is False
    assert is_role_at_least(Role.ADMIN.value, Role.ADMIN) is True
    assert is_role_at_least(Role.ADMIN.value, Role.REVIEWER) is True

    assert is_role_at_least(Role.REVIEWER.value, Role.ADMIN) is False
    assert is_role_at_least(Role.REVIEWER.value, Role.REVIEWER) is True

    assert is_role_at_least(Role.ANALYST.value, Role.REVIEWER) is False
    assert is_role_at_least(Role.ANALYST.value, Role.ANALYST) is True

    # Invalid role returns False
    assert is_role_at_least("unknown_role", Role.ANALYST) is False
    assert has_permission("unknown_role", Permission.ORGANIZATION_READ) is False
