# Inventory Management System: app (Phase 0 skeleton)

A runnable skeleton that proves the pieces connect. **No business features yet.**
Planning documents (the source of truth) are in `D:\IMS`.

## What is in the folders

| Folder | What it holds |
|---|---|
| `backend/` | Python backend (FastAPI). Phase 0: one health-check endpoint. |
| `frontend/` | React + TypeScript web app. Phase 0: one empty page that calls the health check. |
| `migrations/` | Database migration tool (Alembic) with one empty first migration. |
| `tests/` | `backend/` tests and the `cross_business/` suite (runs before every release). |
| `env/` | Settings per environment. Only `.example` files are saved in git. No secrets. |
| `scripts/` | Helper that runs the local database. |
| `docs/` | Cloud setup checklist, environments, free pilot setup (Render + Neon), row-level-security test plan, later list. |
| `.local/` | Local database and downloads. Created by setup. Not saved in git. |

## First time (about 5 to 10 minutes)

Needs Python 3.11 and Node.js (already on this computer). Open PowerShell in `D:\IMS\app`:

```powershell
.\dev.ps1 setup
```

It installs the Python and web packages inside this folder, downloads a portable PostgreSQL
(about 320 MB, into `.local`, no administrator rights, nothing installed on Windows) and creates
two fake-data databases: `ims_dev` (for you) and `ims_test` (for automatic checks).

## Start the app (one command per part)

| Part | Command | Then open |
|---|---|---|
| Database | `.\dev.ps1 db` (the next two start it for you) | none |
| Database tables | `.\dev.ps1 migrate` | none |
| Backend | `.\dev.ps1 backend` (keep window open) | http://127.0.0.1:8000/api/health |
| Web app | `.\dev.ps1 frontend` (second window) | http://localhost:5173 |

The web page should say **"Backend OK, database OK"**. If the backend is off it says so.
Stop the database with `.\dev.ps1 stop`.

## Run all automatic checks (one command)

```powershell
.\check.ps1
```

Runs: backend lint (ruff), type check (mypy), tests (pytest, including the cross-business
suite), web lint (eslint), type check (tsc) and tests (vitest). It prints PASS or FAIL for each
step and ends with `ALL CHECKS PASSED` (exit code 0) or a failure count.

## Free test site (GitHub Pages, test and pilot only, nothing real)

The web app can be published as a public test site at `https://jvnvn.github.io/ims/`
by the workflow `.github/workflows/pages.yml`. The whole repository is public, so it must
never hold real business data or secrets. The site finds its backend through one public
repository variable named `API_URL` (set it in GitHub: Settings > Secrets and variables >
Actions > Variables). Without it the page says "Backend not connected" and nothing breaks.
To try the built site on your computer: `cd frontend; npm run build; npx vite preview`, then
open http://localhost:4173/ims/.

## Safety rules built in

- No passwords in code. Settings come from environment variables. See `docs/ENVIRONMENTS.md`.
- The backend refuses to start with a mix such as live settings pointing at a test database.
- The backend's database login is not allowed to skip row-level security
  (checked by the cross-business suite).

## Not in Phase 0

Anything else is on `docs/LATER.md`. Cloud setup is a written checklist only:
`docs/CLOUD_SETUP_CHECKLIST.md`. Nothing has been created in the cloud.
