from fastapi import APIRouter, Depends
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session
from app.api.deps import WorkspaceContext, get_workspace_context
from app.db.session import get_db
from app.models import Annotation, Assignment, AssignmentStatus, Dataset, Document, DocumentStatus, JobStatus, ProcessingJob, Project, Review, ReviewDecision
from app.schemas import DashboardMetrics

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/metrics", response_model=DashboardMetrics)
def dashboard_metrics(ctx: WorkspaceContext = Depends(get_workspace_context), db: Session = Depends(get_db)) -> DashboardMetrics:
    workspace_id = ctx.workspace.id
    project_ids = select(Project.id).where(Project.workspace_id == workspace_id)
    dataset_ids = select(Dataset.id).where(Dataset.project_id.in_(project_ids))
    document_ids = select(Document.id).where(Document.dataset_id.in_(dataset_ids))
    assignment_ids = select(Assignment.id).where(Assignment.document_id.in_(document_ids))
    annotation_ids = select(Annotation.id).where(Annotation.assignment_id.in_(assignment_ids))
    projects = db.scalar(select(func.count()).select_from(Project).where(Project.workspace_id == workspace_id)) or 0
    datasets = db.scalar(select(func.count()).select_from(Dataset).where(Dataset.project_id.in_(project_ids))) or 0
    documents = db.scalar(select(func.count()).select_from(Document).where(Document.dataset_id.in_(dataset_ids))) or 0
    ready_documents = db.scalar(select(func.count()).select_from(Document).where(Document.dataset_id.in_(dataset_ids), Document.status == DocumentStatus.READY)) or 0
    queued_jobs = db.scalar(select(func.count()).select_from(ProcessingJob).where(ProcessingJob.document_id.in_(document_ids), ProcessingJob.status.in_([JobStatus.PENDING, JobStatus.RUNNING]))) or 0
    open_assignments = db.scalar(select(func.count()).select_from(Assignment).where(Assignment.document_id.in_(document_ids), Assignment.status.in_([AssignmentStatus.OPEN, AssignmentStatus.IN_PROGRESS]))) or 0
    submitted_annotations = db.scalar(select(func.count()).select_from(Annotation).where(Annotation.assignment_id.in_(assignment_ids), Annotation.is_submitted.is_(True))) or 0
    total_reviews = db.scalar(select(func.count()).select_from(Review).where(Review.annotation_id.in_(annotation_ids))) or 0
    approved_reviews = db.scalar(select(func.count()).select_from(Review).where(Review.annotation_id.in_(annotation_ids), Review.decision == ReviewDecision.APPROVED)) or 0
    approval_rate = round(approved_reviews / total_reviews, 4) if total_reviews else 0.0
    return DashboardMetrics(projects=projects, datasets=datasets, documents=documents, ready_documents=ready_documents, queued_jobs=queued_jobs, open_assignments=open_assignments, submitted_annotations=submitted_annotations, approval_rate=approval_rate)
