from app.core.security import create_access_token, hash_password
from app.modules.users.models import User
from app.modules.rbac.seed import seed_rbac
from app.modules.billing.models import Invoice
from app.modules.clinical.models import ClinicalNote


def test_doctor_history_hides_invoice_but_preserves_clinical_note(client, db, admin_headers):
    facility = client.post("/api/v1/facilities", headers=admin_headers,
                           json={"code": "HIST-PRIV", "name": "Synthetic site"})
    assert facility.status_code == 200
    fid = facility.json()["data"]["id"]
    patient = client.post("/api/v1/patients", headers=admin_headers,
                          json={"facility_id": fid, "first_name": "Synthetic", "last_name": "Patient"})
    assert patient.status_code == 200
    pid = patient.json()["data"]["id"]
    seed_rbac(db)
    user = User(email="history-doctor@example.test", first_name="Synthetic", last_name="Doctor",
                role="DOCTOR", facility_id=fid, is_active=True,
                password_hash=hash_password("SyntheticPassword123!"))
    db.add_all([user, Invoice(facility_id=fid, patient_id=pid, invoice_number="HIST-PRIVATE",
                              net_amount=1000, paid_amount=0, balance_due=1000, status="ISSUED"),
                ClinicalNote(facility_id=fid, patient_id=pid, note_type="CONSULTATION",
                             content="Synthetic clinical note")])
    db.commit()
    headers = {"Authorization": "Bearer " + create_access_token(subject=user.id, facility_id=fid, role="DOCTOR")}
    path = f"/api/v1/patients/{pid}/history"
    response = client.get(path, headers=headers)
    assert response.status_code == 200, response.text
    assert {event["type"] for event in response.json()["events"]} == {"clinical_note"}
    assert "HIST-PRIVATE" not in response.text
    response = client.get(path, headers=admin_headers)
    assert response.status_code == 200
    assert {event["type"] for event in response.json()["events"]} == {"clinical_note", "invoice"}
