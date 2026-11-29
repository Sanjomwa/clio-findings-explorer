import { Link } from "react-router-dom";

/** Shown in place of the ledger and the findings while ACLED-derived content is withdrawn. */
export default function Withdrawn() {
  return (
    <section aria-labelledby="withdrawn-title">
      <h1 id="withdrawn-title">Findings withdrawn</h1>
      <p>
        The weekly classification and the findings built on it are withdrawn while CLIO&rsquo;s use of ACLED
        data is reviewed. Google Transparency data is no longer published.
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
