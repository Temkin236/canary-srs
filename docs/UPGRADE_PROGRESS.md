# Canary SRS 2.0 — Upgrade Progress & Traceability Tracker

This document tracks the incremental professionalization and upgrade of the Canary SRS platform across all 15 implementation milestones (Milestone 0 through Milestone 14).

---

## Milestone Tracking Matrix

| Milestone | Title | Branch | PR URL | Status | Verified Tests |
|---|---|---|---|---|---|
| **Milestone 0** | Repository Audit, Baseline Tests, Architecture Review & Upgrade Plan | `main` | N/A | **Completed** | 57 Backend / 8 Frontend |
| **Milestone 1** | Design System & Professional Reviewer Dashboard | `feat/professional-dashboard` | PR #11 | **Completed** | 59 Backend / 12 Frontend |
| **Milestone 2** | Advanced Evidence Investigation & Reviewer Workflow | `feat/evidence-investigation` | PR #12 | **Completed** | 60 Backend / 16 Frontend |
| **Milestone 3** | Dataset Quality Analytics | `feat/dataset-quality-analytics` | PR #13 | **Completed** | 63 Backend / 20 Frontend |
| **Milestone 4** | Benchmark Laboratory and Calibration | `feat/benchmark-laboratory` | Pending | **Completed** | 100 Backend / 26 Frontend |
| **Milestone 5** | Organizations, Memberships and RBAC | `feat/organizations-rbac` | Pending | **Completed** | 119 Backend / 31 Frontend |
| **Milestone 6** | Dataset Provenance and Audit History | `feat/dataset-provenance-audit-history` | PR #20 | **Completed** | 144 Backend / 35 Frontend |
| **Milestone 7** | Contamination Relationship Graph | `feat/contamination-graph` | Pending | Planned | — |
| **Milestone 8** | Professional Report Generation (PDF/HTML/CSV/JSON) | `feat/professional-reports` | Pending | Planned | — |
| **Milestone 9** | Public API and Developer Experience (API Keys, SDK) | `feat/public-api-sdk` | Pending | Planned | — |
| **Milestone 10** | Security and Privacy Center | `feat/security-center` | Pending | Planned | — |
| **Milestone 11** | Observability and Background Job Reliability | `feat/observability` | Pending | Planned | — |
| **Milestone 12** | Performance Optimization and Load Testing | `feat/performance-optimization` | Pending | Planned | — |
| **Milestone 13** | Automated End-to-End Testing & Documentation | `test/end-to-end-coverage` | Pending | Planned | — |
| **Milestone 14** | Production Deployment and Release Verification | `chore/production-deployment-readiness` | PR #17 | **Completed** | 78 Backend / 20 Frontend |

---

## Detailed Milestone Records

### Milestone 0: Repository Audit & Baseline Verification
- **Status**: Completed
- **Date**: 2026-10-30
- **Baseline Test Results**:
  - Backend: 57 tests passing in `backend/tests/` (unit, integration, security).
  - Frontend: 8 tests passing in `frontend/tests/` (navigation, homepage).
  - TypeScript: strict typecheck passed with 0 errors (`tsc --noEmit`).
  - Production build: passed (`tsc && vite build`).
  - Linting: 100% clean with Ruff (Python) and ESLint (TS).
- **Core Findings & Architectural Invariants Verified**:
  - Invariant 1 (Evidence, Not Verdict): Verified in report outputs and schemas.
  - Invariant 2 (No Automated Punishment): Zero auto-punishment mechanisms.
  - Invariant 3 (No Stylometric Hallucination): Offline deterministic checks.
  - Invariant 4 (Explicit AI Consent): `consent_external_ai=True` guard active.
  - Invariant 5 (Token Security): 256-bit entropy tokens hashed with SHA-256 before DB persistence.
  - Invariant 6 (Offline Capability): Core checks run without internet egress.
  - Invariant 7 (Ephemeral Retention): 7-day retention + instant cascading purge.

---

