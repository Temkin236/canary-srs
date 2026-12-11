import { apiFetch } from './api';
import {
  AuthResponse,
  InvitationInfo,
  Organization,
  OrganizationAuditLogPage,
  OrganizationInvitation,
  OrganizationMembership,
  OrganizationRole,
  User,
} from '../types/organization';

// ==========================================
// Authentication
// ==========================================

export async function registerUser(email: string, fullName: string, password: string): Promise<AuthResponse> {
  const res = await apiFetch('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ email, full_name: fullName, password }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Registration failed' }));
    throw new Error(err.detail || 'Registration failed');
  }
  return res.json();
}

export async function loginUser(email: string, password: string): Promise<AuthResponse> {
  const res = await apiFetch('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Invalid credentials' }));
    throw new Error(err.detail || 'Invalid credentials');
  }
  return res.json();
}

export async function getCurrentUser(): Promise<User> {
  const res = await apiFetch('/auth/me');
  if (!res.ok) {
    throw new Error('Not authenticated');
  }
  return res.json();
}

export async function getMyMemberships(): Promise<OrganizationMembership[]> {
  const res = await apiFetch('/auth/memberships');
  if (!res.ok) {
    throw new Error('Failed to load user memberships');
  }
  return res.json();
}

// ==========================================
// Organizations
// ==========================================

export async function listOrganizations(): Promise<Organization[]> {
  const res = await apiFetch('/organizations');
  if (!res.ok) {
    throw new Error('Failed to list organizations');
  }
  return res.json();
}

export async function createOrganization(data: { name: string; description?: string }): Promise<Organization> {
  const res = await apiFetch('/organizations', {
    method: 'POST',
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Failed to create organization' }));
    throw new Error(err.detail || 'Failed to create organization');
  }
  return res.json();
}

export async function getOrganization(orgId: string): Promise<Organization> {
  const res = await apiFetch(`/organizations/${orgId}`);
  if (!res.ok) {
    throw new Error('Organization not found or access denied');
  }
  return res.json();
}

export async function updateOrganization(
  orgId: string,
  data: { name?: string; description?: string }
): Promise<Organization> {
  const res = await apiFetch(`/organizations/${orgId}`, {
    method: 'PATCH',
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Failed to update organization' }));
    throw new Error(err.detail || 'Failed to update organization');
  }
  return res.json();
}

export async function deleteOrganization(orgId: string): Promise<void> {
  const res = await apiFetch(`/organizations/${orgId}`, {
    method: 'DELETE',
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Failed to delete organization' }));
    throw new Error(err.detail || 'Failed to delete organization');
  }
}

export async function transferOrganizationOwnership(orgId: string, newOwnerUserId: string): Promise<void> {
  const res = await apiFetch(`/organizations/${orgId}/transfer-ownership`, {
    method: 'POST',
    body: JSON.stringify({ new_owner_user_id: newOwnerUserId }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Failed to transfer ownership' }));
    throw new Error(err.detail || 'Failed to transfer ownership');
  }
}

// ==========================================
// Memberships
// ==========================================

export async function listOrganizationMembers(orgId: string): Promise<OrganizationMembership[]> {
  const res = await apiFetch(`/organizations/${orgId}/members`);
  if (!res.ok) {
    throw new Error('Failed to list members');
  }
  return res.json();
}

export async function updateMemberRole(
  orgId: string,
  memberId: string,
  role: OrganizationRole
): Promise<OrganizationMembership> {
  const res = await apiFetch(`/organizations/${orgId}/members/${memberId}`, {
    method: 'PATCH',
    body: JSON.stringify({ role }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Failed to update role' }));
    throw new Error(err.detail || 'Failed to update role');
  }
  return res.json();
}

export async function removeOrganizationMember(orgId: string, memberId: string): Promise<void> {
  const res = await apiFetch(`/organizations/${orgId}/members/${memberId}`, {
    method: 'DELETE',
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Failed to remove member' }));
    throw new Error(err.detail || 'Failed to remove member');
  }
}

// ==========================================
// Invitations
// ==========================================

export async function listOrganizationInvitations(orgId: string): Promise<OrganizationInvitation[]> {
  const res = await apiFetch(`/organizations/${orgId}/invitations`);
  if (!res.ok) {
    throw new Error('Failed to list invitations');
  }
  return res.json();
}

export async function createOrganizationInvitation(
  orgId: string,
  data: { invited_email: string; role: OrganizationRole }
): Promise<OrganizationInvitation> {
  const res = await apiFetch(`/organizations/${orgId}/invitations`, {
    method: 'POST',
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Failed to invite member' }));
    throw new Error(err.detail || 'Failed to invite member');
  }
  return res.json();
}

export async function revokeOrganizationInvitation(orgId: string, invitationId: string): Promise<void> {
  const res = await apiFetch(`/organizations/${orgId}/invitations/${invitationId}/revoke`, {
    method: 'POST',
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Failed to revoke invitation' }));
    throw new Error(err.detail || 'Failed to revoke invitation');
  }
}

export async function getInvitationInfo(token: string): Promise<InvitationInfo> {
  const res = await apiFetch(`/invitations/${token}/info`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Invalid or expired invitation' }));
    throw new Error(err.detail || 'Invalid or expired invitation');
  }
  return res.json();
}

export async function acceptInvitation(token: string): Promise<OrganizationMembership> {
  const res = await apiFetch(`/invitations/${token}/accept`, {
    method: 'POST',
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Failed to accept invitation' }));
    throw new Error(err.detail || 'Failed to accept invitation');
  }
  return res.json();
}

// ==========================================
// Audit Logs
// ==========================================

export async function listOrganizationAuditLogs(
  orgId: string,
  page: number = 1,
  size: number = 20
): Promise<OrganizationAuditLogPage> {
  const res = await apiFetch(`/organizations/${orgId}/audit-logs?page=${page}&size=${size}`);
  if (!res.ok) {
    throw new Error('Failed to list audit logs');
  }
  return res.json();
}
