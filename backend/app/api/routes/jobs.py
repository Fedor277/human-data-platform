import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import WorkspaceContext, get_workspace_context, require_role
from app.db.session import get_db
from app.models import Dataset, Document, JobStatus, ProcessingJob, Project, Role
from app.schemas import JobRead
from app.workers.tasks import process_document

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=list[JobRead])
def list_jobs(status_filter: JobStatus | None = None, limit: int = 100, ctx: WorkspaceContext = Depends(get_workspace_context), db: Session = Depends(get_db)) -> list[ProcessingJob]:
    stmt = select(ProcessingJob).join(Document).join(Dataset).join(Project).where(Project.workspace_id == ctx.workspace.id)
    if status_filter:
        stmt = stmt.where(ProcessingJob.status == status_filter)
    return list(db.scalars(stmt.order_by(ProcessingJob.created_at.desc()).limit(min(max(limit, 1), 200))))


@router.post("/{job_id}/retry", response_model=JobRead, status_code=202)
def retry_job(job_id: uuid.UUID, ctx: WorkspaceContext = Depends(require_role(Role.MANAGER)), db: Session = Depends(get_db)) -> ProcessingJob:
    stmt = select(ProcessingJob).join(Document).join(Dataset).join(Project).where(ProcessingJob.id == job_id, Project.workspace_id == ctx.workspace.id)
    job = db.scalar(stmt)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status not in {JobStatus.FAILED, JobStatus.CANCELLED}:
        raise HTTPException(status_code=409, detail="Only failed or cancelled jobs can be retried")
    job.status = JobStatus.PENDING
    job.progress = 0
    job.error_message = None
    task = process_document.delay(str(job.id))
    job.celery_task_id = task.id
    db.commit(); db.refresh(job)
    return job
