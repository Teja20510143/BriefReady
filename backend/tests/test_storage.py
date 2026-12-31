"""Check storage selection, restart behavior, and importing an optional old database."""
import os

import psycopg
import pytest

from backend.app.storage import Storage
from backend.app.import_sqlite import copy_backup
from backend.app.backup_sqlite import backup as create_backup


@pytest.mark.parametrize("env", [
    {"APP_ENV":"production"}, {"RENDER":"true", "DB_PATH":"local.db"},
    {"BASE_URL":"https://example.onrender.com"}, {"RENDER_SERVICE_ID":"test"},
    {"DATABASE_URL":"not-a-url"},
    {"APP_ENV":"production","DATABASE_URL":"postgresql://localhost/db?sslmode=disable"},
])
def test_cannot_fall_back_to_disposable_file(env):
    with pytest.raises(RuntimeError):
        Storage(env)


def test_local_storage_and_url_precedence(tmp_path):
    path = tmp_path / "test.db"
    env = {"DB_PATH":str(path), "APP_ENV":"production",
           "DATABASE_URL":"postgresql://db.example/test?sslmode=verify-full"}
    store = Storage(env)
    assert store.url and store.pg_options["sslmode"] == "verify-full"
    assert not path.exists()
    local = Storage({"DB_PATH":str(path)})
    local.initialize()
    key = local.sql("INSERT INTO users(email) VALUES(?)", "local@example.invalid", insert_id=True)
    assert Storage({"DB_PATH":str(path)}).sql("SELECT id FROM users") == [(key,)]


@pytest.fixture
def postgres():
    url = os.getenv("BRIEFREADY_TEST_POSTGRES")
    if not url:
        pytest.skip("Requires a disposable PostgreSQL instance")
    # Never run the integration suite in the application's own database.
    import secrets
    from psycopg import sql
    from psycopg.conninfo import conninfo_to_dict
    options = conninfo_to_dict(url)
    assert options["host"] in ("localhost", "127.0.0.1", "::1")
    name = "br_test_" + secrets.token_hex(8)
    identifier = sql.Identifier(name)
    with psycopg.connect(url, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(identifier))
        try:
            from urllib.parse import urlsplit
            yield Storage({"DATABASE_URL":urlsplit(url)._replace(path="/"+name).geturl()})
        finally:
            admin.execute(sql.SQL("DROP DATABASE {}").format(identifier))


def test_postgres_restart_and_account_isolation(postgres):
    import subprocess
    import sys
    from pathlib import Path
    code = """
from backend.app.main import app
from fastapi.testclient import TestClient
url="http://127.0.0.1:8000"
client = TestClient(app, base_url=url, headers={"origin":url,"x-briefready":"1"})
account = dict(email="Returning@Example.invalid", password="Testing-87!")
brief = dict(title="Bakery", source="Online store", draft=dict(
    confirmed=[], unclear=[], missing=[], proposed=[], questions=["Which products?"]))
"""
    steps = [
        """
assert client.post("/api/signup",json=account).status_code == 200
assert client.post("/api/signup",json=account).status_code == 409
assert client.put("/api/profile/theme",json={"theme":"dark"}).is_success
assert client.put("/api/profile/logo", content=bytes(160*160*4),
                  headers={"content-type":"application/octet-stream"}).is_success
assert client.post("/api/briefs",json=brief).json()["id"] == 1
print(client.cookies["br"])
""",
        """
import sys
client.cookies.set("br",sys.stdin.read().strip())
assert client.get("/api/me").json()["theme"] == "dark"
assert client.get("/api/profile/logo").content.startswith(b"\\x89PNG")
assert client.get("/api/briefs/1").json() == brief
client.cookies.clear()
assert client.post("/api/login",json={**account,"password":"Wrong-456!"}).status_code == 401
assert client.post("/api/login",json=account).is_success
assert len(client.get("/api/briefs").json()) == 1
assert client.put("/api/briefs/1",json={**brief,"title":"Revised"}).is_success
assert client.post("/api/logout",json={}).is_success
assert client.post("/api/signup",json={**account,"email":"two@example.invalid"}).is_success
assert client.get("/api/briefs").json() == []
assert client.get("/api/briefs/1").status_code == 404
"""
    ]
    env = dict(os.environ, DATABASE_URL=postgres.url, APP_ENV="development",
               BASE_URL="http://127.0.0.1:8000", RENDER="", RENDER_SERVICE_ID="")
    output = ""
    for step in steps:
        result = subprocess.run([sys.executable, "-B", "-c", code+step], env=env, text=True,
                                cwd=Path(__file__).resolve().parents[2], input=output, capture_output=True)
        assert not result.returncode, result.stderr
        output = result.stdout


