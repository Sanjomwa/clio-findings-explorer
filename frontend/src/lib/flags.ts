// Publication flags (withdrawn 2026-11). ACLED-derived content (the weekly classification, the
// ledger and the findings) is withdrawn while CLIO's use of ACLED data is reviewed; Google
// Transparency data is no longer published. Off unless the build sets VITE_ACLED_CONTENT_ENABLED=1.
export const acledContentEnabled = import.meta.env.VITE_ACLED_CONTENT_ENABLED === "1";
