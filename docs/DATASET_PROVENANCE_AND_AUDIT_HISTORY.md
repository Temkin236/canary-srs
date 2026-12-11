# Canary SRS 2.0 — Dataset Provenance, Data Lineage & Immutable Audit History

## 1. Executive Summary & Core Philosophy

Canary SRS operates under a foundational non-negotiable principle: **Evidence, Not Verdict**.

In dataset audits and contamination investigations, determining whether human data has been contaminated by LLM outputs requires rigorous technical defensibility. However, cryptographic content hashes and audit event trails prove only **exact bitwise or canonical reproduction of submitted data**. They **never** prove original human authorship, worker guilt, or employment veracity.

Milestone 6 introduces a production-grade, multi-tenant dataset provenance and data lineage subsystem to Canary SRS. Reviewers, auditors, and dataset stewards can trace every meaningful stage of a dataset's lifecycle:
- **Where did this dataset originate?** (Upload, synthetic generator, internal benchmark, API ingestion)
- **Who uploaded or generated it?** (User identifier and organization tenancy)
- **When was it received?** (UTC timestamps accurate to milliseconds)
- **What was its original content hash?** (Exact bitwise SHA-256)
- **What was its normalized canonical representation?** (`canary-canonical-v1` SHA-256)
- **Which transformations were performed?** (Validation, column mapping, normalization, canary injection)
- **Which dataset versions were created?** (Immutable version tree with parent-child links)
- **Which detection engine and configuration evaluated it?** (Engine version, detector configurations, threshold snapshots)
- **Who reviewed findings and when?** (Adjudications linked to dataset version and detection run)
- **Has any historical record been altered?** (Append-only tamper-evident hash chain verification)

### 1.1 Evidence Boundary

Provenance records establish a verifiable chain of custody for dataset bytes and recorded workflow events. They do not establish the identity or intent of an uploader, the origin of the underlying work, or proof of AI authorship. Human reviewers must treat provenance results and detector findings as evidence with limitations, never as an automatic verdict or basis for punishment.

---

## 2. Provenance Architecture & Data Model

The provenance subsystem is implemented in `backend/app/models/provenance.py` and backed by Alembic migration `1baf08f8cf77_add_dataset_provenance_and_audit_history.py` (revision `1baf08f8cf77`, down_revision `66c6c2828ddf` from Milestone 5).

```mermaid
erDiagram
    ORGANIZATION ||--o{ DATASET_PROVENANCE : owns
    AUDIT ||--o| DATASET_PROVENANCE : tracks
    DATASET_PROVENANCE ||--|{ DATASET_VERSION : versions
    DATASET_PROVENANCE ||--|{ PROVENANCE_EVENT : "hash chain events"
    DATASET_PROVENANCE ||--o{ PROCESSING_SNAPSHOT : snapshots
    DATASET_VERSION ||--o{ PROCESSING_SNAPSHOT : evaluates
    DATASET_VERSION ||--o{ PROVENANCE_EVENT : scopes
```

### 2.1 Database Models

1. **`DatasetProvenance` (`dataset_provenances`)**:
   - `id`: UUID primary key.
   - `organization_id`: Foreign key to `organizations.id` (ON DELETE CASCADE), enforcing multi-tenant isolation.
   - `audit_id`: Foreign key to `audits.id` (ON DELETE SET NULL), allowing provenance records to persist as audit tombstones even if the operational audit is deleted.
   - `dataset_name`: Human-readable dataset name.
   - `original_filename`: Ingested file name (sanitized, never treated as proof of origin).
   - `source_type`: `csv_upload`, `jsonl_upload`, `synthetic_benchmark`, `internal_benchmark`, `api_submission`.
   - `source_description`: Contextual notes on origin.
   - `submitted_by`: User identifier or system service.
   - `original_content_sha256`: Hexadecimal SHA-256 hash of the exact raw uploaded bytes.
   - `canonical_content_sha256`: Hexadecimal SHA-256 hash of the canonical logical representation.
   - `canonical_algorithm`: `canary-canonical-v1`.
   - `current_version_id`: Foreign key to current `dataset_versions.id`.
   - `current_version_number`: Integer version counter (1, 2, ...).
   - `record_count`: Number of validated task answers.
   - `file_size_bytes`: Raw byte size.
   - `detected_format`: `csv` or `jsonl`.
   - `retention_expires_at`: UTC timestamp respecting 7-day default retention.
   - `status`: `verified`, `partial`, `legacy_unverified`, `integrity_warning`, `integrity_failed`.
   - `metadata_json`: Safe JSON metadata dictionary (no passwords, tokens, or raw worker answers).

