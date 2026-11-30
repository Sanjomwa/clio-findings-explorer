# AGENTS.md: CLIO Findings Explorer

Project instructions for any coding agent working in this repository. Read this file fully before acting. `CLAUDE.md` is a one-line pointer to it.

**Version:** 4 (2026-10-26: rule on editing with the Edit and Write tools; snapshot deny rule; 2026-10-21: the tracker detail moved to `docs/process.md`, and a documentation map was added; first revised 2026-10-05). This file grows as the project does. When a rule here turns out to be wrong or missing, say so in your report; do not work around it.

## What this project is

A public, read-only web app that presents curated Kenya civil-liberties findings from a committed snapshot of CLIO output. It is a course final project (AI Dev Tools Zoomcamp 2026) and is graded by peer review against a published rubric.

- Product definition: `product-spec.md`
- API contract: `openapi.yaml` (the source of truth for the API)
- Stack: FastAPI and Pydantic v2 on Python 3.12, SQLAlchemy 2.0 and Alembic on PostgreSQL 16, React 18 with TypeScript and Vite, Docker Compose, GitHub Actions, Cloud Run and Neon.

This repository is not CLIO. It has no access to CLIO's repository, pipeline or BigQuery project, and must not try to get any.

## Who does what

- **The agent (you)** writes and edits code, runs tests, Docker and local tooling, and reports what it did.
- **Sam** reviews, commits, pushes, tags and deploys. He alone runs `ops/export_snapshot.py`, the only script that reads CLIO's BigQuery. Deploy credentials live in GitHub Actions and are never available to the agent.
- **Planning and review** happen in a separate session with no access to this filesystem. Its prompts arrive through Sam. Treat a prompt's factual claims about this repo as things to check, and report any that are wrong.

## Hard rules

1. **No git writes.** Never run `git commit`, `push`, `pull`, `tag`, `merge`, `rebase`, `reset`, `cherry-pick`, `revert`, `am`, `branch -d`/`-D`, `update-ref` or `commit-tree`, and never any GitHub write except the three below (the hook denies `gh pr` actions other than `list`, `view`, `diff`, `checks` and `status`, all `gh release` and `gh api`, and the other `gh` write actions). Also never `git stash`, `checkout`, `switch`, `clean`, `rm`, `mv` or a `restore` that discards changes (`restore --staged` is fine), and never `gh alias set`, `import` or `delete`. Read commands (`status`, `diff`, `log`, `show`, `fetch`) and `git add` / `git restore --staged` are fine. The only GitHub writes allowed: `gh issue create` and `gh label create`, when a prompt explicitly asks for them; and `gh issue comment`, on the issue a prompt names. Never close, edit, reopen or delete issues: Sam closes them through commit messages (`Closes #N`). Leave the tree modified, stage only if asked, and describe the change. The `block-autonomous-git` hook covers commands run through the Bash tool and the Monitor tool and enforces the common forms once it is installed; the rule holds whether or not the hook catches a given command. A hook block is a signal to stop and report, not something to route around.
2. **Spec first.** A route's method and path must exist in `openapi.yaml` before the router is written or changed. To change the API, edit `openapi.yaml` first and stop so Sam can commit that edit separately, then regenerate `frontend/src/api/schema.d.ts`, then change the backend models and tests. Routers use literal paths (and a literal `APIRouter` prefix, if any) so `spec-first-guard` can check them.
3. **One place for HTTP in the frontend.** Every backend call goes through `frontend/src/api/client.ts`. No `fetch` anywhere else.
4. **Diagnose before fixing.** When something fails, find and state the cause, with the evidence, before changing code. Do not stack speculative fixes.
5. **No unverified factual claims.** Any statement about the data (a count, a date, a classification) must come from a query against the snapshot, and the query goes in your report. "It should be" is not a source. While the ACLED-derived data is withdrawn, `query_snapshot` refuses every query and agents make no claims about that data (see "Data rules").
6. **No causation or targeting claims.** A conflict-event spike and a network anomaly in the same week are a correlation. Never write that one caused the other or that anyone was targeted, in code, fixtures, prose or tests.
7. **Docs change in the same change.** If a change alters behaviour that `README.md`, `product-spec.md`, `openapi.yaml` or anything in `docs/` describes, update that document in the same piece of work.
8. **Stop at stop points.** When a prompt says STOP, stop and report. Do not continue to the next step on your own judgment.
9. **Edit files with the Edit and Write tools.** Never change a tracked file with `sed -i`, `perl -i`, `awk -i inplace`, a shell redirect (`>`, `>>`, `tee`) or a script that writes files itself (for example `python3 -c` or a Python or Node heredoc). The `spec-first-guard` hook only sees the Edit and Write tools, so a shell or script edit to `openapi.yaml` or a router would bypass it. The snapshot deny rule does not cover scripts either. And from Claude Code 2.1.309, `/rewind` no longer restores files changed by `sed -i`.

