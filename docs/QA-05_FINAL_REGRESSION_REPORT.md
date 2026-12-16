# QA-05 — Final Regression Report (Round 2)

**Execution date:** 16 December 2026  
**Build under test:** Docker Compose backend and frontend images; isolated PostgreSQL 16.16 service  
**Overall result:** **PASS** — all regression tests passed

## Executive summary

The regression failure from the first QA-05 run was corrected by aligning the rendered badge copy with the existing test and product guidance: `AI-generated · Unverified`. The backend and frontend Docker images were rebuilt and recreated. The isolated PostgreSQL, backend, and frontend containers became healthy; both `/health` and `/_stcore/health` returned `ok`, and the browser loaded the SalesGenie sign-in screen.

The complete 91-test regression suite was rerun inside the rebuilt backend container with the PostgreSQL integration test enabled:

| Result | Count |
|---|---:|
| Passed | 91 |
| Failed | 0 |
| Skipped | 0 |

The previously failing badge test now passes. No regression failures remain in this run.

## Build and environment

The stack uses the repository's `compose.yaml` services, with a separate Compose project and database to avoid the normal development database:

- Backend: built from `docker/backend.Dockerfile`
- Frontend: built from `docker/frontend.Dockerfile`
- Database: `postgres:16-alpine` (runtime reported PostgreSQL 16.16)
- Project: `salesgenie-qa0506`
- Host URLs: frontend `http://127.0.0.1:8501`, API `http://127.0.0.1:28005`
- Database host port: `25436`

The project is isolated by its Compose project name and database volume. Compose binds the published ports to localhost, not to the LAN.

## Regression issue resolved

| Test | Expected | Actual | Assessment |
|---|---|---|---|
| `ui/tests/test_lead_intelligence.py::test_saved_analysis_shows_unscored_estimate_without_zero_score` | Rendered markup contains `AI-generated · Unverified` | Rendered markup now contains `AI-generated · Unverified` | **PASS — resolved** |

The first QA-05 run failed because the renderer used `AI Generated · Unverified`. The renderer in `ui/components.py` now uses the copy already specified by the test and product guidance. The test itself was retained unchanged.

## Execution evidence

Image build:

```sh
docker compose -p salesgenie-qa0506 build backend frontend
```

Isolated staging-style stack:

```sh
POSTGRES_DB=salesgenie_qa0506 POSTGRES_HOST_PORT=25436 BACKEND_HOST_PORT=28005 \
  docker compose -p salesgenie-qa0506 up -d --force-recreate backend frontend
```

All three services reached healthy status. Runtime checks returned:

```text
GET http://127.0.0.1:28005/health          {"status":"ok"}
GET http://127.0.0.1:8501/_stcore/health   ok
```

Full regression inside the built backend container, with the PostgreSQL test pointed to the isolated project database:

```sh
backend_id=$(docker ps -q --filter name=salesgenie-qa0506_backend_1)
docker exec "$backend_id" sh -c \
  'TEST_DATABASE_URL="$DATABASE_URL" python -m pytest -c tests/pytest.ini db/tests tests/unit tests/api tests/integration ui/tests -q'
```

Result: **91 passed, 0 failed, 0 skipped in 8.05s**. This covered the database, provider, API/security, auth, integration, and UI test directories. The previously failing UI test file was also run separately first: **3 passed**. Pytest reported 33 warnings, principally SQLAlchemy/Alembic expression-index reflection and deprecation warnings; none caused a failure.

## Release disposition

**QA-05 passes for the isolated Docker Compose build.** The project has no separate deployment pipeline or staging-specific Compose configuration; this validates a local staging-style Docker deployment, not a remotely hosted staging environment.

The isolated stack is left running for QA-06 access on this host. After UAT or if it is no longer needed, stop it without deleting its test database volume:

```sh
docker compose -p salesgenie-qa0506 down
```

