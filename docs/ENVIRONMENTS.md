# Environments and secrets

Source: Security design, section 8. Separate test and live. No real customer data in test.

| | development | test | live |
|---|---|---|---|
| Used for | You, on this computer | Automatic checks, later the cloud test site | Real customers |
| Data | Fake only | Fake only | Real |
| Database | local `ims_dev` | local `ims_test` (later a separate Cloud SQL test database) | Cloud SQL `ims` |
| Settings from | `env/development.env` | `env/test.env` | Environment variables only. No file is read. |
| Passwords from | random, made by setup, on this computer only | same | Google Secret Manager |

## Rules

1. **No secrets in code or in git.** `env/*.env` are ignored by git. Only `*.env.example` are saved.
2. **Settings are read from environment variables** (`backend/app/config.py`). The same code runs
   everywhere. Only the values differ.
3. **Guards** stop dangerous mixes. The backend will not start if live points at a local or
   `_test`/`_dev` database, if live has no passwords, if test does not use a `_test` database, or if
   development points at a non-local database. Covered by `tests/backend/test_config_guards.py`.
4. **Encrypted database connection** (`DB_SSLMODE`): optional on this computer (`prefer`). A
   database on another computer (for example Neon) must use `require` or stronger, otherwise the
   backend will not start. Cloud SQL sockets (`/cloudsql/...`) are exempt (Google encrypts them).
5. **Websites allowed to call the backend** (`CORS_ALLOWED_ORIGINS`): a comma-separated list of exact
   origins, never `*`. Default is the local page only. Live must be https and not local. The free
   pilot adds `https://jvnvn.github.io`. This list is not secret.
6. **Two database logins** (least privilege):
   - `ims_app`: the running backend. Cannot create tables, cannot skip row-level security.
   - `ims_migrator`: only the migration tool, run at release time.
   - Later (Phase 1): a separate owner-tools login with no permission on stock tables, and a
     restricted deletion permission for account closure (security design, sections 3 and 6).

## Managed secret store design (live and cloud test)

- Passwords live in **Google Secret Manager**, one secret each, for example
  `ims-live-db-app-password`, `ims-live-db-migrator-password`.
- Cloud Run gets a secret as an environment variable through "reference a secret" in the service
  settings. The Cloud Run service account is the only identity allowed to read the secret
  (role "Secret Manager Secret Accessor", on that secret only).
- The web app (browser) never receives a database password. Firebase's public web config
  (not secret) is the only thing in the web build.
- Firebase Authentication verification on the server uses the Cloud Run service account's own
  identity. No downloaded key file is created or stored.
- Rotating a password: add a new secret version, re-deploy, disable the old version.
- Live and test use **separate projects or at least separate databases and service accounts**.
  Recommendation: two Google Cloud projects (`ims-test`, `ims-live`) so a test mistake cannot touch
  live. This is a decision for the owner; see the checklist.
