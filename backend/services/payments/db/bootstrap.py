from services.shared.db.connection import connect, database_path

DB_PATH = database_path("payments")


def initialize(db_path: str = DB_PATH) -> None:
    with connect(db_path) as connection:
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute(
            """CREATE TABLE IF NOT EXISTS payments (
                id TEXT PRIMARY KEY, order_id TEXT NOT NULL UNIQUE,
                method TEXT NOT NULL, status TEXT NOT NULL,
                amount_cents INTEGER NOT NULL, customer_name TEXT NOT NULL,
                created_at TEXT NOT NULL
            )"""
        )
        connection.commit()
