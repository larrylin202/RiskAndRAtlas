import uuid
import pytest

from app.extensions import db
from app.models import Account

# These tests use the configured database (accounts hold JSONB, so SQLite won't do).
# Every account they create has a "pytest-" username and is deleted afterwards.


@pytest.fixture
def username(app):
    name = f"pytest-{uuid.uuid4().hex[:8]}"
    yield name
    with app.app_context():
        Account.query.filter(Account.username.like("pytest-%")).delete(synchronize_session=False)
        db.session.commit()


def signup(client, username, password="correct horse", email=None):
    email = email or f"{username}@example.com"
    return client.post("/api/account/signup", json={"username": username, "email": email, "password": password})


def auth(res):
    return {"Authorization": f"Bearer {res.get_json()['token']}"}


def test_signup_hashes_password_and_signin_works(client, app, username):
    res = signup(client, username)
    assert res.status_code == 201 and res.get_json()["username"] == username
    with app.app_context():
        stored = db.session.get(Account, username).password
    assert stored != "correct horse" and ":" in stored  # werkzeug hash format

    assert client.post("/api/account/signin", json={"username": username.upper(), "password": "correct horse"}).status_code == 200
    by_email = client.post("/api/account/signin", json={"username": f"{username}@EXAMPLE.com", "password": "correct horse"})
    assert by_email.status_code == 200 and by_email.get_json()["username"] == username
    assert client.post("/api/account/signin", json={"username": f"{username}@example.com", "password": "wrong password"}).status_code == 401
    assert client.post("/api/account/signin", json={"username": username, "password": "wrong password"}).status_code == 401
    assert client.post("/api/account/signin", json={"username": "pytest-nobody", "password": "x"}).status_code == 401


def test_signup_validation(client, username):
    assert signup(client, username, "short").status_code == 400
    assert signup(client, "ab").status_code == 400
    assert signup(client, "pytest-a@b.com").status_code == 400  # "@" would make a username look like an email
    assert client.post("/api/account/signup", json={"username": 5, "password": "correct horse"}).status_code == 400
    assert signup(client, username, email="not-an-email").status_code == 400
    assert client.post("/api/account/signup", json={"username": username, "password": "correct horse"}).status_code == 400  # no email
    assert signup(client, username).status_code == 201
    assert signup(client, username, email="other@example.com").status_code == 409


def test_signup_rejects_an_email_already_in_use(client, username):
    email = f"{username}@example.com"
    assert signup(client, username, email=email).status_code == 201
    res = signup(client, f"{username}-b", email=email.upper())  # emails compare case-insensitively
    assert res.status_code == 409 and "email" in res.get_json()["error"]


def test_locations_need_a_valid_token(client, username):
    assert client.get("/api/account/locations").status_code == 401
    assert client.get("/api/account/locations", headers={"Authorization": "Bearer junk"}).status_code == 401

    headers = auth(signup(client, username))
    assert client.get("/api/account/me", headers=headers).get_json() == {"username": username}
    assert client.put("/api/account/locations/Home", json={"lat": 33.87, "lon": -117.93}, headers=headers).status_code == 200
    assert client.put("/api/account/locations/Bad", json={"lat": 999, "lon": 0}, headers=headers).status_code == 400
    assert client.get("/api/account/locations", headers=headers).get_json() == {"Home": {"lat": 33.87, "lon": -117.93}}
    assert client.delete("/api/account/locations/Home", headers=headers).get_json() == {}
    assert client.delete("/api/account/locations/Home", headers=headers).status_code == 404
