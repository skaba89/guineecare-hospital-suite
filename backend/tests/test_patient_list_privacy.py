import pytest

from app.core.security import create_access_token, hash_password
from app.modules.users.models import User
from app.modules.rbac.seed import seed_rbac


@pytest.mark.parametrize("role", ["CASHIER", "LAB_TECH", "PHARMACIST", "DOCTOR"])
def test_patient_list_matches_detail_privacy(client, db, admin_headers, role):
    facility = client.post("/api/v1/facilities", headers=admin_headers, json={
        "code": "PRIV-A", "name": "Fictitious privacy site",
    })
    assert facility.status_code == 200
    fid = facility.json()["data"]["id"]
    patient = client.post("/api/v1/patients", headers=admin_headers, json={
        "facility_id": fid, "patient_number": "PRIV-001", "first_name": "Test",
        "last_name": "Patient", "allergies": "Synthetic private value",
        "national_id": "SYNTHETIC-ID-001",
    })
    assert patient.status_code == 200, patient.text
    pid = patient.json()["data"]["id"]
    seed_rbac(db)
    user = User(email=f"{role.lower()}@privacy.test", first_name="Test", last_name="Role",
                role=role, facility_id=fid, is_active=True,
                password_hash=hash_password("SyntheticPassword123!"))
    db.add(user)
    db.commit()
    token = create_access_token(subject=user.id, facility_id=fid, role=role)
    headers = {"Authorization": f"Bearer {token}"}
    response = client.get("/api/v1/patients", headers=headers)
    assert response.status_code == 200, response.text
    row = next(item for item in response.json()["data"] if item["id"] == pid)
    detail = client.get(f"/api/v1/patients/{pid}", headers=headers)
    assert detail.status_code == 200
    assert row["allergies"] == detail.json()["data"]["allergies"]
    if role == "DOCTOR":
        assert row["allergies"] == "Synthetic private value"
    else:
        assert row["allergies"] == "[RESTREINT]"
        for field in ("national_id", "insurance_number", "emergency_contact_name", "emergency_contact_phone"):
            assert field not in row

    history = client.get(f"/api/v1/patients/{pid}/history", headers=headers)
    assert history.status_code == (200 if role == "DOCTOR" else 403), history.text
