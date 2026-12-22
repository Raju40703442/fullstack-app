from services.shared.db.connection import connect, database_path, is_postgres_path

DB_PATH = database_path("inventory")
SEED_STOCK = {
    "linen-shirt": 24, "arc-lamp": 12, "ceramic-set": 18,
    "weekender-bag": 8, "daily-sneaker": 15, "glass-bottle": 31,
}


def initialize(db_path: str = DB_PATH) -> None:
    with connect(db_path) as connection:
        is_postgres = is_postgres_path(db_path)
        if not is_postgres:
            connection.execute("PRAGMA journal_mode = WAL")
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS inventory (
                product_id TEXT PRIMARY KEY, quantity INTEGER NOT NULL CHECK(quantity >= 0),
                reserved INTEGER NOT NULL DEFAULT 0 CHECK(reserved >= 0)
            );
            CREATE TABLE IF NOT EXISTS reservations (
                order_id TEXT NOT NULL, product_id TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity > 0),
                status TEXT NOT NULL DEFAULT 'reserved',
                PRIMARY KEY(order_id, product_id)
            );
            """
        )
        if not is_postgres:
            columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(reservations)").fetchall()
            }
        else:
            columns = {"status"}
        if "status" not in columns:
            connection.execute(
                "ALTER TABLE reservations ADD COLUMN status TEXT NOT NULL DEFAULT 'reserved'"
            )
        connection.executemany(
            "INSERT INTO inventory(product_id, quantity) VALUES (?, ?) ON CONFLICT(product_id) DO NOTHING",
            SEED_STOCK.items(),
        )
        connection.commit()
