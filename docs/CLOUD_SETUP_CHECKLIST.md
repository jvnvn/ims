# Cloud setup checklist (written only, nothing has been created)

**Status:** Not started. Every step needs the owner's approval first. No Google Cloud or Firebase
account, project, billing or resource exists yet. No credentials have been entered anywhere.

## About the costs

All prices below are **rough, unverified planning figures** from public pages and third-party
trackers, in US dollars. Google's own pricing must be confirmed with the Google pricing
calculator before launch (this is already a Phase 7 launch check). Regions change prices.
Where I could not find a figure, it says "confirm".

Expected small-scale monthly cost while testing: roughly **$10 to $35** (mostly the database).
For live with one business and a small shared-core database: roughly **$15 to $45**.
A dedicated-core database (recommended for live, because shared-core has no uptime guarantee)
costs noticeably more, which is the Phase 7 decision. Unverified.

## Who does what

- **Owner:** anything that needs your Google account, billing card, or an "I agree" box.
  Marked **[OWNER]**.
- **Builder (me):** configuration after you give me access, marked **[BUILDER]**. I will never
  ask for your password in chat. Access is given by adding the builder's work account as a
  project member, or by you running the commands I write for you.

## Steps, in order

### 1. Decide the layout (owner decision, free)
- [ ] **[OWNER]** Choose: two Google Cloud projects (`ims-test` and `ims-live`, recommended, so
  test can never touch real data) or one project with separate databases. Two projects cost the
  same unless both databases run all month.
- [ ] **[OWNER]** Choose a region (one near your businesses, for example Singapore
  `asia-southeast1`). Keep the same region for everything. Prices differ by region (confirm).

### 2. Google account and billing
- [ ] **[OWNER]** Sign in with a Google account that you will keep long term (a work account
  that the business owns, not a personal one you might lose).
- [ ] **[OWNER]** Create a Cloud Billing account and add a payment card.
  Cost: free to create. New accounts may get free trial credit (confirm current offer).
- [ ] **[OWNER]** Set a budget alert (for example $30 a month, alerts at 50% and 100%). Free.
  A budget alert warns you but does not stop spending.

### 3. Google Cloud project
- [ ] **[OWNER]** Create the project(s) and link billing. Free.
- [ ] **[OWNER]** Turn on two-step verification on the Google account (free).
- [ ] **[BUILDER]** Enable the APIs: Cloud SQL Admin, Cloud Run, Secret Manager, Cloud Build /
  Artifact Registry, Cloud Storage, Identity Toolkit. Free to enable.
- [ ] **[BUILDER]** Create service accounts with the least permission each needs (backend,
  migrations, deploy).

