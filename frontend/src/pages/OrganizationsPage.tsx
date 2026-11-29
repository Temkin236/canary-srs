import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useOrganization } from '../context/OrganizationContext';
import { createOrganization } from '../services/organization';
import { Building2, Plus, Users, Calendar, ArrowRight, Shield, X } from 'lucide-react';
import { AuthModal } from '../components/organization/AuthModal';

export const OrganizationsPage: React.FC = () => {
  const { currentUser, organizations, refreshOrganizations, selectOrganization } = useOrganization();
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    setLoading(true);
    setError(null);

    try {
      const newOrg = await createOrganization({ name: name.trim(), description: description.trim() || undefined });
      await refreshOrganizations();
      selectOrganization(newOrg);
      setShowCreateModal(false);
      navigate(`/organizations/${newOrg.id}`);
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError('Failed to create organization');
      }
    } finally {
      setLoading(false);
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

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8 animate-in fade-in duration-200">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-[#E7E5E4] pb-6">
        <div>
          <div className="flex items-center gap-2 text-xs font-mono uppercase tracking-wider text-[#B8860B] mb-1">
            <Shield className="w-3.5 h-3.5" />
            <span>Multi-Tenant Workspaces</span>
          </div>
          <h1 className="text-3xl font-editorial font-medium text-[#1C1917] tracking-tight">
            Organizations
          </h1>
          <p className="text-sm text-[#78716C] mt-1 max-w-2xl">
            Manage your research teams, dataset review workspaces, and role-based permissions with strict isolation.
          </p>
        </div>

        {currentUser ? (
          <button
            onClick={() => {
              setName('');
              setDescription('');
              setError(null);
              setShowCreateModal(true);
            }}
            className="flex items-center gap-2 px-4 py-2 bg-[#1C1917] text-[#FAF8F5] rounded-md text-sm font-medium hover:bg-[#292524] transition-colors shadow-2xs self-start sm:self-auto"
          >
            <Plus className="w-4 h-4" />
            <span>Create Organization</span>
          </button>
        ) : (
          <button
            onClick={() => setShowAuthModal(true)}
            className="flex items-center gap-2 px-4 py-2 bg-[#1C1917] text-[#FAF8F5] rounded-md text-sm font-medium hover:bg-[#292524] transition-colors shadow-2xs self-start sm:self-auto"
          >
            <span>Sign In to Manage Organizations</span>
          </button>
        )}
      </div>

      {/* Content */}
      {!currentUser ? (
        <div className="p-12 text-center bg-white rounded-xl border border-[#E7E5E4] shadow-2xs space-y-4">
          <div className="w-12 h-12 rounded-full bg-[#F4EFEA] text-[#1C1917] flex items-center justify-center mx-auto">
            <Building2 className="w-6 h-6" />
          </div>
          <h2 className="text-lg font-editorial font-medium text-[#1C1917]">
            Sign in to access your organizations
          </h2>
          <p className="text-sm text-[#78716C] max-w-md mx-auto">
            Canary SRS multi-tenant architecture enables multiple organizations to collaborate on contamination investigations with independent audit databases.
          </p>
          <button
            onClick={() => setShowAuthModal(true)}
            className="px-5 py-2 bg-[#1C1917] text-[#FAF8F5] rounded-md text-sm font-medium hover:bg-[#292524] transition-colors"
          >
            Sign In or Register
          </button>
        </div>
      ) : organizations.length === 0 ? (
        <div className="p-12 text-center bg-white rounded-xl border border-[#E7E5E4] shadow-2xs space-y-4">
          <div className="w-12 h-12 rounded-full bg-[#F4EFEA] text-[#1C1917] flex items-center justify-center mx-auto">
            <Building2 className="w-6 h-6" />
          </div>
          <h2 className="text-lg font-editorial font-medium text-[#1C1917]">
            No organizations yet
          </h2>
          <p className="text-sm text-[#78716C] max-w-md mx-auto">
            Create an organization to invite team members, share audits, run benchmark suites, and maintain administrative audit trails.
          </p>
          <button
            onClick={() => setShowCreateModal(true)}
            className="px-5 py-2 bg-[#1C1917] text-[#FAF8F5] rounded-md text-sm font-medium hover:bg-[#292524] transition-colors"
          >
            Create Your First Organization
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {organizations.map((org) => (
            <div
              key={org.id}
              className="bg-white rounded-xl border border-[#E7E5E4] shadow-2xs p-6 flex flex-col justify-between hover:border-[#D6D3D1] transition-all hover:shadow-sm"
            >
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="w-10 h-10 rounded-lg bg-[#FAF8F5] border border-[#E7E5E4] flex items-center justify-center text-[#1C1917]">
                    <Building2 className="w-5 h-5" />
                  </div>
                  {org.current_user_role && (
                    <span
                      className={`text-[10px] uppercase font-mono px-2 py-0.5 rounded-full border ${getRoleBadge(
                        org.current_user_role
                      )}`}
                    >
                      {org.current_user_role}
                    </span>
                  )}
                </div>

                <div>
                  <h3 className="font-editorial text-lg font-medium text-[#1C1917] truncate">
                    {org.name}
                  </h3>
                  <p className="text-xs font-mono text-[#78716C]">{org.slug}</p>
                </div>

                {org.description ? (
                  <p className="text-xs text-[#57534E] line-clamp-2">{org.description}</p>
                ) : (
                  <p className="text-xs text-[#A8A29E] italic">No description provided</p>
                )}
              </div>

              <div className="mt-6 pt-4 border-t border-[#F4EFEA] flex items-center justify-between text-xs text-[#78716C]">
                <div className="flex items-center gap-3">
                  <span className="flex items-center gap-1">
                    <Users className="w-3.5 h-3.5" />
                    <span>{org.members_count ?? 1} members</span>
                  </span>
                  <span className="flex items-center gap-1">
                    <Calendar className="w-3.5 h-3.5" />
                    <span>{new Date(org.created_at).toLocaleDateString()}</span>
                  </span>
                </div>

                <Link
                  to={`/organizations/${org.id}`}
                  onClick={() => selectOrganization(org)}
                  className="flex items-center gap-1 text-[#1C1917] font-medium hover:text-[#B8860B] transition-colors"
                >
                  <span>Open</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Create Org Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm p-4">
          <div className="bg-[#FAF8F5] rounded-xl border border-[#E7E5E4] shadow-xl w-full max-w-md overflow-hidden animate-in fade-in zoom-in-95 duration-150">
            <div className="flex items-center justify-between p-4 border-b border-[#E7E5E4]">
              <h2 className="text-lg font-editorial font-medium text-[#1C1917]">
                Create Organization
              </h2>
              <button
                onClick={() => setShowCreateModal(false)}
                className="p-1 rounded-md text-[#78716C] hover:text-[#1C1917] hover:bg-[#F4EFEA]"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleCreate} className="p-6 space-y-4">
              {error && (
                <div className="p-3 text-sm text-red-700 bg-red-50 border border-red-200 rounded-md">
                  {error}
                </div>
              )}

              <div>
                <label className="block text-xs font-mono uppercase tracking-wider text-[#78716C] mb-1">
                  Organization Name *
                </label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Acme Research Lab"
                  className="w-full px-3 py-2 bg-white border border-[#E7E5E4] rounded-md text-sm text-[#1C1917] focus:outline-none focus:ring-1 focus:ring-[#B8860B]"
                />
              </div>

              <div>
                <label className="block text-xs font-mono uppercase tracking-wider text-[#78716C] mb-1">
                  Description (Optional)
                </label>
                <textarea
                  rows={3}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Purpose of this organization workspace..."
                  className="w-full px-3 py-2 bg-white border border-[#E7E5E4] rounded-md text-sm text-[#1C1917] focus:outline-none focus:ring-1 focus:ring-[#B8860B]"
                />
              </div>

              <div className="flex items-center justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-4 py-2 border border-[#E7E5E4] rounded-md text-sm font-medium text-[#44403C] hover:bg-[#F4EFEA]"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={loading}
                  className="px-4 py-2 bg-[#1C1917] text-[#FAF8F5] rounded-md text-sm font-medium hover:bg-[#292524] transition-colors disabled:opacity-50"
                >
                  {loading ? 'Creating...' : 'Create'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <AuthModal isOpen={showAuthModal} onClose={() => setShowAuthModal(false)} />
    </div>
  );
};
