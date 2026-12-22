from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from services.shared.db.connection import connect, database_path

DB_PATH = database_path("catalog")


def health_check() -> None:
    with connect(DB_PATH) as connection:
        connection.execute("SELECT 1").fetchone()


def list_products() -> list[dict[str, Any]]:
    with connect(DB_PATH) as connection:
        rows = connection.execute("SELECT * FROM products ORDER BY category, name").fetchall()
    return [
        {key: row[key] for key in ("id", "name", "category", "description", "price_cents", "color")}
        for row in rows
    ]


def get_product(product_id: str) -> dict[str, Any] | None:
    with connect(DB_PATH) as connection:
        row = connection.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if row is None:
        return None
    return {key: row[key] for key in ("id", "name", "category", "description", "price_cents", "color")}


def create_product(product: dict[str, Any]) -> None:
    now = datetime.now(timezone.utc).isoformat()
    with connect(DB_PATH) as connection:
        connection.execute(
            """INSERT INTO products
               (id, name, category, description, price_cents, color, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (product["id"], product["name"], product["category"], product["description"],
             product["price_cents"], product["color"], now),
        )
        connection.commit()


def delete_product(product_id: str) -> None:
    with connect(DB_PATH) as connection:
        connection.execute("DELETE FROM products WHERE id = ?", (product_id,))
        connection.commit()
