from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from services.shared.db.connection import connect, database_path

DB_PATH = database_path("orders")


class OrderNotFound(Exception):
    pass


def health_check() -> None:
    with connect(DB_PATH) as connection:
        connection.execute("SELECT 1").fetchone()


def _serialize_order(connection: Any, order: Any) -> dict[str, Any]:
    items = connection.execute(
        """SELECT product_id, product_name, quantity, unit_price_cents
           FROM order_items WHERE order_id = ? ORDER BY id""",
        (order["id"],),
    ).fetchall()
    return {**dict(order), "items": [dict(item) for item in items]}


def list_orders() -> list[dict[str, Any]]:
    with connect(DB_PATH) as connection:
        orders = connection.execute("SELECT * FROM orders ORDER BY created_at DESC").fetchall()
        return [_serialize_order(connection, order) for order in orders]


def create_order(payload: dict[str, Any]) -> dict[str, Any]:
    items = payload["items"]
    total = sum(item["quantity"] * item["unit_price_cents"] for item in items)
    now = datetime.now(timezone.utc).isoformat()
    with connect(DB_PATH) as connection:
        try:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (payload["id"], payload["customer_name"].strip(), payload["customer_email"],
                 payload["payment_method"], "pending", "processing", total, now),
            )
            connection.executemany(
                """INSERT INTO order_items
                   (order_id, product_id, product_name, quantity, unit_price_cents)
                   VALUES (?, ?, ?, ?, ?)""",
                [(payload["id"], item["product_id"], item["product_name"],
                  item["quantity"], item["unit_price_cents"]) for item in items],
            )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        order = connection.execute(
            "SELECT * FROM orders WHERE id = ?", (payload["id"],)
        ).fetchone()
        return _serialize_order(connection, order)


def update_order(order_id: str, status: str, payment_status: str) -> dict[str, Any]:
    with connect(DB_PATH) as connection:
        cursor = connection.execute(
            "UPDATE orders SET status = ?, payment_status = ? WHERE id = ?",
            (status, payment_status, order_id),
        )
        if cursor.rowcount == 0:
            raise OrderNotFound
        connection.commit()
        order = connection.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        return _serialize_order(connection, order)
