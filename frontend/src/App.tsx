import React from 'react';
import { Routes, Route } from 'react-router-dom';
import { Layout } from './components/layout/Layout';
import { HomePage } from './pages/HomePage';
import { DashboardPage } from './pages/DashboardPage';
import { HowItWorksPage } from './pages/HowItWorksPage';
import { PreparePage } from './pages/PreparePage';
import { AuditPage } from './pages/AuditPage';
import { ResultsPage } from './pages/ResultsPage';
import { InvestigationPage } from './pages/InvestigationPage';
import { AccuracyPage } from './pages/AccuracyPage';
import { BenchmarkPage } from './pages/BenchmarkPage';
import { OrganizationProvider } from './context/OrganizationContext';
import { OrganizationsPage } from './pages/OrganizationsPage';
import { OrganizationDetailPage } from './pages/OrganizationDetailPage';
import { AcceptInvitationPage } from './pages/AcceptInvitationPage';
import { ProvenancePage } from './pages/ProvenancePage';
import { ProvenanceDetailPage } from './pages/ProvenanceDetailPage';
import { PrivacyPage } from './pages/PrivacyPage';
import { TermsPage } from './pages/TermsPage';
import { ContactPage } from './pages/ContactPage';
import { NotFoundPage } from './pages/NotFoundPage';

export const App: React.FC = () => {
  return (
    <OrganizationProvider>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<HomePage />} />
          <Route path="dashboard" element={<DashboardPage />} />
          <Route path="audits/:auditId" element={<InvestigationPage />} />
          <Route path="investigate/:auditId" element={<InvestigationPage />} />
          <Route path="how-it-works" element={<HowItWorksPage />} />
          <Route path="prepare" element={<PreparePage />} />
          <Route path="audit" element={<AuditPage />} />
          <Route path="results/:secret" element={<ResultsPage />} />
          <Route path="accuracy" element={<AccuracyPage />} />
          <Route path="benchmarks" element={<BenchmarkPage />} />
          <Route path="benchmarks/:suiteId" element={<BenchmarkPage />} />
          <Route path="provenance" element={<ProvenancePage />} />
          <Route path="provenance/:provenanceId" element={<ProvenanceDetailPage />} />
          <Route path="organizations" element={<OrganizationsPage />} />
          <Route path="organizations/:orgId" element={<OrganizationDetailPage />} />
          <Route path="invitations/accept" element={<AcceptInvitationPage />} />
          <Route path="privacy" element={<PrivacyPage />} />
          <Route path="terms" element={<TermsPage />} />
          <Route path="contact" element={<ContactPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </OrganizationProvider>
  );
};
