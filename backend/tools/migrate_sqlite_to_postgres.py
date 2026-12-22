from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from services.catalog.db.bootstrap import initialize as initialize_catalog
from services.inventory.db.bootstrap import initialize as initialize_inventory
from services.orders.db.bootstrap import initialize as initialize_orders
from services.payments.db.bootstrap import initialize as initialize_payments
from services.shared.db.connection import connect, database_path

LEGACY_ROOT = Path("/legacy")

TABLES: dict[str, tuple[tuple[str, tuple[str, ...], tuple[str, ...]], ...]] = {
    "catalog": (
        (
            "products",
            ("id", "name", "category", "description", "price_cents", "color", "created_at"),
            ("id",),
        ),
    ),
    "inventory": (
        ("inventory", ("product_id", "quantity", "reserved"), ("product_id",)),
        (
            "reservations",
            ("order_id", "product_id", "quantity", "status"),
            ("order_id", "product_id"),
        ),
    ),
    "orders": (
        (
            "orders",
            (
                "id", "customer_name", "customer_email", "payment_method",
                "payment_status", "status", "total_cents", "created_at",
            ),
            ("id",),
        ),
        (
            "order_items",
            ("id", "order_id", "product_id", "product_name", "quantity", "unit_price_cents"),
            ("id",),
        ),
    ),
    "payments": (
        (
            "payments",
            (
                "id", "order_id", "method", "status", "amount_cents",
                "customer_name", "created_at",
            ),
            ("id",),
        ),
    ),
}

INITIALIZERS = {
    "catalog": initialize_catalog,
    "inventory": initialize_inventory,
    "orders": initialize_orders,
    "payments": initialize_payments,
}


def _upsert_sql(
    table: str, columns: tuple[str, ...], conflict_columns: tuple[str, ...]
) -> str:
    placeholders = ", ".join("?" for _ in columns)
    column_list = ", ".join(columns)
    conflict_key = ", ".join(conflict_columns)
    updates = ", ".join(
        f"{column} = EXCLUDED.{column}" for column in columns if column not in conflict_columns
    )
    return (
        f"INSERT INTO {table} ({column_list}) VALUES ({placeholders}) "
        f"ON CONFLICT ({conflict_key}) DO UPDATE SET {updates}"
    )


def _migrate_database(service: str) -> None:
    source_path = LEGACY_ROOT / service / f"{service}.sqlite3"
    if not source_path.is_file():
        raise FileNotFoundError(f"Legacy SQLite database not found: {source_path}")

    target_path = database_path(service)
    INITIALIZERS[service](target_path)
    counts: list[str] = []
    with sqlite3.connect(f"file:{source_path}?mode=ro", uri=True) as source:
        source.row_factory = sqlite3.Row
        with connect(target_path) as target:
            for table, columns, conflict_columns in TABLES[service]:
                rows = source.execute(
                    f"SELECT {', '.join(columns)} FROM {table}"
                ).fetchall()
                if rows:
                    target.executemany(
                        _upsert_sql(table, columns, conflict_columns),
                        [tuple(row[column] for column in columns) for row in rows],
                    )
                target_count = target.execute(
                    f"SELECT COUNT(*) AS count FROM {table}"
                ).fetchone()["count"]
                if target_count < len(rows):
                    raise RuntimeError(
                        f"Migration verification failed for {service}.{table}: "
                        f"source has {len(rows)} rows, target has {target_count}"
                    )
                counts.append(f"{table}={len(rows)} source/{target_count} target")

            if service == "orders":
                target.execute(
                    """SELECT setval(
                           pg_get_serial_sequence('order_items', 'id'),
                           COALESCE(MAX(id), 1),
                           COUNT(*) > 0
                       ) FROM order_items"""
                )
    print(f"{service}: " + ", ".join(counts))


def main() -> None:
    missing = [
        LEGACY_ROOT / service / f"{service}.sqlite3"
        for service in TABLES
        if not (LEGACY_ROOT / service / f"{service}.sqlite3").is_file()
    ]
    if missing:
        names = ", ".join(str(path) for path in missing)
        raise FileNotFoundError(f"Missing legacy SQLite database file(s): {names}")

    for service in TABLES:
        _migrate_database(service)


if __name__ == "__main__":
    main()
