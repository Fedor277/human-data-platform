from __future__ import annotations

import uuid
from datetime import UTC, datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import WorkspaceContext, get_current_user, get_workspace_context, require_role
from app.db.session import get_db
from app.models import (
    Annotation, Assignment, AssignmentStatus, Dataset, Document, Project, Review,
    ReviewDecision, Role, User,
)
from app.schemas import AnnotationCreate, AnnotationRead, AssignmentCreate, AssignmentRead, ReviewCreate, ReviewRead
from app.services.audit import write_audit
from app.services.quality import calculate_quality_score, validate_annotation

router = APIRouter(prefix="/annotations", tags=["annotations"])


def _assignment_for_workspace(db: Session, assignment_id: uuid.UUID, workspace_id: uuid.UUID) -> Assignment:
    stmt = (
        select(Assignment)
        .join(Document)
        .join(Dataset)
        .join(Project)
        .where(Assignment.id == assignment_id, Project.workspace_id == workspace_id)
    )
    assignment = db.scalar(stmt)
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return assignment


def _annotation_for_workspace(db: Session, annotation_id: uuid.UUID, workspace_id: uuid.UUID) -> Annotation:
    stmt = (
        select(Annotation)
        .join(Assignment)
        .join(Document)
        .join(Dataset)
        .join(Project)
        .where(Annotation.id == annotation_id, Project.workspace_id == workspace_id)
    )
    annotation = db.scalar(stmt)
    if not annotation:
        raise HTTPException(status_code=404, detail="Annotation not found")
    return annotation


@router.post("/assignments", response_model=AssignmentRead, status_code=201)
def create_assignment(payload: AssignmentCreate, ctx: WorkspaceContext = Depends(require_role(Role.MANAGER)), db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> Assignment:
    stmt = select(Document).join(Dataset).join(Project).where(Document.id == payload.document_id, Project.workspace_id == ctx.workspace.id)
    if not db.scalar(stmt):
        raise HTTPException(status_code=404, detail="Document not found")
    existing = db.scalar(select(Assignment).where(Assignment.document_id == payload.document_id, Assignment.assignee_id == payload.assignee_id))
    if existing:
        raise HTTPException(status_code=409, detail="Assignment already exists")
    assignment = Assignment(**payload.model_dump())
    db.add(assignment); db.flush()
    write_audit(db, action="assignment.created", resource_type="assignment", resource_id=str(assignment.id), actor=user, workspace_id=ctx.workspace.id)
    db.commit(); db.refresh(assignment)
    return assignment


@router.get("/assignments/my", response_model=list[AssignmentRead])
def my_assignments(status_filter: AssignmentStatus | None = None, ctx: WorkspaceContext = Depends(get_workspace_context), db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[Assignment]:
    stmt = select(Assignment).join(Document).join(Dataset).join(Project).where(Assignment.assignee_id == user.id, Project.workspace_id == ctx.workspace.id)
    if status_filter:
        stmt = stmt.where(Assignment.status == status_filter)
    return list(db.scalars(stmt.order_by(Assignment.priority.desc(), Assignment.created_at)))


@router.post("/assignments/{assignment_id}", response_model=AnnotationRead, status_code=201)
def save_annotation(assignment_id: uuid.UUID, payload: AnnotationCreate, ctx: WorkspaceContext = Depends(require_role(Role.ANNOTATOR)), db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> Annotation:
    assignment = _assignment_for_workspace(db, assignment_id, ctx.workspace.id)
    if assignment.assignee_id != user.id and ctx.membership.role not in {Role.OWNER, Role.ADMIN, Role.MANAGER}:
        raise HTTPException(status_code=403, detail="Assignment belongs to another user")
    project = assignment.document.dataset.project
    latest_version = db.scalar(select(func.max(Annotation.version)).where(Annotation.assignment_id == assignment.id)) or 0
    if payload.expected_version != latest_version:
        raise HTTPException(status_code=409, detail={"message": "Annotation version conflict", "current_version": latest_version})
    errors = validate_annotation(payload.payload, project.annotation_schema)
    if errors:
        raise HTTPException(status_code=422, detail=errors)
    annotation = Annotation(
        assignment_id=assignment.id,
        author_id=user.id,
        version=latest_version + 1,
        payload=payload.payload,
        quality_score=calculate_quality_score(payload.payload, project.annotation_schema),
        is_submitted=payload.submit,
        submitted_at=datetime.now(UTC) if payload.submit else None,
    )
    assignment.status = AssignmentStatus.SUBMITTED if payload.submit else AssignmentStatus.IN_PROGRESS
    db.add(annotation); db.flush()
    write_audit(db, action="annotation.submitted" if payload.submit else "annotation.saved", resource_type="annotation", resource_id=str(annotation.id), actor=user, workspace_id=ctx.workspace.id, details={"version": annotation.version})
    db.commit(); db.refresh(annotation)
    return annotation


@router.get("/assignments/{assignment_id}/versions", response_model=list[AnnotationRead])
def annotation_versions(assignment_id: uuid.UUID, ctx: WorkspaceContext = Depends(get_workspace_context), db: Session = Depends(get_db)) -> list[Annotation]:
    assignment = _assignment_for_workspace(db, assignment_id, ctx.workspace.id)
    return list(db.scalars(select(Annotation).where(Annotation.assignment_id == assignment.id).order_by(Annotation.version.desc())))


@router.post("/{annotation_id}/reviews", response_model=ReviewRead, status_code=201)
def review_annotation(annotation_id: uuid.UUID, payload: ReviewCreate, ctx: WorkspaceContext = Depends(require_role(Role.REVIEWER)), db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> Review:
    annotation = _annotation_for_workspace(db, annotation_id, ctx.workspace.id)
    if not annotation.is_submitted:
        raise HTTPException(status_code=409, detail="Only submitted annotations can be reviewed")
    existing = db.scalar(select(Review).where(Review.annotation_id == annotation.id, Review.reviewer_id == user.id))
    if existing:
        raise HTTPException(status_code=409, detail="Reviewer has already reviewed this annotation")
    review = Review(annotation_id=annotation.id, reviewer_id=user.id, **payload.model_dump())
    db.add(review)
    assignment = annotation.assignment
    if payload.decision == ReviewDecision.APPROVED:
        assignment.status = AssignmentStatus.REVIEWED
    elif payload.decision in {ReviewDecision.REJECTED, ReviewDecision.CHANGES_REQUESTED}:
        assignment.status = AssignmentStatus.IN_PROGRESS
    write_audit(db, action="annotation.reviewed", resource_type="annotation", resource_id=str(annotation.id), actor=user, workspace_id=ctx.workspace.id, details={"decision": payload.decision.value, "score": payload.score})
    db.commit(); db.refresh(review)
    return review
