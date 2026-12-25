
import pytest


@pytest.fixture
def registered_user(client):
    payload = {
        "name": "Test User",
        "email": "test.user@example.com",
        "password": "TestPassword@123",
        "city": "Bengaluru",
        "address": "Test Address",
        "diet": "veg",
        "allergens": ["peanut"],
        "budget": 500,
    }
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 201
    return payload


def test_register_user(client, registered_user):
    response = client.post(
        "/api/auth/login",
        json={
            "email": registered_user["email"],
            "password": registered_user["password"],
        },
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"


def test_login_success(client, registered_user):
    response = client.post(
        "/api/auth/login",
        json={
            "email": registered_user["email"],
            "password": registered_user["password"],
        },
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_wrong_password(client, registered_user):
    response = client.post(
        "/api/auth/login",
        json={
            "email": registered_user["email"],
            "password": "WrongPassword@123",
        },
    )
    assert response.status_code == 401


def test_duplicate_registration(client, registered_user):
    response = client.post(
        "/api/auth/register",
        json=registered_user,
    )
    assert response.status_code == 409


def test_eval_token_generation(client):
    response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": ["peanut"],
            "city": "Bengaluru",
            "budget": 500,
        },
    )
    assert response.status_code == 200
    assert "token" in response.json()


def test_authenticated_profile(client, registered_user):
    login = client.post(
        "/api/auth/login",
        json={
            "email": registered_user["email"],
            "password": registered_user["password"],
        },
    )
    token = login.json()["access_token"]

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["diet"] == "veg"
    assert response.json()["allergens"] == ["peanut"]
    assert response.json()["city"] == "Bengaluru"


def test_invalid_token_rejected(client):
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )
    assert response.status_code == 401
