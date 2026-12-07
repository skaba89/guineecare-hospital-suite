import pytest


@pytest.mark.parametrize("case", ["other_facility", "missing_patient", "missing_admission", "missing_prescription"])
def test_dispense_invalid_reference_preserves_inventory(client, admin_headers, case):
    def post(path, **payload):
        response = client.post(f"/api/v1/{path}", headers=admin_headers, json=payload)
        assert response.status_code == 200, response.text
        return response.json()["data"]

    a = post("facilities", code="DISP-A", name="Synthetic A")["id"]
    b = post("facilities", code="DISP-B", name="Synthetic B")["id"]
    patient = post("patients", facility_id=b if case == "other_facility" else a,
                   first_name="Synthetic", last_name="Patient", patient_number="DISP-P")["id"]
    product = post("pharmacy/products", facility_id=a, code="DISP-X", name="Synthetic product")["id"]
    post("pharmacy/stock/movements", facility_id=a, product_id=product, movement_type="IN", quantity=10)
    payload = {"product_id": product, "patient_id": patient, "quantity": 2}
    if case == "missing_patient":
        payload["patient_id"] = "missing"
    elif case == "missing_admission":
        payload["admission_id"] = "missing"
    elif case == "missing_prescription":
        payload["prescription_id"] = "missing"
    response = client.post("/api/v1/pharmacy/dispense", headers=admin_headers, json=payload)
    assert response.status_code == 404, response.text
    inventory = client.get("/api/v1/pharmacy/stock", headers=admin_headers)
    assert inventory.status_code == 200
    assert [row["quantity_available"] for row in inventory.json()["data"]] == [10]
    movements = client.get("/api/v1/pharmacy/stock/movements", headers=admin_headers)
    assert movements.status_code == 200
    assert movements.json()["total"] == 1
