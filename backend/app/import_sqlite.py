"""Copy a consistent SQLite backup to an empty BriefReady PostgreSQL database."""
import argparse
import os
import sqlite3
from contextlib import closing
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql

from .storage import ROOT, Storage, schema

# Session cookies are deliberately not migrated. Users sign in again.
TABLES = {
    "users": ("id", "email", "password", "identity"),
    "briefs": ("id", "uid", "title", "body", "updated"),
    "account_settings": ("uid", "theme", "logo"),
}


def copy_backup(path, target, *, apply=False):
    if not target.url:
        raise ValueError("Set DATABASE_URL to an empty PostgreSQL database.")
    uri = Path(path).resolve(strict=True).as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as source:
        source.execute("PRAGMA query_only=ON")
        source.execute("BEGIN")
        if source.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise ValueError("SQLite backup integrity check failed.")
        tables = {r[0] for r in source.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"users", "briefs"} <= tables:
            raise ValueError("The backup must include users and briefs.")
        counts = {t: source.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                  for t in TABLES if t in tables}
        if not counts["users"]:
            raise ValueError("The backup contains no accounts.")
        with target.transaction() as db:
            for statement in schema(True):
                db.execute(statement)
            db.execute("LOCK TABLE users, briefs, account_settings, sessions IN ACCESS EXCLUSIVE MODE NOWAIT")
            for table in (*TABLES, "sessions"):
                if db.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone():
                    raise ValueError("Target is not empty. No accounts were merged or replaced.")
            for table, count in counts.items():
                columns = ",".join(TABLES[table])
                with db.cursor() as cur, cur.copy(f"COPY {table} ({columns}) FROM STDIN") as stream:
                    for row in source.execute(f"SELECT {columns} FROM {table}"):
                        stream.write_row(row)
                if db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] != count:
                    raise ValueError("Row count mismatch. Import cancelled.")
            for table in ("users", "briefs"):
                next_id = db.execute(f"SELECT COALESCE(MAX(id),0)+1 FROM {table}").fetchone()[0]
                db.execute(sql.SQL("ALTER TABLE {} ALTER COLUMN id RESTART WITH {}")
                           .format(sql.Identifier(table), sql.Literal(next_id)))
            if not apply:
                db.rollback()  # Dry-run includes constraints and sequence setup.
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup", type=Path, help="A consistent private backup of briefready.db")
    parser.add_argument("--apply", action="store_true", help="Commit after all checks succeed")
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    try:
        if not os.environ.get("DATABASE_URL"):
            raise ValueError("Set DATABASE_URL before importing.")
        result = copy_backup(args.backup, Storage(), apply=args.apply)
    except (psycopg.Error, sqlite3.Error, OSError, ValueError, RuntimeError):
        # Exceptions from COPY can contain data. Do not print them.
        parser.exit(1, "Import failed. Check the backup, credentials and empty target. Verify target counts before retrying.\n")
    print("Committed" if args.apply else "Dry run rolled back", result)
