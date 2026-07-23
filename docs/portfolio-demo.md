# Portfolio demonstration guide

## Two-minute explanation

> This is a multi-tenant human-data operations platform. Raw PDFs, scans, images, and text enter through a controlled ingestion API, are stored privately in S3-compatible storage, and are processed asynchronously by retry-safe Celery workers. Native PDF text is extracted first and scanned pages fall back to OCR. PostgreSQL stores governed dataset versions, assignments, append-only annotation versions, independent reviews, audit events, and a generated full-text search vector. The Next.js console exposes the operational workflow for owners, managers, annotators, reviewers, and viewers.

## Senior-engineering decisions to discuss

- Tenant access is proven through relational joins, not trusted object identifiers.
- Human labels are versioned with optimistic concurrency rather than overwritten.
- Reviews are separate records so disagreement and adjudication remain measurable.
- PostgreSQL is the system of record; Redis is replaceable queue infrastructure.
- Object access uses short-lived signed URLs after authorization.
- Workers are idempotent and retain progress, attempts, results, and terminal errors.
- The search index is a stored generated `tsvector` with a GIN index.
- Audit records are committed with the mutation they describe.
- The repository includes health probes, metrics, tests, CI, release images, Docker Compose, Kubernetes examples, a threat model, and a runbook.

## Suggested live demo

1. Sign in as the owner.
2. Show workspace metrics and processing queues.
3. Create a project and discuss the JSON annotation schema.
4. Upload a text file or PDF into a dataset.
5. Queue processing and inspect the job state.
6. Search extracted content.
7. Open the annotation workspace and submit labels.
8. Switch to review and approve or request changes.
9. Export approved records as JSONL or CSV.
10. Show audit events and explain tenant isolation.

## Discussion prompts

- How would you introduce SAML/OIDC and enterprise SCIM provisioning?
- When would PostgreSQL search stop being sufficient?
- How would you measure inter-annotator agreement for different schema types?
- How would you isolate regulated customer data by region?
- How would you split OCR, classification, and export workers into independent autoscaling pools?