2. **`DatasetVersion` (`dataset_versions`)**:
   - `id`: UUID primary key.
   - `provenance_id`: Foreign key to `dataset_provenances.id` (ON DELETE CASCADE).
   - `version_number`: Sequential integer within provenance (unique `(provenance_id, version_number)`).
   - `parent_version_id`: Foreign key to previous `dataset_versions.id` for branching/lineage.
   - `content_sha256`: Hash of this version's byte representation.
   - `canonical_content_sha256`: Hash of this version's canonical logical representation.
   - `schema_fingerprint`: Hash of sorted canonical column keys.
   - `record_count`: Number of records in this version.
   - `file_size_bytes`: Byte length.
   - `transformation_summary`: Human-readable summary of transformations applied.
   - `created_by`: User or component identifier.
   - `created_at`: Creation timestamp.
   - `processing_metadata`: Transformation parameters and parameters snapshot.

3. **`ProvenanceEvent` (`provenance_events`)**:
   - `id`: UUID primary key.
   - `organization_id`: Foreign key to `organizations.id`.
   - `provenance_id`: Foreign key to `dataset_provenances.id`.
   - `dataset_version_id`: Nullable foreign key to `dataset_versions.id`.
   - `actor_user_id`: Acting user or `system`.
   - `event_type`: Categorical lifecycle event (e.g., `dataset.uploaded`, `dataset.validated`, `dataset.analysis_completed`, `dataset.reviewed`, `dataset.deleted`).
   - `event_timestamp`: UTC timestamp.
   - `event_sequence`: 1-based sequential integer per provenance (unique `(provenance_id, event_sequence)`).
   - `previous_event_hash`: SHA-256 hash of preceding event in sequence (Genesis event uses 64 zeros: `0000...0000`).
   - `event_hash`: Deterministic SHA-256 hash of this event's canonical fields and previous hash.
   - `payload_json`: Safe event metadata summary.

4. **`ProcessingSnapshot` (`processing_snapshots`)**:
   - `id`: UUID primary key.
   - `provenance_id`: Foreign key to `dataset_provenances.id`.
   - `dataset_version_id`: Foreign key to `dataset_versions.id`.
   - `audit_id`: Nullable foreign key to `audits.id`.
   - `benchmark_run_id`: Nullable foreign key to `benchmark_runs.id`.
   - `execution_type`: `audit_detection` or `benchmark_evaluation`.
   - `engine_version`: Canary detection engine version (e.g., `0.2.0`).
   - `app_version`: Canary application version.
   - `git_commit`: Deployment commit or release tag.
   - `dataset_content_hash`: Verified content hash of evaluated dataset version.
   - `detector_configurations`: Detector parameters and enabled state.
   - `threshold_snapshot`: Thresholds applied during execution.
   - `summary_metrics`: Summary metrics produced (records, flags, duration).
   - `execution_duration_ms`: Wall-clock execution time in milliseconds.
   - `status`: `completed` or `failed`.

---

## 3. Content Hashing & Canonicalization (`canary-canonical-v1`)

### 3.1 Raw Byte Hash vs Canonical Logical Hash

A CSV or JSONL file may contain identical semantic records across different environments, yet yield differing raw SHA-256 checksums due to:
- Windows CRLF (`\r\n`) vs Unix LF (`\n`) line endings.
- CSV column header ordering.
- Extraneous trailing whitespace or UTF-8 BOM prefixes.
- Quoting variations around unescaped text.

Canary SRS explicitly maintains two distinct checksums:
1. **`original_content_sha256`**: Exact cryptographic SHA-256 of the byte stream as received over HTTP or disk. Used to detect bitwise corruption or tampering of stored original files.
2. **`canonical_content_sha256`**: Deterministic SHA-256 of the canonical logical representation according to `canary-canonical-v1`.

### 3.2 Canonicalization Specification (`canary-canonical-v1`)

The canonical representation algorithm follows strict deterministic rules:
1. **Unicode Normalization**: All text fields (`prompt`, `answer`, `worker_id`, `task_id`) are normalized to Unicode NFC (Canonical Composition).
2. **Whitespace Stripping**: Leading and trailing whitespace is trimmed from all keys and string values.
3. **Key Sorting**: Dictionary keys for each record are sorted lexicographically.
4. **Deterministic Record Sorting**: Records are sorted deterministically by composite tuple `(task_id, worker_id, answer)`.
5. **JSON Encoding**: Records are serialized with UTF-8 encoding, without spaces (`separators=(',', ':')`), with ASCII escaping disabled (`ensure_ascii=False`).
6. **Schema Fingerprint**: Computed by hashing the sorted lowercase column keys: `sha256(",".join(sorted(columns)))`.

