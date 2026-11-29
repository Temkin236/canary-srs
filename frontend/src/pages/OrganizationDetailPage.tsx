import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useSearchParams, useNavigate, Link } from 'react-router-dom';
import { useOrganization } from '../context/OrganizationContext';
import {
  getOrganization,
  listOrganizationMembers,
  updateMemberRole,
  removeOrganizationMember,
  listOrganizationInvitations,
  createOrganizationInvitation,
  revokeOrganizationInvitation,
  listOrganizationAuditLogs,
  updateOrganization,
  deleteOrganization,
  transferOrganizationOwnership,
} from '../services/organization';
import {
  Organization,
  OrganizationMembership,
  OrganizationInvitation,
  OrganizationAuditLog,
  OrganizationRole,
} from '../types/organization';
import {
  Building2,
  Users,
  Mail,
  Shield,
  FileText,
  Sliders,
  Settings,
  Plus,
  Trash2,
  Copy,
  Check,
  AlertTriangle,
  X,
  History,
  UserCheck,
} from 'lucide-react';

export const OrganizationDetailPage: React.FC = () => {
  const { orgId } = useParams<{ orgId: string }>();
  const [searchParams, setSearchParams] = useSearchParams();
  const currentTab = searchParams.get('tab') || 'overview';
  const navigate = useNavigate();

  const {
    currentUser,
    activeOrg,
    selectOrganization,
    refreshOrganizations,
    canManageMembers,
    canManageSettings,
    isOwner,
  } = useOrganization();

  const [org, setOrg] = useState<Organization | null>(null);
  const [members, setMembers] = useState<OrganizationMembership[]>([]);
  const [invitations, setInvitations] = useState<OrganizationInvitation[]>([]);
  const [auditLogs, setAuditLogs] = useState<OrganizationAuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Modals state
  const [showInviteModal, setShowInviteModal] = useState(false);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState<OrganizationRole>('reviewer');
  const [inviteLoading, setInviteLoading] = useState(false);
  const [inviteSuccessLink, setInviteSuccessLink] = useState<string | null>(null);
  const [copiedLink, setCopiedLink] = useState(false);

  // Settings form state
  const [editName, setEditName] = useState('');
  const [editDescription, setEditDescription] = useState('');
  const [settingsLoading, setSettingsLoading] = useState(false);
  const [settingsMsg, setSettingsMsg] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  // Transfer Ownership state
  const [showTransferModal, setShowTransferModal] = useState(false);
  const [transferTargetUserId, setTransferTargetUserId] = useState('');
  const [transferLoading, setTransferLoading] = useState(false);

  // Delete Org state
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [confirmDeleteName, setConfirmDeleteName] = useState('');
  const [deleteLoading, setDeleteLoading] = useState(false);

  const loadData = useCallback(async () => {
    if (!orgId) return;
    setLoading(true);
    setError(null);

    try {
      const orgData = await getOrganization(orgId);
      setOrg(orgData);
      setEditName(orgData.name);
      setEditDescription(orgData.description || '');

      // Load members
      const membersData = await listOrganizationMembers(orgId);
      setMembers(membersData);

      // Load invitations if permitted
      if (canManageMembers) {
        try {
          const invData = await listOrganizationInvitations(orgId);
          setInvitations(invData);
        } catch {
          // not permitted or error
        }
      }

      // Load audit logs if permitted
      if (canManageSettings) {
        try {
          const logsData = await listOrganizationAuditLogs(orgId, 1, 30);
          setAuditLogs(logsData.items);
        } catch {
          // not permitted
        }
      }

      if (activeOrg?.id !== orgId) {
        selectOrganization(orgData);
      }
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError('Failed to load organization workspace');
      }
    } finally {
      setLoading(false);
    }
  }, [orgId, canManageMembers, canManageSettings, activeOrg?.id, selectOrganization]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!orgId || !inviteEmail.trim()) return;
    setInviteLoading(true);
    try {
      const inv = await createOrganizationInvitation(orgId, {
        invited_email: inviteEmail.trim(),
        role: inviteRole,
      });
      setInviteSuccessLink(inv.invitation_link || `${window.location.origin}/invitations/accept?token=${inv.raw_token}`);
      const invData = await listOrganizationInvitations(orgId);
      setInvitations(invData);
    } catch (err: unknown) {
      alert(err instanceof Error ? err.message : 'Failed to send invitation');
    } finally {
      setInviteLoading(false);
    }
  };

  const handleRevokeInvitation = async (invitationId: string) => {
    if (!orgId) return;
    if (!confirm('Are you sure you want to revoke this invitation?')) return;
    try {
      await revokeOrganizationInvitation(orgId, invitationId);
      setInvitations((prev) => prev.filter((i) => i.id !== invitationId));
    } catch (err: unknown) {
      alert(err instanceof Error ? err.message : 'Failed to revoke invitation');
    }
  };

  const handleRoleChange = async (memberId: string, newRole: OrganizationRole) => {
    if (!orgId) return;
    try {
      const updated = await updateMemberRole(orgId, memberId, newRole);
      setMembers((prev) => prev.map((m) => (m.id === memberId ? updated : m)));
    } catch (err: unknown) {
      alert(err instanceof Error ? err.message : 'Failed to change role');
    }
  };

  const handleRemoveMember = async (memberId: string) => {
    if (!orgId) return;
    if (!confirm('Are you sure you want to remove this member from the organization?')) return;
    try {
      await removeOrganizationMember(orgId, memberId);
      setMembers((prev) => prev.filter((m) => m.id !== memberId));
    } catch (err: unknown) {
      alert(err instanceof Error ? err.message : 'Failed to remove member');
    }
  };

  const handleUpdateSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!orgId) return;
    setSettingsLoading(true);
    setSettingsMsg(null);
    try {
      const updated = await updateOrganization(orgId, {
        name: editName.trim(),
        description: editDescription.trim() || undefined,
      });
      setOrg(updated);
      await refreshOrganizations();
      setSettingsMsg({ type: 'success', text: 'Organization settings updated successfully' });
    } catch (err: unknown) {
      setSettingsMsg({
        type: 'error',
        text: err instanceof Error ? err.message : 'Failed to update settings',
      });
    } finally {
      setSettingsLoading(false);
    }
  };

  const handleTransferOwnership = async () => {
    if (!orgId || !transferTargetUserId) return;
    setTransferLoading(true);
    try {
      await transferOrganizationOwnership(orgId, transferTargetUserId);
      setShowTransferModal(false);
      await loadData();
      await refreshOrganizations();
    } catch (err: unknown) {
      alert(err instanceof Error ? err.message : 'Failed to transfer ownership');
    } finally {
      setTransferLoading(false);
    }
  };

  const handleDeleteOrg = async () => {
    if (!orgId || !org) return;
    if (confirmDeleteName !== org.name) return;
    setDeleteLoading(true);
    try {
      await deleteOrganization(orgId);
      await refreshOrganizations();
      navigate('/organizations');
    } catch (err: unknown) {
      alert(err instanceof Error ? err.message : 'Failed to delete organization');
    } finally {
      setDeleteLoading(false);
    }
  };

  const getRoleBadge = (role?: string) => {
    switch (role) {
      case 'owner':
        return 'bg-amber-100 text-amber-800 border-amber-200';
      case 'admin':
        return 'bg-purple-100 text-purple-800 border-purple-200';
      case 'reviewer':
        return 'bg-blue-100 text-blue-800 border-blue-200';
      case 'analyst':
        return 'bg-stone-100 text-stone-800 border-stone-200';
      default:
        return 'bg-stone-100 text-stone-700 border-stone-200';
    }
  };

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 text-center text-[#78716C] animate-pulse">
        Loading organization workspace...
      </div>
    );
  }

  if (error || !org) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-16 text-center space-y-4">
        <div className="w-12 h-12 rounded-full bg-red-100 text-red-600 flex items-center justify-center mx-auto">
          <AlertTriangle className="w-6 h-6" />
        </div>
        <h2 className="text-xl font-editorial font-medium text-[#1C1917]">
          {error || 'Organization Not Found'}
        </h2>
        <p className="text-sm text-[#78716C]">
          You may not have permission to view this organization, or it may have been deleted.
        </p>
        <Link
          to="/organizations"
          className="inline-flex items-center gap-2 px-4 py-2 bg-[#1C1917] text-[#FAF8F5] rounded-md text-sm font-medium hover:bg-[#292524] transition-colors"
        >
          Return to Organizations
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8 animate-in fade-in duration-150">
      {/* Header Banner */}
      <div className="bg-white rounded-xl border border-[#E7E5E4] shadow-2xs p-6 flex flex-col md:flex-row md:items-center md:justify-between gap-6">
        <div className="flex items-start gap-4">
          <div className="w-14 h-14 rounded-xl bg-[#FAF8F5] border border-[#E7E5E4] flex items-center justify-center text-[#1C1917] shrink-0">
            <Building2 className="w-7 h-7" />
          </div>
          <div className="space-y-1">
            <div className="flex items-center gap-2 flex-wrap">
              <h1 className="text-2xl font-editorial font-medium text-[#1C1917]">{org.name}</h1>
              {org.current_user_role && (
                <span
                  className={`text-[10px] uppercase font-mono px-2 py-0.5 rounded-full border ${getRoleBadge(
                    org.current_user_role
                  )}`}
                >
                  Your Role: {org.current_user_role}
                </span>
              )}
            </div>
            <p className="text-xs font-mono text-[#78716C]">{org.slug}</p>
            {org.description && <p className="text-sm text-[#57534E] pt-1">{org.description}</p>}
          </div>
        </div>

        <div className="flex items-center gap-3 shrink-0">
          <Link
            to="/dashboard"
            className="flex items-center gap-2 px-3 py-2 bg-[#FAF8F5] border border-[#E7E5E4] hover:bg-[#F4EFEA] rounded-md text-xs font-medium text-[#1C1917] transition-colors"
          >
            <FileText className="w-4 h-4 text-[#78716C]" />
            <span>Audits</span>
          </Link>
          <Link
            to="/benchmarks"
            className="flex items-center gap-2 px-3 py-2 bg-[#FAF8F5] border border-[#E7E5E4] hover:bg-[#F4EFEA] rounded-md text-xs font-medium text-[#1C1917] transition-colors"
          >
            <Sliders className="w-4 h-4 text-[#78716C]" />
            <span>Benchmarks</span>
          </Link>
          {canManageMembers && (
            <button
              onClick={() => {
                setInviteEmail('');
                setInviteRole('reviewer');
                setInviteSuccessLink(null);
                setShowInviteModal(true);
              }}
              className="flex items-center gap-2 px-3.5 py-2 bg-[#1C1917] text-[#FAF8F5] rounded-md text-xs font-medium hover:bg-[#292524] transition-colors shadow-2xs"
            >
              <Plus className="w-4 h-4" />
              <span>Invite Member</span>
            </button>
          )}
        </div>
      </div>

      {/* Workspace Navigation Tabs */}
      <div className="border-b border-[#E7E5E4]">
        <nav className="flex gap-4">
          {[
            { id: 'overview', label: 'Overview', icon: Building2 },
            { id: 'members', label: `Members (${members.length})`, icon: Users },
            ...(canManageMembers
              ? [{ id: 'invitations', label: `Invitations (${invitations.length})`, icon: Mail }]
              : []),
            ...(canManageSettings
              ? [{ id: 'audit-logs', label: 'Audit Trail', icon: History }]
              : []),
            ...(canManageSettings
              ? [{ id: 'settings', label: 'Settings', icon: Settings }]
              : []),
          ].map((tab) => {
            const isActive = currentTab === tab.id;
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                onClick={() => setSearchParams({ tab: tab.id })}
                className={`flex items-center gap-2 pb-3 pt-1 text-sm font-medium border-b-2 transition-colors ${
                  isActive
                    ? 'border-[#1C1917] text-[#1C1917]'
                    : 'border-transparent text-[#78716C] hover:text-[#1C1917] hover:border-[#D6D3D1]'
                }`}
              >
                <Icon className="w-4 h-4" />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      {/* Tab 1: Overview */}
      {currentTab === 'overview' && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-white rounded-xl border border-[#E7E5E4] shadow-2xs p-6 space-y-4">
            <h3 className="font-editorial text-base font-medium text-[#1C1917] flex items-center gap-2">
              <Users className="w-4 h-4 text-[#B8860B]" />
              <span>Workspace Membership</span>
            </h3>
            <div className="text-3xl font-mono font-medium text-[#1C1917]">{members.length}</div>
            <p className="text-xs text-[#78716C]">
              Active researchers and reviewers with tenant-isolated access.
            </p>
            <button
              onClick={() => setSearchParams({ tab: 'members' })}
              className="text-xs font-medium text-[#B8860B] hover:underline"
            >
              Manage members & permissions &rarr;
            </button>
          </div>

          <div className="bg-white rounded-xl border border-[#E7E5E4] shadow-2xs p-6 space-y-4">
            <h3 className="font-editorial text-base font-medium text-[#1C1917] flex items-center gap-2">
              <Shield className="w-4 h-4 text-[#B8860B]" />
              <span>Tenant Security</span>
            </h3>
            <div className="text-3xl font-mono font-medium text-emerald-700">Enforced</div>
            <p className="text-xs text-[#78716C]">
              Database foreign keys and queries ensure cross-tenant queries return non-disclosing 404 responses.
            </p>
            <span className="inline-block text-[10px] font-mono uppercase bg-emerald-50 text-emerald-800 px-2 py-0.5 rounded border border-emerald-200">
              Deterministic Isolation
            </span>
          </div>

          <div className="bg-white rounded-xl border border-[#E7E5E4] shadow-2xs p-6 space-y-4">
            <h3 className="font-editorial text-base font-medium text-[#1C1917] flex items-center gap-2">
              <History className="w-4 h-4 text-[#B8860B]" />
              <span>Audit Logging</span>
            </h3>
            <div className="text-3xl font-mono font-medium text-[#1C1917]">{auditLogs.length}</div>
            <p className="text-xs text-[#78716C]">
              Administrative events recorded to immutable organization history.
            </p>
            {canManageSettings && (
              <button
                onClick={() => setSearchParams({ tab: 'audit-logs' })}
                className="text-xs font-medium text-[#B8860B] hover:underline"
              >
                View audit trail &rarr;
              </button>
            )}
          </div>
        </div>
      )}

      {/* Tab 2: Members */}
      {currentTab === 'members' && (
        <div className="bg-white rounded-xl border border-[#E7E5E4] shadow-2xs overflow-hidden">
          <div className="p-4 border-b border-[#E7E5E4] flex items-center justify-between">
            <h3 className="text-sm font-medium text-[#1C1917]">Organization Members</h3>
            {canManageMembers && (
              <button
                onClick={() => {
                  setInviteEmail('');
                  setInviteRole('reviewer');
                  setInviteSuccessLink(null);
                  setShowInviteModal(true);
                }}
                className="flex items-center gap-1.5 px-3 py-1.5 bg-[#1C1917] text-[#FAF8F5] rounded-md text-xs font-medium hover:bg-[#292524] transition-colors"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>Invite Member</span>
              </button>
            )}
          </div>

          <div className="divide-y divide-[#E7E5E4]">
            {members.map((member) => {
              const isCurrentUserMember = member.user_id === currentUser?.id;
              const isMemberOwner = member.role === 'owner';
              const canEditThisMember =
                canManageMembers &&
                !isCurrentUserMember &&
                (isOwner || (!isOwner && member.role !== 'owner' && member.role !== 'admin'));

              return (
                <div
                  key={member.id}
                  className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4 hover:bg-[#FAF8F5] transition-colors"
                >
                  <div className="flex items-center gap-3">
                    <div className="w-9 h-9 rounded-full bg-[#F4EFEA] border border-[#E7E5E4] flex items-center justify-center text-[#1C1917] font-medium text-xs">
                      {member.user?.full_name ? member.user.full_name[0].toUpperCase() : 'U'}
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-medium text-[#1C1917]">
                          {member.user?.full_name || 'Anonymous User'}
                        </span>
                        {isCurrentUserMember && (
                          <span className="text-[10px] font-mono text-[#78716C] bg-[#F4EFEA] px-1.5 py-0.5 rounded">
                            You
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-[#78716C] font-mono">{member.user?.email}</p>
                    </div>
                  </div>

                  <div className="flex items-center gap-3">
                    {/* Role selector or badge */}
                    {canEditThisMember ? (
                      <select
                        value={member.role}
                        onChange={(e) =>
                          handleRoleChange(member.id, e.target.value as OrganizationRole)
                        }
                        className="text-xs bg-white border border-[#E7E5E4] rounded px-2 py-1 font-mono focus:outline-none focus:ring-1 focus:ring-[#B8860B]"
                      >
                        <option value="reviewer">Reviewer</option>
                        <option value="analyst">Analyst</option>
                        {isOwner && <option value="admin">Admin</option>}
                      </select>
                    ) : (
                      <span
                        className={`text-[10px] uppercase font-mono px-2 py-0.5 rounded-full border ${getRoleBadge(
                          member.role
                        )}`}
                      >
                        {member.role}
                      </span>
                    )}

                    <span className="text-xs text-[#A8A29E] font-mono hidden md:inline">
                      Joined {new Date(member.joined_at).toLocaleDateString()}
                    </span>

                    {/* Remove Member Button */}
                    {canEditThisMember && (
                      <button
                        onClick={() => handleRemoveMember(member.id)}
                        className="p-1 rounded text-red-600 hover:bg-red-50 transition-colors"
                        title="Remove Member"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}

                    {/* Transfer Ownership action for owner */}
                    {isOwner && !isMemberOwner && (
                      <button
                        onClick={() => {
                          setTransferTargetUserId(member.user_id);
                          setShowTransferModal(true);
                        }}
                        className="text-xs text-[#78716C] hover:text-[#B8860B] underline"
                      >
                        Transfer Ownership
                      </button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Tab 3: Invitations */}
      {currentTab === 'invitations' && canManageMembers && (
        <div className="bg-white rounded-xl border border-[#E7E5E4] shadow-2xs overflow-hidden">
          <div className="p-4 border-b border-[#E7E5E4] flex items-center justify-between">
            <h3 className="text-sm font-medium text-[#1C1917]">Pending Invitations</h3>
            <button
              onClick={() => {
                setInviteEmail('');
                setInviteRole('reviewer');
                setInviteSuccessLink(null);
                setShowInviteModal(true);
              }}
              className="flex items-center gap-1.5 px-3 py-1.5 bg-[#1C1917] text-[#FAF8F5] rounded-md text-xs font-medium hover:bg-[#292524] transition-colors"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Create Invitation</span>
            </button>
          </div>

          {invitations.length === 0 ? (
            <div className="p-8 text-center text-xs text-[#78716C]">
              No pending invitations. Invite team members using their email address.
            </div>
          ) : (
            <div className="divide-y divide-[#E7E5E4]">
              {invitations.map((inv) => (
                <div
                  key={inv.id}
                  className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-[#FAF8F5] transition-colors"
                >
                  <div>
                    <p className="text-sm font-medium text-[#1C1917] font-mono">
                      {inv.invited_email}
                    </p>
                    <p className="text-xs text-[#78716C]">
                      Expires: {new Date(inv.expires_at).toLocaleString()}
                    </p>
                  </div>

                  <div className="flex items-center gap-3">
                    <span
                      className={`text-[10px] uppercase font-mono px-2 py-0.5 rounded-full border ${getRoleBadge(
                        inv.role
                      )}`}
                    >
                      {inv.role}
                    </span>

                    <button
                      onClick={() => handleRevokeInvitation(inv.id)}
                      className="px-2.5 py-1 text-xs text-red-600 hover:bg-red-50 border border-red-200 rounded transition-colors"
                    >
                      Revoke
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 4: Audit Logs */}
      {currentTab === 'audit-logs' && canManageSettings && (
        <div className="bg-white rounded-xl border border-[#E7E5E4] shadow-2xs overflow-hidden">
          <div className="p-4 border-b border-[#E7E5E4]">
            <h3 className="text-sm font-medium text-[#1C1917]">Administrative Audit Trail</h3>
            <p className="text-xs text-[#78716C] mt-0.5">
              Immutable log of organization settings changes, membership actions, and role updates.
            </p>
          </div>

          {auditLogs.length === 0 ? (
            <div className="p-8 text-center text-xs text-[#78716C]">
              No administrative events recorded yet.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-[#FAF8F5] border-b border-[#E7E5E4] text-[#78716C] font-mono uppercase">
                  <tr>
                    <th className="p-3">Timestamp</th>
                    <th className="p-3">Actor</th>
                    <th className="p-3">Action</th>
                    <th className="p-3">Resource</th>
                    <th className="p-3">Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E7E5E4]">
                  {auditLogs.map((log) => (
                    <tr key={log.id} className="hover:bg-[#FAF8F5] transition-colors">
                      <td className="p-3 font-mono text-[#78716C]">
                        {new Date(log.created_at).toLocaleString()}
                      </td>
                      <td className="p-3 font-medium text-[#1C1917]">
                        {log.actor_email || log.actor_user_id || 'System'}
                      </td>
                      <td className="p-3 font-mono text-[#B8860B]">{log.action}</td>
                      <td className="p-3 font-mono text-[#78716C]">
                        {log.resource_type} {log.resource_id ? `(${log.resource_id.slice(0, 8)})` : ''}
                      </td>
                      <td className="p-3 text-[#57534E] max-w-xs truncate">
                        {log.metadata ? JSON.stringify(log.metadata) : '—'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Tab 5: Settings */}
      {currentTab === 'settings' && canManageSettings && (
        <div className="space-y-6">
          <div className="bg-white rounded-xl border border-[#E7E5E4] shadow-2xs p-6 space-y-4">
            <h3 className="text-base font-editorial font-medium text-[#1C1917]">
              General Settings
            </h3>

            {settingsMsg && (
              <div
                className={`p-3 text-sm rounded-md border ${
                  settingsMsg.type === 'success'
                    ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                    : 'bg-red-50 text-red-800 border-red-200'
                }`}
              >
                {settingsMsg.text}
              </div>
            )}

            <form onSubmit={handleUpdateSettings} className="space-y-4 max-w-lg">
              <div>
                <label className="block text-xs font-mono uppercase tracking-wider text-[#78716C] mb-1">
                  Organization Name
                </label>
                <input
                  type="text"
                  required
                  value={editName}
                  onChange={(e) => setEditName(e.target.value)}
                  className="w-full px-3 py-2 bg-white border border-[#E7E5E4] rounded-md text-sm text-[#1C1917] focus:outline-none focus:ring-1 focus:ring-[#B8860B]"
                />
              </div>

              <div>
                <label className="block text-xs font-mono uppercase tracking-wider text-[#78716C] mb-1">
                  Unique Slug
                </label>
                <input
                  type="text"
                  disabled
                  value={org.slug}
                  className="w-full px-3 py-2 bg-[#F4EFEA] border border-[#E7E5E4] rounded-md text-sm text-[#78716C] font-mono cursor-not-allowed"
                />
              </div>

              <div>
                <label className="block text-xs font-mono uppercase tracking-wider text-[#78716C] mb-1">
                  Description
                </label>
                <textarea
                  rows={3}
                  value={editDescription}
                  onChange={(e) => setEditDescription(e.target.value)}
                  className="w-full px-3 py-2 bg-white border border-[#E7E5E4] rounded-md text-sm text-[#1C1917] focus:outline-none focus:ring-1 focus:ring-[#B8860B]"
                />
              </div>

              <button
                type="submit"
                disabled={settingsLoading}
                className="px-4 py-2 bg-[#1C1917] text-[#FAF8F5] rounded-md text-sm font-medium hover:bg-[#292524] transition-colors disabled:opacity-50"
              >
                {settingsLoading ? 'Saving...' : 'Save Settings'}
              </button>
            </form>
          </div>

          {/* Danger Zone: Only for Owner */}
          {isOwner && (
            <div className="bg-white rounded-xl border border-red-200 shadow-2xs p-6 space-y-4">
              <h3 className="text-base font-editorial font-medium text-red-700 flex items-center gap-2">
                <AlertTriangle className="w-4 h-4" />
                <span>Danger Zone</span>
              </h3>
              <p className="text-xs text-[#78716C]">
                Deleting this organization permanently removes all memberships, benchmark suites, and investigation records associated with it. This action cannot be undone.
              </p>
              <button
                onClick={() => {
                  setConfirmDeleteName('');
                  setShowDeleteModal(true);
                }}
                className="px-4 py-2 bg-red-600 text-white rounded-md text-xs font-medium hover:bg-red-700 transition-colors"
              >
                Delete Organization
              </button>
            </div>
          )}
        </div>
      )}

      {/* Invite Member Modal */}
      {showInviteModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm p-4">
          <div className="bg-[#FAF8F5] rounded-xl border border-[#E7E5E4] shadow-xl w-full max-w-md overflow-hidden animate-in fade-in zoom-in-95 duration-150">
            <div className="flex items-center justify-between p-4 border-b border-[#E7E5E4]">
              <h2 className="text-lg font-editorial font-medium text-[#1C1917]">
                Invite to {org.name}
              </h2>
              <button
                onClick={() => setShowInviteModal(false)}
                className="p-1 rounded-md text-[#78716C] hover:text-[#1C1917] hover:bg-[#F4EFEA]"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {inviteSuccessLink ? (
              <div className="p-6 space-y-4">
                <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-lg text-emerald-900 text-sm space-y-2">
                  <p className="font-medium flex items-center gap-1.5">
                    <UserCheck className="w-4 h-4 text-emerald-700" />
                    <span>Cryptographic Invitation Created</span>
                  </p>
                  <p className="text-xs text-emerald-800">
                    Share this one-time link with the invitee. The raw token is not stored in the database.
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  <input
                    type="text"
                    readOnly
                    value={inviteSuccessLink}
                    className="w-full px-3 py-2 bg-white border border-[#E7E5E4] rounded-md text-xs font-mono text-[#1C1917]"
                  />
                  <button
                    onClick={() => {
                      navigator.clipboard.writeText(inviteSuccessLink);
                      setCopiedLink(true);
                      setTimeout(() => setCopiedLink(false), 2000);
                    }}
                    className="p-2 border border-[#E7E5E4] rounded-md hover:bg-[#F4EFEA] text-[#1C1917]"
                    title="Copy Link"
                  >
                    {copiedLink ? <Check className="w-4 h-4 text-emerald-600" /> : <Copy className="w-4 h-4" />}
                  </button>
                </div>

                <div className="pt-2">
                  <button
                    onClick={() => setShowInviteModal(false)}
                    className="w-full py-2 bg-[#1C1917] text-[#FAF8F5] rounded-md text-sm font-medium hover:bg-[#292524]"
                  >
                    Done
                  </button>
                </div>
              </div>
            ) : (
              <form onSubmit={handleInvite} className="p-6 space-y-4">
                <div>
                  <label className="block text-xs font-mono uppercase tracking-wider text-[#78716C] mb-1">
                    Invitee Email Address *
                  </label>
                  <input
                    type="email"
                    required
                    value={inviteEmail}
                    onChange={(e) => setInviteEmail(e.target.value)}
                    placeholder="colleague@domain.com"
                    className="w-full px-3 py-2 bg-white border border-[#E7E5E4] rounded-md text-sm text-[#1C1917] focus:outline-none focus:ring-1 focus:ring-[#B8860B]"
                  />
                </div>

                <div>
                  <label className="block text-xs font-mono uppercase tracking-wider text-[#78716C] mb-1">
                    Role *
                  </label>
                  <select
                    value={inviteRole}
                    onChange={(e) => setInviteRole(e.target.value as OrganizationRole)}
                    className="w-full px-3 py-2 bg-white border border-[#E7E5E4] rounded-md text-sm text-[#1C1917] focus:outline-none focus:ring-1 focus:ring-[#B8860B]"
                  >
                    <option value="reviewer">Reviewer (Audits & Benchmarks Review)</option>
                    <option value="analyst">Analyst (Read-Only Analytics)</option>
                    {isOwner && <option value="admin">Admin (Member & Resource Management)</option>}
                  </select>
                </div>

                <div className="flex items-center justify-end gap-3 pt-2">
                  <button
                    type="button"
                    onClick={() => setShowInviteModal(false)}
                    className="px-4 py-2 border border-[#E7E5E4] rounded-md text-sm font-medium text-[#44403C] hover:bg-[#F4EFEA]"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={inviteLoading}
                    className="px-4 py-2 bg-[#1C1917] text-[#FAF8F5] rounded-md text-sm font-medium hover:bg-[#292524] transition-colors disabled:opacity-50"
                  >
                    {inviteLoading ? 'Generating...' : 'Generate Invitation'}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}

      {/* Transfer Ownership Modal */}
      {showTransferModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm p-4">
          <div className="bg-[#FAF8F5] rounded-xl border border-[#E7E5E4] shadow-xl w-full max-w-md p-6 space-y-4">
            <h2 className="text-lg font-editorial font-medium text-[#1C1917]">
              Transfer Organization Ownership
            </h2>
            <p className="text-xs text-[#78716C]">
              You are about to transfer full ownership of <strong>{org.name}</strong>. Your role will be demoted to Admin. The new owner will have full authority over memberships, settings, and deletion.
            </p>

            <div className="flex items-center justify-end gap-3 pt-4">
              <button
                type="button"
                onClick={() => setShowTransferModal(false)}
                className="px-4 py-2 border border-[#E7E5E4] rounded-md text-sm font-medium text-[#44403C] hover:bg-[#F4EFEA]"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleTransferOwnership}
                disabled={transferLoading}
                className="px-4 py-2 bg-amber-600 text-white rounded-md text-sm font-medium hover:bg-amber-700 transition-colors disabled:opacity-50"
              >
                {transferLoading ? 'Transferring...' : 'Confirm Transfer'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Delete Org Modal */}
      {showDeleteModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm p-4">
          <div className="bg-[#FAF8F5] rounded-xl border border-red-200 shadow-xl w-full max-w-md p-6 space-y-4">
            <h2 className="text-lg font-editorial font-medium text-red-700">
              Confirm Organization Deletion
            </h2>
            <p className="text-xs text-[#78716C]">
              Please type <strong className="text-[#1C1917]">{org.name}</strong> below to confirm deletion.
            </p>
            <input
              type="text"
              value={confirmDeleteName}
              onChange={(e) => setConfirmDeleteName(e.target.value)}
              placeholder={org.name}
              className="w-full px-3 py-2 bg-white border border-[#E7E5E4] rounded-md text-sm text-[#1C1917] focus:outline-none focus:ring-1 focus:ring-red-500"
            />
            <div className="flex items-center justify-end gap-3 pt-4">
              <button
                type="button"
                onClick={() => setShowDeleteModal(false)}
                className="px-4 py-2 border border-[#E7E5E4] rounded-md text-sm font-medium text-[#44403C] hover:bg-[#F4EFEA]"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleDeleteOrg}
                disabled={confirmDeleteName !== org.name || deleteLoading}
                className="px-4 py-2 bg-red-600 text-white rounded-md text-sm font-medium hover:bg-red-700 transition-colors disabled:opacity-50"
              >
                {deleteLoading ? 'Deleting...' : 'Delete Permanently'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
