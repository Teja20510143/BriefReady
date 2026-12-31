# Account recovery and PostgreSQL setup

A session expires after eight hours. Expiration leaves saved accounts and briefs intact. Sign in with the original method. Google and GitHub accounts do not automatically have an email password. The password form returns the same error for a missing account and an incorrect password.

## Preserve existing records first

1. If an editor is still open, keep that tab open and export private copies before refreshing or signing out. Save any unsaved edits separately. Only saved briefs appear in history.
2. Check the running revision before restarting, deploying or changing Render settings. The old backend uses SQLite even with a PostgreSQL URL configured. [Render Free](https://render.com/docs/free) can lose local files on spin-down, restart or deployment. A code rollback cannot restore runtime files.
3. Check the original machine, persistent volumes and database backups. A local Mac database contains records from the local server only. If Neon has data, verify the project, branch, database, schema and row counts privately. Preserve that database and investigate available recovery points on a separate branch. Never overwrite an existing database or merge accounts based on email alone.

## Back up an accessible SQLite file

Run from this checkout on the machine holding the file. Adjust the source path for a custom DB_PATH. This command uses SQLite's backup API and refuses to create an empty source or overwrite an existing backup.

```sh
python3 -m backend.app.backup_sqlite data/briefready.db "$HOME/briefready-recovery.db"
```

Keep the backup private and off the ephemeral host. It contains sensitive records, including client data and password hashes. Never post it in chat or commit it to Git. If the database is gone, look for older backups and exported documents.

## Test the cutover separately

Set DATABASE_URL privately to the [Neon connection string](https://neon.com/docs/connect/connect-from-any-app) for a dedicated database with TLS. Use a direct connection for imports. The app also supports the pooled URL. Keep credentials out of logs and screenshots.

For a surviving SQLite backup, install requirements in a virtual environment. The importer reads DATABASE_URL from the environment or a private .env. Use an empty destination. First validate the data in a transaction that rolls back. Only run the second command once the destination and counts are verified and changes to the source have stopped.

```sh
python3 -m backend.app.import_sqlite "$HOME/briefready-recovery.db"
python3 -m backend.app.import_sqlite "$HOME/briefready-recovery.db" --apply
```

The importer keeps IDs, password hashes, provider identities, saved briefs, themes and logos. It refuses nonempty targets and deliberately skips sessions. Sign in again after import. When an original PostgreSQL database already holds the data, test with a compatible branch of that database instead. An empty database cannot restore a missing account.

## Deploy after recovery checks

- Stage the storage fix together with DATABASE_URL. Environment changes may cause a deployment, so preserve data first. Keep BASE_URL set to the public HTTPS origin and preserve SESSION_SECRET and OAuth settings. Leave MAIL_OWNER_ID unset until its account ID and ownership are verified in the destination.
- In staging, check /health, a returning sign-in, a saved brief and a profile setting. Confirm a second account cannot see the first account's history. Repeat after a restart. Keep backups and stop the cutover if counts differ.
- Without DATABASE_URL, local development uses data/briefready.db. Self-hosted production may use an explicit DB_PATH on a persistent volume. Render always requires PostgreSQL. Connection failures never switch storage engines.

## Developer checks

Run `python -m pytest -q backend/tests`. For PostgreSQL restart and import tests, set BRIEFREADY_TEST_POSTGRES to a disposable local PostgreSQL URL with database creation permission. Tests create and drop only their own randomly named test databases. They do not use production DATABASE_URL.
