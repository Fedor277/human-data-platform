import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import WorkspaceContext, get_workspace_context, require_role
from app.db.session import get_db
from app.models import Dataset, Project, Role, User
from app.schemas import DatasetCreate, DatasetRead, ProjectCreate, ProjectRead
from app.api.deps import get_current_user
from app.services.audit import write_audit

router = APIRouter(prefix="/projects", tags=["projects"])


def get_project_or_404(db: Session, project_id: uuid.UUID, workspace_id: uuid.UUID) -> Project:
    project = db.scalar(select(Project).where(Project.id == project_id, Project.workspace_id == workspace_id))
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("", response_model=list[ProjectRead])
def list_projects(ctx: WorkspaceContext = Depends(get_workspace_context), db: Session = Depends(get_db)) -> list[Project]:
    return list(db.scalars(select(Project).where(Project.workspace_id == ctx.workspace.id).order_by(Project.created_at.desc())))


@router.post("", response_model=ProjectRead, status_code=201)
def create_project(payload: ProjectCreate, ctx: WorkspaceContext = Depends(require_role(Role.MANAGER)), db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> Project:
    project = Project(workspace_id=ctx.workspace.id, **payload.model_dump())
    db.add(project); db.flush()
    write_audit(db, action="project.created", resource_type="project", resource_id=str(project.id), actor=user, workspace_id=ctx.workspace.id)
    db.commit(); db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(project_id: uuid.UUID, ctx: WorkspaceContext = Depends(get_workspace_context), db: Session = Depends(get_db)) -> Project:
    return get_project_or_404(db, project_id, ctx.workspace.id)


@router.post("/{project_id}/datasets", response_model=DatasetRead, status_code=201)
def create_dataset(project_id: uuid.UUID, payload: DatasetCreate, ctx: WorkspaceContext = Depends(require_role(Role.MANAGER)), db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> Dataset:
    project = get_project_or_404(db, project_id, ctx.workspace.id)
    latest = db.scalar(select(func.max(Dataset.version)).where(Dataset.project_id == project.id)) or 0
    dataset = Dataset(project_id=project.id, name=payload.name, description=payload.description, metadata_json=payload.metadata, version=latest + 1)
    db.add(dataset); db.flush()
    write_audit(db, action="dataset.created", resource_type="dataset", resource_id=str(dataset.id), actor=user, workspace_id=ctx.workspace.id, details={"version": dataset.version})
    db.commit(); db.refresh(dataset)
    return dataset


@router.get("/{project_id}/datasets", response_model=list[DatasetRead])
def list_datasets(project_id: uuid.UUID, ctx: WorkspaceContext = Depends(get_workspace_context), db: Session = Depends(get_db)) -> list[Dataset]:
    project = get_project_or_404(db, project_id, ctx.workspace.id)
    return list(db.scalars(select(Dataset).where(Dataset.project_id == project.id).order_by(Dataset.version.desc())))
