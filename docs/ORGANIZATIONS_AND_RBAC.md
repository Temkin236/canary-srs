# Milestone 5: Organizations, Memberships & Role-Based Access Control (RBAC)

## 1. Overview & Architectural Philosophy

Canary SRS 2.0 introduces a multi-tenant foundation designed to allow research institutions, data platforms, and trust & safety teams to collaborate on dataset contamination audits with strict isolation, role-based governance, and immutable administrative audit trails.

### Core Invariants Preserved
- **Evidence, Not Verdict**: Organizations manage evidence collection and review workflows. Canary never issues automated employment decisions, punishments, or vendor payment rejections.
- **Strict Server-Side Isolation**: Authorization is never delegated to the browser. Cross-organization requests return **non-disclosing HTTP 404 (Not Found)** to prevent leaking whether another organization's private resource exists.
- **Cryptographic Token Security**: Raw invitation tokens (`cnry_inv_...`) are generated using Python's `secrets.token_urlsafe(32)` (256 bits of entropy) and displayed once. Only the SHA-256 digest is persisted to the database.
- **Ownership Invariants**: Every active organization must have at least one active `owner`. The last owner cannot demote themselves or be removed. Admins cannot demote or remove owners.
- **Backward Compatibility**: Existing audits and benchmark suites without an explicit organization assignment remain accessible to their creator or in anonymous single-user mode.

---

## 2. Multi-Tenant Architecture & Data Model

```mermaid
erDiagram
    ORGANIZATION ||--o{ ORGANIZATION_MEMBERSHIP : has
    ORGANIZATION ||--o{ ORGANIZATION_INVITATION : issues
    ORGANIZATION ||--o{ ORGANIZATION_AUDIT_LOG : records
    ORGANIZATION ||--o{ AUDIT : owns
    ORGANIZATION ||--o{ BENCHMARK_SUITE : owns
    USER ||--o{ ORGANIZATION_MEMBERSHIP : belongs_to
    USER ||--o{ ORGANIZATION_INVITATION : invited_by
    USER ||--o{ ORGANIZATION_AUDIT_LOG : actor
```

### Entity Specifications

1. **`User`** (`users` table)
   - `id`: UUID (String 36), Primary Key.
   - `email`: Case-normalized unique email string.
   - `hashed_password`: PBKDF2-HMAC-SHA256 (600,000 iterations, 16-byte cryptographic salt).
   - `full_name`: Optional user display name.
   - `is_active`: Boolean status flag.
   - `created_at`, `updated_at`: UTC timestamps.

2. **`Organization`** (`organizations` table)
   - `id`: UUID (String 36), Primary Key.
   - `name`: Organization display name.
   - `slug`: URL-safe unique slug (e.g., `acme-research-lab`).
   - `description`: Optional text description.
   - `created_by`: Foreign key to `users.id` (SET NULL on delete).
   - `status`: Organization status (`active`, `suspended`, `deleted`).
   - `settings`: JSON configuration object for organization-level preferences.
   - `created_at`, `updated_at`: UTC timestamps.

3. **`OrganizationMembership`** (`organization_memberships` table)
   - `id`: UUID (String 36), Primary Key.
   - `organization_id`: Foreign key to `organizations.id` (CASCADE).
   - `user_id`: Foreign key to `users.id` (CASCADE).
   - `role`: Membership role (`owner`, `admin`, `reviewer`, `analyst`).
   - `status`: Membership status (`active`, `suspended`).
   - `joined_at`, `created_at`, `updated_at`: UTC timestamps.
   - `invited_by`: Foreign key to `users.id` (SET NULL).
   - **Unique Constraint**: `(organization_id, user_id)` ensures a user cannot have duplicate memberships in the same organization.

4. **`OrganizationInvitation`** (`organization_invitations` table)
   - `id`: UUID (String 36), Primary Key.
   - `organization_id`: Foreign key to `organizations.id` (CASCADE).
   - `invited_email`: Target email address.
   - `role`: Permitted role (`admin`, `reviewer`, `analyst` — `owner` cannot be invited directly).
   - `token_hash`: SHA-256 digest of the one-time invitation token (Unique).
   - `status`: Invitation status (`pending`, `accepted`, `revoked`, `expired`).
   - `invited_by`: Foreign key to `users.id` (SET NULL).
   - `expires_at`: UTC timestamp (default: 7 days from creation).
   - `accepted_at`: UTC timestamp when accepted.
   - `created_at`: UTC timestamp.

