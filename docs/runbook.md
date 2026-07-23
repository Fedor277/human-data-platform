# Operations runbook

## Healthy startup

1. PostgreSQL reports ready.
2. Redis responds to `PING`.
3. MinIO live health succeeds and the bucket initialization container exits successfully.
4. Alembic upgrades complete.
5. FastAPI `/health/live` and `/health/ready` return 200.
6. Celery workers subscribe to the `documents` queue.
7. Next.js starts and can authenticate against the API.

## Common incidents

### Jobs remain pending

- Check worker process health and queue subscription.
- Inspect Redis queue length.
- Confirm API and worker share broker URLs.
- Confirm the worker imports `app.workers.tasks`.
- Retry only after correcting the dependency failure.

### OCR failures spike

- Group failures by content type and error signature.
- Check page dimensions and corrupted-image rates.
- Cap rendered pixels and reject image bombs.
- Add a quarantine path and preserve the original object.
- Compare Tesseract language packs against the dataset language mix.

### Search returns no results

- Verify documents reached `ready` status and extracted text is non-empty.
- Confirm PostgreSQL is used; the production search query relies on `to_tsvector` and `websearch_to_tsquery`.
- Add a persisted generated search vector and GIN index for larger deployments.

### Object download fails

- Verify bucket, endpoint, region, credentials, and clock synchronization.
- Confirm the signed URL has not expired.
- Check that the key stored on the document exactly matches the object key.

## Backup and recovery

- Continuous PostgreSQL backups with point-in-time recovery.
- Versioned/object-locked source bucket when policy requires it.
- Redis is not the system of record; jobs can be reconstructed from PostgreSQL.
- Export encryption keys and JWT signing keys through the organization's secret-management backup process.

## Deployment checklist

- Replace all demo secrets and credentials.
- Disable API reload and Next.js development mode.
- Set trusted CORS origins.
- Configure TLS, CSP, HSTS, and secure cookies/BFF authentication.
- Enable database statement timeouts and connection limits.
- Set object lifecycle and retention policies.
- Add centralized tracing, logs, alerts, and SLO dashboards.