## Data rules

- **Withdrawn (November 2026).** ACLED-derived data (`regime_weeks`, `acled_signal_context`, the findings, drafts and review logs built on them) was withdrawn in November 2026, and CLIO no longer uses ACLED data. Google Transparency data is no longer published. No agent may open, query, print, parse or summarise it, or any finding text built on it. That covers files, the database and the MCP tool, which is disabled. `.claude/settings.json` denies Read on those paths and denies `query_snapshot`. `/new-finding` and the `evidence-reviewer` are withdrawn. The flags are in `backend/app/config.py`, `frontend/src/lib/flags.ts` and `mcp-server/snapshot_query.py`; only Sam turns them on. Rule 5 still applies in full. Because the query route is unavailable, agents make no factual claims about the withdrawn data at all, and add no curated content that rests on it.
- `data/snapshot/` is read-only for the agent. Do not edit, regenerate or "fix" snapshot files. A deny rule in `.claude/settings.json` enforces this for Claude Code's file tools and the shell edits it recognises.
- `ops/export_snapshot.py` is run by Sam only. You may write and test it against fixtures; you never run it against BigQuery.
- Nothing flagged synthetic enters the snapshot, the database, the curated content or the UI. The export enforces this strictly: it refuses any source table that carries a synthetic flag column at all (any column whose name ends in `is_synthetic`), whatever its values, and the manifest's synthetic-data audit records the tables checked and the result. CLIO's Lumen-derived signal and its composite pressure score are excluded entirely.
- One exception, for tests only: fixtures under `ops/tests/` may contain an obviously fake synthetic flag column, to prove the export refuses it.
- **Curated content is separate from the snapshot.** Text written by a person (finding titles, summaries, caveats, teasers, regime-state and band definitions, source notes) lives in `content/`, is committed, and is loaded by the same seed step. The agent may draft it; every factual claim in it follows rule 5.
- Findings enter `content/findings/` only through `/new-finding`, and each needs a verdict log in `docs/reviews/`.
- A finding with zero caveats is invalid. Keep the database constraint and the model validator that enforce this.

## Task tracker

Tasks are public GitHub Issues: <https://github.com/Sanjomwa/clio-findings-explorer/issues>, each with acceptance criteria. The full rules are in [docs/process.md](docs/process.md); the short form:

- Every task prompt names its issue. Read it first: `gh issue view <N> --json title,body,state,comments` (the plain `--comments` form fails with a Projects (classic) GraphQL error).
- At STOP, post one comment with `gh issue comment <N> --body-file <file>` (file in the scratchpad directory): what was done, checks run and results, which acceptance criteria are met, what is left for Sam. No secrets, tokens, database URLs or personal data. If a prompt says not to comment yet, don't.
- Never close, edit, reopen or delete an issue. Sam closes it through a commit message.

## Secrets and network

