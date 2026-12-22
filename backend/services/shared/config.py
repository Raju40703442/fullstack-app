from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    cors_origins: tuple[str, ...]
    service_urls: dict[str, str]
    request_timeout_seconds: float
    connect_timeout_seconds: float


def load_settings() -> Settings:
    default_data_dir = Path(__file__).resolve().parents[2] / "data"
    cors_origins = tuple(
        origin.strip()
        for origin in os.environ.get(
            "SHOPEASY_CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
    )
    return Settings(
        data_dir=Path(os.environ.get("DATA_DIR", str(default_data_dir))),
        cors_origins=cors_origins,
        service_urls={
            "catalog": os.environ.get("CATALOG_URL", "http://catalog:8001"),
            "inventory": os.environ.get("INVENTORY_URL", "http://inventory:8002"),
            "orders": os.environ.get("ORDERS_URL", "http://orders:8003"),
            "payments": os.environ.get("PAYMENTS_URL", "http://payments:8004"),
        },
        request_timeout_seconds=float(os.environ.get("SERVICE_REQUEST_TIMEOUT", "5")),
        connect_timeout_seconds=float(os.environ.get("SERVICE_CONNECT_TIMEOUT", "2")),
    )


settings = load_settings()
