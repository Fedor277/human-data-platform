from tests.factories import create_user_workspace


def test_login_returns_token(client, db):
    create_user_workspace(db)
    response = client.post("/api/v1/auth/login", json={"email": "owner@test.com", "password": "ChangeMe123!"})
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_login_rejects_bad_password(client, db):
    create_user_workspace(db)
    response = client.post("/api/v1/auth/login", json={"email": "owner@test.com", "password": "wrong-pass"})
    assert response.status_code == 401
