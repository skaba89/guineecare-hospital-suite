def test_payment_replay_after_settlement(client, admin_headers):
    def post(path, payload):
        return client.post("/api/v1/" + path, json=payload, headers=admin_headers)
    facility = post("facilities", {"code":"IDEMP-A","name":"Synthetic site"}).json()["data"]["id"]
    patient = post("patients", {"facility_id":facility,"first_name":"Synthetic","last_name":"Patient"}).json()["data"]["id"]
    invoice = post("billing/invoices", {"patient_id":patient,"net_amount":100}).json()["data"]["id"]
    path = f"billing/invoices/{invoice}/payments"
    payload = {"amount":100,"payment_method":"CASH","idempotency_key":"synthetic-retry-001"}
    first = post(path, payload)
    assert first.status_code == 200, first.text
    replay = post(path, payload)
    assert replay.status_code == 200, replay.text
    assert replay.json()["data"]["payment"]["id"] == first.json()["data"]["payment"]["id"]
    assert replay.json()["data"]["invoice"]["paid_amount"] == 100
    assert post(path, {**payload,"amount":50}).status_code == 409
    listing = client.get("/api/v1/billing/payments", params={"invoice_id":invoice}, headers=admin_headers)
    assert listing.json()["total"] == 1
