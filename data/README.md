# Data in this repository

> **Withdrawn (November 2026).** The ACLED-derived files (`regime_weeks.ndjson`, `acled_signal_context.ndjson`) were withdrawn in November 2026, and CLIO no longer uses ACLED data. The Google Transparency file (`google_transparency_requests.ndjson`) is no longer published, because its reuse terms could not be determined. These files have been removed from `data/snapshot/`, and their entries are gone from `MANIFEST.json`. While the flags in `backend/app/config.py` are off, the seed neither loads nor checks them, the API does not serve them (410), and the `query_snapshot` MCP tool is disabled; the files are out of the current tree, though git history still holds earlier revisions (see "ACLED-derived files (withdrawn)" below for what the Claude Code settings do and do not cover). The ACLED and Google rows in the table below are withdrawn and are kept for the record only. `ooni_weekly_signals.ndjson` stays. Since 29 November 2026 `MANIFEST.json` also no longer carries the ACLED or Google Transparency attribution entries (including the ACLED access date) or the `finding_anchors`; its attribution covers OONI only.

The files in `data/snapshot/` are third-party derived data. They are **not** covered by the MIT licence in [LICENSE](../LICENSE), which applies to the code only. Each file stays under the terms of the source it was derived from. `data/snapshot/MANIFEST.json` records, for every file, the source table, the exact SQL, the row count, a sha256 checksum and the export time, plus the attribution details below. The test fixtures in `backend/tests/fixtures/snapshot/` contain a few rows copied unchanged from these files and carry the same terms.

| Source | Files | Terms | Filter | Manipulation |
|---|---|---|---|---|
| ACLED (Armed Conflict Location & Event Data), withdrawn in November 2026; CLIO no longer uses ACLED data | `regime_weeks.ndjson`, `acled_signal_context.ndjson` | Withdrawn in November 2026; no longer used. Until then the export was obtained under ACLED's contractual licence for non-commercial use (its EULA and Attribution Policy). The access date of the ACLED export was in the manifest (removed November 2026). | Kenya | Weekly aggregation and classification by CLIO |
| OONI (Open Observatory of Network Interference) | `ooni_weekly_signals.ndjson` | CC BY-NC-SA 4.0. Derived files carry the same licence. | Kenya | Weekly aggregation by CLIO |
| Google Transparency Report | `google_transparency_requests.ndjson` | Reuse terms not determined | Kenya | Filtered to Kenya. `period_date` derived by CLIO from the reporting period label. |

## ACLED-derived files (withdrawn)

Until November 2026, this folder held two ACLED-derived files: CLIO's weekly regime classifications for Kenya (`regime_weeks.ndjson`) and, for the weeks around each finding, national weekly totals with statistics CLIO derived from them (`acled_signal_context.ndjson`). Both were withdrawn in November 2026, and CLIO no longer uses ACLED data.

**AI tools.** The withdrawn files have been removed from this repository's current tree; earlier revisions remain in git history. The `query_snapshot` MCP tool refuses every query while the withdrawal flag is off, which is the default; the MCP server is switched off for Claude Code; and Claude Code's settings deny calling `query_snapshot` and reading the withdrawn paths. That deny rule covers Claude Code's Read tool, applies to Grep and Glob only on a best-effort basis, and does not stop a shell command from reading a file.

## How the snapshot is made

The snapshot is produced once, by hand, with [`ops/export_snapshot.py`](../ops/export_snapshot.py) (see [ops/README.md](../ops/README.md)). Nothing in it is edited after export.
