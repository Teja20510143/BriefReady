"""Back up an existing BriefReady SQLite file, including committed WAL changes."""
import argparse
import os
import sqlite3
from contextlib import closing
from pathlib import Path


def backup(path, destination):
    uri = path.resolve(strict=True).as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as source:
        source.execute("PRAGMA query_only=ON")
        source.execute("BEGIN")
        counts = tuple(source.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                       for t in ("users", "briefs"))
        if not counts[0]:
            raise ValueError("No accounts found in this file.")
        # Never overwrite a previous recovery point.
        descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(descriptor)
        try:
            with closing(sqlite3.connect(destination)) as target:
                source.backup(target)
                if target.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                    raise ValueError("Backup integrity check failed.")
        except BaseException:
            destination.unlink()
            raise
        return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        users, briefs = backup(args.source, args.destination)
    except (OSError, sqlite3.Error, ValueError) as exc:
        parser.exit(1, f"Backup unsuccessful. {exc}\n")
    print(f"Verified private backup of {users} accounts and {briefs} briefs. Keep this file private.")