### Milestone 1: Design System & Professional Reviewer Dashboard
- **Status**: Completed
- **Branch**: `feat/professional-dashboard`
- **Files Modified/Created**:
  - `backend/app/models/audit.py`: Added `dataset_name`, `owner_id`, `review_status`, `reviewer_notes`, `assigned_reviewer`, `reviewed_at`.
  - `backend/app/schemas/dashboard.py`: Pydantic response models for dashboard statistics and paginated audits.
  - `backend/app/api/v1/dashboard.py`: Endpoints for `/stats`, `/audits` (search, filter, sort, paginate), and `/export` (CSV with formula injection mitigation).
  - `backend/app/api/v1/audits.py`: Added `dataset_name` persistence from file upload metadata.
  - `backend/app/api/v1/router.py`: Mounted `/dashboard` router.
  - `backend/tests/integration/test_dashboard.py`: Integration tests for dashboard stats and audit queries.
  - `frontend/src/types/index.ts`: Added `DashboardStats`, `DashboardAuditItem`, `DashboardAuditsResponse`.
  - `frontend/src/pages/DashboardPage.tsx`: Full-featured reviewer workspace with KPI cards, 14-day activity chart, check category distribution, audits table with search/filtering, and CSV export.
  - `frontend/src/components/layout/Navbar.tsx`: Added Dashboard navigation link.
  - `frontend/tests/Dashboard.test.tsx`: Unit tests for Dashboard rendering, search, empty states, and mock handling.
  - `frontend/tests/Navigation.test.tsx`: Route integration test for `/dashboard`.
- **Verified Tests**:
  - Backend: 59 passed (2 new integration tests).
  - Frontend: 12 passed (3 new dashboard tests, 1 updated navigation test).
  - Ruff: 0 errors, 100% formatted.
  - TypeScript: 0 errors (`tsc --noEmit`).
  - Vite build: passed (`dist/assets/index-*.js`).

---

### Milestone 2: Advanced Evidence Investigation & Reviewer Workflow
- **Status**: Completed
- **Branch**: `feat/evidence-investigation`
- **Files Modified/Created**:
  - `backend/app/models/audit.py`: Added `FindingReviewHistory` entity linked to `Finding` for immutable audit logs of status changes, reviewer assignments, notes, and dismissal rationales.
  - `backend/app/schemas/investigation.py`: Models for `InvestigationWorkspaceResponse`, `FindingReviewUpdateRequest`, `SideBySideComparisonResponse`, `ComparisonDiffSegment`, `MarkerInvestigationItem`, and `DuplicateClusterItem`.
  - `backend/app/api/v1/investigation.py`: Endpoints for `GET /audits/{id}/investigate`, `PATCH /findings/{id}/review`, `GET /findings/{id}/history`, and `GET /findings/{id}/comparison` (SequenceMatcher diffs).
  - `backend/app/api/v1/router.py`: Mounted `/investigation` router.
  - `backend/app/api/v1/audits.py`: Guaranteed 100% progress return on completed/partially_completed audits.
  - `backend/tests/integration/test_investigation.py`: Integration tests for full investigation payload, finding adjudication workflow, decision history, and side-by-side diff generation.
  - `frontend/src/types/index.ts`: Added types for `FindingDetailedItem`, `ReviewStatus`, `SideBySideComparisonResponse`, `InvestigationWorkspaceResponse`.
  - `frontend/src/components/investigation/SideBySideComparisonModal.tsx`: Side-by-side text comparison with highlighted matching substrings, sequence metrics, and methodology limitation disclaimers.
  - `frontend/src/components/investigation/AdjudicationModal.tsx`: Reviewer status update modal (`pending_review`, `under_review`, `reviewed`, `dismissed`, `needs_investigation`) with dismissal reasons, assignment, notes, and decision audit trail.
  - `frontend/src/pages/InvestigationPage.tsx`: Dedicated investigation workspace with tabbed sections (Findings Adjudication, Overview & Metadata, Marker Verification, Duplicate Clusters, Review History, Privacy & Purge).
  - `frontend/src/App.tsx`: Registered `/audits/:auditId` and `/investigate/:auditId` routes.
  - `frontend/tests/Investigation.test.tsx`: Component tests for workspace rendering, tab navigation, comparison modal, and adjudication workflow.
- **Verified Tests**:
  - Backend: 60 passed (1 new integration test suite covering adjudication, diffing, and history).
  - Frontend: 16 passed (4 new investigation workspace tests).
  - Ruff: 0 errors, 100% formatted.
  - TypeScript: 0 errors (`tsc --noEmit`).
  - Vite build: passed (`dist/assets/index-*.js`).

---

