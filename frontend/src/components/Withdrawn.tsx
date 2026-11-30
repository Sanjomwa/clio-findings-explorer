import { Link } from "react-router-dom";

/** Shown in place of the ledger and the findings while ACLED-derived content is withdrawn. */
export default function Withdrawn() {
  return (
    <section aria-labelledby="withdrawn-title">
      <h1 id="withdrawn-title">Findings withdrawn</h1>
      <p>
        The weekly classification and the findings built on it were withdrawn in November 2026. CLIO no
        longer uses ACLED data. Google Transparency data is no longer published.
      </p>
      <p>
        The CLIO Findings Explorer is offline while it&rsquo;s rebuilt on network-measurement data only.
      </p>
      <p>
        <Link to="/about">About this project</Link>
      </p>
    </section>
  );
}
