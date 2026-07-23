from app.models import Role
from tests.factories import create_user_workspace


def auth_headers(client, email: str, workspace_id: object) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "ChangeMe123!"},
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}", "X-Workspace-ID": str(workspace_id)}


def test_owner_can_create_project(client, db):
    _, workspace = create_user_workspace(db, Role.OWNER)
    headers = auth_headers(client, "owner@test.com", workspace.id)
    response = client.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "name": "Evaluation corpus",
            "description": "Synthetic project",
            "instructions": "Apply the rubric.",
            "annotation_schema": {"fields": []},
            "quality_threshold": 0.9,
        },
    )
    assert response.status_code == 201
    assert response.json()["workspace_id"] == str(workspace.id)


def test_viewer_cannot_create_project(client, db):
    _, workspace = create_user_workspace(db, Role.VIEWER)
    headers = auth_headers(client, "viewer@test.com", workspace.id)
    response = client.post(
        "/api/v1/projects",
        headers=headers,
        json={"name": "Forbidden project", "annotation_schema": {}},
    )
    assert response.status_code == 403


def test_workspace_header_is_required(client, db):
    create_user_workspace(db, Role.OWNER)
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@test.com", "password": "ChangeMe123!"},
    )
    response = client.get(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    assert response.status_code == 422
