"""Один и тот же запуск для Windows и GitHub Actions, без доступа к рабочей базе."""
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile

import psycopg2

ROOT = Path(__file__).resolve().parent


def pg_bin():
    """На Runner есть PGBIN. На обычном ПК проверяем также PATH и Program Files."""
    paths = []
    if os.getenv("PGBIN"):
        paths.append(Path(os.environ["PGBIN"]))
    if shutil.which("initdb"):
        paths.append(Path(shutil.which("initdb")).parent)
    for version in ("18", "17"):
        paths.append(Path(os.getenv("ProgramFiles", r"C:\Program Files")) /
                     "PostgreSQL" / version / "bin")
    for path in paths:
        if (path / "initdb.exe").exists():
            return path
    raise RuntimeError("Укажите PGBIN — папку bin PostgreSQL 17 или 18.")


def run_checks(tmp, demo):
    # Чужие параметры подключения не должны влиять на тесты.
    env = {k: v for k, v in os.environ.items() if not k.startswith("PG")}
    tools = pg_bin()
    env["PYTHONUTF8"] = "1"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
    password = secrets.token_urlsafe(24)
    env.update(PGHOST="127.0.0.1", PGPORT=port, PGUSER="ci_user",
               PGPASSWORD=password, PGDATABASE="prices_ci", PGCLIENTENCODING="UTF8")
    data = tmp / "data"
    log = tmp / "server.log"
    pwfile = tmp / "pw.txt"
    pwfile.write_text(password + "\n", encoding="ascii")

    def run(*args, timeout=180):
        subprocess.run(args, cwd=ROOT, env=env, check=True, timeout=timeout)

    print("1. Создание временного кластера PostgreSQL", flush=True)
    run(tools / "initdb.exe", "-D", data, "-U", "ci_user", "-A", "scram-sha-256",
        "--pwfile", pwfile, "--encoding=UTF8", "--locale=C",
        "--locale-provider=builtin", "--builtin-locale=C.UTF-8", "--no-sync")
    pwfile.unlink()
    ctl = tools / "pg_ctl.exe"
    try:
        run(ctl, "-D", data, "-l", log, "-o", f"-h 127.0.0.1 -p {port}", "-w", "start")
        run(tools / "createdb.exe", "prices_ci")
        print("2. Создание схемы и тестовых записей", flush=True)
        conn = psycopg2.connect(host="127.0.0.1", port=port, user="ci_user",
                                password=password, dbname="prices_ci", connect_timeout=5)
        try:
            with conn, conn.cursor() as cur:
                for path in ("init.sql", "tests/fixtures.sql"):
                    cur.execute((ROOT / path).read_text(encoding="utf-8"))
                env["DEMO_PASSWORD"] = secrets.token_hex(5)
                cur.execute("SELECT add_user(%s,%s,%s,%s)",
                            ("demo", env["DEMO_PASSWORD"], "Демо", "Администратор"))
        finally:
            conn.close()

        if demo:
            print("Логин demo, одноразовый пароль", env["DEMO_PASSWORD"], flush=True)
            run(sys.executable, "gui.py", timeout=None)
        else:
            print("3. Запуск gui.py", flush=True)
            run(sys.executable, "gui.py", "--smoke-test", timeout=30)
            print("4. Проверка PostgreSQL и интерфейса wxPython", flush=True)
            run(sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v",
                timeout=180)
    finally:
        if (data / "postmaster.pid").exists():
            run(ctl, "-D", data, "-m", "fast", "-w", "stop")
        if sys.exc_info()[0] and log.exists():
            print(log.read_text(encoding="utf-8", errors="replace")[-1600:])


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="Запуск с учебными данными")
    args = parser.parse_args()
    if os.getenv("GITHUB_ACTIONS") == "true":
        # На Windows Runner процесс PostgreSQL должен унаследовать доступ к папке.
        tmp = Path(os.environ["RUNNER_TEMP"]) / ("prices_" + secrets.token_hex(8))
        tmp.mkdir()
        try:
            run_checks(tmp, args.demo)
        finally:
            shutil.rmtree(tmp)
    else:
        with tempfile.TemporaryDirectory(prefix="prices_") as folder:
            run_checks(Path(folder), args.demo)
    print("Временная база удалена.")
