# QA-03 — Security Hardening Test Report

**Execution date:** 14 December 2026  
**Environment:** Docker backend container, Python 3.11, isolated SQLite fixtures  
**Result:** **PASS** — focused security and related regression suite: 46 passed

## Scope and evidence

| Security check | Result | Automated evidence |
|---|---|---|
| Missing or invalid authentication | **PASS** | Protected lead-list requests return `401 AUTHENTICATION_REQUIRED`; existing auth flow also verifies revoked sessions are rejected. |
| Role authorization | **PASS** | A regular member receives `403` for admin-only requests. |
| ID-based access to another user's admin resource | **PASS** | A member cannot approve or reject a different pending user's request by supplying its valid numeric ID; the request remains pending. |
| SQL injection in lead search | **PASS** | Three SQL-shaped search inputs return no matches, and the existing lead row remains queryable. |
| Signup privilege escalation | **PASS** | Signup input cannot assign the `admin` role. |

The new tests are in `tests/api/test_auth.py` and `tests/api/test_api_and_security.py`. The security tests exercise missing/invalid bearer credentials, both admin-review mutation paths, and injection strings containing `DROP TABLE`, a boolean predicate, and `UNION SELECT`.

## Important authorization boundary

`Lead` records do not currently have an owner or tenant identifier. The application therefore behaves as a shared workspace: approved members can access shared lead records. The IDOR test above verifies that a member cannot use another user's ID to cross the admin-only boundary; it does **not** establish member-to-member lead isolation. Treat lead ownership as a product/security requirement to resolve before introducing tenant-isolated workspaces, rather than describing the present shared-data behavior as tested isolation.

## Reproduction

Run the focused suite in Docker:

```sh
docker compose run --rm --no-deps --user root backend sh -c \
  'python -m pytest -c tests/pytest.ini tests/api/test_auth.py tests/api/test_api_and_security.py tests/integration/test_workflows_and_perf.py db/tests/test_api.py db/tests/test_milestone3.py db/tests/test_ai_provider_cascade.py -q'
```

Result: **46 passed in 3.36s**. No live external AI or CRM services are contacted by these deterministic tests.


