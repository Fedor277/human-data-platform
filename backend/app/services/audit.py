from typing import Any
from sqlalchemy.orm import Session
from app.models import AuditEvent, User


def write_audit(
    db: Session,
    *,
    action: str,
    resource_type: str,
    resource_id: str | None,
    actor: User | None,
    workspace_id: object | None,
    details: dict[str, Any] | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AuditEvent:
    event = AuditEvent(
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        actor_id=actor.id if actor else None,
        workspace_id=workspace_id,
        details=details or {},
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(event)
    return event
