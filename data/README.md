# Data in this repository

> **Withdrawn (November 2026).** The ACLED-derived files (`regime_weeks.ndjson`, `acled_signal_context.ndjson`) were withdrawn in November 2026, and CLIO no longer uses ACLED data. The Google Transparency file (`google_transparency_requests.ndjson`) is no longer published, because its reuse terms could not be determined. These files are being removed from `data/snapshot/`, and their entries are gone from `MANIFEST.json`. While the flags in `backend/app/config.py` are off, the seed neither loads nor checks them, the API does not serve them (410), and the `query_snapshot` MCP tool is disabled, so no AI tool in this repository can reach them. The ACLED and Google rows in the table below are withdrawn and are kept for the record only. `ooni_weekly_signals.ndjson` stays. Since 29 November 2026 `MANIFEST.json` also no longer carries the ACLED or Google Transparency attribution entries (including the ACLED access date) or the `finding_anchors`; its attribution covers OONI only.

The files in `data/snapshot/` are third-party derived data. They are **not** covered by the MIT licence in [LICENSE](../LICENSE), which applies to the code only. Each file stays under the terms of the source it was derived from. `data/snapshot/MANIFEST.json` records, for every file, the source table, the exact SQL, the row count, a sha256 checksum and the export time, plus the attribution details below. The test fixtures in `backend/tests/fixtures/snapshot/` contain a few rows copied unchanged from these files and carry the same terms.

| Source | Files | Terms | Filter | Manipulation |
|---|---|---|---|---|
| ACLED (Armed Conflict Location & Event Data), withdrawn in November 2026; CLIO no longer uses ACLED data | `regime_weeks.ndjson`, `acled_signal_context.ndjson` | Contractual licence, non-commercial use, under ACLED's EULA and Attribution Policy. The access date of the ACLED export was in the manifest (removed November 2026). | Kenya | Weekly aggregation and classification by CLIO |
| OONI (Open Observatory of Network Interference) | `ooni_weekly_signals.ndjson` | CC BY-NC-SA 4.0. Derived files carry the same licence. | Kenya | Weekly aggregation by CLIO |
| Google Transparency Report | `google_transparency_requests.ndjson` | Reuse terms not determined | Kenya | Filtered to Kenya. `period_date` derived by CLIO from the reporting period label. |

## ACLED-derived files

The ACLED-derived files hold CLIO's weekly regime classifications for Kenya (`regime_weeks.ndjson`). For the weeks around each finding, `acled_signal_context.ndjson` holds national weekly totals of events and fatalities across all types (`total_events`, `total_fatalities`), plus statistics CLIO derives: z-scores, baseline week counts and data-quality flags.

They contain no event-level records, no sub-national data and no data broken down by ACLED's sub-event types. They cannot be used to recreate ACLED's dataset. Use of ACLED-derived material is governed by ACLED's End User License Agreement (EULA) and ACLED's Attribution Policy.

**AI tools.** This repository's `query_snapshot` MCP tool lets coding agents query the snapshot through a read-only database role. Of ACLED's data, it exposes only the derived files described above (national weekly totals and CLIO's z-scores, flags and classifications), which are already published here as transformative material, and no event-level, sub-national or sub-event-type ACLED data. It is not used to train, test, develop or improve any AI model. As ACLED's EULA (§7.2, version of [withdrawn]) requires of AI tools that reference ACLED content, ACLED is credited as the source here and in the tool's documentation.

## How the snapshot is made

The snapshot is produced once, by hand, with [`ops/export_snapshot.py`](../ops/export_snapshot.py) (see [ops/README.md](../ops/README.md)). Nothing in it is edited after export.
