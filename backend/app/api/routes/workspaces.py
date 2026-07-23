import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import WorkspaceContext, get_current_user, get_workspace_context, require_role
from app.db.session import get_db
from app.models import Membership, Role, User, Workspace
from app.schemas import MembershipRead, WorkspaceCreate, WorkspaceRead
from app.services.audit import write_audit

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.get("", response_model=list[WorkspaceRead])
def list_workspaces(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[Workspace]:
    stmt = select(Workspace).join(Membership).where(Membership.user_id == user.id).order_by(Workspace.name)
    return list(db.scalars(stmt))


@router.post("", response_model=WorkspaceRead, status_code=201)
def create_workspace(payload: WorkspaceCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Workspace:
    if db.scalar(select(Workspace).where(Workspace.slug == payload.slug)):
        raise HTTPException(status_code=409, detail="Workspace slug already exists")
    workspace = Workspace(name=payload.name, slug=payload.slug)
    db.add(workspace); db.flush()
    db.add(Membership(workspace_id=workspace.id, user_id=user.id, role=Role.OWNER))
    write_audit(db, action="workspace.created", resource_type="workspace", resource_id=str(workspace.id), actor=user, workspace_id=workspace.id)
    db.commit(); db.refresh(workspace)
    return workspace


@router.get("/current", response_model=WorkspaceRead)
def current_workspace(ctx: WorkspaceContext = Depends(get_workspace_context)) -> Workspace:
    return ctx.workspace


@router.get("/members", response_model=list[MembershipRead])
def list_members(ctx: WorkspaceContext = Depends(require_role(Role.MANAGER)), db: Session = Depends(get_db)) -> list[Membership]:
    return list(db.scalars(select(Membership).where(Membership.workspace_id == ctx.workspace.id)))


@router.put("/members/{user_id}/role", response_model=MembershipRead)
def update_member_role(user_id: uuid.UUID, role: Role, ctx: WorkspaceContext = Depends(require_role(Role.ADMIN)), db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> Membership:
    membership = db.scalar(select(Membership).where(Membership.workspace_id == ctx.workspace.id, Membership.user_id == user_id))
    if not membership:
        raise HTTPException(status_code=404, detail="Membership not found")
    if membership.role == Role.OWNER and role != Role.OWNER:
        owners = db.scalar(select(func.count()).select_from(Membership).where(Membership.workspace_id == ctx.workspace.id, Membership.role == Role.OWNER)) or 0
        if owners == 1:
            raise HTTPException(status_code=409, detail="Cannot demote the final owner")
    membership.role = role
    write_audit(db, action="membership.role_changed", resource_type="membership", resource_id=str(membership.id), actor=user, workspace_id=ctx.workspace.id, details={"role": role.value})
    db.commit(); db.refresh(membership)
    return membership
