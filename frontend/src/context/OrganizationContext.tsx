import React, { createContext, useContext, useState, useEffect, useCallback, ReactNode } from 'react';
import { Organization, OrganizationRole, User } from '../types/organization';
import {
  getCurrentUser,
  listOrganizations,
  loginUser,
  registerUser,
} from '../services/organization';
import {
  clearActiveOrgId,
  clearAuthToken,
  getActiveOrgId,
  getAuthToken,
  setActiveOrgId,
  setAuthToken,
} from '../services/api';

interface OrganizationContextType {
  currentUser: User | null;
  activeOrg: Organization | null;
  organizations: Organization[];
  currentRole: OrganizationRole | null;
  isLoading: boolean;
  login: (email: string, pass: string) => Promise<void>;
  register: (email: string, name: string, pass: string) => Promise<void>;
  logout: () => void;
  selectOrganization: (org: Organization) => void;
  refreshOrganizations: () => Promise<void>;
  canManageMembers: boolean;
  canManageSettings: boolean;
  canDeleteOrg: boolean;
  isOwner: boolean;
}

const OrganizationContext = createContext<OrganizationContextType | undefined>(undefined);

export const OrganizationProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [currentUser, setCurrentUser] = useState<User | null>(null);
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [activeOrg, setActiveOrg] = useState<Organization | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  const refreshOrganizations = useCallback(async () => {
    try {
      const orgs = await listOrganizations();
      setOrganizations(orgs);

      const savedOrgId = getActiveOrgId();
      if (savedOrgId) {
        const found = orgs.find((o) => o.id === savedOrgId);
        if (found) {
          setActiveOrg(found);
          return;
        }
      }

      if (orgs.length > 0) {
        setActiveOrg(orgs[0]);
        setActiveOrgId(orgs[0].id);
      } else {
        setActiveOrg(null);
        clearActiveOrgId();
      }
    } catch {
      setOrganizations([]);
      setActiveOrg(null);
    }
  }, []);

  const initAuth = useCallback(async () => {
    const token = getAuthToken();
    if (!token) {
      setCurrentUser(null);
      setOrganizations([]);
      setActiveOrg(null);
      setIsLoading(false);
      return;
    }

    try {
      const user = await getCurrentUser();
      setCurrentUser(user);
      await refreshOrganizations();
    } catch {
      clearAuthToken();
      clearActiveOrgId();
      setCurrentUser(null);
      setOrganizations([]);
      setActiveOrg(null);
    } finally {
      setIsLoading(false);
    }
  }, [refreshOrganizations]);

  useEffect(() => {
    initAuth();
  }, [initAuth]);

  const login = async (email: string, pass: string) => {
    const res = await loginUser(email, pass);
    setAuthToken(res.access_token);
    setCurrentUser(res.user);
    await refreshOrganizations();
  };

  const register = async (email: string, name: string, pass: string) => {
    const res = await registerUser(email, name, pass);
    setAuthToken(res.access_token);
    setCurrentUser(res.user);
    await refreshOrganizations();
  };

  const logout = () => {
    clearAuthToken();
    clearActiveOrgId();
    setCurrentUser(null);
    setOrganizations([]);
    setActiveOrg(null);
  };

  const selectOrganization = (org: Organization) => {
    setActiveOrg(org);
    setActiveOrgId(org.id);
  };

  const currentRole = activeOrg?.current_user_role || null;
  const isOwner = currentRole === 'owner';
  const canManageMembers = currentRole === 'owner' || currentRole === 'admin';
  const canManageSettings = currentRole === 'owner' || currentRole === 'admin';
  const canDeleteOrg = isOwner;

  return (
    <OrganizationContext.Provider
      value={{
        currentUser,
        activeOrg,
        organizations,
        currentRole,
        isLoading,
        login,
        register,
        logout,
        selectOrganization,
        refreshOrganizations,
        canManageMembers,
        canManageSettings,
        canDeleteOrg,
        isOwner,
      }}
    >
      {children}
    </OrganizationContext.Provider>
  );
};

export const useOrganization = (): OrganizationContextType => {
  const context = useContext(OrganizationContext);
  if (!context) {
    throw new Error('useOrganization must be used within an OrganizationProvider');
  }
  return context;
};
