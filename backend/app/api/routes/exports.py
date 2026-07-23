from __future__ import annotations

import csv
import io
import json
import uuid
from typing import Literal

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import WorkspaceContext, get_current_user, require_role
from app.db.session import get_db
from app.models import (
    Annotation,
    Assignment,
    Dataset,
    Document,
    Project,
    Review,
    ReviewDecision,
    Role,
    User,
)
from app.services.audit import write_audit

router = APIRouter(prefix="/exports", tags=["exports"])


@router.get("/approved")
def export_approved_annotations(
    project_id: uuid.UUID,
    format: Literal["jsonl", "csv"] = "jsonl",
    ctx: WorkspaceContext = Depends(require_role(Role.MANAGER)),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> StreamingResponse:
    stmt = (
        select(Annotation, Document, Review)
        .join(Assignment, Annotation.assignment_id == Assignment.id)
        .join(Document, Assignment.document_id == Document.id)
        .join(Dataset, Document.dataset_id == Dataset.id)
        .join(Project, Dataset.project_id == Project.id)
        .join(Review, Review.annotation_id == Annotation.id)
        .where(
            Project.id == project_id,
            Project.workspace_id == ctx.workspace.id,
            Review.decision == ReviewDecision.APPROVED,
        )
        .order_by(Document.external_id, Annotation.version)
    )
    rows = db.execute(stmt).all()

    records = [
        {
            "document_id": str(document.id),
            "external_id": document.external_id,
            "filename": document.filename,
            "annotation_id": str(annotation.id),
            "annotation_version": annotation.version,
            "payload": annotation.payload,
            "quality_score": annotation.quality_score,
            "review_score": review.score,
            "reviewed_at": review.created_at.isoformat(),
        }
        for annotation, document, review in rows
    ]

    write_audit(
        db,
        action="export.generated",
        resource_type="project",
        resource_id=str(project_id),
        actor=user,
        workspace_id=ctx.workspace.id,
        details={"format": format, "records": len(records)},
    )
    db.commit()

    if format == "jsonl":
        payload = "".join(json.dumps(record, default=str) + "\n" for record in records)
        media_type = "application/x-ndjson"
        filename = f"approved-{project_id}.jsonl"
    else:
        buffer = io.StringIO()
        writer = csv.DictWriter(
            buffer,
            fieldnames=[
                "document_id",
                "external_id",
                "filename",
                "annotation_id",
                "annotation_version",
                "payload",
                "quality_score",
                "review_score",
                "reviewed_at",
            ],
        )
        writer.writeheader()
        for record in records:
            writer.writerow({**record, "payload": json.dumps(record["payload"], sort_keys=True)})
        payload = buffer.getvalue()
        media_type = "text/csv"
        filename = f"approved-{project_id}.csv"

    return StreamingResponse(
        iter([payload]),
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