def test_import_is_atomic_and_preserves_ownership(postgres, tmp_path):
    from argon2 import PasswordHasher
    old = tmp_path / "live.db"
    backup = tmp_path / "old.db"
    src = Storage({"DB_PATH":str(old)})
    src.initialize()
    ph = PasswordHasher()
    src.sql("INSERT INTO users(id,email,password) VALUES(7,?,?)","a@example.invalid", ph.hash("Test-123!"))
    src.sql("INSERT INTO users(id,email,identity) VALUES(9,?,?)","b@example.invalid","google:test")
    src.sql("INSERT INTO account_settings VALUES(7,'dark',?)", b"\x00\xff")
    src.sql("INSERT INTO sessions VALUES('old',7,9999999999)")
    src.sql("INSERT INTO briefs VALUES(26,7,'Private',?,0)", '{"source":"store"}')
    assert create_backup(old,backup) == (2,1)
    before = backup.read_bytes()
    with pytest.raises(FileExistsError):
        create_backup(old,backup)
    assert copy_backup(backup, postgres)["users"] == 2
    assert postgres.sql("SELECT to_regclass('users')") == [(None,)]
    copy_backup(backup, postgres, apply=True)
    assert backup.read_bytes() == before
    assert ph.verify(postgres.sql("SELECT password FROM users WHERE id=7")[0][0], "Test-123!")
    assert postgres.sql("SELECT id FROM users WHERE identity=?", "google:test") == [(9,)]
    assert postgres.sql("SELECT uid,logo FROM account_settings") == [(7, b"\x00\xff")]
    assert postgres.sql("SELECT * FROM sessions") == []
    assert postgres.sql("SELECT uid,body FROM briefs") == [(7, '{"source":"store"}')]
    with pytest.raises(ValueError, match="not empty"):
        copy_backup(backup, postgres, apply=True)
    assert postgres.sql("INSERT INTO users(email) VALUES(?)","c@example.invalid",insert_id=True) == 10
    assert postgres.sql("INSERT INTO briefs(uid,title,body,updated) VALUES(10,'Next','{}',1)",insert_id=True) == 27
    with pytest.raises(FileNotFoundError):
        copy_backup(tmp_path / "missing.db",postgres)


def test_backup_does_not_create_an_empty_source(tmp_path):
    source = tmp_path / "absent.db"
    target = tmp_path / "copy.db"
    with pytest.raises(FileNotFoundError):
        create_backup(source, target)
    assert not source.exists() and not target.exists()


def test_import_rolls_back_bad_ownership(postgres, tmp_path):
    import sqlite3
    from contextlib import closing
    path = tmp_path / "bad.db"
    src = Storage({"DB_PATH":str(path)})
    src.initialize()
    src.sql("INSERT INTO users(id,email) VALUES(1,'sample@example.invalid')")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA foreign_keys=OFF")
        db.execute("INSERT INTO briefs VALUES(1,99,'Orphan','{}',0)")
    postgres.initialize()
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        copy_backup(path, postgres, apply=True)
    assert postgres.sql("SELECT id FROM users") == []
