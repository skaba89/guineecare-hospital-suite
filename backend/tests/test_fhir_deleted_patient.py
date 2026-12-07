from app.modules.patients.models import Patient


def test_deleted_patient_not_available_via_fhir(client, db, admin_headers):
    response = client.post("/api/v1/facilities", headers=admin_headers,
                           json={"code": "FHIR-PRIV", "name": "Synthetic site"})
    assert response.status_code == 200
    fid = response.json()["data"]["id"]
    patient = Patient(facility_id=fid, patient_number="FHIR-DELETED",
                      first_name="Synthetic", last_name="Patient", status="DELETED")
    db.add(patient)
    db.commit()
    pid = patient.id
    response = client.get(f"/api/v1/fhir/Patient/{pid}", headers=admin_headers)
    assert response.status_code == 404
    response = client.get("/api/v1/fhir/Patient", params={"_id": pid}, headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["total"] == 0
