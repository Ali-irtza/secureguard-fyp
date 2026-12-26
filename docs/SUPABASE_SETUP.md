# SecureGuard hosted setup

Updated December 27, 2026. Working code is on `dev` in the public `Ali-irtza/secureguard-fyp` repository. The private `SecureGuard-Pro` repository is unchanged; `main` is an older frontend prototype.

## Infrastructure

- Supabase project `aptyguhlsbmghspxlpfp`, SecureGuard, Mumbai, in `ali-irtza's projects`, Free plan. Existing Insure Connect was not changed. Old account data was not migrated.
- Frontend: https://secureguard-ali-irtzas-projects.vercel.app, Vercel Hobby, Vite.
- API: https://secureguard-api-ali-irtzas-projects.vercel.app, Vercel Hobby Container Runtime, `backend/Dockerfile.vercel`, `PORT=8000`.

The bootstrap applies the original SQL migrations followed by `20261226201920_secureguard_fresh_project_access.sql`. All public tables have RLS. Source/report buckets are private. Browser grants exclude server-side repository credentials. The Supabase security and health advisors returned no findings after bootstrap.

Backend settings: `SUPABASE_URL`, compatible legacy `SUPABASE_ANON_KEY`, server-only `SUPABASE_SERVICE_ROLE_KEY`, `APP_ENV=production`, `CORS_ORIGINS` set to the exact frontend origin, `SCANNER_AI_ENABLED=false`. Never expose the service-role key to the frontend or repository. Frontend public settings: `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_API_URL`.

## Authentication

Site URL is the frontend production origin. Allowed redirects are that origin's `/auth/callback` and `/reset-password` routes. Email confirmation remains enabled.

GitHub OAuth app `SecureGuard` uses `https://aptyguhlsbmghspxlpfp.supabase.co/auth/v1/callback`. Its client secret is saved only in Supabase settings. **GitHub login was verified through consent, the Supabase callback and the authenticated dashboard.** Social login requests identity/email access, not repository access.

Google remains disabled: Google Cloud Console returned `Site Unavailable` in the connected browser, including a reload. Real Google client credentials and a successful callback test are still required. Do not claim Google login works.

Supabase's default email service is restricted to pre-authorized organization addresses. Public email signup and recovery need custom SMTP. The login page directs visitors to GitHub for the hosted demo. Do not disable email confirmation as a substitute for email delivery.

## Feature checks

The live browser workflow verified project creation, public repository connection (21 branches), source upload, scanning a C file, four persisted findings with correct source lines, Scan History, report detail, generation of PDF/CSV report records, real security-alert counts and notification navigation. Earlier API tests verified PDF bytes, owner isolation and archive cleanup with synthetic users.

A final regression pass fixes Unicode download filenames, removes stored source/report objects before project deletion, preserves project preselection when opening New Scan and distinguishes scan activity from AI corrections. The backend regression suite has 45 tests; TypeScript and Vite builds pass. CI runs these checks on push and pull requests.

Dashboard figures, alerts, notifications and teams use account data. Query caches clear on account changes and service caches are account-scoped. Notification read markers persist in this browser. Support opens a GitHub issue draft for the user to review; it does not silently send a message.

## Capability limits

Public repositories use GitHub's anonymous API when no App installation exists; its rate limits apply. `GET /auth/capabilities` selects the URL connection flow when the App is absent. Private repository installation requires separately configured GitHub App credentials. App callback destinations derive from the configured frontend origin.

The hosted scanner uses Flawfinder and Cppcheck. AI review, automatic code repairs, scheduled/on-push scanning, personal API-key issuance and email notifications are not configured. The app must not simulate these operations. Static findings require human review and do not establish that a file is secure.

The progress panel can be hidden while a server request finishes. That does not cancel server-side analysis. Saved report artifacts expire after five days. Free-plan quotas, cold starts, rate limits and platform availability still apply; no paid upgrades, cards or domains were added.

## Final live verification

Both Vercel production deployments are ready at code commit `7977c30ab95b522979ffaa5644fc0657a01d87fa`. The final GitHub CI run passed. The live browser successfully downloaded the generated PDF and CSV reports for the Unicode-named project. Team creation produced an actual admin membership, and the team appeared in Settings.

At the user's request, the verification data was retained: one project, one team, one completed scan and three report records, plus the test source file. Deletion was cancelled. Project storage cleanup is covered by regression tests; the retained live project was not deleted.

The final Supabase security advisor reports one warning: leaked-password protection is disabled. Supabase documents that feature as Pro-plan-and-above only. It remains disabled to preserve the user's zero-cost requirement; no plan upgrade was made. Public-table RLS and private storage remain in place.
