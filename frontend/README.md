# Frontend

> **Withdrawn (November 2026).** `src/lib/flags.ts` reads `VITE_ACLED_CONTENT_ENABLED` at build time; it is off unless set to `1`. While it is off, `/`, `/findings` and `/findings/:slug` render `src/components/Withdrawn.tsx` in place of the ledger and the findings, and make no API calls; the footer says the content is withdrawn. The ledger, finding and findings-list tests are skipped with the withdrawal reason; `src/components/Withdrawn.test.tsx` covers the notice. The sections below describe the gated pages.

React 18, TypeScript and Vite. Node 22 (`.nvmrc`). Pages: the ledger (`/`), the register (`/findings`), the finding page (`/findings/:slug`), methodology (`/methodology`) and about (`/about`, including a table of the snapshot's files with the SQL that produced each). Also built: the Vite scaffold, typed API client, design tokens and both themes, and the page shell.

## Commands

Run from `frontend/`.

| Purpose | Command |
|---|---|
| Install (exact versions from `package-lock.json`) | `npm ci` |
| Dev server on `localhost:5173` (proxies `/api` to `127.0.0.1:8000`) | `npm run dev` |
| Type-check | `npm run typecheck` |
| Lint | `npm run lint` |
| Tests (Vitest, Testing Library, jsdom) | `npm test` |
| Production build to `dist/` | `npm run build` |
| Regenerate API types from `../openapi.yaml` | `npm run gen:api` |

The dev proxy needs the API running (`docker compose up -d --build` at the repo root).

## One client

Every backend call goes through `src/api/client.ts`, the only file that calls `fetch` (AGENTS.md rule 3). A test fails if any other file under `src/` contains `fetch(`. The base URL is `VITE_API_BASE`, default `""` (same origin). A non-2xx response throws `ApiError` with the `status`; `isNotFound` is true for 404.

## API types

`src/api/schema.d.ts` is generated from `openapi.yaml` by `npm run gen:api` and committed. Do not edit it by hand. CI regenerates it and fails if the committed file differs.

## Theme

Two states, light and dark. An inline script in `index.html` sets `data-theme` on `<html>` before first paint: the stored choice if there is one, otherwise `prefers-color-scheme`. The reader's choice is kept in `localStorage` under `cfe-theme`; every storage access is wrapped in try/catch, so the switch still works for the page view when storage is blocked.

## Fonts

Self-hosted through `@fontsource` packages (Schibsted Grotesk, Literata, Spline Sans Mono). No request goes to a third-party font host.

## Ledger (`/`)

The landing page draws every classified week as one SVG cell: one row per calendar year, one column per `floor(dayOfYear / 7)` (1 January is day 0, so 53 columns). All date maths is in UTC (`src/lib/weeks.ts`).

- **Data:** `getTimeline()` (country KE) for the weeks and `listFindings()` for the findings, both through the client. If only the findings list fails, the ledger is drawn without outlines; if the timeline fails, the page offers "Try again".
- **Insufficient data:** a week is "insufficient data" only when its state is STABLE and its confidence is INSUFFICIENT_DATA. It is drawn with `--st-I`. Every other week uses its own state colour, including ESCALATION weeks with INSUFFICIENT_DATA confidence. Fills are CSS variables, so a theme switch needs no redraw.
- **Hover:** one mouse handler on the SVG finds the cell from the pointer position; the memoised cell layer does not re-render. The tooltip shows the Saturday-to-Friday range, the state and the confidence, and for a finding week `Finding: open ↵`. It carries no family bands.
- **Keyboard:** ordinary cells are not focusable. Each finding is one focusable element (Tab to reach it, Enter to open `/findings/<slug>`); focus shows the tooltip and a focus ring. Below 600px of width the margin labels and leader lines are hidden and the outlines stay.
- **`FindingRegister`:** the list of findings in API (curated) order, reused by `/findings` later.

## Finding page (`/findings/:slug`)

`src/pages/Finding.tsx` with components in `src/components/finding/` and pure helpers in `src/lib/finding.ts`.

- **Data, all through the client:** `getFinding` (record header, state, headline, dek, summary, limits, citations, data sources), `listFindings` (the "Finding N of M" item and previous/next), `getTimeline` for 91 days either side of the week (the context strip; it starts once the finding's date is known), and the three evidence calls. The family band z-scores come from the ACLED card's `supporting.week`.
- **Independent loading:** the page renders as soon as the finding arrives. Each of the other five requests fills in or fails on its own: a failed evidence call shows `This exhibit could not be loaded.` in that card only, a failed list hides the pager and the "Finding N of M" item, a failed timeline hides the strip, and a failed ACLED card leaves the band names without bars. The page remounts per slug, so moving between findings starts every part again and scrolls to the top.
- **Errors:** a 404 for the finding shows `No finding with this name.` with links to the ledger and `/findings`; any other error shows `This finding could not be loaded.` and `Try again`.
- **No data:** a card with `has_data: false` is still shown, with `No data` and the API's `provenance_note` verbatim. The frontend writes no coverage dates.
- **OONI number:** the card leads with the top test's anomaly rate (`metric_value`, as a percentage to one decimal), as spec §4.2 says. The description gives the test's count, its 12-week baseline rate (both from the top test's row in `supporting.tests`) and the z-score (`comparison.value`); with no z-score, the sentence ends after the baseline.
- **Wording:** the STABLE and pre-transition sentences are the spec's §4.1 strings (`src/lib/finding.ts`). Summary and caveats are split on blank lines into plain paragraphs; nothing is rendered as HTML, and a test fails if `dangerouslySetInnerHTML` appears in the page or its components.

## Docker image

`frontend/Dockerfile` is multi-stage: Node 22 runs `npm ci` and `npm run build`, then `nginx:1.29-alpine` serves `dist/` on port 8080. `nginx/default.conf.template` is rendered by the image's envsubst step: `server_tokens off`, SPA fallback to `index.html` (served `no-cache`), long cache for hashed files in `/assets/`, and `/api/` proxied to `BACKEND_URL` (default `http://backend:8000`). It is the `frontend` service in `docker-compose.yml`, on `127.0.0.1:8080`, and the compose-smoke CI job checks `/`, the proxied `/api/health` and the SPA fallback.

**Browser security headers.** `nginx/security-headers.conf` (copied to `/etc/nginx/snippets/`, not rendered by envsubst) holds a strict Content-Security-Policy, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Permissions-Policy` and `Cross-Origin-Opener-Policy`, all with `always`. It is included in the server block and in every location, because a location with its own `add_header` drops the server-level ones. There is no HSTS: the `.app` TLD is already HSTS-preloaded and local compose is plain http. The CSP allows only same-origin resources, plus `data:` for images and fonts (Vite inlines small fonts into the CSS) and one script hash for the inline theme script in `index.html`. **If you edit that inline script, update the `sha256-` hash in `security-headers.conf`**; `ops/tests/test_security_headers.py` fails otherwise. Print the new hash with `python3` (sha256 of the exact text between `<script>` and `</script>`, base64).

**Rate limit.** `/api/` has one global bucket (key `$server_name`): 30 requests/s with a burst of 60, no delay, answered `429` beyond that. A page load makes at most 6 API calls (a finding page: the finding, three evidence cards, the timeline, and the shell's health check), so normal browsing does not reach it. There is no per-client limit, because the client address behind Cloud Run is not shown to be unforgeable. The trade-off: a flood can make the API answer 429 to everyone for as long as it lasts. Static files are not limited. Rejections are not logged (`limit_req_log_level info`, below the image's `notice` error log), because nginx would write them with the client address.

| Purpose | Command |
|---|---|
| Build and run the whole app at `http://localhost:8080` (from the repo root) | `docker compose up -d --build` |
