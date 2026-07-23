from __future__ import annotations

import uuid
from datetime import UTC, datetime
from app.core.logging import get_logger
from app.db.session import SessionLocal
from app.models import Document, DocumentStatus, JobStatus, ProcessingJob
from app.services.processing import extract_content
from app.services.storage import storage
from app.workers.celery_app import celery

log = get_logger("worker")


@celery.task(bind=True, autoretry_for=(OSError,), retry_backoff=True, retry_jitter=True, max_retries=4)
def process_document(self, job_id: str) -> dict[str, object]:
    db = SessionLocal()
    job = db.get(ProcessingJob, uuid.UUID(job_id))
    if not job:
        db.close()
        return {"status": "missing"}
    document = db.get(Document, job.document_id)
    if not document:
        job.status = JobStatus.FAILED
        job.error_message = "Document not found"
        db.commit(); db.close()
        return {"status": "failed"}
    if job.status == JobStatus.SUCCEEDED and document.status == DocumentStatus.READY:
        db.close()
        return {"status": "already-complete", "document_id": str(document.id)}
    try:
        job.status = JobStatus.RUNNING
        job.started_at = datetime.now(UTC)
        job.attempts += 1
        job.progress = 10
        document.status = DocumentStatus.PROCESSING
        db.commit()

        data = storage.get_bytes(document.object_key)
        job.progress = 35
        db.commit()
        result = extract_content(data, document.content_type)
        job.progress = 85
        document.extracted_text = result.text
        document.page_count = result.page_count
        document.confidence = result.confidence
        document.metadata_json = {**document.metadata_json, "extraction_method": result.method}
        document.status = DocumentStatus.READY
        document.error_message = None
        job.status = JobStatus.SUCCEEDED
        job.progress = 100
        job.finished_at = datetime.now(UTC)
        job.result = {"characters": len(result.text), "pages": result.page_count, "method": result.method}
        db.commit()
        log.info("document_processed", document_id=str(document.id), job_id=job_id)
        return {"status": "succeeded", "document_id": str(document.id)}
    except Exception as exc:
        db.rollback()
        job = db.get(ProcessingJob, uuid.UUID(job_id))
        document = db.get(Document, job.document_id) if job else None
        if job:
            job.status = JobStatus.FAILED
            job.error_message = str(exc)[:2000]
            job.finished_at = datetime.now(UTC)
        if document:
            document.status = DocumentStatus.FAILED
            document.error_message = str(exc)[:2000]
        db.commit()
        log.exception("document_processing_failed", job_id=job_id)
        raise
    finally:
        db.close()
