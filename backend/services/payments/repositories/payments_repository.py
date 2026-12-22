from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from services.shared.db.connection import connect, database_path

DB_PATH = database_path("payments")


class PaymentNotFound(Exception):
    pass


class PaymentCannotBeVoided(Exception):
    pass


def health_check() -> None:
    with connect(DB_PATH) as connection:
        connection.execute("SELECT 1").fetchone()


def list_payments() -> list[dict[str, Any]]:
    with connect(DB_PATH) as connection:
        rows = connection.execute("SELECT * FROM payments ORDER BY created_at DESC").fetchall()
    return [dict(row) for row in rows]


def create_payment(payload: dict[str, Any]) -> dict[str, Any]:
    payment = {
        "id": f"pay_{uuid4().hex[:16]}",
        "order_id": payload["order_id"],
        "method": payload["method"],
        "status": "pending" if payload["method"] == "cash_on_delivery" else "authorized",
        "amount_cents": payload["amount_cents"],
        "customer_name": payload["customer_name"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    with connect(DB_PATH) as connection:
        connection.execute(
            "INSERT INTO payments VALUES (?, ?, ?, ?, ?, ?, ?)",
            tuple(payment[key] for key in (
                "id", "order_id", "method", "status", "amount_cents", "customer_name", "created_at"
            )),
        )
        connection.commit()
    return payment


def void_payment(payment_id: str) -> dict[str, Any]:
    with connect(DB_PATH) as connection:
        cursor = connection.execute(
            "UPDATE payments SET status = 'voided' WHERE id = ? AND status IN ('authorized', 'pending')",
            (payment_id,),
        )
        if cursor.rowcount == 0:
            row = connection.execute("SELECT * FROM payments WHERE id = ?", (payment_id,)).fetchone()
            if row is None:
                raise PaymentNotFound
            if row["status"] != "voided":
                raise PaymentCannotBeVoided
        connection.commit()
        row = connection.execute("SELECT * FROM payments WHERE id = ?", (payment_id,)).fetchone()
    return dict(row)


def void_order_payment(order_id: str) -> dict[str, Any]:
    with connect(DB_PATH) as connection:
        row = connection.execute("SELECT * FROM payments WHERE order_id = ?", (order_id,)).fetchone()
        if row is None:
            return {"order_id": order_id, "status": "not_found"}
        if row["status"] in {"authorized", "pending"}:
            connection.execute(
                "UPDATE payments SET status = 'voided' WHERE order_id = ?", (order_id,)
            )
            connection.commit()
        row = connection.execute("SELECT * FROM payments WHERE order_id = ?", (order_id,)).fetchone()
    return dict(row)
