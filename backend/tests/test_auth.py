def test_register_success(client):
    payload = {
        "name": "Jane Doe",
        "email": "jane@mobiloitte.com",
        "password": "StrongPassword123!"
    }
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert data["user"]["email"] == "jane@mobiloitte.com"

def test_register_duplicate_email(client, test_user):
    payload = {
        "name": "Duplicate User",
        "email": test_user.email,
        "password": "Password123!"
    }
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 422

def test_login_success(client, test_user):
    payload = {
        "email": test_user.email,
        "password": "SecretPassword123!"
    }
    response = client.post("/auth/login", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data

def test_login_invalid_password(client, test_user):
    payload = {
        "email": test_user.email,
        "password": "WrongPassword999!"
    }
    response = client.post("/auth/login", json=payload)
    assert response.status_code == 401

def test_get_me(client, auth_headers, test_user):
    response = client.get("/auth/me", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == test_user.id
    assert data["email"] == test_user.email
