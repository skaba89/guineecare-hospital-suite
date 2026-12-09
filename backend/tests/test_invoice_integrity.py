import pytest

@pytest.mark.parametrize("case,status", [("facility",403), ("admission",404), ("negative",422), ("valid",200)])
def test_invoice_integrity(client, admin_headers, case, status):
    def post(path, payload):
        response = client.post("/api/v1/" + path, json=payload, headers=admin_headers)
        assert response.status_code == 200, response.text
        return response.json()["data"]["id"]
    a = post("facilities", {"code":"INV-A","name":"Synthetic A"})
    b = post("facilities", {"code":"INV-B","name":"Synthetic B"})
    patient = post("patients", {"facility_id":a,"first_name":"Synthetic","last_name":"Patient"})
    payload = {"patient_id":patient,"net_amount":100,"invoice_number":"INTEGRITY-001"}
    if case == "facility":
        payload["facility_id"] = b
    elif case == "admission":
        payload["admission_id"] = "missing-admission"
    elif case == "negative":
        payload["net_amount"] = -100
    response = client.post("/api/v1/billing/invoices", json=payload, headers=admin_headers)
    assert response.status_code == status, response.text
    result = client.get("/api/v1/billing/invoices", params={"patient_id":patient}, headers=admin_headers)
    assert result.status_code == 200
    assert result.json()["total"] == (1 if case == "valid" else 0)
