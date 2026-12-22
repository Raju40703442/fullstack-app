from __future__ import annotations

from typing import Any

from services.shared.db.connection import begin_write, connect, database_path

DB_PATH = database_path("inventory")


class InventoryItemNotFound(Exception):
    pass


class InsufficientStock(Exception):
    pass


class ReservationAlreadyExists(Exception):
    pass


class ReservationNotFound(Exception):
    pass


class ReservationAlreadyReleased(Exception):
    pass


class ActiveReservationExists(Exception):
    pass


def health_check() -> None:
    with connect(DB_PATH) as connection:
        connection.execute("SELECT 1").fetchone()


def list_inventory() -> dict[str, Any]:
    with connect(DB_PATH) as connection:
        rows = connection.execute(
            "SELECT product_id, quantity, reserved FROM inventory ORDER BY quantity, product_id"
        ).fetchall()
    items = [dict(row) for row in rows]
    return {
        "items": items,
        "total_units": sum(row["quantity"] for row in items),
        "low_stock_count": sum(row["quantity"] <= 10 for row in items),
    }


def set_stock(product_id: str, quantity: int) -> dict[str, Any]:
    with connect(DB_PATH) as connection:
        connection.execute(
            """INSERT INTO inventory(product_id, quantity) VALUES (?, ?)
               ON CONFLICT(product_id) DO UPDATE SET quantity = excluded.quantity""",
            (product_id, quantity),
        )
        connection.commit()
        row = connection.execute(
            "SELECT product_id, quantity, reserved FROM inventory WHERE product_id = ?",
            (product_id,),
        ).fetchone()
    return dict(row)


def delete_stock(product_id: str) -> None:
    with connect(DB_PATH) as connection:
        row = connection.execute(
            "SELECT reserved FROM inventory WHERE product_id = ?", (product_id,)
        ).fetchone()
        if row and row["reserved"]:
            raise ActiveReservationExists
        connection.execute("DELETE FROM inventory WHERE product_id = ?", (product_id,))
        connection.commit()


def reserve_stock(order_id: str, items: list[dict[str, Any]]) -> None:
    quantities: dict[str, int] = {}
    for item in items:
        quantities[item["product_id"]] = quantities.get(item["product_id"], 0) + item["quantity"]

    with connect(DB_PATH) as connection:
        try:
            begin_write(connection)
            if connection.execute(
                "SELECT 1 FROM reservations WHERE order_id = ?", (order_id,)
            ).fetchone():
                raise ReservationAlreadyExists
            for product_id, quantity in quantities.items():
                query = "SELECT quantity FROM inventory WHERE product_id = ?"
                if connection.is_postgres:
                    query += " FOR UPDATE"
                row = connection.execute(
                    query, (product_id,)
                ).fetchone()
                if row is None:
                    raise InventoryItemNotFound(product_id)
                if row["quantity"] < quantity:
                    raise InsufficientStock(product_id)
            for product_id, quantity in quantities.items():
                connection.execute(
                    "UPDATE inventory SET quantity = quantity - ?, reserved = reserved + ? WHERE product_id = ?",
                    (quantity, quantity, product_id),
                )
                connection.execute(
                    """INSERT INTO reservations(order_id, product_id, quantity, status)
                       VALUES (?, ?, ?, 'reserved')""",
                    (order_id, product_id, quantity),
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise


def commit_reservation(order_id: str) -> None:
    with connect(DB_PATH) as connection:
        begin_write(connection)
        query = "SELECT product_id, quantity, status FROM reservations WHERE order_id = ?"
        if connection.is_postgres:
            query += " FOR UPDATE"
        rows = connection.execute(query, (order_id,)).fetchall()
        if not rows:
            connection.rollback()
            raise ReservationNotFound
        for row in rows:
            if row["status"] == "released":
                connection.rollback()
                raise ReservationAlreadyReleased
            if row["status"] == "committed":
                continue
            connection.execute(
                "UPDATE inventory SET reserved = reserved - ? WHERE product_id = ?",
                (row["quantity"], row["product_id"]),
            )
            connection.execute(
                "UPDATE reservations SET status = 'committed' WHERE order_id = ? AND product_id = ?",
                (order_id, row["product_id"]),
            )
        connection.commit()


def release_reservation(order_id: str) -> None:
    with connect(DB_PATH) as connection:
        begin_write(connection)
        query = "SELECT product_id, quantity, status FROM reservations WHERE order_id = ?"
        if connection.is_postgres:
            query += " FOR UPDATE"
        rows = connection.execute(query, (order_id,)).fetchall()
        for row in rows:
            if row["status"] == "released":
                continue
            connection.execute(
                """UPDATE inventory SET quantity = quantity + ?,
                   reserved = reserved - ? WHERE product_id = ?""",
                (row["quantity"], row["quantity"] if row["status"] == "reserved" else 0, row["product_id"]),
            )
            connection.execute(
                "UPDATE reservations SET status = 'released' WHERE order_id = ? AND product_id = ?",
                (order_id, row["product_id"]),
            )
        connection.commit()
