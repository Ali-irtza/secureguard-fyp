# File scanning

The scanner works in static mode without an AI provider. It invokes Flawfinder and Cppcheck; no source code is sent to a model unless `SCANNER_AI_ENABLED=true`. Tool errors abort the scan rather than returning a clean result. Findings are warnings to review, not proof that a program is exploitable or secure.

## Run a file locally without database credentials

Install Python 3.12 and the dependencies in `requirements.txt`. Ensure `flawfinder` and `cppcheck` are on PATH. The Docker image includes the analysis tools. On Debian/Ubuntu, Cppcheck can also be installed using `apt-get install cppcheck`.

From the repository root:

```bash
python backend/scan_file.py path/to/source.c
```

Exit codes: 0 means no findings, 1 means findings were reported, 2 means analysis did not complete. The CLI uses static tools only and needs no Supabase or model credentials.

## Web application

Start the backend using its existing setup instructions and configure the frontend's Supabase settings and API URL. Authentication, source uploads and saved reports still require the existing Supabase project, schema and storage setup. This change does not provision, alter, or verify the live database.

Multipart uploads accept C/C++ files or ZIP archives, up to 5 MiB per upload/source file, 10 MiB expanded source total, and 50 source files. ZIP archives may have at most 50 entries. Empty sources, unsupported-only uploads, suspicious paths and oversized archives are rejected. No uploaded source is executed by this scanner.

## Optional AI review

AI is disabled by default to avoid external usage or charges. Enabling it uses the existing model endpoint or Groq configuration. When AI is unavailable or returns invalid analysis JSON, static findings remain available and the response identifies the scan as static. AI corrections are optional and are not produced in static mode. Generated fixes must be reviewed; absence of static findings is not proof of correctness.

## Regression checks

```bash
PYTHONPATH=backend python -m pytest -q backend/tests/test_scanner_reliability.py
```

The tests use real local analysis tools, multipart decoding and scanner code. Supabase placeholders are used only for offline configuration loading; no live database or model requests are made. Tests cover both a small upload harness and the actual application upload and streaming routes. Actual-route tests replace authentication and storage dependencies with offline test doubles; they do not establish live database persistence. The anonymous upload rejection is also checked.
