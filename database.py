"""Подключение клиента к PostgreSQL. Пароль берётся из PGPASSWORD или pgpass.conf."""
import os

import psycopg2


def get_conn():
    return psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "rpr25"),
        user=os.getenv("PGUSER", "postgres"),
        options="-c search_path=anikiev_l",
        connect_timeout=5,
    )


def test_connection():
    """Тесты работают только с временной БД, которую создаёт run_checks.py."""
    if os.getenv("PGDATABASE") != "prices_ci" or os.getenv("PGHOST") != "127.0.0.1":
        raise RuntimeError("Запустите python run_checks.py для создания тестовой БД")
    return get_conn()