5. **`OrganizationAuditLog`** (`organization_audit_logs` table)
   - `id`: UUID (String 36), Primary Key.
   - `organization_id`: Foreign key to `organizations.id` (CASCADE).
   - `actor_user_id`: Foreign key to `users.id` (SET NULL).
   - `action`: Administrative action string (e.g. `member.invited`, `role.updated`, `ownership.transferred`).
   - `resource_type`: Affected resource entity (`organization`, `membership`, `invitation`).
   - `resource_id`: Affected resource UUID string.
   - `metadata`: Sanitized JSON payload (no secret tokens, passwords, or private worker answers).
   - `created_at`: UTC timestamp.

6. **Resource Linkage**
   - `audits.organization_id`: Foreign key to `organizations.id` (SET NULL on delete).
   - `benchmark_suites.organization_id`: Foreign key to `organizations.id` (SET NULL on delete).

---

## 3. Role & Permission Matrix

Canary SRS implements four primary organization roles with explicit, centralized permissions:

| Permission | Owner | Admin | Reviewer | Analyst | Description |
|---|:---:|:---:|:---:|:---:|---|
| `organization.read` | ✅ | ✅ | ✅ | ✅ | View organization profile, slug, and details |
| `organization.update` | ✅ | ✅ | ❌ | ❌ | Update organization name and description |
| `organization.delete` | ✅ | ❌ | ❌ | ❌ | Delete organization with confirmation |
| `organization.transfer_ownership` | ✅ | ❌ | ❌ | ❌ | Explicitly transfer ownership to an existing member |
| `organization.members.read` | ✅ | ✅ | ✅ | ✅ | List organization members |
| `organization.members.invite` | ✅ | ✅ | ❌ | ❌ | Generate cryptographic invitation tokens |
| `organization.members.update` | ✅ | ✅* | ❌ | ❌ | Update member roles (*Admins cannot modify Owners) |
| `organization.members.remove` | ✅ | ✅* | ❌ | ❌ | Remove members (*Admins cannot remove Owners) |
| `organization.invitations.manage` | ✅ | ✅ | ❌ | ❌ | List and revoke pending invitations |
| `organization.audit_logs.read` | ✅ | ✅ | ❌ | ❌ | View immutable organization administrative audit trail |
| `audit.read` | ✅ | ✅ | ✅ | ✅ | Read audits and dataset summaries |
| `audit.create` | ✅ | ✅ | ✅ | ❌ | Upload datasets and trigger audits |
| `audit.delete` | ✅ | ✅ | ❌ | ❌ | Delete audits immediately |
| `investigation.read` | ✅ | ✅ | ✅ | ✅ | Inspect contamination evidence and worker answers |
| `investigation.review` | ✅ | ✅ | ✅ | ❌ | Adjudicate findings (`confirmed`, `dismissed`, `needs_review`) |
| `benchmark.read` | ✅ | ✅ | ✅ | ✅ | View benchmark suites, datasets, runs, ROC/PR curves |
| `benchmark.create` | ✅ | ✅ | ✅ | ❌ | Generate synthetic benchmarks and execute calibration runs |
| `benchmark.delete` | ✅ | ✅ | ❌ | ❌ | Delete benchmark suites and datasets |

---

## 4. Security & Tenant Isolation Invariants

### 1. Non-Disclosing HTTP 404 Responses
When a user belonging to Organization B attempts to access, modify, or delete a private resource belonging to Organization A:
- The backend returns **HTTP 404 (Not Found)**, NOT HTTP 403.
- This prevents malicious actors from enumerating resource UUIDs or detecting whether a competitor organization has uploaded a specific dataset.

### 2. Last Owner Protection
- An organization cannot be left without an active owner.
- Attempting to remove the last owner raises **HTTP 400 (`Cannot remove the last owner`)**.
- Attempting to demote the last owner to admin, reviewer, or analyst raises **HTTP 400 (`Cannot demote the last owner`)**.

### 3. Hierarchical Admin Boundaries
- Admins cannot promote anyone to `owner`.
- Admins cannot demote or remove an `owner`.
- Admins cannot perform ownership transfers or delete the organization.

