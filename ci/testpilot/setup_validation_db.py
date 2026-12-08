"""Create the Oracle validation fixtures in a Test Pilot database."""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from adbc_driver_manager import dbapi


ROOT = Path(__file__).resolve().parents[2]
DRIVER = ROOT / "target" / "debug" / "libadbc_oracle.so"
SQL_FILE = ROOT / "ci" / "testpilot" / "validation_setup.sql"


def main() -> None:
    admin_user = os.environ["TESTPILOT_ADMIN_USER"]
    admin_password = os.environ["TESTPILOT_ADMIN_PASSWORD"]
    connect_string = os.environ["TESTPILOT_CONNECT_STRING"]

    if not DRIVER.is_file():
        raise FileNotFoundError(f"Built Oracle driver not found: {DRIVER}")

    validation_password = secrets.token_hex(24)
    print(f"::add-mask::{validation_password}")

    sql = SQL_FILE.read_text(encoding="utf-8").replace(
        "__VALIDATION_PASSWORD__", validation_password
    )
    if "__VALIDATION_PASSWORD__" in sql:
        raise ValueError("Validation password placeholder was not replaced")

    with dbapi.connect(
        driver=str(DRIVER),
        db_kwargs={
            "uri": connect_string,
            "username": admin_user,
            "password": admin_password,
        },
        autocommit=True,
    ) as connection:
        with connection.cursor() as cursor:
            for statement in sql.split(";"):
                statement = statement.strip()
                if statement:
                    cursor.execute(statement)

            cursor.execute(
                "SELECT SYS_CONTEXT('USERENV', 'DB_NAME') FROM SYS.DUAL"
            )
            catalog = cursor.fetchone()[0]

    if not catalog or any(char in catalog for char in "\r\n"):
        raise ValueError(f"Unexpected Oracle DB_NAME value: {catalog!r}")

    github_env = os.environ.get("GITHUB_ENV")
    if not github_env:
        raise RuntimeError("GITHUB_ENV is required to export validation settings")

    with Path(github_env).open("a", encoding="utf-8") as env_file:
        env_file.write("ADBC_ORACLE_TEST_USERNAME=VALIDATION\n")
        env_file.write(f"ADBC_ORACLE_TEST_PASSWORD={validation_password}\n")
        env_file.write(f"ADBC_ORACLE_TEST_URI={connect_string}\n")
        env_file.write(f"ADBC_ORACLE_TEST_CATALOG={catalog}\n")


if __name__ == "__main__":
    main()
