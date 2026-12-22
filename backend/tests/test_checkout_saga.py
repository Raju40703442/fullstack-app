from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from services.api_gateway.main import app
from services.catalog.db import bootstrap as catalog_database
from services.catalog.main import app as catalog_app
from services.catalog.repositories import catalog_repository
from services.inventory.db import bootstrap as inventory_database
from services.inventory.main import app as inventory_app
from services.inventory.repositories import inventory_repository
from services.orders.db import bootstrap as orders_database
from services.orders.main import app as orders_app
from services.orders.repositories import orders_repository
from services.payments.db import bootstrap as payments_database
from services.payments.main import app as payments_app
from services.payments.repositories import payments_repository


class PracticeApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_scenario_attempt_advances_and_scores(self) -> None:
        start = self.client.post("/api/scenarios/checkout-latency/start")
        self.assertEqual(start.status_code, 200)
        attempt = start.json()
        self.assertEqual(attempt["phase"]["title"], "Triage the signal")

        result = self.client.post(
            f"/api/attempts/{attempt['attempt_id']}/choice",
            json={"choice_id": "trace"},
        )
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["phase_index"], 1)
        self.assertEqual(result.json()["score"], 2)

    def test_invalid_choice_and_completed_attempt_are_rejected(self) -> None:
        attempt_id = self.client.post("/api/scenarios/search-outage/start").json()["attempt_id"]
        invalid = self.client.post(
            f"/api/attempts/{attempt_id}/choice", json={"choice_id": "not-a-choice"}
        )
        self.assertEqual(invalid.status_code, 400)
        for choice_id in ("coverage", "alias", "queries"):
            result = self.client.post(
                f"/api/attempts/{attempt_id}/choice", json={"choice_id": choice_id}
            )
        self.assertTrue(result.json()["completed"])
        repeated = self.client.post(
            f"/api/attempts/{attempt_id}/choice", json={"choice_id": "coverage"}
        )
        self.assertEqual(repeated.status_code, 409)


class MicroservicesCheckoutTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        for repository, database, name in (
            (catalog_repository, catalog_database, "catalog"),
            (inventory_repository, inventory_database, "inventory"),
            (orders_repository, orders_database, "orders"),
            (payments_repository, payments_database, "payments"),
        ):
            database_path = str(Path(self.temp_dir.name) / f"{name}.sqlite3")
            repository.DB_PATH = database_path
            database.initialize(database_path)
        self.fail_payment = False
        self.client = TestClient(app)
        self.client.__enter__()
        self.original_http = app.state.http
        self.forwarded_request_ids: list[str | None] = []

        service_apps = {
            "catalog": catalog_app,
            "inventory": inventory_app,
            "orders": orders_app,
            "payments": payments_app,
        }

        async def route(request: httpx.Request) -> httpx.Response:
            self.forwarded_request_ids.append(request.headers.get("x-request-id"))
            service_name = request.url.host
            if (
                self.fail_payment
                and request.method == "POST"
                and service_name == "payments"
                and request.url.path == "/payments"
            ):
                return httpx.Response(503, json={"detail": "simulated payment outage"})
            target = service_apps[service_name]
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=target),
                base_url=f"http://{service_name}",
            ) as service_client:
                return await service_client.request(
                    request.method,
                    request.url.path,
                    params=request.url.params,
                    content=request.content,
                    headers={"content-type": request.headers.get("content-type", "application/json")},
                )

        self.mock_http = httpx.AsyncClient(transport=httpx.MockTransport(route), timeout=5)
        app.state.http = self.mock_http

    def test_request_id_is_returned_and_forwarded(self) -> None:
        with patch(
            "services.shared.middleware.request_id.newrelic.agent.add_custom_attribute"
        ) as add_custom_attribute:
            response = self.client.get(
                "/api/catalog",
                headers={"x-request-id": "checkout-trace-123"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("x-request-id"), "checkout-trace-123")
        add_custom_attribute.assert_any_call("request_id", "checkout-trace-123")
        self.assertTrue(self.forwarded_request_ids)
        self.assertTrue(
            all(request_id == "checkout-trace-123" for request_id in self.forwarded_request_ids)
        )

    def tearDown(self) -> None:
        app.state.http = self.original_http
        self.client.__exit__(None, None, None)
        asyncio.run(self.mock_http.aclose())
        self.temp_dir.cleanup()

    def test_gateway_checkout_coordinates_services(self) -> None:
        catalog = self.client.get("/api/catalog")
        self.assertEqual(catalog.status_code, 200)
        product = next(item for item in catalog.json()["products"] if item["id"] == "linen-shirt")

        response = self.client.post(
            "/api/orders",
            json={
                "customer_name": "Avery Customer",
                "customer_email": "avery@example.com",
                "payment_method": "card",
                "items": [{"product_id": product["id"], "quantity": 2}],
            },
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["total_cents"], product["price_cents"] * 2)
        self.assertEqual(response.json()["payment_status"], "authorized")
        self.assertEqual(len(self.client.get("/api/orders").json()["orders"]), 1)
        self.assertEqual(len(self.client.get("/api/payments").json()["payments"]), 1)
        inventory = self.client.get("/api/inventory").json()
        remaining = next(item for item in inventory["items"] if item["product_id"] == product["id"])
        self.assertEqual(remaining["quantity"], product["stock"] - 2)
        self.assertEqual(remaining["reserved"], 0)

    def test_payment_failure_releases_stock_and_marks_order_failed(self) -> None:
        self.fail_payment = True
        response = self.client.post(
            "/api/orders",
            json={
                "customer_name": "Avery Customer",
                "customer_email": "avery@example.com",
                "payment_method": "card",
                "items": [{"product_id": "linen-shirt", "quantity": 2}],
            },
        )
        self.assertEqual(response.status_code, 502)
        item = next(
            item for item in self.client.get("/api/inventory").json()["items"]
            if item["product_id"] == "linen-shirt"
        )
        self.assertEqual(item["quantity"], 24)
        self.assertEqual(item["reserved"], 0)
        order = self.client.get("/api/orders").json()["orders"][0]
        self.assertEqual(order["status"], "payment_failed")
        self.assertEqual(self.client.get("/api/payments").json()["payments"], [])

    def test_insufficient_inventory_does_not_create_order(self) -> None:
        response = self.client.post(
            "/api/orders",
            json={
                "customer_name": "Avery Customer",
                "customer_email": "avery@example.com",
                "payment_method": "paypal",
                "items": [{"product_id": "weekender-bag", "quantity": 9}],
            },
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.client.get("/api/orders").json()["orders"], [])


if __name__ == "__main__":
    unittest.main()