- Read `.env.example`; never create or edit `.env` with real values, and never print a secret in output or a report.
- Never write key files (`*-key.json`, `*.pem`, `service-account*`) into the repository.
- Package installs from PyPI and npm are fine. No calls to BigQuery, other GCP APIs or any CLIO endpoint.
- Reading public documentation on the web is fine.
- Stay inside this repository's directory, with one exception: the session scratchpad directory may be used for temporary files. Do not read `~/.ssh`, `~/.config/gcloud` or other projects.

## How to work

- **Check the prompt against the repo first.** Start each task with a short read-only look at the files involved, and report anything that contradicts the prompt before building on it.
- **Small steps.** One concern per change. Run the relevant tests before reporting.
- **Tests.** Backend unit tests live in `backend/tests/unit/`, integration tests in `backend/tests/integration/`, with separate pytest markers. Integration tests run against a real Postgres loaded with the real snapshot. Do not delete or weaken a test to make it pass; report it.
- **Report format.** (The STOP-and-report pattern is in [docs/process.md](docs/process.md).) End every task with: what changed (files), what you ran and the result, what you did not do, anything in the prompt that was wrong, and any command Sam needs to run himself.
- **Workflow log.** After each task, append an entry to `docs/ai-workflow-log.md`: the task as given, what you produced, what was verified and how. This is written as the work happens, never reconstructed later.

## Commands

Commands are added here when they exist and have been run successfully. Do not add a command you have not run.

| Purpose | Command |
|---|---|
| Validate the API contract as OpenAPI 3.1 | `uvx openapi-spec-validator --schema 3.1.0 openapi.yaml` |
| Run the hook tests (git guard and spec-first guard) | `python3 -m unittest discover -s agent-hooks/tests -v` |
| Run the MCP server tests (integration tests need the seeded db; otherwise skipped) | `uv run --directory mcp-server pytest -v` |
| Run the MCP server tests while the data is withdrawn (the integration module is skipped with the withdrawal reason; `query_snapshot` refuses every call) | `uv run --directory mcp-server pytest -v -rs` |
| Run the snapshot export tests (fake bq, fixtures only) | `python3 -m unittest discover -s ops/tests -v` |
| Start the local database | `docker compose up -d db` |
| Seed (migrate, then load snapshot and content), then exit | `docker compose run --rm seed` |
| Start db, seed and the API (`127.0.0.1:8000`; leaves them running) | `docker compose up -d --build` |
| Check the API is up | `curl -s localhost:8000/api/health` |
| Apply migrations to the dev database (rebuild the image first if a migration is new) | `docker compose build seed && docker compose run --rm seed` |
| Run the backend unit tests | `uv run --directory backend pytest tests/unit -v` |
| Run the backend integration tests (db running; `DATABASE_URL` set as in `backend/README.md`) | `uv run --directory backend pytest tests/integration -v` |
| Run every test suite in one command (db running and seeded; stops on the first failure) | `scripts/test-all.sh` |
| Lint all Python (the CI lint job) | `uvx ruff@0.17.3 check backend mcp-server agent-hooks ops` |
| Lint the CI workflow | `docker run --rm -v "$PWD":/repo -w /repo rhysd/actionlint:1.7.7 -color` |
| Install frontend dependencies (from `frontend/`) | `npm ci` |
| Regenerate frontend API types from `openapi.yaml` (from `frontend/`) | `npm run gen:api` |
| Frontend type-check, lint, tests, build (from `frontend/`) | `npm run typecheck`, `npm run lint`, `npm test`, `npm run build` |
| View telemetry (Grafana, anonymous viewer; dashboard "Finding-page journey"; `docker compose up -d` starts it) | open `http://127.0.0.1:3000`; see `docs/observability.md` |
| Fire the finding-page alert on purpose (stops `db`, sends failing requests; restore with `docker compose start db`; see `docs/alerting.md`) | `ops/alerting/trigger-db-down.sh` |
| Wake-up demo: fire the alert, then watch it land in the inbox (`ops/oncall/inbox/`; restore with `docker compose start db`; see `docs/on-call.md`) | `ops/alerting/trigger-db-down.sh` |
| On-call agent: handle the inbox (`ONCALL_ENABLED=1` is required; `touch ops/oncall/PAUSE` pauses it; `--once <file>` handles one file, `--usage` shows model-call counts; see `docs/on-call.md`) | `ONCALL_ENABLED=1 python3 ops/oncall/actor.py --watch` |
| Frontend dev server on `localhost:5173`, proxying `/api` to the API (from `frontend/`) | `npm run dev` |