### Milestone 3: Dataset Quality Analytics
- **Status**: Completed
- **Branch**: `feat/dataset-quality-analytics`
- **Files Modified/Created**:
  - `backend/app/schemas/quality.py`: Pydantic models for `DatasetQualityResponse`, `AnswerLengthStats`, `HistogramBucket`, `WorkerParticipationStats`, `WorkerContribution`, `TaskCoverageStats`, `SubmissionTimeStats`, and `QualityWarning`.
  - `backend/app/services/quality.py`: Pure descriptive dataset profiling engine calculating entity counts, weighted completeness score (0-100), character and word length statistics, binned histograms (length, worker participation, task coverage), submission-time 24-hour distribution, velocity metrics, and automated quality warnings (empty answers, missing timestamps, worker concentration >35%, short answers, verbatim duplicates). Includes zero-record dataset fallback.
  - `backend/app/api/v1/quality.py`: Endpoints for `GET /api/v1/audits/{id}/quality` and `GET /api/v1/audits/{id}/quality/export` (CSV and JSON format with strict CSV formula injection mitigation escaping `=`, `+`, `-`, `@`, `\t`, `\r` with `'` and disclaimer notice).
  - `backend/app/api/v1/router.py`: Mounted `/quality` router.
  - `backend/tests/integration/test_quality.py`: Integration test suite validating profile generation, entity statistics, histogram buckets, warnings, formula-injection protected CSV exports, and zero-record dataset handling.
  - `frontend/src/types/index.ts`: Added TypeScript interfaces for quality models, histogram buckets, warnings, and responses.
  - `frontend/src/components/investigation/DatasetQualityView.tsx`: Full-featured interactive quality tab view with completeness score progress bar, scorecard grid, quality warnings cards, character length histogram, worker participation distribution & top contributors table, task coverage histogram, 24-hour submission distribution bar chart, and CSV/JSON export buttons.
  - `frontend/src/pages/InvestigationPage.tsx`: Integrated Dataset Quality tab into the workspace navigation and tab switching.
  - `frontend/tests/Quality.test.tsx`: Component tests for quality view rendering, scorecard metrics, warnings, histogram bars, tab navigation from InvestigationPage, empty state fallback, and error/retry states.
- **Verified Tests**:
  - Backend: 63 passed (3 new integration tests in `test_quality.py`).
  - Frontend: 20 passed (4 new quality tests in `Quality.test.tsx`).
  - Ruff: 0 errors, 100% formatted.
  - TypeScript: 0 errors (`tsc --noEmit`).
  - Vite build: passed (`dist/assets/index-*.js`).

---

### Milestone 4: Benchmark Laboratory and Calibration
- **Status**: Completed
- **Branch**: `feat/benchmark-laboratory`
- **Architectural Scope**:
  - Implemented reproducible, scientifically grounded Benchmark Laboratory & Calibration platform adhering strictly to "Evidence, Not Verdict".
  - Ground-truth isolation: Ground-truth labels (`clean`, `marker_contamination`, `duplicate_contamination`, `similarity_contamination`, `velocity_anomaly`, `mixed_evidence`) are strictly isolated from detection pipelines to eliminate data leakage.
  - Deterministic synthetic generator (`SyntheticBenchmarkGenerator`): Generates multi-domain text corpora (astronomy, biochemistry, distributed systems, constitutional law) with seeded random engines (`random.Random(seed)`), exact markers, zero-width spaces, typo markers, cross-worker exact/near duplicates, typing velocity anomalies, and difficult shared-domain negative controls.
  - Custom dataset upload validator: Robust CSV and JSONL parsing with row-by-row validation, duplicate ID rejection, invalid task relationship defense, and CSV formula injection protection escaping (`=`, `+`, `-`, `@`, `\t`, `\r`).
  - Mathematically verified statistical evaluation engine (`BenchmarkEvaluator`): Computes 2×2 contingency matrix (TP, FP, TN, FN), Accuracy, Precision (PPV), Recall (TPR), Specificity (TNR), F1 score, False Positive Rate (FPR), and Negative Predictive Value (NPV). Computes exact Wilson score 95% confidence intervals ($z \approx 1.95996$) with correct negative denominator for FPR ($FP / (FP + TN)$) and safe `null` representation for zero-denominator edge cases.
  - Independent per-detector evaluation: Evaluates Hidden Canary Marker Detection, AI Reference/Peer Similarity, Cross-Worker Duplicates, and Typing Velocity Plausibility with explicit denominator applicability rules (e.g. speed check requires non-zero duration; similarity requires reference answers; duplicates require multi-worker tasks).
  - Interactive threshold calibration lab: Sweeps high, medium, and low evidence configurations against fixed benchmark datasets; plots empirical ROC and Precision-Recall SVG curves; presents threshold comparison tables; and generates advisory operating point recommendations (production thresholds are never modified automatically).
  - Side-by-side run comparison: Computes statistical deltas across engine versions, dataset versions, and threshold configurations with statistical comparability verification.