```python
# Canonical hash computation
canonical_json = json.dumps(
    sorted_records,
    sort_keys=True,
    ensure_ascii=False,
    separators=(",", ":"),
).encode("utf-8")
canonical_content_sha256 = hashlib.sha256(canonical_json).hexdigest()
```

---

## 4. Tamper-Evident Hash Chain & Verification Algorithm

### 4.1 Chain Architecture

Every meaningful lifecycle mutation is recorded as an immutable `ProvenanceEvent`. Events within a dataset provenance form an append-only, cryptographic hash-linked chain:

$$\text{Event}_1 \longrightarrow \text{Event}_2 \longrightarrow \text{Event}_3 \longrightarrow \dots \longrightarrow \text{Event}_N$$

- **Genesis Event ($\text{seq}=1$)**: `previous_event_hash = "0" * 64`
- **Successor Event ($\text{seq}=k$)**: `previous_event_hash = Event_{k-1}.event_hash`
- **Event Hash Formula**:
$$\text{event\_hash} = \text{SHA256}\Big(\text{canonical\_json}\big(\text{seq}, \text{prev\_hash}, \text{prov\_id}, \text{type}, \text{timestamp}, \text{ver\_id}, \text{payload}, \text{actor}\big)\Big)$$

### 4.2 Verification Algorithm & Guarantees

When a reviewer or auditor invokes `POST /api/v1/provenance/{id}/verify`, Canary executes `verify_event_chain` which rigorously checks:
1. **Event Sequence Continuity**: Validates sequence continuity: sequence numbers must be contiguous $1, 2, \dots, N$.
2. **Genesis Linking**: Event 1 must point to `"0" * 64`.
3. **Inter-Event Linking**: Event $k$ must have `previous_event_hash == event_{k-1}.event_hash`.
4. **Payload Hash Recomputation**: Recalculates `compute_event_hash` and checks exact match with stored `event_hash`.
5. **Stored Hash Format & Version Consistency**: Checks that stored content hashes are valid 64-character hex strings and that Version 1 matches `original_content_sha256`.
6. **Independent Content Rehashing (When Source Bytes Are Available)**:
   - If the original uploaded raw file exists on disk (`storage_path`), Canary independently recomputes `sha256(raw_bytes)` and compares it to `original_content_sha256`.
   - If the raw bytes match, `content_rehash_status` is marked `"verified_match"`. If they differ, it is marked `"hash_mismatch"`.
   - If the source bytes were purged (due to retention expiration or "Delete Now"), `content_rehash_status` is explicitly set to `"source_bytes_unavailable"`.
   - **Critical Distinction**: A successful event-chain verification proves that the recorded event history is internally consistent and untampered; it does **not** falsely imply that missing original raw bytes were rehashed.
7. **Earliest Inconsistency Reporting**: If an event was deleted, modified, or reordered, reports the earliest sequence number where divergence occurred.

### 4.3 Technical Limitation Notice

> [!WARNING]
> **Tamper-Evident, Not Tamper-Proof**:
> A hash-linked event chain provides strong evidence of unauthorized modification or payload alteration under normal application operation. However, an attacker with root administrative privileges over the underlying SQL database who rewrites the entire database and recomputes all hash chains can defeat local hash chains. Cryptographic immutability guarantees require external immutable ledgers or external timestamping authorities. Canary SRS documents this boundary transparently.

---

## 5. Review & Adjudication History Integration

Canary preserves all historical review adjudications without overwriting prior records:
- When an investigator marks a finding as `CONFIRMED`, `DISMISSED`, or `NEEDS_REVIEW`, a `dataset.reviewed` event is appended to the provenance hash chain.
- The review event records:
  - Finding ID.
  - Acting Reviewer User ID.
  - Previous finding status.
  - New finding status.
  - Relevant dataset version.
  - Safe reviewer reason notes.
- Historical adjudications are preserved; changes in review decisions create a new event in the tamper-evident chain rather than mutating prior events.

---

## 6. Retention, Privacy & Deletion Guarantees

