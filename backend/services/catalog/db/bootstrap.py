from datetime import datetime, timezone

from services.shared.db.connection import connect, database_path, is_postgres_path

DB_PATH = database_path("catalog")
PRODUCT_SEED = [
    ("linen-shirt", "Everyday Linen Shirt", "Clothing", "Lightweight, breathable linen for everyday wear.", 4800, "Natural"),
    ("arc-lamp", "Arc Table Lamp", "Home", "A warm, sculptural lamp for slow evenings.", 8900, "Sand"),
    ("ceramic-set", "Hand-thrown Ceramic Set", "Home", "A set of two tactile stoneware mugs.", 3600, "Clay"),
    ("weekender-bag", "Canvas Weekender Bag", "Accessories", "Durable canvas with room for a long weekend.", 11200, "Olive"),
    ("daily-sneaker", "Daily Court Sneaker", "Footwear", "A clean low-top made for all-day comfort.", 7600, "Chalk"),
    ("glass-bottle", "Insulated Glass Bottle", "Accessories", "Double-wall glass keeps your drink just right.", 2800, "Moss"),
]


def initialize(db_path: str = DB_PATH) -> None:
    with connect(db_path) as connection:
        if not is_postgres_path(db_path):
            connection.execute("PRAGMA journal_mode = WAL")
        connection.execute(
            """CREATE TABLE IF NOT EXISTS products (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,
                description TEXT NOT NULL, price_cents INTEGER NOT NULL CHECK(price_cents >= 0),
                color TEXT NOT NULL, created_at TEXT NOT NULL
            )"""
        )
        if connection.execute("SELECT COUNT(*) AS count FROM products").fetchone()["count"] == 0:
            now = datetime.now(timezone.utc).isoformat()
            connection.executemany(
                """INSERT INTO products
                   (id, name, category, description, price_cents, color, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                [(*product, now) for product in PRODUCT_SEED],
            )
        connection.commit()
