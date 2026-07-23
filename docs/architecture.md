# Architecture

## Design goals

The platform is designed around five non-negotiable properties: tenant isolation, traceable human decisions, retry-safe asynchronous processing, private object storage, and measurable data quality.

## Service topology

```mermaid
flowchart TB
  Browser[Next.js operations console] -->|JWT / REST| API[FastAPI API]
  API --> Auth[RBAC dependency layer]
  Auth --> PG[(PostgreSQL)]
  API --> S3[(S3-compatible object storage)]
  API --> Redis[(Redis broker/result backend)]
  Redis --> Workers[Celery document workers]
  Workers --> Extract[Native PDF extraction]
  Workers --> OCR[Tesseract OCR fallback]
  Extract --> PG
  OCR --> PG
  API --> Search[PostgreSQL full-text search]
  Search --> PG
  API --> Metrics[Prometheus metrics]
```

## Request path

1. The web client authenticates and stores a short-lived JWT.
2. Every workspace-scoped request includes `X-Workspace-ID`.
3. A FastAPI dependency validates the token, loads the user, resolves membership, and enforces the minimum role.
4. Endpoint queries join through project ownership to prevent cross-workspace object access.
5. Mutating actions append an audit event within the same database transaction.

## Ingestion path

1. The caller requests a presigned PUT or uploads through the API.
2. The API validates MIME type and size, computes or receives a SHA-256 checksum, and rejects duplicates per dataset.
3. The object is stored beneath a workspace/dataset/document key hierarchy.
4. A processing job is created and sent to the `documents` queue.
5. The worker extracts native PDF text first. Sparse PDFs are rendered and OCR'd page by page.
6. Extracted text, method, page count, confidence, job status, and errors are persisted.
7. PostgreSQL full-text search indexes the resulting record at query time in this demo. A production deployment should use a generated `tsvector` column with a GIN index.

## Annotation consistency

Annotations are append-only versions. The client sends `expected_version`; a stale write receives HTTP 409 rather than overwriting another annotator's work. Reviewer decisions are separate records and preserve disagreement history.

## Scaling model

- Scale API replicas horizontally behind a load balancer.
- Scale Celery worker pools by queue: OCR can use CPU-optimized nodes while exports use memory-optimized nodes.
- Move Redis and PostgreSQL to managed high-availability services.
- Use object-store lifecycle rules for source, derivative, and export retention.
- Add a generated `tsvector` plus GIN index, or swap the search adapter for OpenSearch when corpus/query requirements justify it.
- Partition audit and document tables by time or workspace at high volume.
