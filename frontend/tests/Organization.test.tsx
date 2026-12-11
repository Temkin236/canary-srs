import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { OrganizationProvider } from '../src/context/OrganizationContext';
import { OrganizationSwitcher } from '../src/components/organization/OrganizationSwitcher';
import { OrganizationsPage } from '../src/pages/OrganizationsPage';
import { OrganizationDetailPage } from '../src/pages/OrganizationDetailPage';
import { AcceptInvitationPage } from '../src/pages/AcceptInvitationPage';
import { Organization, User, OrganizationMembership } from '../src/types/organization';

import {
  clearActiveOrgId,
  clearAuthToken,
  setActiveOrgId,
  setAuthToken,
} from '../src/services/api';

describe('Organizations & RBAC Frontend (Milestone 5)', () => {
  const mockUser: User = {
    id: 'user-123',
    email: 'alice@example.com',
    full_name: 'Alice Cooper',
    is_active: true,
    created_at: '2026-11-29T10:00:00Z',
  };

  const mockOrg: Organization = {
    id: 'org-456',
    name: 'Canary Research Lab',
    slug: 'canary-research-lab',
    description: 'Leading benchmark and contamination investigations',
    created_at: '2026-11-29T10:00:00Z',
    current_user_role: 'owner',
    members_count: 3,
  };

  const mockMembers: OrganizationMembership[] = [
    {
      id: 'mem-1',
      organization_id: 'org-456',
      user_id: 'user-123',
      role: 'owner',
      status: 'active',
      joined_at: '2026-11-29T10:00:00Z',
      created_at: '2026-11-29T10:00:00Z',
      user: mockUser,
    },
    {
      id: 'mem-2',
      organization_id: 'org-456',
      user_id: 'user-456',
      role: 'reviewer',
      status: 'active',
      joined_at: '2026-11-29T11:00:00Z',
      created_at: '2026-11-29T11:00:00Z',
      user: {
        id: 'user-456',
        email: 'bob@example.com',
        full_name: 'Bob Reviewer',
        is_active: true,
        created_at: '2026-11-29T11:00:00Z',
      },
    },
  ];

  beforeEach(() => {
    clearAuthToken();
    clearActiveOrgId();
    vi.stubGlobal(
      'fetch',
      vi.fn().mockImplementation((url: string) => {
        if (url.includes('/auth/me')) {
          return Promise.resolve({
            ok: true,
            json: async () => mockUser,
          });
        }
        if (url.includes('/organizations/org-456/members')) {
          return Promise.resolve({
            ok: true,
            json: async () => mockMembers,
          });
        }
        if (url.includes('/organizations/org-456/invitations')) {
          return Promise.resolve({
            ok: true,
            json: async () => [],
          });
        }
        if (url.includes('/organizations/org-456/audit-logs')) {
          return Promise.resolve({
            ok: true,
            json: async () => ({ total: 0, page: 1, size: 30, items: [] }),
          });
        }
        if (url.includes('/organizations/org-456')) {
          return Promise.resolve({
            ok: true,
            json: async () => mockOrg,
          });
        }
        if (url.includes('/organizations')) {
          return Promise.resolve({
            ok: true,
            json: async () => [mockOrg],
          });
        }
        if (url.includes('/invitations/test-inv-token/info')) {
          return Promise.resolve({
            ok: true,
            json: async () => ({
              organization_id: 'org-456',
              organization_name: 'Canary Research Lab',
              invited_email: 'alice@example.com',
              role: 'reviewer',
              status: 'pending',
              is_expired: false,
            }),
          });
        }
        return Promise.resolve({
          ok: true,
          json: async () => ({}),
        });
      })
    );
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('renders unauthenticated OrganizationSwitcher with Sign In button', async () => {
    render(
      <MemoryRouter>
        <OrganizationProvider>
          <OrganizationSwitcher />
        </OrganizationProvider>
      </MemoryRouter>
    );

    expect(screen.getByText('Sign In')).toBeInTheDocument();
  });

  it('renders authenticated OrganizationSwitcher with active organization and role badge', async () => {
    setAuthToken('test-token');
    setActiveOrgId('org-456');

    render(
      <MemoryRouter>
        <OrganizationProvider>
          <OrganizationSwitcher />
        </OrganizationProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Canary Research Lab')).toBeInTheDocument();
      expect(screen.getByText('owner')).toBeInTheDocument();
    });
  });

  it('renders OrganizationsPage with organization cards and metadata', async () => {
    setAuthToken('test-token');

    render(
      <MemoryRouter>
        <OrganizationProvider>
          <OrganizationsPage />
        </OrganizationProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Organizations')).toBeInTheDocument();
      expect(screen.getByText('Canary Research Lab')).toBeInTheDocument();
      expect(screen.getByText('canary-research-lab')).toBeInTheDocument();
      expect(screen.getByText('3 members')).toBeInTheDocument();
      expect(screen.getByText('Create Organization')).toBeInTheDocument();
    });
  });

  it('renders OrganizationDetailPage with members list and tabs', async () => {
    setAuthToken('test-token');

    render(
      <MemoryRouter initialEntries={['/organizations/org-456?tab=members']}>
        <OrganizationProvider>
          <Routes>
            <Route path="/organizations/:orgId" element={<OrganizationDetailPage />} />
          </Routes>
        </OrganizationProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Canary Research Lab')).toBeInTheDocument();
      expect(screen.getByText('Bob Reviewer')).toBeInTheDocument();
      expect(screen.getByText('bob@example.com')).toBeInTheDocument();
    });
  });

  it('renders AcceptInvitationPage with invited organization details', async () => {
    render(
      <MemoryRouter initialEntries={['/invitations/accept?token=test-inv-token']}>
        <OrganizationProvider>
          <AcceptInvitationPage />
        </OrganizationProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getAllByText('alice@example.com').length).toBeGreaterThan(0);
    });
    expect(screen.getByText(/Organization Invitation/i)).toBeInTheDocument();
  });
});
