"""Local development PostgreSQL, kept entirely inside D:\\IMS\\app\\.local (nothing installed globally).

Commands:  setup | start | stop | status

`setup` downloads a portable PostgreSQL (once), creates an empty database cluster, creates two
databases (ims_dev, ims_test) and two logins, and writes env/development.env and env/test.env
with random passwords. It never contacts the cloud and holds no real data.
"""

from __future__ import annotations

import secrets
import subprocess  # noqa: S404
import sys
import urllib.request
import zipfile
from pathlib import Path

import psycopg
from psycopg import sql

APP_DIR = Path(__file__).resolve().parents[1]
LOCAL = APP_DIR / ".local"
PG_ZIP = LOCAL / "downloads" / "pg.zip"
PG_URL = "https://get.enterprisedb.com/postgresql/postgresql-17.5-1-windows-x64-binaries.zip"
PG_HOME = LOCAL / "pgsql"
PG_BIN = PG_HOME / "bin"
PG_DATA = LOCAL / "pgdata"
PG_LOG = LOCAL / "postgres.log"
SUPER_PW_FILE = LOCAL / "superuser.pw"
PORT = 5433
HOST = "127.0.0.1"
DATABASES = {"development": "ims_dev", "test": "ims_test"}
APP_USER = "ims_app"
MIGRATOR_USER = "ims_migrator"


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603
        args, capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL
    )


def is_running() -> bool:
    result = run(str(PG_BIN / "pg_ctl.exe"), "status", "-D", str(PG_DATA))
    return result.returncode == 0


def download_and_unpack() -> None:
    if (PG_BIN / "pg_ctl.exe").is_file():
        return
    PG_ZIP.parent.mkdir(parents=True, exist_ok=True)
    if not PG_ZIP.is_file():
        print("Downloading portable PostgreSQL 17 (about 320 MB, once)...")
        urllib.request.urlretrieve(PG_URL, PG_ZIP)  # noqa: S310 (fixed https URL)
    print("Unpacking PostgreSQL...")
    with zipfile.ZipFile(PG_ZIP) as archive:
        archive.extractall(LOCAL)  # zip contains a top-level "pgsql" folder
    if not (PG_BIN / "pg_ctl.exe").is_file():
        sys.exit("PostgreSQL unpack failed: pg_ctl.exe not found")


def start() -> None:
    if is_running():
        print(f"PostgreSQL already running on {HOST}:{PORT}")
        return
    # No pipes: the server would keep them open and hang us. Its own log file is PG_LOG.
    result = subprocess.run(  # noqa: S603
        [
            str(PG_BIN / "pg_ctl.exe"),
            "start",
            "-D",
            str(PG_DATA),
            "-l",
            str(PG_LOG),
            "-w",
            "-o",
            f"-p {PORT} -c listen_addresses={HOST}",
        ],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if result.returncode != 0:
        sys.exit(f"Could not start PostgreSQL. See {PG_LOG}")
    print(f"PostgreSQL running on {HOST}:{PORT}")


def stop() -> None:
    if not is_running():
        print("PostgreSQL is not running")
        return
    run(str(PG_BIN / "pg_ctl.exe"), "stop", "-D", str(PG_DATA), "-m", "fast", "-w")
    print("PostgreSQL stopped")


def status() -> None:
    print("running" if is_running() else "stopped")
    sys.exit(0 if is_running() else 1)


def write_env_files(app_pw: str, migrator_pw: str) -> None:
    env_dir = APP_DIR / "env"
    for app_env, db_name in DATABASES.items():
        target = env_dir / f"{app_env}.env"
        target.write_text(
            f"APP_ENV={app_env}\n"
            f"DB_HOST={HOST}\nDB_PORT={PORT}\nDB_NAME={db_name}\n"
            f"DB_USER={APP_USER}\nDB_PASSWORD={app_pw}\n"
            f"DB_MIGRATOR_USER={MIGRATOR_USER}\nDB_MIGRATOR_PASSWORD={migrator_pw}\n",
            encoding="utf-8",
        )
        print(f"Wrote {target.relative_to(APP_DIR)} (local-only passwords, not saved in git)")


def superuser_connect(dbname: str = "postgres") -> psycopg.Connection[tuple[object, ...]]:
    password = SUPER_PW_FILE.read_text(encoding="utf-8").strip()
    return psycopg.connect(
        host=HOST,
        port=PORT,
        user="postgres",
        password=password,
        dbname=dbname,
        autocommit=True,
    )


def setup() -> None:
    LOCAL.mkdir(exist_ok=True)
    download_and_unpack()
    if not (PG_DATA / "PG_VERSION").is_file():
        SUPER_PW_FILE.write_text(secrets.token_urlsafe(24), encoding="utf-8")
        result = run(
            str(PG_BIN / "initdb.exe"),
            "-D",
            str(PG_DATA),
            "-U",
            "postgres",
            "-A",
            "scram-sha-256",
            f"--pwfile={SUPER_PW_FILE}",
            "-E",
            "UTF8",
            "--locale=C",
        )
        if result.returncode != 0:
            sys.exit(f"initdb failed:\n{result.stdout}{result.stderr}")
        print("Created an empty local database cluster")
    start()

    env_files_exist = all((APP_DIR / "env" / f"{e}.env").is_file() for e in DATABASES)
    app_pw = secrets.token_urlsafe(24)
    migrator_pw = secrets.token_urlsafe(24)
    with superuser_connect() as conn:
        existing = {r[0] for r in conn.execute("SELECT rolname FROM pg_roles").fetchall()}
        if env_files_exist and {APP_USER, MIGRATOR_USER} <= existing:
            print("Logins and env files already exist, leaving them as they are")
        else:
            for role, pw, extra in (
                (APP_USER, app_pw, "NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE"),
                (MIGRATOR_USER, migrator_pw, "NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE"),
            ):
                verb = "ALTER" if role in existing else "CREATE"
                conn.execute(
                    sql.SQL("{} ROLE {} LOGIN {} PASSWORD {}").format(
                        sql.SQL(verb),
                        sql.Identifier(role),
                        sql.SQL(extra),
                        sql.Literal(pw),
                    )
                )
            write_env_files(app_pw, migrator_pw)
        have_dbs = {r[0] for r in conn.execute("SELECT datname FROM pg_database").fetchall()}
        for db_name in DATABASES.values():
            if db_name not in have_dbs:
                conn.execute(
                    sql.SQL("CREATE DATABASE {} OWNER {}").format(
                        sql.Identifier(db_name), sql.Identifier(MIGRATOR_USER)
                    )
                )
            conn.execute(
                sql.SQL("REVOKE ALL ON DATABASE {} FROM PUBLIC").format(sql.Identifier(db_name))
            )
            conn.execute(
                sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
                    sql.Identifier(db_name), sql.Identifier(APP_USER)
                )
            )
    print("Local database ready: ims_dev (development) and ims_test (automated tests)")


COMMANDS = {"setup": setup, "start": start, "stop": stop, "status": status}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        sys.exit(f"usage: local_db.py {{{'|'.join(COMMANDS)}}}")
    COMMANDS[sys.argv[1]]()
