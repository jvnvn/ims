# Free pilot: Render (backend) + Neon (database) + GitHub Pages (web page)

TEST / PILOT ONLY. Fake data only. This is not the real launch setup (that stays Google Cloud).
Free plans sleep when idle, have small limits, and Render says free services are not for
production. Nothing here stores a password in the repository.

## What you type into Render (Web Service)

| Field | Value |
|---|---|
| Language | Python 3 |
| Branch | `main` |
| Region | Singapore |
| Root Directory | `backend` |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Instance type | Free |
| Health Check Path | leave empty (a short database hiccup should not restart the service) |

The health check address of the running backend is `https://<your-service>.onrender.com/api/health`.

## Environment variables on Render (typed by you on the Render page, never in chat or git)

| Name | Value |
|---|---|
| `PYTHON_VERSION` | `3.11.11` (the version the automatic checks use; also set in `.python-version`) |
| `APP_ENV` | `test` |
| `DB_HOST` | the Neon host name, like `ep-xxxx.ap-southeast-1.aws.neon.tech` (direct, no `-pooler`) |
| `DB_PORT` | `5432` |
| `DB_NAME` | `ims_test` (must end with `_test`) |
| `DB_USER` | `ims_app` |
| `DB_PASSWORD` | the password of `ims_app` (mark it secret on Render) |
| `DB_SSLMODE` | `require` (or `verify-full`, see below) |
| `DB_SSLROOTCERT` | only with `verify-full`: `system` |
| `CORS_ALLOWED_ORIGINS` | `https://jvnvn.github.io,http://localhost:5173` |

`DB_MIGRATOR_USER` / `DB_MIGRATOR_PASSWORD` are NOT needed on Render: the running backend never
migrates. Migrations run from your own computer (next section).

## Run the migrations from your own computer

After the Neon database exists and `ims_migrator` has its password:

```powershell
cd D:\IMS\app
.\scripts\migrate_remote.ps1            # add -Verify to also check the server certificate
```

It asks for the host, shows what it is about to do, asks you to type YES, then asks for the
password (hidden). Nothing is saved to a file, to git or to your command history. It only accepts
a database name ending in `_test`, only the `ims_migrator` login, and refuses local computers.

## Which encryption mode for Neon

* Neon always refuses unencrypted connections.
* `require` encrypts the connection. In standard PostgreSQL clients it does **not** check who the
  server is. Neon's own page says `require` verifies the certificate, which differs from standard
  PostgreSQL documentation, so treat that as unclear. Fine for the fake-data pilot.
* `verify-full` also checks the server's identity and is what Neon recommends. It needs no Neon
  file: set `DB_SSLROOTCERT=system` to use the computer's trusted certificate list.
* Checked locally: the setting is accepted and refuses a server without encryption. NOT yet
  checked against a real Neon server (no account exists), so try `verify-full` first on the test
  database and fall back to `require` if it fails.
* The rule is unchanged: a database on another computer must use `require` or stronger, and live
  never accepts weaker settings.