### 4. Cloud SQL for PostgreSQL
- [ ] **[BUILDER]** Create instance: PostgreSQL 17, Enterprise edition, same region, small tier to
  start, SSD storage 10 GB with automatic growth limited, **no public access beyond what Cloud Run
  needs** (Cloud Run connects through Cloud SQL's built-in connector).
- [ ] **[BUILDER]** Create databases `ims` (live) or `ims_test` (test), and the two logins
  `ims_app` and `ims_migrator` with passwords from Secret Manager (step 5).
- Cost (unverified): shared-core `db-f1-micro` about $8 to $11 a month, `db-g1-small` about
  $26 a month; SSD storage about $0.17 per GB a month (10 GB about $1.70). Shared-core tiers have
  **no uptime guarantee** (Google says they are not covered by the Cloud SQL SLA), so they are for
  test only. A dedicated-core tier for live costs more (confirm, Phase 7).
- Turning the test database off when not in use saves most of its cost. Storage is still billed.

### 5. Secret Manager (managed secret store)
- [ ] **[BUILDER]** Store the database passwords as secrets, generated randomly, never shown in
  chat or code. Allow only the Cloud Run service account to read them. See `ENVIRONMENTS.md`.
- Cost: a few cents a month at this size (confirm; first secret versions have a free allowance).

### 6. Cloud Run (backend)
- [ ] **[BUILDER]** Add a Dockerfile (on the "later" list), build the container, deploy the
  backend as a service: connected to Cloud SQL, secrets attached, memory and time limits set,
  maximum instances set to 2 to 3 to cap cost.
- Cost (unverified): billed per use. Public pages list a monthly free allowance (about 2 million
  requests, plus free CPU and memory seconds). At 50 to 500 stock entries a day per business this
  is expected to stay near **$0 to $5 a month**. Confirm.
- Note: Cloud Run needs billing turned on.

### 7. Firebase project and Authentication
- [ ] **[OWNER]** Add Firebase to the same Google Cloud project (Firebase console, accept the
  terms). Free.
- [ ] **[BUILDER]** Turn on email and password sign-in, disable public sign-up (owner creates
  administrators, decision 15), set the password-reset email text.
- Cost (unverified): basic email sign-in is free at this scale.
- **Check before Phase 1 (possible extra cost):** two-step login (SEC1, required for the owner)
  in Firebase usually needs the upgraded "Identity Platform" option. Its price and which
  second-step methods are free (authenticator app versus text message) must be confirmed.
  If text messages are the only option they cost per message. I will confirm and report before
  Phase 1.

### 8. Cloud Storage (private files)
- [ ] **[BUILDER]** Create one **private** bucket per environment, same region, "uniform
  access", public access **prevented**, no public links. Layout: one folder per business.
  Lifecycle rule: delete uploaded, error and export files after 30 days (SEC3). Attachments
  follow the account-closure rule (Phase 6).
- Cost (unverified): about $0.02 to $0.03 per GB a month. Expected well under $1 a month.
- Note: Firebase's default storage bucket may require the pay-as-you-go plan (confirm). Using
  our own private bucket through the backend avoids exposing it to browsers.

### 9. Firebase Hosting (web app)
- [ ] **[BUILDER]** Create the hosting site, connect it to the backend through a "rewrite" so
  `/api` goes to Cloud Run (the browser then sees one address). Deploy the web build.
- [ ] **[OWNER, optional]** Buy a custom domain (about $10 to $20 a year, unverified).
- Cost (unverified): free allowance covers a small app. Expected $0.

### 10. Daily automatic backups kept 35 days (decision 17, SEC4)
- [ ] **[BUILDER]** On the Cloud SQL instance: turn on automated backups, one a day, in a quiet
  window (for example 03:00 local time), **retained backups = 35**.
- **Checked against Google's documentation (Phase 0 launch check):** automated backup retention
  is a *count* from 1 to 365, so 35 daily backups = 35 days. Requirement met, with no special
  edition needed. Point-in-time recovery (extra, optional) keeps change logs 1 to 7 days on
  Enterprise edition (up to 35 only on Enterprise Plus). It is not required by the decisions;
  the owner may choose to add it (extra storage cost, confirm).
- Cost (unverified): backup storage about $0.08 per GB a month. A few GB of data means well
  under $1 a month. Backups are incremental, so 35 of them do not cost 35 times the size.
- Closure rule reminder (Phase 6): backups hold a closed business for up to 35 days after the
  90-day deletion.

### 11. Restore test into a temporary copy (SEC10)
- [ ] **[BUILDER]** With test data only: take a backup, restore it into a **new temporary
  instance** (never over the original), run the health check and a row count against the copy,
  record the date, the time it took, and the result in the Phase 0 report, then **delete the
  temporary instance**.
- [ ] **[OWNER]** Confirm the test happened and see the result.
- Cost (unverified): a temporary small instance for about one hour costs cents. Repeat before
  launch and then regularly (suggest every 3 months).

### 12. Test environment end to end (the Phase 0 "done when")
- [ ] **[BUILDER]** Deploy backend and web app to the test project, open the test address, see
  "Backend OK, database OK". Run `.\check.ps1` against the test settings.

## What I need from the owner to start

1. Approval to begin the cloud steps (all, or step by step).
2. The layout choice (step 1) and the region.
3. A Google account with billing set up (step 2) and the budget alert.
4. A way to give me access that does not involve sending a password in chat.

## Risks to keep in mind

- A forgotten running database or leftover temporary restore copy keeps charging. The
  restore test step ends with deleting it.
- Billing keeps running whether or not anyone uses the app.
- Shared-core databases are not suitable for real customers (no uptime guarantee).
