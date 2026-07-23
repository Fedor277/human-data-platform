from app.core.security import get_password_hash
from app.models import Membership, Role, User, Workspace


def create_user_workspace(db, role: Role = Role.OWNER):
    user = User(email=f"{role.value}@test.com", full_name="Test User", password_hash=get_password_hash("ChangeMe123!"), is_superuser=False)
    workspace = Workspace(name="Test Workspace", slug=f"test-{role.value}")
    db.add_all([user, workspace]); db.flush()
    db.add(Membership(workspace_id=workspace.id, user_id=user.id, role=role)); db.commit()
    return user, workspace
