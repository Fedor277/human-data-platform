# Human Data Platform

A production-style, multi-tenant platform for collecting, processing, searching, annotating, reviewing, and exporting human-generated data. It is intentionally designed as a senior-engineering portfolio project rather than a toy CRUD demo.

## What it demonstrates

- **FastAPI** service with typed APIs, dependency-injected authorization, JWT authentication, audit logging, health probes, pagination, and OpenAPI docs.
- **Next.js / React** operations console for ingestion, project management, annotation, review, search, queue monitoring, and administration.
- **PostgreSQL** relational model with workspace isolation, role-based access control, full-text search, constraints, indexes, and Alembic migrations.
- **S3-compatible storage** through MinIO locally and AWS S3-compatible APIs in production.
- **OCR and PDF processing** using PyMuPDF, pypdf, Pillow, and Tesseract.
- **Queues** with Celery and Redis, idempotent processing jobs, retries, dead-letter-style failure records, and progress tracking.
- **Human-in-the-loop workflow** with assignments, annotation versions, reviewer decisions, disagreements, quality scores, and exports.
- **Security and operations** with RBAC, tenant boundaries, signed object URLs, immutable audit records, structured logs, Docker, tests, and CI/CD.
- **Large demo corpus** with 500+ synthetic documents and 1,200+ annotation examples.

## Architecture

```mermaid
flowchart LR
  U[Annotators / Reviewers / Admins] --> W[Next.js Web Console]
  W -->|JWT + REST| A[FastAPI API]
  A --> P[(PostgreSQL)]
  A --> S[(S3 / MinIO)]
  A --> R[(Redis)]
  R --> C[Celery Workers]
  C --> S
  C --> O[PDF + OCR Pipeline]
  C --> P
  A --> FTS[PostgreSQL Full-Text Search]
```

## Quick start

```bash
cp .env.example .env
docker compose up --build
```

Then open:

- Web console: `http://localhost:3000`
- API docs: `http://localhost:8000/docs`
- MinIO console: `http://localhost:9001`

Demo credentials after automatic seed:

| Role | Email | Password |
|---|---|---|
| Owner | owner@example.com | `ChangeMe123!` |
| Admin | admin@example.com | `ChangeMe123!` |
| Manager | manager@example.com | `ChangeMe123!` |
| Annotator | annotator@example.com | `ChangeMe123!` |
| Reviewer | reviewer@example.com | `ChangeMe123!` |
| Viewer | viewer@example.com | `ChangeMe123!` |

## Main workflows

1. Create a workspace and project.
2. Define an annotation schema.
3. Upload PDF/image/text files directly or request presigned upload URLs.
4. Queue extraction and OCR jobs.
5. Search extracted content and metadata.
6. Assign documents to annotators.
7. Submit annotations with optimistic version checks.
8. Review, approve, reject, or request changes.
9. Inspect quality metrics and disagreement rates.
10. Export approved data as JSONL or CSV.

## Repository map

```text
backend/              FastAPI service, workers, migrations, tests
frontend/             Next.js App Router application and component tests
docs/                 Architecture, data model, RBAC, threat model, runbook
examples/             API examples, annotation schemas, generated demo corpus
scripts/              Demo corpus generator and verification scripts
.github/workflows/    CI pipeline
```

## Production notes

This repository is production-shaped but still a demonstration. For a real deployment, replace local credentials, use a managed PostgreSQL/Redis/object store, terminate TLS at a trusted ingress, rotate signing keys, centralize secrets, enable malware scanning, configure autoscaling, and integrate enterprise identity through OIDC/SAML.

See `docs/architecture.md`, `docs/threat-model.md`, and `docs/runbook.md` for deeper implementation details. Windows users can follow `docs/windows-quickstart.md`; `docs/portfolio-demo.md` provides an interview walkthrough.
