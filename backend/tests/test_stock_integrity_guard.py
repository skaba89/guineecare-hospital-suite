import pytest


@pytest.mark.parametrize("quantity,other_site,status", [(-1, False, 422), (0, False, 422), (1, True, 404)])
def test_invalid_stock_movement(client, admin_headers, quantity, other_site, status):
    def post(path, **payload):
        response = client.post(f"/api/v1/{path}", headers=admin_headers, json=payload)
        assert response.status_code == 200, response.text
        return response.json()["data"]
    a = post("facilities", code="STOCK-A", name="Synthetic A")["id"]
    b = post("facilities", code="STOCK-B", name="Synthetic B")["id"]
    product = post("pharmacy/products", facility_id=a, code="STOCK-P", name="Synthetic")["id"]
    response = client.post("/api/v1/pharmacy/stock/movements", headers=admin_headers, json={
        "facility_id": b if other_site else a, "product_id": product,
        "movement_type": "IN", "quantity": quantity,
    })
    assert response.status_code == status, response.text
    inventory = client.get("/api/v1/pharmacy/stock", headers=admin_headers)
    assert inventory.status_code == 200
    assert inventory.json()["data"] == []
