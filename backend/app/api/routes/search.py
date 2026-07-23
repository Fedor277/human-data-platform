from __future__ import annotations

import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, literal_column, select
from sqlalchemy.orm import Session
from app.api.deps import WorkspaceContext, get_workspace_context
from app.db.session import get_db
from app.models import Dataset, Document, Project
from app.schemas import DocumentRead, SearchHit

router = APIRouter(prefix="/search", tags=["search"])


@router.get("", response_model=list[SearchHit])
def search_documents(
    q: str = Query(min_length=2, max_length=200),
    project_id: uuid.UUID | None = None,
    dataset_id: uuid.UUID | None = None,
    limit: int = Query(default=25, ge=1, le=100),
    ctx: WorkspaceContext = Depends(get_workspace_context),
    db: Session = Depends(get_db),
) -> list[SearchHit]:
    vector = literal_column("documents.search_vector")
    query = func.websearch_to_tsquery("english", q)
    rank = func.ts_rank_cd(vector, query).label("rank")
    snippet = func.ts_headline(
        "english", Document.extracted_text, query, "MaxWords=28, MinWords=8"
    ).label("snippet")
    stmt = (
        select(Document, rank, snippet)
        .join(Dataset)
        .join(Project)
        .where(Project.workspace_id == ctx.workspace.id, vector.op("@@")(query))
    )
    if project_id:
        stmt = stmt.where(Project.id == project_id)
    if dataset_id:
        stmt = stmt.where(Dataset.id == dataset_id)
    rows = db.execute(stmt.order_by(rank.desc(), Document.created_at.desc()).limit(limit)).all()
    return [SearchHit(document=DocumentRead.model_validate(doc), rank=float(score or 0), snippet=text or "") for doc, score, text in rows]
