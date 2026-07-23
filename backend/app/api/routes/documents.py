from __future__ import annotations

import hashlib
import uuid
from pathlib import Path
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import WorkspaceContext, get_current_user, get_workspace_context, require_role
from app.core.config import settings
from app.db.session import get_db
from app.models import Dataset, Document, DocumentStatus, JobStatus, ProcessingJob, Project, Role, User
from app.schemas import DocumentDetail, DocumentRead, JobRead, Page, PresignedUploadRequest, PresignedUploadResponse
from app.services.audit import write_audit
from app.services.storage import storage
from app.workers.tasks import process_document

router = APIRouter(prefix="/documents", tags=["documents"])


def _dataset_for_workspace(db: Session, dataset_id: uuid.UUID, workspace_id: uuid.UUID) -> Dataset:
    stmt = select(Dataset).join(Project).where(Dataset.id == dataset_id, Project.workspace_id == workspace_id)
    dataset = db.scalar(stmt)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return dataset


def _document_for_workspace(db: Session, document_id: uuid.UUID, workspace_id: uuid.UUID) -> Document:
    stmt = select(Document).join(Dataset).join(Project).where(Document.id == document_id, Project.workspace_id == workspace_id)
    document = db.scalar(stmt)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


@router.get("", response_model=Page[DocumentRead])
def list_documents(dataset_id: uuid.UUID, page: int = 1, page_size: int = 25, status_filter: DocumentStatus | None = None, ctx: WorkspaceContext = Depends(get_workspace_context), db: Session = Depends(get_db)) -> Page[DocumentRead]:
    _dataset_for_workspace(db, dataset_id, ctx.workspace.id)
    page = max(page, 1); page_size = min(max(page_size, 1), 100)
    conditions = [Document.dataset_id == dataset_id]
    if status_filter:
        conditions.append(Document.status == status_filter)
    total = db.scalar(select(func.count()).select_from(Document).where(*conditions)) or 0
    items = list(db.scalars(select(Document).where(*conditions).order_by(Document.created_at.desc()).offset((page - 1) * page_size).limit(page_size)))
    return Page(items=[DocumentRead.model_validate(i) for i in items], total=total, page=page, page_size=page_size)


@router.post("/presign", response_model=PresignedUploadResponse, status_code=201)
def create_presigned_upload(dataset_id: uuid.UUID, payload: PresignedUploadRequest, ctx: WorkspaceContext = Depends(require_role(Role.ANNOTATOR)), db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> PresignedUploadResponse:
    dataset = _dataset_for_workspace(db, dataset_id, ctx.workspace.id)
    if payload.content_type not in settings.allowed_content_types:
        raise HTTPException(status_code=415, detail="Unsupported content type")
    if db.scalar(select(Document).where(Document.dataset_id == dataset.id, Document.checksum == payload.checksum)):
        raise HTTPException(status_code=409, detail="Duplicate document checksum")
    safe_name = Path(payload.filename).name.replace(" ", "_")
    document_id = uuid.uuid4()
    key = f"workspaces/{ctx.workspace.id}/datasets/{dataset.id}/{document_id}/{safe_name}"
    document = Document(
        id=document_id, dataset_id=dataset.id, external_id=payload.external_id, filename=safe_name,
        content_type=payload.content_type, size_bytes=payload.size_bytes, checksum=payload.checksum,
        object_key=key, metadata_json=payload.metadata,
    )
    db.add(document)
    write_audit(db, action="document.upload_requested", resource_type="document", resource_id=str(document.id), actor=user, workspace_id=ctx.workspace.id)
    db.commit(); db.refresh(document)
    signed = storage.presign_put(key, payload.content_type)
    return PresignedUploadResponse(document=DocumentRead.model_validate(document), upload_url=signed.url, upload_headers=signed.headers)


@router.post("/upload", response_model=DocumentRead, status_code=201)
async def upload_document(dataset_id: uuid.UUID, file: UploadFile = File(...), ctx: WorkspaceContext = Depends(require_role(Role.ANNOTATOR)), db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> Document:
    dataset = _dataset_for_workspace(db, dataset_id, ctx.workspace.id)
    content_type = file.content_type or "application/octet-stream"
    if content_type not in settings.allowed_content_types:
        raise HTTPException(status_code=415, detail="Unsupported content type")
    data = await file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="File is too large")
    checksum = hashlib.sha256(data).hexdigest()
    if db.scalar(select(Document).where(Document.dataset_id == dataset.id, Document.checksum == checksum)):
        raise HTTPException(status_code=409, detail="Duplicate document checksum")
    document_id = uuid.uuid4()
    safe_name = Path(file.filename or "upload.bin").name.replace(" ", "_")
    key = f"workspaces/{ctx.workspace.id}/datasets/{dataset.id}/{document_id}/{safe_name}"
    storage.put_bytes(key, data, content_type)
    document = Document(id=document_id, dataset_id=dataset.id, filename=safe_name, content_type=content_type, size_bytes=len(data), checksum=checksum, object_key=key)
    db.add(document); db.flush()
    write_audit(db, action="document.uploaded", resource_type="document", resource_id=str(document.id), actor=user, workspace_id=ctx.workspace.id)
    db.commit(); db.refresh(document)
    return document


@router.get("/{document_id}", response_model=DocumentDetail)
def get_document(document_id: uuid.UUID, ctx: WorkspaceContext = Depends(get_workspace_context), db: Session = Depends(get_db)) -> Document:
    return _document_for_workspace(db, document_id, ctx.workspace.id)


@router.get("/{document_id}/download-url")
def get_download_url(document_id: uuid.UUID, ctx: WorkspaceContext = Depends(get_workspace_context), db: Session = Depends(get_db)) -> dict[str, str]:
    document = _document_for_workspace(db, document_id, ctx.workspace.id)
    return {"url": storage.presign_get(document.object_key)}


@router.post("/{document_id}/process", response_model=JobRead, status_code=202)
def queue_processing(document_id: uuid.UUID, ctx: WorkspaceContext = Depends(require_role(Role.ANNOTATOR)), db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> ProcessingJob:
    document = _document_for_workspace(db, document_id, ctx.workspace.id)
    active = db.scalar(select(ProcessingJob).where(ProcessingJob.document_id == document.id, ProcessingJob.status.in_([JobStatus.PENDING, JobStatus.RUNNING])))
    if active:
        return active
    document.status = DocumentStatus.QUEUED
    job = ProcessingJob(document_id=document.id, kind="extract", status=JobStatus.PENDING)
    db.add(job); db.flush()
    task = process_document.delay(str(job.id))
    job.celery_task_id = task.id
    write_audit(db, action="document.processing_queued", resource_type="document", resource_id=str(document.id), actor=user, workspace_id=ctx.workspace.id, details={"job_id": str(job.id)})
    db.commit(); db.refresh(job)
    return job


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: uuid.UUID, ctx: WorkspaceContext = Depends(require_role(Role.MANAGER)), db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> None:
    document = _document_for_workspace(db, document_id, ctx.workspace.id)
    key = document.object_key
    write_audit(db, action="document.deleted", resource_type="document", resource_id=str(document.id), actor=user, workspace_id=ctx.workspace.id)
    db.delete(document); db.commit()
    storage.delete(key)