- **Files Modified/Created**:
  - `backend/app/models/benchmark.py`: Models `BenchmarkSuite`, `BenchmarkDataset`, and `BenchmarkRun` with cascading deletes, JSON columns, and indexes.
  - `backend/app/models/__init__.py`: Registered all models.
  - `backend/alembic/versions/862ce6a15ef1_add_benchmark_laboratory_tables.py`: Reversible migration for benchmark laboratory tables.
  - `backend/app/schemas/benchmark.py`: Pydantic v2 schemas for benchmark records, generation requests, metrics with CIs, calibration results, and run comparisons.
  - `backend/app/services/benchmark_generator.py`: Deterministic synthetic generator with negative controls.
  - `backend/app/services/benchmark_validator.py`: Dataset validation and formula injection sanitization.
  - `backend/app/services/benchmark_evaluator.py`: Statistical evaluation engine with Wilson CIs and calibration sweeps.
  - `backend/app/api/v1/benchmarks.py`: Full REST API mounted at `/api/v1/benchmarks` for suites, datasets, runs, calibration, export, and comparisons.
  - `backend/app/api/v1/router.py`: Mounted benchmarks router.
  - `backend/tests/unit/test_benchmark_metrics.py`: Mathematical tests for Wilson intervals and confusion matrix metrics.
  - `backend/tests/unit/test_benchmark_generator.py`: Deterministic reproducibility and category distribution tests.
  - `backend/tests/unit/test_benchmark_validator.py`: CSV/JSONL parsing, row error, and formula injection tests.
  - `backend/tests/integration/test_benchmark_api.py`: Integration tests for full benchmark lifecycle.
  - `frontend/src/types/benchmark.ts`: TypeScript interfaces for benchmark models.
  - `frontend/src/components/benchmark/ConfusionMatrixCard.tsx`: Visual 2×2 contingency matrix card.
  - `frontend/src/components/benchmark/PerDetectorBreakdown.tsx`: Independent per-detector breakdown table.
  - `frontend/src/components/benchmark/CalibrationLabView.tsx`: Interactive calibration view with SVG ROC and PR curves.
  - `frontend/src/components/benchmark/CreateBenchmarkModal.tsx`: Tabbed modal for synthetic generation and CSV/JSONL uploads.
  - `frontend/src/components/benchmark/RunComparisonModal.tsx`: Side-by-side run comparison modal.
  - `frontend/src/pages/BenchmarkPage.tsx`: Interactive Benchmark Laboratory workspace.
  - `frontend/src/App.tsx`: Added `/benchmarks` route.
  - `frontend/src/components/layout/Navbar.tsx`: Added "Benchmark Lab" navigation link.
  - `frontend/src/pages/AccuracyPage.tsx`: Added interactive laboratory promotion banner.
  - `frontend/tests/Benchmark.test.tsx`: Component tests for Benchmark Laboratory workspaces.
- **Verified Tests**:
  - Backend: 100 passed (+22 new tests across unit and integration).
  - Frontend: 26 passed (+6 new component tests in `Benchmark.test.tsx`).
  - Total automated tests: 126 passed (100% pass rate).
  - Ruff: 0 errors, 100% formatted (79 files checked).
  - TypeScript: 0 errors (`tsc && vite build`).
  - Vite production build: passed (`dist/assets/index-*.js`).

---

