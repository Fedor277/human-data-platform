from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import Membership, Role, User, Workspace

bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class WorkspaceContext:
    workspace: Workspace
    membership: Membership


ROLE_WEIGHT = {
    Role.VIEWER: 10,
    Role.ANNOTATOR: 20,
    Role.REVIEWER: 30,
    Role.MANAGER: 40,
    Role.ADMIN: 50,
    Role.OWNER: 60,
}


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = uuid.UUID(str(payload["sub"]))
    except (ValueError, KeyError) as exc:
        raise HTTPException(status_code=401, detail="Invalid access token") from exc
    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Inactive or missing user")
    return user


def get_workspace_context(
    x_workspace_id: str = Header(..., alias="X-Workspace-ID"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkspaceContext:
    try:
        workspace_id = uuid.UUID(x_workspace_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid X-Workspace-ID") from exc
    stmt = (
        select(Membership)
        .join(Workspace)
        .where(Membership.workspace_id == workspace_id, Membership.user_id == user.id, Workspace.is_active.is_(True))
    )
    membership = db.scalar(stmt)
    if not membership and not user.is_superuser:
        raise HTTPException(status_code=403, detail="No access to this workspace")
    workspace = db.get(Workspace, workspace_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    if membership is None:
        membership = Membership(workspace_id=workspace.id, user_id=user.id, role=Role.OWNER)
    return WorkspaceContext(workspace=workspace, membership=membership)


def require_role(minimum: Role) -> Callable[[WorkspaceContext], WorkspaceContext]:
    def dependency(ctx: WorkspaceContext = Depends(get_workspace_context)) -> WorkspaceContext:
        if ROLE_WEIGHT[ctx.membership.role] < ROLE_WEIGHT[minimum]:
            raise HTTPException(status_code=403, detail=f"Requires {minimum.value} role or higher")
        return ctx
    return dependency
