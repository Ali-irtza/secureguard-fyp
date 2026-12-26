# SecureGuard hosted setup

The new Supabase project is `aptyguhlsbmghspxlpfp` (SecureGuard), Mumbai, in `ali-irtza's projects`. The organization is on Free. The previous Insure Connect project was not changed. No old account data has been migrated.

The fresh project was bootstrapped from the existing SQL migrations followed by `20261226201920_secureguard_fresh_project_access.sql`. The final migration aligns language values with the API, replaces recursive access policies, keeps trigger-only elevated code in a private schema and removes browser access to GitHub OAuth credentials. Public tables have RLS. Source and report storage buckets are private.

Verification completed: schema applied; security advisor returned no findings; synthetic user/profile creation and owner-versus-other-user access checks passed inside a rolled-back transaction. The test users and records were not retained.

## Deployment

Two Vercel Hobby projects are prepared:

- `secureguard-api`: backend root; `Dockerfile.vercel` selects Container Runtime (beta on all plans), required for local C/C++ analysis tools. Set `PORT=8000`.
- `secureguard`: frontend root, Vite, with SPA routing.

Deployment source must include the current `dev` integration changes. Do not deploy the old frontend-only `main` as the working app.

Backend environment: `SUPABASE_URL`, legacy `SUPABASE_ANON_KEY` for compatibility with supabase-py 2.10, server-only `SUPABASE_SERVICE_ROLE_KEY`, `CORS_ORIGINS`, `APP_ENV=production`, `SCANNER_AI_ENABLED=false`. Never expose the service-role key to the browser or commit it.

Frontend environment: `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_API_URL`. These are public browser settings.

In Supabase Authentication URL Configuration, set the Site URL to the actual frontend production origin and allow that origin's `/auth/callback` and `/reset-password` routes. Keep email confirmation enabled. OAuth login buttons require separately configured provider credentials; email/password login does not require GitHub or Google OAuth setup.

## Remaining hosted checks

The backend server key is saved for Production. The API Container Runtime deployment reached READY on commit `011dd98`; the frontend reached READY on `5934e19`.

Live URLs:
- Frontend: https://secureguard-ali-irtzas-projects.vercel.app
- API: https://secureguard-api-ali-irtzas-projects.vercel.app

Hosted verification on December 27, 2026: production health returned HTTP 200; a temporary synthetic account signed in through Supabase Auth; the API created a C project, accepted a multipart source upload, found CWE-120/CWE-119, saved two vulnerability rows and a completed scan, reopened the scan and served a valid PDF report. CORS returned the exact frontend origin. These were real hosted API, Auth, database and storage calls. The test account was seeded for verification rather than exercising email confirmation.

The production Site URL and exact `/auth/callback` and `/reset-password` redirect URLs were saved and verified in Supabase Dashboard on December 27, 2026. The public sign-in page renders successfully. Actual email delivery and every browser control have not been tested. Google/GitHub application sign-in still requires provider credentials; dashboard sign-in is separate from application sign-in.

Supabase's default mail service only sends to pre-authorized organization addresses. General public email registration/recovery requires a separately configured SMTP provider (which must respect the zero-spend requirement). Email confirmation remains enabled. AI stays disabled, so the verified scan path uses local static analysis without a paid model.

The temporary hosted test account, database records and PDF report were removed after verification. The archive cleanup defect found during the hosted test was fixed in PR #7 and deployed in backend commit `1d540e9`. Deletion now uses the stored path and rewrites shared ZIPs while preserving other members. All 26 scanner/upload/cleanup tests and GitHub checks passed. The leftover synthetic source ZIP was removed through the deployed API, and database checks confirmed no test project or test storage object remained.

## Feature audit — December 27, 2026

The hosted upload, saved scan, finding persistence, PDF retrieval and archive cleanup workflow was verified with synthetic accounts; the temporary records and objects were removed. Site and callback/reset redirect URLs are configured for the production frontend.

GitHub OAuth application `SecureGuard` is registered with the exact Supabase `/auth/v1/callback` URL. Its secret is saved only in the Supabase provider settings. The live login button reaches GitHub's real identity/email consent screen. Google is still disabled: Google Cloud Console returned `Site Unavailable` in the connected browser. Do not mark Google sign-in as working without adding its genuine client credentials and testing the callback.

The UI audit replaces demo alerts, notifications, teams and fabricated dashboard trends with account data; removes fake API-key generation and fake support submission success; wires Settings team deletion to the existing API; and makes header search apply the history filter. Notification read markers persist only in this browser. Support opens a GitHub issue draft for user review, rather than sending a message automatically.

Public repositories use GitHub's unauthenticated API when no App installation exists. Anonymous GitHub rate limits apply. Private repository access still requires a GitHub App installation with server-side credentials; social sign-in is independent. `GET /auth/capabilities` lets the UI select the public URL flow when the App is unconfigured. Callback destinations derive from the configured frontend origin instead of localhost.

Supabase's default email service is restricted to pre-authorized organization addresses. General email signup/recovery requires custom SMTP. Email confirmation remains enabled. AI review, automatic repairs, personal API-key issuance, scheduled scans and email notifications are not available on this deployment; no dummy controls should claim those operations succeeded.
