from __future__ import annotations

import os
import re
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import psycopg
from psycopg.rows import dict_row
from services.shared.config import settings


def database_path(service_name: str) -> str:
    postgres_host = os.environ.get("POSTGRES_HOST")
    if postgres_host:
        return psycopg.conninfo.make_conninfo(
            host=postgres_host,
            port=os.environ.get("POSTGRES_PORT", "5432"),
            dbname=f"shopeasy_{service_name}",
            user=os.environ.get("POSTGRES_USER", "shopeasy_app"),
        )
    return str(settings.data_dir / f"{service_name}.sqlite3")


@contextmanager
def connect(path: str) -> Iterator[DatabaseConnection]:
    is_postgres = _is_postgres_path(path)
    if is_postgres:
        raw_connection = psycopg.connect(
            path,
            password=os.environ.get("POSTGRES_PASSWORD"),
            row_factory=dict_row,
            connect_timeout=5,
        )
        connection = DatabaseConnection(raw_connection, "postgres")
    else:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        raw_connection = sqlite3.connect(path, timeout=15)
        raw_connection.row_factory = sqlite3.Row
        raw_connection.execute("PRAGMA foreign_keys = ON")
        raw_connection.execute("PRAGMA busy_timeout = 15000")
        connection = DatabaseConnection(raw_connection, "sqlite")

    try:
        yield connection
        connection.commit()
    except BaseException:
        connection.rollback()
        raise
    finally:
        connection.close()


class DatabaseConnection:
    def __init__(self, connection: Any, dialect: str) -> None:
        self._connection = connection
        self.dialect = dialect

    @property
    def is_postgres(self) -> bool:
        return self.dialect == "postgres"

    def execute(self, query: str, parameters: Any = ()) -> Any:
        if self.is_postgres:
            query = re.sub(r"\?", "%s", query)
        return self._connection.execute(query, parameters)

    def executemany(self, query: str, parameters: Any) -> Any:
        if self.is_postgres:
            query = re.sub(r"\?", "%s", query)
        return self._connection.executemany(query, parameters)

    def executescript(self, script: str) -> None:
        if not self.is_postgres:
            self._connection.executescript(script)
            return
        for statement in script.split(";"):
            if statement.strip():
                self.execute(statement)

    def commit(self) -> None:
        self._connection.commit()

    def rollback(self) -> None:
        self._connection.rollback()

    def close(self) -> None:
        self._connection.close()


def begin_write(connection: DatabaseConnection) -> None:
    connection.execute("BEGIN" if connection.is_postgres else "BEGIN IMMEDIATE")


def is_postgres_path(path: str) -> bool:
    return (
        path.startswith(("postgres://", "postgresql://"))
        or path.startswith("dbname=")
        or " dbname=" in path
    )


INTEGRITY_ERRORS = (sqlite3.IntegrityError, psycopg.IntegrityError)


def is_unique_violation(error: Exception) -> bool:
    return "UNIQUE constraint failed" in str(error) or getattr(error, "sqlstate", None) == "23505"