## Where things are documented

| Document | What it holds |
|---|---|
| [README.md](README.md) | The product, the evidence, how to run and test it, deploy, architecture, limitations, self-evaluation |
| [product-spec.md](product-spec.md) | The product definition and acceptance criteria |
| [openapi.yaml](openapi.yaml) | The API contract, the source of truth for the API |
| [docs/process.md](docs/process.md) | The tracker, commit conventions, the sync rule, STOP and report, definition of done |
| [docs/agent-team.md](docs/agent-team.md) | The roles (Sam, the planning session, Claude Code, `evidence-reviewer`, the on-call agent), what each may not do and how it is enforced, and a worked example |
| [docs/permissions.md](docs/permissions.md) | A one-page summary of what a coding agent may and may not do |
| [docs/reader-test.md](docs/reader-test.md) | The 2-minute reader test (spec §9.3): protocol, expected answers, results |
| [docs/clio-give-back.md](docs/clio-give-back.md) | What transfers to CLIO's roadmap (spec §9.4), and a question for CLIO |
| [docs/ai-workflow-log.md](docs/ai-workflow-log.md) | A running record of every AI-assisted task: the task, what was produced, what was verified |
| [docs/ci-cd.md](docs/ci-cd.md) | The pipeline from pull request to production: triggers, gates, smoke test, credentials, rollback, evidence |
| [docs/security.md](docs/security.md) | Each security layer, what it stops, the evidence, the live checks and the known gaps; the reporting policy is in `SECURITY.md` |
| [docs/ci.md](docs/ci.md) | The CI workflow, job by job, and how to reproduce each locally |
| [docs/deploy.md](docs/deploy.md) | Cloud Run and Neon setup, dev and production, promotion and rollback |
| [docs/observability.md](docs/observability.md) | Traces, metrics and logs, what is never collected, the Grafana dashboard |
| [docs/alerting.md](docs/alerting.md) | The finding-page alert rule, the webhook payload, how to fire it on purpose |
| [docs/on-call.md](docs/on-call.md) | The on-call agent: receiver, actor, allow-list, gates, usage guards, recorded runs |
| [data/README.md](data/README.md) | Where the snapshot data comes from and the terms it carries |
| [docs/reviews/](docs/reviews) | The evidence-review verdict log for each published finding |
| [docs/incidents/](docs/incidents) | One report folder per on-call incident |
| `docs/agent-extension-demos/` ([withdrawn]) | Recorded demonstrations of the `/new-finding` workflow; withdrawn in November 2026 with the ACLED-derived content |
| [agent-hooks/README.md](agent-hooks/README.md) | The git guard and spec-first guard hooks |
| [mcp-server/README.md](mcp-server/README.md) | The `spec_lookup` and `query_snapshot` tools |
| [agent-capabilities/README.md](agent-capabilities/README.md) | The `/new-finding` workflow |
| [custom-agent/evidence-reviewer/README.md](custom-agent/evidence-reviewer/README.md) | The `evidence-reviewer` subagent |
| [ops/README.md](ops/README.md) | The snapshot export and its guards |
| [backend/README.md](backend/README.md) | Running and testing the backend |

## Repository layout (target)

```
README.md            product-spec.md      AGENTS.md           CLAUDE.md
openapi.yaml         docker-compose.yml   .env.example
frontend/            backend/             data/snapshot/      content/
.github/workflows/   docs/                security/           ops/
agent-capabilities/  agent-hooks/         mcp-server/         custom-agent/
```

Create a directory only when the task at hand needs it.
