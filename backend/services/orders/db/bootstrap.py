from services.shared.db.connection import connect, database_path

DB_PATH = database_path("orders")


def initialize(db_path: str = DB_PATH) -> None:
    with connect(db_path) as connection:
        connection.execute("PRAGMA journal_mode = WAL")
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id TEXT PRIMARY KEY, customer_name TEXT NOT NULL, customer_email TEXT NOT NULL,
                payment_method TEXT NOT NULL, payment_status TEXT NOT NULL,
                status TEXT NOT NULL, total_cents INTEGER NOT NULL, created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT, order_id TEXT NOT NULL REFERENCES orders(id),
                product_id TEXT NOT NULL, product_name TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity > 0), unit_price_cents INTEGER NOT NULL
            );
            """
        )
        connection.commit()
