// Publication flags (withdrawn 2026-11). ACLED-derived content (the weekly classification, the
// ledger and the findings) was withdrawn for good; CLIO no longer uses ACLED data. Google
// Transparency data is no longer published. Off unless the build sets VITE_ACLED_CONTENT_ENABLED=1.
export const acledContentEnabled = import.meta.env.VITE_ACLED_CONTENT_ENABLED === "1";
