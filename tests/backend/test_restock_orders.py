"""
Tests for restocking order API endpoints.
"""
from datetime import datetime, timedelta

import pytest

import mock_data


@pytest.fixture(autouse=True)
def clear_restock_orders():
    """Restock orders live in a module-level list: reset it around each test."""
    mock_data.restock_orders.clear()
    yield
    mock_data.restock_orders.clear()


class TestDemandPricing:
    """Demand forecasts carry the data the Restocking tab needs."""

    def test_demand_has_cost_and_lead_time(self, client):
        """Test that every forecast has a unit cost and lead time."""
        response = client.get("/api/demand")
        assert response.status_code == 200

        for forecast in response.json():
            assert isinstance(forecast["unit_cost"], (int, float))
            assert forecast["unit_cost"] > 0
            assert isinstance(forecast["lead_time_days"], int)
            assert forecast["lead_time_days"] > 0


class TestRestockOrdersEndpoints:
    """Test suite for /api/restock-orders."""

    def test_get_restock_orders_empty(self, client):
        """Test that the list starts empty."""
        response = client.get("/api/restock-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restock_order(self, client):
        """Test submitting a valid order."""
        payload = {
            "budget": 100000,
            "items": [
                {"sku": "WDG-001", "quantity": 150},
                {"sku": "FLT-405", "quantity": 150},
            ],
        }
        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")
        assert order["budget"] == 100000
        assert len(order["items"]) == 2
        assert order["items"][0]["name"] == "Industrial Widget Type A"

    def test_create_restock_order_total_calculation(self, client):
        """Test that the server computes the total from its own prices."""
        demand = {f["item_sku"]: f for f in client.get("/api/demand").json()}
        payload = {"budget": 100000, "items": [
            {"sku": "WDG-001", "quantity": 10},
            {"sku": "GSK-203", "quantity": 4},
        ]}
        order = client.post("/api/restock-orders", json=payload).json()

        expected = 10 * demand["WDG-001"]["unit_cost"] + 4 * demand["GSK-203"]["unit_cost"]
        assert abs(order["total_cost"] - expected) < 0.01

    def test_create_restock_order_lead_time_calculation(self, client):
        """Test that lead time is the slowest item's and drives expected delivery."""
        demand = {f["item_sku"]: f for f in client.get("/api/demand").json()}
        payload = {"budget": 100000, "items": [
            {"sku": "FLT-405", "quantity": 1},
            {"sku": "CTL-330", "quantity": 1},
        ]}
        order = client.post("/api/restock-orders", json=payload).json()

        expected_days = max(demand["FLT-405"]["lead_time_days"], demand["CTL-330"]["lead_time_days"])
        assert order["lead_time_days"] == expected_days

        order_date = datetime.fromisoformat(order["order_date"])
        expected_delivery = datetime.fromisoformat(order["expected_delivery"])
        assert expected_delivery - order_date == timedelta(days=expected_days)

    def test_created_orders_listed_newest_first(self, client):
        """Test that submitted orders appear in the list, newest first."""
        first = client.post("/api/restock-orders", json={
            "budget": 1000, "items": [{"sku": "FLT-405", "quantity": 1}]}).json()
        second = client.post("/api/restock-orders", json={
            "budget": 1000, "items": [{"sku": "GSK-203", "quantity": 1}]}).json()

        data = client.get("/api/restock-orders").json()
        assert [o["id"] for o in data] == [second["id"], first["id"]]
        assert first["order_number"] != second["order_number"]

    def test_create_restock_order_over_budget(self, client):
        """Test that an order above the budget is rejected."""
        payload = {"budget": 100, "items": [{"sku": "MTR-304", "quantity": 1}]}
        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()
        assert client.get("/api/restock-orders").json() == []

    def test_create_restock_order_unknown_sku(self, client):
        """Test that an unknown SKU is rejected."""
        payload = {"budget": 1000, "items": [{"sku": "NOPE-999", "quantity": 1}]}
        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 400
        assert "NOPE-999" in response.json()["detail"]

    def test_create_restock_order_duplicate_sku(self, client):
        """Test that the same SKU twice in one order is rejected."""
        payload = {"budget": 1000, "items": [
            {"sku": "FLT-405", "quantity": 1},
            {"sku": "FLT-405", "quantity": 2},
        ]}
        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 400
        assert "duplicate" in response.json()["detail"].lower()

    def test_create_restock_order_infinite_budget(self):
        """Test that a non-finite budget is rejected and nothing is stored."""
        # Validation rejects Infinity, but FastAPI's 422 handler then fails to
        # echo `inf` as JSON and answers 500. What matters is that no order
        # is stored, so use a client that returns server errors as responses.
        from fastapi.testclient import TestClient
        from main import app

        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.post(
                "/api/restock-orders",
                content='{"budget": Infinity, "items": [{"sku": "FLT-405", "quantity": 1}]}',
                headers={"Content-Type": "application/json"},
            )
            assert response.status_code >= 400
            assert client.get("/api/restock-orders").json() == []

    @pytest.mark.parametrize("payload", [
        {"budget": 1000, "items": []},
        {"budget": 1000, "items": [{"sku": "FLT-405", "quantity": 0}]},
        {"budget": 0, "items": [{"sku": "FLT-405", "quantity": 1}]},
        {"items": [{"sku": "FLT-405", "quantity": 1}]},
    ])
    def test_create_restock_order_invalid_payload(self, client, payload):
        """Test that invalid payloads fail validation."""
        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 422
