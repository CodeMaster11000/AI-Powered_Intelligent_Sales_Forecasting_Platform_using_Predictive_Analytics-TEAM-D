# QA-04 — Integration and Failure-Handling Report

**Execution date:** 14 December 2026  
**Environment:** Docker backend container with isolated SQLite fixtures; separate PostgreSQL 16.16 Compose project  
**Result:** **PASS with stated boundaries** — the requested CRM, bulk-import, and AI-provider failure/fallback paths have existing automated coverage. The PostgreSQL import case also passed against the isolated PostgreSQL service.

## Coverage review

| Area | Evidence in the existing suite | Result |
|---|---|---|
| CRM success and idempotency | `db/tests/test_milestone3.py::test_crm_sync_sends_contacts_activities_and_existing_deal_stage_once` verifies contact/activity/deal synchronization, repeat behavior, and persisted sync logs. | **PASS** |
| CRM partial failure | `db/tests/test_milestone3.py::test_crm_sync_reports_partial_activity_failures` checks a partial result and failed-operation log; `tests/api/test_api_and_security.py::test_crm_partial_failure_and_transcript_non_retention` checks the API route's partial-failure response. | **PASS** |
| CRM configuration and mapping failures | `db/tests/test_milestone3.py::test_crm_sync_requires_configured_credentials_and_records_failure` and `test_deal_stage_is_not_updated_without_an_explicit_mapping` verify explicit failure responses and no unintended deal update. | **PASS** |
| Bulk CSV import success and atomic rollback | `db/tests/test_api.py` covers a complete valid import, within-file duplicates, and rollback when a row is invalid or duplicates existing data. The test verifies both row-level results and persisted `ImportBatch`/`Lead` state. | **PASS** |
| PostgreSQL import parity | `db/tests/test_postgres.py::test_postgresql_milestone_flow_and_atomic_csv` verifies a PostgreSQL-backed API workflow and atomic rollback of the CSV batch. | **PASS** |
| AI provider fallback | `db/tests/test_ai_provider_cascade.py` checks that analysis falls through to the next provider, stops on success, and raises an explicit error if every provider fails. | **PASS at cascade layer** |
| API failure when AI is unavailable | `db/tests/test_api.py` and `tests/api/test_api_and_security.py` assert explicit error responses and that failed analysis is not persisted. | **PASS** |
| Cross-module integration | `tests/integration/test_workflows_and_perf.py::test_end_to_end_workflows_and_performance` exercises lead analysis, scoring, outreach, conversation summary, CRM sync, and analytics in one workflow. | **PASS** |

## Execution results

The focused Docker test command also used for QA-03 completed with **46 passed in 3.36s**. It includes the API, CRM, CSV, provider-cascade, auth/security, and cross-module cases listed above.

The PostgreSQL integration test ran separately inside the backend container against an isolated `postgres:16-alpine` service (PostgreSQL 16.16): **1 passed in 0.68s**. This verifies the actual PostgreSQL path rather than counting a skipped test as a pass. The isolated containers were stopped after the run; their dedicated database volume was retained.

## Assessment and limitations

- The existing suite substantively covers the requested integration/failure scenarios; no QA-04 test implementation changes were needed.
- CRM tests use deterministic stubs/fakes. They do not verify live Salesforce/HubSpot credentials, external rate limits, or provider-side outages.
- Fallback behavior is directly verified for the analysis cascade. The end-to-end workflow uses deterministic providers; there is not a separate HTTP-level test that forces a real provider adapter failure and then observes a second provider succeed through the API.
- PostgreSQL verification covers the existing milestone/CSV integration case, not the entire test suite on PostgreSQL.
- No performance or production-capacity claim is made by these integration tests.

## Reproduction

Run the focused SQLite-backed suite in Docker:

```sh
docker compose run --rm --no-deps --user root backend sh -c \
  'python -m pytest -c tests/pytest.ini tests/api/test_auth.py tests/api/test_api_and_security.py tests/integration/test_workflows_and_perf.py db/tests/test_api.py db/tests/test_milestone3.py db/tests/test_ai_provider_cascade.py -q'
```

To run the PostgreSQL case, start a separate Compose project with a distinct database and host ports, wait until the backend is healthy, and run pytest through the actual container environment:

```sh
POSTGRES_DB=salesgenie_qa0304 POSTGRES_HOST_PORT=25433 BACKEND_HOST_PORT=28002 \
  docker compose -p salesgenie-qa0304 up -d backend
docker compose -p salesgenie-qa0304 ps
backend_id=$(docker compose -p salesgenie-qa0304 ps -q backend)
docker exec "$backend_id" sh -c \
  'TEST_DATABASE_URL="$DATABASE_URL" python -m pytest -c tests/pytest.ini db/tests/test_postgres.py -q'
docker compose -p salesgenie-qa0304 down
```

`POSTGRES_PASSWORD` must be set in `.env`, as required by the Compose configuration. The final `down` stops the isolated services and retains the project volume; use `down -v` only when intentionally deleting that QA database.

