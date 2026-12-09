# Row-level security (RLS) and cross-business test plan

Plan only. The tables do not exist yet, so Phase 0 has one placeholder test
(`tests/cross_business/test_placeholder.py`). Source: Security design sections 4 and 6,
Database design section 4, Build phases section 4.

## What the suite proves

Logged in as Business A, nothing of Business B can be read, changed, counted, or referred to.
It runs before **every** release (`.\check.ps1`, marker `cross_business`).

## How the tests will work (from Phase 1)

1. A fixture creates two fake businesses, A and B, each with one administrator and fake data.
2. Each test opens the backend as A's administrator (a test login token) and tries to touch B.
3. The same checks run again directly in the database as the app login, with the session set
   to A's business, to prove RLS holds even if application code is wrong.

## Checks, per table (added as each table is created)

| Check | Expected |
|---|---|
| Read B's rows as A (SELECT) | zero rows |
| Insert a row with B's business ID as A | rejected |
| Update or delete B's row as A | zero rows changed |
| Move own row to B (update business ID) | rejected |
| No business set on the session | zero rows, never "all rows" |
| App login attributes | not superuser, not BYPASSRLS, not table owner (**already tested in Phase 0**) |
| Ledger and audit log | app login can add and read, cannot update or delete |
| Owner-tools login | no permission at all on stock, product, supplier, report tables |

## Checks, per endpoint and file route (added as each is created)

- Request for B's record by ID while logged in as A: "not found" (not "forbidden", to not leak existence).
- A business ID sent in the request body, query or header is ignored. The server uses the login.
- Lists, searches, counts, reports and Excel exports contain only A's rows.
- File download, attachment and error-file routes check the business before returning a file.
- Not logged in: login and password reset only.
- Closed business: export only.

## Rule for the team

A table or endpoint is **not finished** until its cross-business checks exist and pass.
A new table needs RLS enabled **and forced** (`FORCE ROW LEVEL SECURITY`) in the same migration.
