export type OrganizationRole = 'owner' | 'admin' | 'reviewer' | 'analyst';

export interface User {
  id: string;
  email: string;
  full_name?: string | null;
  is_active: boolean;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Organization {
  id: string;
  name: string;
  slug: string;
  description?: string | null;
  created_at: string;
  updated_at?: string | null;
  current_user_role?: OrganizationRole;
  members_count?: number;
}

export interface OrganizationMembership {
  id: string;
  organization_id: string;
  user_id: string;
  role: OrganizationRole;
  status: string;
  joined_at: string;
  created_at: string;
  updated_at?: string | null;
  user?: User;
}

export interface OrganizationInvitation {
  id: string;
  organization_id: string;
  invited_email: string;
  role: OrganizationRole;
  status: 'pending' | 'accepted' | 'revoked' | 'expired';
  expires_at: string;
  accepted_at?: string | null;
  created_at: string;
  raw_token?: string;
  invitation_link?: string;
}

export interface OrganizationAuditLog {
  id: string;
  organization_id: string;
  actor_user_id?: string | null;
  action: string;
  resource_type: string;
  resource_id?: string | null;
  metadata?: Record<string, unknown> | null;
  created_at: string;
  actor_email?: string | null;
}

export interface OrganizationAuditLogPage {
  total: number;
  page: number;
  size: number;
  items: OrganizationAuditLog[];
}

export interface InvitationInfo {
  organization_id: string;
  organization_name: string;
  invited_email: string;
  role: OrganizationRole;
  status: string;
  is_expired: boolean;
}
