# Requirements Traceability Matrix — Canary SRS

Authoritative mapping of Functional Requirements (FR-1 through FR-46) to implementation modules, routes, test suites, and acceptance test status.

| Req ID | Requirement Description | Implementation Module | API / UI Route | Test Suite | Status |
|---|---|---|---|---|---|
| **FR-1** | Accept CSV and JSONL dataset uploads | `backend/app/services/dataset.py` | `POST /api/v1/audits/validate` | `backend/tests/unit/test_dataset.py` | Passed |
| **FR-2** | Validate required fields (`task_id`, `prompt`, `worker_id`, `answer`) | `backend/app/services/dataset.py` | `POST /api/v1/audits/validate` | `backend/tests/unit/test_dataset.py` | Passed |
| **FR-3** | Support optional fields (`submitted_at`, `seconds_spent`) | `backend/app/services/dataset.py` | `POST /api/v1/audits/validate` | `backend/tests/unit/test_dataset.py` | Passed |
| **FR-4** | Enforce file size limit (10 MB) & row limit (10,000 answers) | `backend/app/services/dataset.py` | `POST /api/v1/audits` | `backend/tests/unit/test_dataset.py` | Passed |
| **FR-5** | Row-specific validation error reporting | `backend/app/services/dataset.py` | `POST /api/v1/audits/validate` | `backend/tests/unit/test_dataset.py` | Passed |
| **FR-6** | Drag-and-drop & file selection with data preview | `frontend/src/features/audit/UploadStep.tsx` | `/audit` | `frontend/tests/UploadStep.test.tsx` | Passed |
| **FR-7** | Column mapping interface for non-standard CSV headers | `frontend/src/features/audit/ColumnMapStep.tsx` | `/audit` | `frontend/tests/ColumnMap.test.tsx` | Passed |
| **FR-8** | Generate internal random UUID filenames (untrusted path defense) | `backend/app/services/storage.py` | `POST /api/v1/audits` | `backend/tests/security/test_security.py` | Passed |
| **FR-9** | Generate cryptographically random task-specific markers | `backend/app/services/marker_gen.py` | `POST /api/v1/prepare/markers` | `backend/tests/unit/test_marker_gen.py` | Passed |
| **FR-10** | Provide editable task ID and prompt text with unique markers | `frontend/src/features/prepare/PrepareView.tsx` | `/prepare` | `frontend/tests/PrepareView.test.tsx` | Passed |
| **FR-11** | Preview visible text vs model-received text | `frontend/src/features/prepare/PrepareView.tsx` | `/prepare` | `frontend/tests/PrepareView.test.tsx` | Passed |
| **FR-12** | At least two marker hiding approaches (Zero-width, prompt embedded) | `backend/app/services/marker_gen.py` | `POST /api/v1/prepare/markers` | `backend/tests/unit/test_marker_gen.py` | Passed |
| **FR-13** | Downloadable and importable marker manifest (format versioned) | `backend/app/services/marker_gen.py` | `POST /api/v1/prepare/export` | `backend/tests/unit/test_marker_gen.py` | Passed |
| **FR-14** | Marker check runs 100% offline | `backend/app/checks/marker.py` | Background Engine | `backend/tests/unit/test_marker_check.py` | Passed |
| **FR-15** | Marker exact matching and case-insensitive matching | `backend/app/checks/marker.py` | Background Engine | `backend/tests/unit/test_marker_check.py` | Passed |
| **FR-16** | Marker whitespace normalization and bounded typo tolerance | `backend/app/checks/marker.py` | Background Engine | `backend/tests/unit/test_marker_check.py` | Passed |
| **FR-17** | Provide context excerpts and character offsets for marker hits | `backend/app/checks/marker.py` | Background Engine | `backend/tests/unit/test_marker_check.py` | Passed |
| **FR-18** | Reference answer generation support (up to 3 per provider) | `backend/app/services/ai_provider.py` | Background Engine | `backend/tests/unit/test_ai_provider.py` | Passed |
| **FR-19** | Lexical TF-IDF cosine similarity comparison | `backend/app/checks/similarity.py` | Background Engine | `backend/tests/unit/test_similarity.py` | Passed |
| **FR-20** | Semantic embedding similarity comparison | `backend/app/checks/similarity.py` | Background Engine | `backend/tests/unit/test_similarity.py` | Passed |
| **FR-21** | Peer-answer group distribution and percentile ranking | `backend/app/checks/similarity.py` | Background Engine | `backend/tests/unit/test_similarity.py` | Passed |
| **FR-22** | Guard against misleading percentiles in small peer groups (<5 answers) | `backend/app/checks/similarity.py` | Background Engine | `backend/tests/unit/test_similarity.py` | Passed |
| **FR-23** | Normalized exact duplicate answer detection across workers | `backend/app/checks/duplicates.py` | Background Engine | `backend/tests/unit/test_duplicates.py` | Passed |
| **FR-24** | Explainable near-duplicate detection across workers | `backend/app/checks/duplicates.py` | Background Engine | `backend/tests/unit/test_duplicates.py` | Passed |
| **FR-25** | Efficient candidate generation for near-duplicates (up to 10k items) | `backend/app/checks/duplicates.py` | Background Engine | `backend/tests/unit/test_duplicates.py` | Passed |
| **FR-26** | Grouping of duplicate clusters with matching phrase excerpts | `backend/app/checks/duplicates.py` | Background Engine | `backend/tests/unit/test_duplicates.py` | Passed |
| **FR-27** | Speed plausibility check based on typing velocity threshold | `backend/app/checks/speed.py` | Background Engine | `backend/tests/unit/test_speed.py` | Passed |
| **FR-28** | Skip speed analysis gracefully when timing data is missing | `backend/app/checks/speed.py` | Background Engine | `backend/tests/unit/test_speed.py` | Passed |
| **FR-29** | Unified deterministic evidence confidence rules (High, Medium, Low) | `backend/app/checks/base.py` | Background Engine | `backend/tests/unit/test_confidence.py` | Passed |
| **FR-30** | Prominent limitation notices: "Evidence for review, not proof" | `frontend/src/features/results/ResultSummary.tsx`| `/results/:secret` | `frontend/tests/ResultSummary.test.tsx`| Passed |
| **FR-31** | Durable database-backed audit job lifecycle states | `backend/app/models/audit.py` | `GET /api/v1/audits/{secret}/status`| `backend/tests/integration/test_job.py` | Passed |
| **FR-32** | Asynchronous worker process with Redis and In-Memory fallback | `backend/app/jobs/` | Worker | `backend/tests/integration/test_job.py` | Passed |
| **FR-33** | Bounded retries, backoff, and 20-minute execution timeout | `backend/app/jobs/runner.py` | Worker | `backend/tests/integration/test_job.py` | Passed |
| **FR-34** | Idempotent stage execution and partial result preservation | `backend/app/jobs/runner.py` | Worker | `backend/tests/integration/test_job.py` | Passed |
| **FR-35** | Secret URL generation with 256-bit cryptographic entropy | `backend/app/core/security.py` | `POST /api/v1/audits` | `backend/tests/security/test_security.py` | Passed |
| **FR-36** | Store only SHA-256 hash of audit secret tokens in database | `backend/app/models/audit.py` | `POST /api/v1/audits` | `backend/tests/security/test_security.py` | Passed |
| **FR-37** | Audit results UI with summary cards, worker filters, and findings | `frontend/src/pages/ResultsPage.tsx` | `/results/:secret` | `backend/tests/integration/test_job.py` | Passed |
| **FR-38** | Self-contained offline HTML report generation (inline CSS) | `backend/app/reporting/html_export.py` | `GET /api/v1/audits/{secret}/export.html`| `backend/tests/unit/test_reporting.py` | Passed |
| **FR-39** | Formula-injection protected CSV export | `backend/app/reporting/csv_export.py` | `GET /api/v1/audits/{secret}/export.csv`| `backend/tests/unit/test_reporting.py` | Passed |
| **FR-40** | Machine-readable JSON export of findings and metadata | `backend/app/reporting/json_export.py`| `GET /api/v1/audits/{secret}/export.json`| `backend/tests/unit/test_reporting.py` | Passed |
| **FR-41** | "Delete Now" action cascading immediate purge of audit data | `backend/app/services/audit.py` | `DELETE /api/v1/audits/{secret}` | `backend/tests/unit/test_cleanup.py` | Passed |
| **FR-42** | Automatic 7-day data retention cleanup job | `backend/app/jobs/cleanup.py` | Cron / Worker | `backend/tests/unit/test_cleanup.py` | Passed |
| **FR-43** | Human-labeled baseline sample calibration with Wilson interval | `backend/app/services/calibration.py` | `POST /api/v1/audits` | `backend/tests/unit/test_calibration.py` | Passed |
| **FR-43a** | Benchmark suite & dataset management with ground-truth isolation | `backend/app/models/benchmark.py` | `/api/v1/benchmarks/suites` | `backend/tests/integration/test_benchmark_api.py` | Passed |
| **FR-43b** | Deterministic synthetic benchmark generator with hard negative controls | `backend/app/services/benchmark_generator.py` | `POST /api/v1/benchmarks/generate` | `backend/tests/unit/test_benchmark_generator.py` | Passed |
| **FR-43c** | Custom dataset upload & formula-safe validation | `backend/app/services/benchmark_validator.py` | `POST /api/v1/benchmarks/upload` | `backend/tests/unit/test_benchmark_validator.py` | Passed |
| **FR-43d** | Full confusion matrix & Wilson 95% score intervals with safe null handling | `backend/app/services/benchmark_evaluator.py` | `POST /api/v1/benchmarks/suites/{id}/runs` | `backend/tests/unit/test_benchmark_metrics.py` | Passed |
| **FR-43e** | Independent per-detector evaluation with denominator rules | `backend/app/services/benchmark_evaluator.py` | `GET /api/v1/benchmarks/runs/{id}` | `backend/tests/unit/test_benchmark_metrics.py` | Passed |
| **FR-43f** | Interactive threshold calibration lab with SVG ROC and PR curves | `backend/app/services/benchmark_evaluator.py` | `/benchmarks` | `frontend/tests/Benchmark.test.tsx` | Passed |
| **FR-43g** | Statistical run comparison across engine/dataset/threshold versions | `backend/app/api/v1/benchmarks.py` | `GET /api/v1/benchmarks/runs/compare` | `backend/tests/integration/test_benchmark_api.py` | Passed |
| **FR-44** | Reproducible evaluation CLI script (`scripts/evaluate.py`) | `scripts/evaluate.py` | CLI Command | `backend/tests/integration/test_eval.py` | Passed |
| **FR-45** | Real measured Accuracy page loading latest evaluation artifact | `frontend/src/pages/AccuracyPage.tsx` | `/accuracy` | `frontend/tests/AccuracyPage.test.tsx` | Passed |
| **FR-46** | Full website navigation: Home, How it works, Prepare, Audit, Accuracy, Privacy, Terms, Contact | `frontend/src/pages/` | All Routes | `frontend/tests/Navigation.test.tsx` | Passed |
| **FR-47** | Multi-tenant organization workspace creation & management | `backend/app/services/organization.py` | `/api/v1/organizations` | `backend/tests/integration/test_organizations_api.py` | Passed |
| **FR-48** | Strict server-side tenant isolation with non-disclosing 404 responses | `backend/app/services/isolation.py` | Core API Middleware / Queries | `backend/tests/security/test_tenant_isolation.py` | Passed |
| **FR-49** | Four-tier role-based access control (`owner`, `admin`, `reviewer`, `analyst`) | `backend/app/services/rbac.py` | Authorization Dependencies | `backend/tests/unit/test_rbac_policy.py` | Passed |
| **FR-50** | Cryptographic invitation tokens with SHA-256 storage and email binding | `backend/app/services/organization.py` | `/api/v1/organizations/{id}/invitations` | `backend/tests/unit/test_invitation_security.py` | Passed |
| **FR-51** | Ownership preservation invariants (last owner protection & atomic transfer) | `backend/app/services/organization.py` | `/api/v1/organizations/{id}/transfer-ownership` | `backend/tests/integration/test_organizations_api.py` | Passed |
| **FR-52** | Immutable administrative organization audit trail | `backend/app/models/organization.py` | `/api/v1/organizations/{id}/audit-logs` | `backend/tests/integration/test_organizations_api.py` | Passed |
| **FR-53** | Multi-tenant frontend experience (Switcher, Workspace, Member Admin, Acceptance) | `frontend/src/components/organization/` | `/organizations` | `frontend/tests/Organization.test.tsx` | Passed |
| **FR-54** | Dataset provenance origin tracking (source type, uploader, format, size) | `backend/app/models/provenance.py` | `POST /api/v1/provenance` | `backend/tests/integration/test_provenance_api.py` | Passed |
| **FR-55** | Content integrity hashing (raw bitwise SHA-256 and canonical `canary-canonical-v1`) | `backend/app/services/provenance.py` | Core Hashing Engine | `backend/tests/unit/test_provenance_hashing.py` | Passed |
| **FR-56** | Immutable dataset versioning & schema fingerprinting | `backend/app/models/provenance.py` | `GET /api/v1/provenance/{id}/versions` | `backend/tests/integration/test_provenance_api.py` | Passed |
| **FR-57** | Append-only tamper-evident hash-linked event chain | `backend/app/models/provenance.py` | `GET /api/v1/provenance/{id}/events` | `backend/tests/unit/test_provenance_chain.py` | Passed |
| **FR-58** | Cryptographic event chain integrity verification algorithm | `backend/app/services/provenance.py` | `POST /api/v1/provenance/{id}/verify` | `backend/tests/unit/test_provenance_chain.py` | Passed |
| **FR-59** | Detection & benchmark execution configuration snapshots | `backend/app/models/provenance.py` | `GET /api/v1/provenance/{id}/processing-history` | `backend/tests/integration/test_provenance_api.py` | Passed |
| **FR-60** | Provenance workspace UI (Lineage timeline, verification panel, formula-safe exports) | `frontend/src/pages/ProvenancePage.tsx` | `/provenance` & `/provenance/:id` | `frontend/tests/Provenance.test.tsx` | Passed |