Canary enforces strict privacy and retention invariants across provenance records:
- **Default 7-Day Retention**: Datasets and audits expire 7 days after ingestion by default.
- **Permanent "Delete Now"**: When an audit is deleted via `DELETE /api/v1/audits/{secret}`, a `dataset.deleted` event is logged to the provenance chain.
- **Foreign Key Nullification (`ON DELETE SET NULL`)**: `dataset_provenances.audit_id` is set to `NULL`, retaining an immutable administrative tombstone without holding raw worker answers.
- **Automated Retention Purge**: Background retention cleanup (`run_retention_cleanup`) periodically sweeps expired `DatasetProvenance` records whose `retention_expires_at` timestamp has passed, cascading deletion to all child versions, events, and snapshots.
- **Zero Sensitive Data Leakage**: Full worker answer text, prompts, and authentication tokens are never recorded in `payload_json` or `metadata_json`. Only hashes, counts, and identifiers are stored.
- **Formula-Injection Safe CSV Export**: All exported CSV files prepend single quotes to cells starting with `=`, `+`, `-`, `@`, `\t`, or `\r`.

---

## 7. Multi-Tenant Isolation & Role Permissions

All provenance queries and mutations enforce server-side tenant isolation:
- All queries scope to `organization_id == active_org.id`.
- Accessing a provenance record belonging to another organization returns a non-disclosing `404 Not Found`.
- Cross-tenant verification, lineage viewing, or exports are strictly blocked.

### Permission Matrix

| Role | `provenance:read` | `provenance:verify` | `provenance:export` |
|---|:---:|:---:|:---:|
| **Owner** | Yes | Yes | Yes |
| **Admin** | Yes | Yes | Yes |
| **Reviewer** | Yes | Yes | Yes |
| **Analyst** | Yes | No | Yes |

*Note: Analysts possess read and export permissions, but cannot invoke verification because verification updates database status flags (e.g. marking records `integrity_failed` upon detected tampering).*

---

## 8. REST API Reference

| Method | Endpoint | Description | Required Permission |
|---|---|---|---|
| `GET` | `/api/v1/provenance` | List dataset provenances (search, filter, paginate) | `provenance:read` |
| `GET` | `/api/v1/provenance/{id}` | Retrieve provenance overview and metadata | `provenance:read` |
| `GET` | `/api/v1/provenance/{id}/versions` | List immutable versions for a dataset | `provenance:read` |
| `GET` | `/api/v1/provenance/{id}/versions/{v_id}` | Retrieve specific dataset version details | `provenance:read` |
| `GET` | `/api/v1/provenance/{id}/events` | List append-only event trail | `provenance:read` |
| `GET` | `/api/v1/provenance/{id}/lineage` | Lineage DAG (nodes, edges, timestamps, actors) | `provenance:read` |
| `POST` | `/api/v1/provenance/{id}/verify` | Trigger full cryptographic hash-chain verification | `provenance:verify` |
| `GET` | `/api/v1/provenance/{id}/verification` | Retrieve latest verification result | `provenance:read` |
| `GET` | `/api/v1/provenance/{id}/processing-history` | Execution snapshots (engine, detectors, thresholds) | `provenance:read` |
| `GET` | `/api/v1/provenance/{id}/export?format=json\|csv` | Formula-safe export of dataset provenance | `provenance:export` |
| `GET` | `/api/v1/provenance/{id}/report` | Human-readable Markdown audit report | `provenance:export` |

*Note on Registration*: Initial dataset provenance registration occurs deterministically during audit upload (`POST /api/v1/audits`). A standalone `POST /api/v1/provenance` registration endpoint is intentionally omitted to prevent creating orphaned provenance records detached from audit data and verification pipelines.

---

## 9. Verification & Acceptance Testing

The provenance subsystem is validated by automated test suites:
- `backend/tests/unit/test_provenance_hashing.py`: Validates byte-level SHA-256, canonicalization determinism, whitespace handling, Unicode normalization, and schema fingerprinting.
- `backend/tests/unit/test_provenance_chain.py`: Validates genesis event, sequence increments, chain verification, payload tampering detection, event deletion detection, and sequence gap detection.
- `backend/tests/integration/test_provenance_api.py`: Validates end-to-end API lifecycle, version listing, event listing, lineage graph generation, chain verification, and CSV/JSON export.
- `backend/tests/security/test_provenance_isolation.py`: Validates cross-tenant boundaries, ensuring Organization A cannot inspect, verify, or export Organization B's provenance records.
- `frontend/tests/Provenance.test.tsx`: Validates UI rendering, stat cards, tab transitions, verification triggers, and export actions.
