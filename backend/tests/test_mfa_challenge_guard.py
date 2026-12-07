from app.modules.users.models import User
from app.core.security import hash_password


def test_unenrolled_account_cannot_authenticate_through_mfa(client, db):
    user = User(email="mfa-guard@example.test", first_name="Synthetic",
                last_name="User", role="SUPER_ADMIN", is_active=True,
                password_hash=hash_password("SyntheticPassword123!"))
    db.add(user)
    db.commit()
    response = client.post("/api/v1/auth/2fa/challenge",
                           json={"user_id": user.id, "code": "123456"})
    assert response.status_code == 401
    assert "access_token" not in response.json()
