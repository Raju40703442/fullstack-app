from __future__ import annotations

import unittest

from services.shared.db.connection import (
    DatabaseConnection,
    is_postgres_path,
    is_unique_violation,
)
from tools.migrate_sqlite_to_postgres import _upsert_sql


class FakeConnection:
    def __init__(self) -> None:
        self.statements: list[tuple[str, object]] = []

    def execute(self, query: str, parameters: object = ()) -> None:
        self.statements.append((query, parameters))


class DatabaseConnectionTests(unittest.TestCase):
    def test_postgres_connection_translates_sqlite_placeholders(self) -> None:
        raw_connection = FakeConnection()
        connection = DatabaseConnection(raw_connection, "postgres")

        connection.execute("SELECT * FROM products WHERE id = ?", ("sku-1",))

        self.assertEqual(
            raw_connection.statements,
            [("SELECT * FROM products WHERE id = %s", ("sku-1",))],
        )

    def test_postgres_paths_are_detected(self) -> None:
        self.assertTrue(is_postgres_path("host=postgres dbname=shopeasy_catalog"))
        self.assertTrue(is_postgres_path("postgresql://postgres/db"))
        self.assertFalse(is_postgres_path("/data/catalog.sqlite3"))

    def test_unique_violation_recognizes_postgres_sqlstate(self) -> None:
        error = RuntimeError("duplicate key")
        error.sqlstate = "23505"

        self.assertTrue(is_unique_violation(error))

    def test_reservation_migration_uses_composite_conflict_key(self) -> None:
        query = _upsert_sql(
            "reservations",
            ("order_id", "product_id", "quantity", "status"),
            ("order_id", "product_id"),
        )

        self.assertIn("ON CONFLICT (order_id, product_id)", query)


if __name__ == "__main__":
    unittest.main()
