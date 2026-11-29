import React, { useState, useRef, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useOrganization } from '../../context/OrganizationContext';
import { Building2, ChevronDown, Plus, Users, Settings, LogOut, LogIn, Shield } from 'lucide-react';
import { AuthModal } from './AuthModal';

export const OrganizationSwitcher: React.FC = () => {
  const {
    currentUser,
    activeOrg,
    organizations,
    selectOrganization,
    logout,
  } = useOrganization();

  const [isOpen, setIsOpen] = useState(false);
  const [showAuthModal, setShowAuthModal] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const getRoleBadgeColor = (role?: string) => {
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

  if (!currentUser) {
    return (
      <div className="flex items-center gap-2">
        <button
          onClick={() => setShowAuthModal(true)}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium text-[#44403C] hover:text-[#1C1917] hover:bg-[#F4EFEA] border border-[#E7E5E4] transition-colors"
        >
          <LogIn className="w-3.5 h-3.5" />
          <span>Sign In</span>
        </button>
        <AuthModal isOpen={showAuthModal} onClose={() => setShowAuthModal(false)} />
      </div>
    );
  }

  return (
    <div className="relative" ref={menuRef}>
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-2 px-2.5 py-1.5 rounded-md bg-white border border-[#E7E5E4] hover:border-[#D6D3D1] transition-all text-xs font-medium shadow-2xs max-w-[200px] sm:max-w-[240px]"
        aria-label="Organization Menu"
      >
        <div className="w-5 h-5 rounded bg-[#1C1917] text-[#FAF8F5] flex items-center justify-center shrink-0">
          <Building2 className="w-3 h-3" />
        </div>
        <div className="flex flex-col items-start truncate text-left">
          <span className="truncate font-medium text-[#1C1917] leading-tight">
            {activeOrg ? activeOrg.name : 'Personal Workspace'}
          </span>
          {activeOrg?.current_user_role && (
            <span
              className={`text-[9px] uppercase px-1 py-0.2 rounded font-mono border ${getRoleBadgeColor(
                activeOrg.current_user_role
              )}`}
            >
              {activeOrg.current_user_role}
            </span>
          )}
        </div>
        <ChevronDown className="w-3.5 h-3.5 text-[#78716C] shrink-0 ml-auto" />
      </button>

      {isOpen && (
        <div className="absolute right-0 mt-1.5 w-64 bg-[#FAF8F5] border border-[#E7E5E4] rounded-lg shadow-lg z-50 py-1 divide-y divide-[#E7E5E4] animate-in fade-in zoom-in-95 duration-100">
          {/* User Header */}
          <div className="px-3 py-2 text-xs">
            <p className="font-medium text-[#1C1917] truncate">{currentUser.full_name || 'Canary User'}</p>
            <p className="text-[#78716C] text-[11px] truncate font-mono">{currentUser.email}</p>
          </div>

          {/* Organizations List */}
          <div className="py-1 max-h-48 overflow-y-auto">
            <div className="px-3 py-1 text-[10px] font-mono uppercase tracking-wider text-[#78716C]">
              Organizations
            </div>
            {organizations.length === 0 ? (
              <div className="px-3 py-2 text-xs text-[#78716C] italic">No organizations yet</div>
            ) : (
              organizations.map((org) => {
                const isSelected = activeOrg?.id === org.id;
                return (
                  <button
                    key={org.id}
                    onClick={() => {
                      selectOrganization(org);
                      setIsOpen(false);
                    }}
                    className={`w-full flex items-center justify-between px-3 py-1.5 text-xs text-left transition-colors ${
                      isSelected
                        ? 'bg-[#F4EFEA] font-semibold text-[#1C1917]'
                        : 'text-[#44403C] hover:bg-[#F4EFEA]/60'
                    }`}
                  >
                    <span className="truncate pr-2">{org.name}</span>
                    {org.current_user_role && (
                      <span
                        className={`text-[9px] uppercase px-1 py-0.2 rounded font-mono border shrink-0 ${getRoleBadgeColor(
                          org.current_user_role
                        )}`}
                      >
                        {org.current_user_role}
                      </span>
                    )}
                  </button>
                );
              })
            )}
          </div>

          {/* Org Actions */}
          <div className="py-1 text-xs">
            {activeOrg && (
              <>
                <Link
                  to={`/organizations/${activeOrg.id}`}
                  onClick={() => setIsOpen(false)}
                  className="flex items-center gap-2 px-3 py-1.5 text-[#44403C] hover:bg-[#F4EFEA] hover:text-[#1C1917]"
                >
                  <Shield className="w-3.5 h-3.5 text-[#78716C]" />
                  <span>Workspace Overview</span>
                </Link>
                <Link
                  to={`/organizations/${activeOrg.id}?tab=members`}
                  onClick={() => setIsOpen(false)}
                  className="flex items-center gap-2 px-3 py-1.5 text-[#44403C] hover:bg-[#F4EFEA] hover:text-[#1C1917]"
                >
                  <Users className="w-3.5 h-3.5 text-[#78716C]" />
                  <span>Members & Access</span>
                </Link>
                <Link
                  to={`/organizations/${activeOrg.id}?tab=settings`}
                  onClick={() => setIsOpen(false)}
                  className="flex items-center gap-2 px-3 py-1.5 text-[#44403C] hover:bg-[#F4EFEA] hover:text-[#1C1917]"
                >
                  <Settings className="w-3.5 h-3.5 text-[#78716C]" />
                  <span>Org Settings</span>
                </Link>
              </>
            )}
            <Link
              to="/organizations"
              onClick={() => setIsOpen(false)}
              className="flex items-center gap-2 px-3 py-1.5 text-[#44403C] hover:bg-[#F4EFEA] hover:text-[#1C1917]"
            >
              <Plus className="w-3.5 h-3.5 text-[#78716C]" />
              <span>Create or Manage Orgs</span>
            </Link>
          </div>

          {/* Logout */}
          <div className="py-1 text-xs">
            <button
              onClick={() => {
                logout();
                setIsOpen(false);
                navigate('/');
              }}
              className="w-full flex items-center gap-2 px-3 py-1.5 text-red-600 hover:bg-red-50 text-left"
            >
              <LogOut className="w-3.5 h-3.5" />
              <span>Sign Out</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