### 4. Cryptographic Invitation Security
- Tokens are prefixed with `cnry_inv_` and generated using 256 bits of CSPRNG entropy.
- The raw token is returned once to the inviter; only its SHA-256 digest is stored in the database.
- An invitation can only be accepted by an authenticated user whose verified account email matches `invited_email`.
- Invitations expire automatically after 7 days and cannot be replayed once accepted or revoked.

---

## 5. API Reference

### Authentication Endpoints
- `POST /api/v1/auth/register`: Create user account (`email`, `full_name`, `password`). Returns JWT access token.
- `POST /api/v1/auth/login`: Authenticate with email and password. Returns JWT access token.
- `GET /api/v1/auth/me`: Get current authenticated user profile.
- `GET /api/v1/auth/memberships`: List all organizations the user belongs to.

### Organization Endpoints
- `GET /api/v1/organizations`: List organizations for current user.
- `POST /api/v1/organizations`: Create new organization (user becomes initial `owner`).
- `GET /api/v1/organizations/{id}`: Get organization details.
- `PATCH /api/v1/organizations/{id}`: Update organization name and description (`organization.update`).
- `DELETE /api/v1/organizations/{id}`: Delete organization (`organization.delete`, Owner only).
- `POST /api/v1/organizations/{id}/transfer-ownership`: Transfer ownership (`organization.transfer_ownership`, Owner only).

### Membership Endpoints
- `GET /api/v1/organizations/{id}/members`: List organization members (`organization.members.read`).
- `PATCH /api/v1/organizations/{id}/members/{member_id}`: Update member role (`organization.members.update`).
- `DELETE /api/v1/organizations/{id}/members/{member_id}`: Remove member (`organization.members.remove`).

### Invitation Endpoints
- `GET /api/v1/organizations/{id}/invitations`: List pending invitations (`organization.invitations.manage`).
- `POST /api/v1/organizations/{id}/invitations`: Create invitation (`organization.members.invite`).
- `POST /api/v1/organizations/{id}/invitations/{inv_id}/revoke`: Revoke invitation (`organization.invitations.manage`).
- `GET /api/v1/invitations/{token}/info`: Public endpoint to inspect invitation details before accepting.
- `POST /api/v1/invitations/{token}/accept`: Accept invitation and create active membership.

### Audit Log Endpoints
- `GET /api/v1/organizations/{id}/audit-logs`: Paginated administrative event trail (`organization.audit_logs.read`).

---

## 6. Frontend Architecture

- **`OrganizationContext`** (`src/context/OrganizationContext.tsx`): Manages authentication state, active organization, role capabilities, and header injection.
- **`OrganizationSwitcher`** (`src/components/organization/OrganizationSwitcher.tsx`): Navigation bar component allowing instant organization switching, role badge display, and modal triggers.
- **`OrganizationsPage`** (`src/pages/OrganizationsPage.tsx`): Overview of user organizations, role badges, member counts, and organization creation modal.
- **`OrganizationDetailPage`** (`src/pages/OrganizationDetailPage.tsx`): Workspace with 5 permission-aware tabs: Overview, Members, Invitations, Audit Trail, and Settings (with Danger Zone).
- **`AcceptInvitationPage`** (`src/pages/AcceptInvitationPage.tsx`): Secure acceptance page verifying token, displaying invited email/role, and guiding user through registration or sign-in.
- **`AuthModal`** (`src/components/organization/AuthModal.tsx`): Seamless modal supporting Sign In and Account Creation.

---

## 7. Verification & Test Coverage Summary

- **Backend Pytest**: 119 passed, 0 failed, 1 warning (deprecation).
  - Auth & Password Hashing: `tests/unit/test_auth.py`
  - RBAC Policy Matrix: `tests/unit/test_rbac_policy.py`
  - Cryptographic Invitation Security: `tests/unit/test_invitation_security.py`
  - Organizations & Memberships API: `tests/integration/test_organizations_api.py`
  - Multi-Tenant Isolation & UUID Defense: `tests/security/test_tenant_isolation.py`
- **Frontend Vitest**: 31 passed, 0 failed.
  - Organization switcher, member list, settings, and invitation flows: `frontend/tests/Organization.test.tsx`
- **Code Quality**:
  - Ruff Linter: 0 errors (`ruff check .`).
  - Ruff Formatter: 100% formatted (`ruff format --check .`).
  - TypeScript Compiler: 0 errors in strict mode (`tsc && vite build`).
