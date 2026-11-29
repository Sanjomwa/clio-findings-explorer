# Continuous integration

> **Withdrawn (November 2026).** The ACLED-derived and Google Transparency data is withdrawn, so:
>
> - The **integration** job's MCP step accepts only skips that carry the withdrawal reason (`withdrawn 2026-11`); any other skip still fails.
> - **compose-smoke** no longer prints `/api/health` to the log. It checks that `/api/timeline` answers 410 `Withdrawn` and that `row_counts` lists no withdrawn table. The classified-week count check is retired.
> - Tests that depend on the withdrawn data are skipped with the reason `ACLED-derived and Google Transparency data withdrawn 2026-11, pending review`.

For the whole pipeline, from pull request to production, see [ci-cd.md](ci-cd.md). This page is the job-level detail.

Two workflows check the code. `.github/workflows/ci.yml` runs every test suite and check in the repository; `.github/workflows/codeql.yml` does code scanning (see [CodeQL](#codeql)). `ci.yml` runs on push to `main`, on every pull request and on manual dispatch. It needs **no secrets**: the Postgres service and the compose stack use the local-only placeholder values from `.env.example` (`clio` / `clio-local-only` / `clio_findings`) on a throwaway runner. There is no deploy job in this workflow; deployment is the separate `deploy.yml`, which runs after this one passes on `main` (see [deploy.md](deploy.md)).

Settings: `permissions: contents: read`; one concurrency group per ref with `cancel-in-progress`; a `timeout-minutes` on every job. Actions are pinned to a full commit SHA with the version in a comment. Jobs run in parallel and each sets up its own environment (`astral-sh/setup-uv`, Python 3.12, uv cache on).

## Jobs

| Job | Runs | Why | Reproduce locally |
|---|---|---|---|
| `lint` | `uvx ruff@0.17.3 check backend mcp-server agent-hooks ops` | One style, bug-pattern and security (ruff `S`, flake8-bandit) gate for all Python, including string-built SQL (`S608`). | same command |
| `contract` | `uvx openapi-spec-validator --schema 3.1.0 openapi.yaml` | `openapi.yaml` is the source of truth; it must be valid OpenAPI 3.1. | same command |
| `hooks-and-ops` | hook tests (`agent-hooks/tests`) and snapshot export tests (`ops/tests`), stdlib unittest, with PyYAML supplied by `uv run --with pyyaml` | The git guard and spec-first guard protect the repo rules; the export tests prove the export refuses synthetic data. | `python3 -m unittest discover -s agent-hooks/tests -v` and `... -s ops/tests -v` |
| `backend-unit` | `pytest tests/unit` with `pytest-cov` | Logic that needs no database. | `uv run --directory backend pytest tests/unit -v` |
| `integration` | Postgres 16 service, `alembic upgrade head`, `python -m app.seed`, backend integration tests, then the MCP server tests (unit and integration) | Real database, real snapshot; every API response is validated against `openapi.yaml`; the MCP `query_snapshot` tool is tested as the read-only `snapshot_reader` role. | start a throwaway Postgres, export `DATABASE_URL`, `FINDINGS_DB_URL`, `SNAPSHOT_DIR`, then run the same commands (see `backend/README.md`) |
| `audit` | `pip-audit@2.10.1` over `uv export --frozen --no-dev --no-emit-project --format requirements-txt` for `backend` and for `mcp-server`, with `--require-hashes --disable-pip`; then `npm ci` and `npm audit --omit=dev --audit-level=high` in `frontend/` | Fails the build on a known vulnerability in a locked runtime dependency (any severity for Python, high or critical for npm). Runs in parallel; no other job needs it. | `uv export --directory backend --frozen --no-dev --no-emit-project --format requirements-txt \| uvx pip-audit@2.10.1 -r /dev/stdin --require-hashes --disable-pip` (same for `mcp-server`), and `cd frontend && npm ci && npm audit --omit=dev --audit-level=high` |
| `compose-smoke` | `cp .env.example .env`, `docker compose up -d --build`, wait for `backend` healthy (up to 3 minutes), then check `/api/health` (`snapshot_version` equals the snapshot manifest's `version`) and that `/api/timeline` has 1523 weeks; logs on failure; `docker compose down -v` at the end | The stack as a user starts it actually works. | the same steps against your running stack. Never run `down -v` locally: it deletes your database volume. In CI the runner is throwaway, so it is right there. |

## Things worth knowing

- **Coverage is reported, not enforced.** `backend-unit` and `integration` print a `pytest-cov` table; nothing fails on a threshold.
- **The contract test is the openapi-core response validation.** The backend integration tests validate every response against `openapi.yaml` with `openapi-core`, which satisfies the plan's "Schemathesis, else a hand-written contract test" rule. Schemathesis is deferred to Phase 3 hardening, if time allows.
- **MCP integration tests must not skip.** They skip silently when the database is unreachable, which would look green. The MCP step runs `pytest -v -rs`, tees the output, and fails if it contains `SKIPPED`. (Checked locally: pointing `FINDINGS_DB_URL` at a dead port produces 9 `SKIPPED` lines.)
- **Lint decision (Phase 1d).** Only `backend/` had a ruff config; the other directories were linted with ruff's own, much wider, defaults. A root `ruff.toml` now gives all four directories the backend's selection (`E, F, I, UP, B`), line length 100 and `py312`; `backend/pyproject.toml`'s `[tool.ruff]` is kept (it is now duplicated, and takes precedence for `backend/`). CI pins ruff to 0.17.3, the version in `backend/uv.lock`. `ruff check --fix` (safe fixes only) was applied to `ops/`. The remaining 21 findings were more than 15, so they are per-file ignores in `ruff.toml`, each with a comment: E501 in `agent-hooks/*.py` and `ops/*.py`, B904 in `agent-hooks/spec_first_guard.py` (fail-closed hook), B905 in the two `ops` files that use `zip()`.
- **Workflow lint.** `docker run --rm -v "$PWD":/repo -w /repo rhysd/actionlint:1.7.7 -color`. The first real run on GitHub happens after the first push.
- **Ruff `S` rules (#14).** `S` (flake8-bandit) is on in the root `ruff.toml` and in `backend/pyproject.toml` (which takes precedence for `backend/`). Tests ignore `S101` (assertions). Eleven findings in `ops/` carry a per-line `# noqa: S<code>` with the reason: `subprocess` calls with a list argv and no shell (`S603`, `S607`), the export's SQL built from constant column tuples (`S608`), and the snapshot directory's `0o755` mode (`S103`). Test-only findings in `agent-hooks/tests`, `backend/tests/integration/test_seed.py` and two `ops/tests` files are per-file ignores in the config, each with a comment. No `agent-hooks/` source file has a finding, and none was edited.
- **Injection tests (#14).** `backend/tests/integration/test_api.py` sends seven injection strings (including `' OR 1=1--`, `; DROP TABLE findings;--`, `%27` and 5,000-character strings) to the slug (all four routes), and to the timeline's `country`, `from`, `to` and `state` parameters. Each must return 404 or 422, and the `/api/health` row counts must be the same afterwards. The MCP tests already reject non-`SELECT` and stacked statements (`mcp-server/tests/test_query_snapshot_unit.py`).
- **CodeQL runs in its own workflow.** `codeql.yml` is the rest of #14; see below.

## CodeQL

`.github/workflows/codeql.yml` scans Python, JavaScript/TypeScript and the GitHub Actions workflows (`actions`) with CodeQL's default query suite, one matrix job per language with `build-mode: none`. It runs on push to `main`, on pull requests to `main` and weekly (Tuesday 03:47 UTC). It needs no secrets and uses the same pinning rules as `ci.yml` (`contents: read` at the top, `security-events: write` on the job only). Results appear in the repository's Security tab under Code scanning. The repository's check-run failure threshold for security alerts is High or higher, set in Settings, not in the workflow. It only runs on GitHub; there is no local reproduction beyond linting it with actionlint.

## Dependabot

`.github/dependabot.yml` checks weekly, with `open-pull-requests-limit: 3` per ecosystem: `uv` for `/backend` and `/mcp-server`, `npm` for `/frontend`, `github-actions` for `/`, and `docker` for `/backend`, `/frontend` and `/ops/oncall` (the directories with a Dockerfile). The file was checked against the Dependabot schema with `uvx check-jsonschema --builtin-schema vendor.dependabot`. The `postgres` and `grafana/otel-lgtm` images are named only in `docker-compose.yml`, which the `docker` ecosystem does not read, so they are not covered. Major-version updates are ignored (`ignore` on `version-update:semver-major` for every dependency in each of the four entries) and are taken up deliberately by hand, after Dependabot PR #24 (react 18 to 19 without `@types/react-dom`) failed `npm ci` with ERESOLVE.
