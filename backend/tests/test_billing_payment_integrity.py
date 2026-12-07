import pytest


@pytest.mark.parametrize("case,status", [("other_facility", 403), ("overpayment", 409), ("negative", 400), ("already_paid", 409)])
def test_payment_integrity(client, admin_headers, case, status):
    def post(path, **payload):
        response = client.post(f"/api/v1/{path}", headers=admin_headers, json=payload)
        assert response.status_code == 200, response.text
        return response.json()["data"]

    a = post("facilities", code="PAY-A", name="Synthetic A")["id"]
    b = post("facilities", code="PAY-B", name="Synthetic B")["id"]
    patient = post("patients", facility_id=a, patient_number="PAY-001",
                   first_name="Synthetic", last_name="Patient")["id"]
    invoice = post("billing/invoices", facility_id=a, patient_id=patient,
                   invoice_number="PAY-INV-001", net_amount=1000)
    path = f"billing/invoices/{invoice['id']}/payments"
    if case == "already_paid":
        post(path, amount=1000, payment_method="CASH")
    payload = {"amount": 100, "payment_method": "CASH"}
    if case == "other_facility":
        payload["facility_id"] = b
    elif case == "overpayment":
        payload["amount"] = 1001
    elif case == "negative":
        payload["amount"] = -1
    response = client.post(f"/api/v1/{path}", headers=admin_headers, json=payload)
    assert response.status_code == status, response.text
    payments = client.get("/api/v1/billing/payments", headers=admin_headers,
                          params={"invoice_id": invoice["id"]})
    assert payments.status_code == 200
    assert payments.json()["total"] == (1 if case == "already_paid" else 0)
