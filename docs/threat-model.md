# Threat model

## Assets

Source documents, extracted text, annotations, reviewer decisions, user identities, object-store credentials, signing keys, exports, and audit history.

## Primary threats and controls

### Cross-tenant data access

Every scoped endpoint resolves a membership using the authenticated user and `X-Workspace-ID`. Object queries join through dataset and project ownership. Object keys include workspace identifiers but key naming is not treated as authorization.

### Credential and token compromise

Passwords are bcrypt-hashed. JWTs expire. Production should use asymmetric signing keys, rotation, OIDC/SAML, MFA, device/session revocation, and secure HTTP-only cookies or a BFF pattern rather than browser local storage.

### Malicious uploads

The demo enforces MIME allowlists, size limits, filename normalization, and checksum deduplication. Production must add malware scanning, content sniffing, decompression limits, PDF sandboxing, image bomb protection, and quarantine buckets.

### Queue abuse and duplicate processing

Jobs retain stable database identifiers, state, attempts, and terminal errors. Workers return early for already completed jobs. Production should add idempotency keys to all ingestion commands and rate limits per workspace.

### Unauthorized object access

The bucket is private. APIs return short-lived signed URLs only after tenant checks. Production should use scoped IAM roles, KMS encryption, bucket policies, object lock where required, and access-log review.

### Annotation tampering

Annotations are append-only versions with optimistic concurrency. Reviews are separate records. Audit events record sensitive mutations. Production should prevent updates/deletes to audit tables at the application role level and ship logs to immutable storage.

### PII leakage

The demo includes a PII flag in schemas. Production should add automated detection, redaction derivatives, least-privilege views, field-level export policy, regional residency controls, retention enforcement, and privacy-request workflows.
