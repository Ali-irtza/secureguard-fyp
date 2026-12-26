# SecureGuard Pro

C/C++ source-code security scanner with a React frontend, FastAPI backend and Supabase authentication, database and private file storage.

[Live app](https://secureguard-ali-irtzas-projects.vercel.app) · [Backend setup](backend/README.md) · [Hosted configuration](docs/SUPABASE_SETUP.md)

The working application is on **dev**. The main branch contains an older frontend prototype.

## Try it

Sign in, create a C or C++ project, then upload source files or a ZIP from **New Scan**. Inspect findings and their source lines, revisit **Scan History**, and download reports. Public GitHub repositories can also be connected by URL and scanned by branch.

The hosted app runs **Flawfinder and Cppcheck**. AI review and automatic code correction are disabled. Findings need manual review; a completed scan does not prove that code is secure. Uploads are limited to 5 MiB per source file, 10 MiB total and 50 files for scanning.

## Application

- Projects, source uploads, scan history and PDF/CSV reports backed by Supabase.
- Team creation, existing-user membership, roles and assigned branches.
- Dashboard metrics, security alerts and notifications derived from saved scans.
- Profile editing, theme selection and account-scoped browser caches.
- GitHub social sign-in configured through Supabase. Google setup remains blocked by Google Cloud Console access.

Public repository connections work without a token and are subject to GitHub's anonymous API rate limit. Private repository installation needs a separately configured GitHub App; social sign-in grants identity/email access only. Personal API-key issuance, scheduled scans and email notifications are not implemented. The UI does not simulate their success.

## Run locally

Use Node 22 and Python 3.12. Copy each component's `.env.example`, supply your own Supabase project settings, and install GCC/G++, Cppcheck and the Python requirements. Keep the service-role key server-side. Apply the migrations in `supabase/migrations` to a fresh project in their documented order.

```bash
pip install -r backend/requirements-test.txt
PYTHONPATH=backend uvicorn app.main:app --reload
```

In another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Use the frontend origin in backend `CORS_ORIGINS`; configure Supabase authentication redirect URLs for that origin. See the hosted setup notes for deployment-specific limits.

## Verification

```bash
PYTHONPATH=backend python -m pytest -q backend/tests
cd frontend
npx tsc --noEmit -p tsconfig.app.json
npm run build
```

Tests exercise real static analysis, upload/ZIP validation, scan routes, analysis failure handling, archive cleanup, repository URL validation, branch selection, branch permissions and finding metadata. CI runs these checks on push and pull requests.