### Milestone 5: Organizations, Memberships & Role-Based Access Control (RBAC)
- **Status**: Completed
- **Branch**: `feat/organizations-rbac`
- **Files Modified/Created**:
  - `backend/app/models/user.py`: Added `User` account model with PBKDF2-HMAC-SHA256 password hashing.
  - `backend/app/models/organization.py`: Created `Organization`, `OrganizationMembership`, `OrganizationInvitation`, and `OrganizationAuditLog`.
  - `backend/alembic/versions/66c6c2828ddf_add_organizations_memberships_and_rbac.py`: Reversible batch-mode Alembic migration with foreign keys and unique constraints.
  - `backend/app/core/auth.py`: Token generation, cryptographic invitation hashing, and password hashing.
  - `backend/app/services/rbac.py`: Centralized permission registry, 4 primary roles (`owner`, `admin`, `reviewer`, `analyst`), and role hierarchy.
  - `backend/app/services/isolation.py`: Server-side tenant isolation enforcement dependencies.
  - `backend/app/services/organization.py`: Membership lifecycle, invitation workflows, last-owner invariants, atomic ownership transfer, and audit logging.
  - `backend/app/api/v1/auth.py` & `backend/app/api/v1/organizations.py`: Comprehensive REST API for auth and organizations.
  - `backend/app/api/v1/audits.py`, `dashboard.py`, `investigation.py`, `benchmarks.py`: Hardened with tenant isolation and non-disclosing 404 responses.
  - `backend/tests/unit/test_auth.py`, `test_rbac_policy.py`, `test_invitation_security.py`: Comprehensive unit tests.
  - `backend/tests/integration/test_organizations_api.py` & `backend/tests/security/test_tenant_isolation.py`: Integration and cross-tenant security tests.
  - `frontend/src/types/organization.ts`: TypeScript definitions for multi-tenant entities.
  - `frontend/src/services/organization.ts`: API client methods for organizations, members, invitations, and audit logs.
  - `frontend/src/context/OrganizationContext.tsx`: React state management for active organization and role capabilities.
  - `frontend/src/components/organization/OrganizationSwitcher.tsx`: Navbar switcher dropdown with role badges.
  - `frontend/src/components/organization/AuthModal.tsx`: Modal for Sign In and Account Creation.
  - `frontend/src/pages/OrganizationsPage.tsx`: Organization management workspace.
  - `frontend/src/pages/OrganizationDetailPage.tsx`: 5-tab workspace (Overview, Members, Invitations, Audit Trail, Settings).
  - `frontend/src/pages/AcceptInvitationPage.tsx`: Cryptographic invitation acceptance page.
  - `frontend/tests/Organization.test.tsx`: Vitest component tests.
  - `docs/ORGANIZATIONS_AND_RBAC.md`: Architectural specification and permission matrix.
- **Verified Tests**:
  - Backend: 119 passed (+19 new unit, integration, and tenant isolation tests).
  - Frontend: 31 passed (+5 new component tests in `Organization.test.tsx`).
  - Total automated tests: 150 passed (100% pass rate).
  - Ruff: 0 errors, 100% formatted.
  - TypeScript: 0 errors (`tsc && vite build`).
  - Vite production build: passed (`dist/assets/index-*.js`).

---

### Milestone 6: Dataset Provenance, Data Lineage & Immutable Audit History
- **Status**: Completed
- **Branch**: `feat/dataset-provenance-audit-history`
- **Files Modified/Created**:
  - `backend/app/models/provenance.py`: Comprehensive provenance data models (`DatasetProvenance`, `DatasetVersion`, `ProvenanceEvent`, `ProcessingSnapshot`).
  - `backend/alembic/versions/1baf08f8cf77_add_dataset_provenance_and_audit_history.py`: Reversible database migration adding 4 tables, unique constraints, and indexes.
  - `backend/app/services/provenance.py`: Core provenance service providing raw SHA-256 byte hashing, `canary-canonical-v1` logical hashing, append-only tamper-evident hash-chain linking, chain verification, snapshot recording, DAG lineage graph construction, formula-safe CSV export, and Markdown report generation.
  - `backend/app/services/rbac.py`: Added `PROVENANCE_READ`, `PROVENANCE_VERIFY`, `PROVENANCE_EXPORT` permissions.
  - `backend/app/services/isolation.py`: Added `verify_provenance_access` enforcing non-disclosing 404 tenant isolation.
  - `backend/app/services/audit.py`: Updated `delete_audit_permanently` to append `dataset.deleted` lifecycle event.
  - `backend/app/jobs/runner.py`: Linked audit execution to provenance lifecycle (`dataset.analysis_started`, `dataset.analysis_completed`, `dataset.analysis_failed`).
  - `backend/app/api/v1/investigation.py`: Linked reviewer adjudication to provenance event chain (`dataset.reviewed`).
  - `backend/app/api/v1/audits.py`: Integrated initial provenance registration on upload.
  - `backend/app/api/v1/provenance.py`: REST API router mounted at `/api/v1/provenance`.
  - `frontend/src/types/provenance.ts`: TypeScript type definitions.
  - `frontend/src/services/provenance.ts`: API client functions.
  - `frontend/src/pages/ProvenancePage.tsx`: Dataset provenance dashboard with stat cards, search, and datasets table.
  - `frontend/src/pages/ProvenanceDetailPage.tsx`: 6-tab provenance workspace (Overview, Lineage Timeline, Versions, Event Trail, Chain Verification, Snapshots) with interactive verification, JSON/CSV exports, and Markdown report download.
  - `frontend/src/components/layout/Navbar.tsx`: Added navigation link for Provenance.
  - `frontend/src/App.tsx`: Mounted `/provenance` and `/provenance/:provenanceId` routes.
  - `docs/DATASET_PROVENANCE_AND_AUDIT_HISTORY.md`: Authoritative technical specification.
  - `backend/tests/unit/test_provenance_hashing.py`: Hashing and canonicalization tests.
  - `backend/tests/unit/test_provenance_chain.py`: Append-only hash chain and verification tests.
  - `backend/tests/integration/test_provenance_api.py`: End-to-end API integration tests.
  - `backend/tests/security/test_provenance_isolation.py`: Cross-tenant security tests.
  - `frontend/tests/Provenance.test.tsx`: Component tests.
