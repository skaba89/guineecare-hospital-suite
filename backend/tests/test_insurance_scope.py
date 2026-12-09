import pytest


@pytest.mark.parametrize("rate", [-1, 101, "NaN", "invalid"])
def test_invalid_provider_rate(client, admin_headers, rate):
    response = client.post("/api/v1/billing/insurance/providers", headers=admin_headers,
                           json={"name":"Synthetic insurer","code":"SYN","coverage_rate":rate})
    assert response.status_code == 422, response.text


def test_insurance_cannot_be_applied_to_another_patient(client, admin_headers):
    def post(path, payload):
        response = client.post("/api/v1/" + path, json=payload, headers=admin_headers)
        assert response.status_code == 200, response.text
        return response.json()["data"]["id"]
    site = post("facilities", {"code":"INS-SCOPE","name":"Synthetic site"})
    a = post("patients", {"facility_id":site,"patient_number":"INS-A","first_name":"Synthetic","last_name":"A"})
    b = post("patients", {"facility_id":site,"patient_number":"INS-B","first_name":"Synthetic","last_name":"B"})
    provider = post("billing/insurance/providers", {"name":"Synthetic insurer","code":"INS","facility_id":site,"coverage_rate":80})
    policy = post(f"billing/patients/{a}/insurance", {"provider_id":provider,"policy_number":"SYN-POLICY"})
    invoice = post("billing/invoices", {"patient_id":b,"net_amount":100})
    response = client.post(f"/api/v1/billing/invoices/{invoice}/insurance", headers=admin_headers,
                           json={"insurance_id":policy,"coverage_rate":80})
    assert response.status_code == 404, response.text
