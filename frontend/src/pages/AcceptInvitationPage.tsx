import React, { useState, useEffect, useCallback } from 'react';
import { useSearchParams, useNavigate, Link } from 'react-router-dom';
import { useOrganization } from '../context/OrganizationContext';
import { getInvitationInfo, acceptInvitation } from '../services/organization';
import { InvitationInfo } from '../types/organization';
import { Building2, Shield, CheckCircle2, AlertTriangle, LogIn } from 'lucide-react';
import { AuthModal } from '../components/organization/AuthModal';

export const AcceptInvitationPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token') || '';
  const navigate = useNavigate();

  const { currentUser, refreshOrganizations } = useOrganization();
  const [info, setInfo] = useState<InvitationInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [accepting, setAccepting] = useState(false);
  const [showAuthModal, setShowAuthModal] = useState(false);

  const fetchInfo = useCallback(async () => {
    if (!token) {
      setError('Missing invitation token');
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await getInvitationInfo(token);
      setInfo(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Invalid invitation link');
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    fetchInfo();
  }, [fetchInfo]);

  const handleAccept = async () => {
    if (!token) return;
    setAccepting(true);
    try {
      const membership = await acceptInvitation(token);
      await refreshOrganizations();
      navigate(`/organizations/${membership.organization_id}`);
    } catch (err: unknown) {
      alert(err instanceof Error ? err.message : 'Failed to accept invitation');
    } finally {
      setAccepting(false);
    }
  };

  if (loading) {
    return (
      <div className="max-w-md mx-auto px-4 py-20 text-center text-[#78716C] animate-pulse">
        Verifying invitation credentials...
      </div>
    );
  }

  if (error || !info) {
    return (
      <div className="max-w-md mx-auto px-4 py-16 text-center space-y-4">
        <div className="w-12 h-12 rounded-full bg-red-100 text-red-600 flex items-center justify-center mx-auto">
          <AlertTriangle className="w-6 h-6" />
        </div>
        <h1 className="text-xl font-editorial font-medium text-[#1C1917]">
          Invitation Invalid or Expired
        </h1>
        <p className="text-xs text-[#78716C]">
          {error || 'This invitation link is not valid or has expired.'}
        </p>
        <Link
          to="/"
          className="inline-block px-4 py-2 bg-[#1C1917] text-[#FAF8F5] rounded-md text-xs font-medium hover:bg-[#292524]"
        >
          Return Home
        </Link>
      </div>
    );
  }

  const isEmailMismatch = currentUser && currentUser.email.toLowerCase() !== info.invited_email.toLowerCase();

  return (
    <div className="max-w-lg mx-auto px-4 py-16 animate-in fade-in duration-150">
      <div className="bg-white rounded-xl border border-[#E7E5E4] shadow-sm p-8 space-y-6 text-center">
        <div className="w-16 h-16 rounded-2xl bg-[#FAF8F5] border border-[#E7E5E4] flex items-center justify-center mx-auto text-[#1C1917]">
          <Building2 className="w-8 h-8" />
        </div>

        <div className="space-y-1">
          <div className="flex items-center justify-center gap-1.5 text-xs font-mono uppercase tracking-wider text-[#B8860B]">
            <Shield className="w-3.5 h-3.5" />
            <span>Organization Invitation</span>
          </div>
          <h1 className="text-2xl font-editorial font-medium text-[#1C1917]">
            {`Join ${info.organization_name}`}
          </h1>
          <p className="text-xs text-[#78716C]">
            You have been invited as an <span className="font-semibold text-[#1C1917] font-mono uppercase">{info.role}</span>.
          </p>
        </div>

        <div className="p-4 bg-[#FAF8F5] rounded-lg border border-[#E7E5E4] text-xs text-left space-y-2">
          <div className="flex justify-between">
            <span className="text-[#78716C]">Invited Email:</span>
            <span className="font-mono font-medium text-[#1C1917]">{info.invited_email}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-[#78716C]">Offered Role:</span>
            <span className="font-mono font-medium text-[#B8860B] uppercase">{info.role}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-[#78716C]">Status:</span>
            <span className="font-mono font-medium text-emerald-700 capitalize">{info.status}</span>
          </div>
        </div>

        {!currentUser ? (
          <div className="space-y-3 pt-2">
            <p className="text-xs text-[#78716C]">
              Please sign in or create an account with <strong>{info.invited_email}</strong> to accept this invitation.
            </p>
            <button
              onClick={() => setShowAuthModal(true)}
              className="w-full py-2.5 px-4 bg-[#1C1917] text-[#FAF8F5] rounded-md text-sm font-medium hover:bg-[#292524] transition-colors flex items-center justify-center gap-2"
            >
              <LogIn className="w-4 h-4" />
              <span>Sign In or Register</span>
            </button>
          </div>
        ) : isEmailMismatch ? (
          <div className="p-4 bg-amber-50 border border-amber-200 rounded-lg text-amber-900 text-xs text-left space-y-2">
            <p className="font-medium flex items-center gap-1.5">
              <AlertTriangle className="w-4 h-4 text-amber-700 shrink-0" />
              <span>Email Mismatch</span>
            </p>
            <p>
              You are signed in as <strong>{currentUser.email}</strong>, but this invitation was sent to <strong>{info.invited_email}</strong>.
            </p>
            <p className="text-[11px] text-amber-800">
              Please sign out and sign in with {info.invited_email} to accept.
            </p>
          </div>
        ) : (
          <div className="space-y-3 pt-2">
            <button
              onClick={handleAccept}
              disabled={accepting}
              className="w-full py-2.5 px-4 bg-[#1C1917] text-[#FAF8F5] rounded-md text-sm font-medium hover:bg-[#292524] transition-colors flex items-center justify-center gap-2 disabled:opacity-50"
            >
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              <span>{accepting ? 'Joining...' : 'Accept Invitation & Join'}</span>
            </button>
          </div>
        )}
      </div>

      <AuthModal
        isOpen={showAuthModal}
        onClose={() => {
          setShowAuthModal(false);
          fetchInfo();
        }}
        initialEmail={info.invited_email}
      />
    </div>
  );
};