- **Verified Tests**:
  - Backend: 144 passed (+25 new unit, integration, and security tests across hashing, concurrency, retention, and RBAC).
  - Frontend: 35 passed (+4 new component tests in `Provenance.test.tsx`).
  - Total automated tests: 179 passed (100% pass rate).
  - Ruff: 0 errors, 100% formatted.
  - TypeScript: 0 errors (`tsc && vite build`).
  - Vite production build: passed (`dist/assets/index-*.js`).

---

### Milestone 14: Production Deployment and Release Verification
- **Status**: Completed
- **Branch**: `chore/production-deployment-readiness`
- **PR URL**: PR #17
- **Files Modified/Created**:
  - `render.yaml`: Production Render Blueprint orchestrating 5 cloud services: FastAPI web service (`canary-api`), PostgreSQL 16 database (`canary-postgres`), Redis Key-Value (`canary-redis`), dedicated background worker (`canary-worker`), and daily retention cleanup cron (`canary-retention-cleanup`).
  - `backend/alembic.ini` & `backend/alembic/`: Complete Alembic migration setup with initial migration `7d65e5339942_initial_canary_schema.py` mapping all 9 tables, indexes, and cascading foreign keys.
  - `backend/app/worker.py`: Production-grade RQ background worker listening on `canary-audits` queue with exponential backoff and graceful signal termination (`SIGTERM`, `SIGINT`).
  - `backend/app/jobs/queue.py`: Fail-closed production queue safety (raises `RuntimeError` if Redis is down, preventing silent memory drops in production).
  - `backend/app/main.py`: Container orchestration probes `/health/live` (liveness) and `/health/ready` (readiness with database connectivity check).
  - `backend/app/core/security.py`: Added `verify_secret_token` constant-time verification using `hmac.compare_digest` to defend against timing attacks.
  - `backend/app/db/session.py`: Configured production PostgreSQL connection pool (`pool_size=10`, `max_overflow=20`, `pool_recycle=1800`, `pool_pre_ping=True`) and `postgres://` to `postgresql://` URI normalization.
  - `backend/scripts/cleanup.py`: Dedicated CLI script for daily 7-day retention purge cron job.
  - `frontend/vercel.json`: Vercel SPA routing rules (catch-all rewrites) and hardened security headers (`X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`).
  - `frontend/src/services/api.ts`: Dynamic `apiUrl` helper resolving `VITE_API_BASE_URL` in production while preserving Vite proxy in local development.
  - `.ci/workflows/ci.yml`: Automated CI workflow specification for backend tests, linting, frontend tests, typecheck, and build.
  - `docs/DEPLOYMENT_GUIDE.md`: Comprehensive step-by-step production setup guide for Render and Vercel.
  - `docs/PRODUCTION_SECURITY_CHECKLIST.md`: Production security audit checklist and verification procedures.
  - `backend/tests/integration/test_production_readiness.py`: 8 new integration tests verifying URL normalization, origins parsing, migrations on fresh DB, fail-closed queue, liveness/readiness probes, token hashing, cascading retention purge, and runner idempotency.
- **Verified Tests**:
  - Backend: 78 passed (including 8 new production readiness tests).
  - Frontend: 20 passed.
  - Total automated tests: 98 passed (100% pass rate).
  - Ruff: 0 errors, 100% formatted.
  - TypeScript: 0 errors (`tsc --noEmit`).
  - Vite build: passed (`dist/assets/index-*.js`).
