import pyotp
from app.modules.users.models import User
from app.core.security import hash_password
from app.modules.auth.two_factor_service import setup_2fa, enable_2fa


def test_mfa_requires_password_challenge_and_rejects_replay(client, db):
    user = User(email="mfa-first@example.test", first_name="Synthetic",
                last_name="User", role="SUPER_ADMIN", is_active=True,
                password_hash=hash_password("SyntheticPassword123!"))
    db.add(user)
    db.commit()
    uid = user.id
    setup = setup_2fa(db, uid)
    code = pyotp.TOTP(setup["secret"]).now()
    assert enable_2fa(db, uid, code)[0]
    body = {"user_id": uid, "code": code}
    assert client.post("/api/v1/auth/2fa/challenge", json=body).status_code == 401
    login = client.post("/api/v1/auth/login", json={"email": user.email,
                       "password": "SyntheticPassword123!"})
    assert login.status_code == 200, login.text
    challenge = login.json()["challenge_token"]
    assert "access_token" not in login.json()
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {challenge}"}).status_code == 401
    body["challenge_token"] = challenge
    body["code"] = pyotp.TOTP(setup["secret"]).now()
    response = client.post("/api/v1/auth/2fa/challenge", json=body)
    assert response.status_code == 200, response.text
    assert response.json()["access_token"]
    assert client.post("/api/v1/auth/2fa/challenge", json=body).status_code == 401
