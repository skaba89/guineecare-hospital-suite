def test_patient_journey_from_admission_to_paid_invoice(client, admin_headers):
    """Keep admission, diagnostics, dispensing and billing in one fictitious visit."""
    def post(path, **payload):
        response = client.post(f"/api/v1/{path}", headers=admin_headers, json=payload)
        assert response.status_code == 200, response.text
        return response.json()["data"]

    facility_id = post("facilities", code="PILOT-GN", name="Hôpital fictif pilote")["id"]
    site = {"facility_id": facility_id}
    department_id = post(
        "departments", **site, code="PILOT-MED", name="Médecine", category="CLINICAL"
    )["id"]
    patient_id = post(
        "patients", **site, patient_number="PILOT-001", first_name="Patient", last_name="Fictif"
    )["id"]
    visit = {**site, "patient_id": patient_id}
    admission = post(
        "admissions", **visit, department_id=department_id, admission_type="CONSULTATION"
    )
    assert admission["status"] == "OPEN"

    test_id = post(
        "laboratory/tests", **site, code="PILOT-LAB", name="Analyse fictive",
        category="GENERAL", sample_type="Sample",
    )["id"]
    order_id = post("laboratory/orders", **visit, test_id=test_id, priority="NORMAL")["id"]
    result_id = post(
        f"laboratory/orders/{order_id}/results", **site,
        result_value="OK", interpretation="Résultat fictif",
    )["id"]
    assert post(f"laboratory/results/{result_id}/validate")["status"] == "VALIDATED"

    product_id = post(
        "pharmacy/products", **site, code="PILOT-PROD", name="Produit fictif",
        category="MEDICINE", form="Tablet", dosage="500mg",
    )["id"]
    stock = {**site, "product_id": product_id}
    post("pharmacy/stock/movements", **stock, movement_type="IN", quantity=10, reason="Stock initial")
    post("pharmacy/stock/movements", **stock, movement_type="OUT", quantity=2, reason="Dispensation fictive")
    inventory = client.get("/api/v1/pharmacy/stock", headers=admin_headers)
    assert inventory.status_code == 200
    assert [row["quantity_available"] for row in inventory.json()["data"]] == [8]

    invoice = post(
        "billing/invoices", **visit, invoice_number="PILOT-INV-001",
        description="Consultation fictive", net_amount=50000,
    )
    assert invoice["balance_due"] == 50000
    payment = post(
        f"billing/invoices/{invoice['id']}/payments", **site, amount=50000, payment_method="CASH"
    )
    assert payment["invoice"]["status"] == "PAID"
    assert payment["invoice"]["balance_due"] == 0
    payment_id = payment["payment"]["id"]
    receipt = client.get(f"/api/v1/billing/payments/{payment_id}/receipt", headers=admin_headers)
    assert receipt.status_code == 200
    assert receipt.json()["data"]["payment_id"] == payment_id
    assert post(f"admissions/{admission['id']}/close")["status"] == "CLOSED"
