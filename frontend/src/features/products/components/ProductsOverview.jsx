export default function ProductsOverview({ apiStatus }) {
  return (
    <section className="panel feature-overview">
      <div className="panel-heading">
        <h2>POC Overview</h2>
        <span className="mini-badge">Demo workflow</span>
      </div>

      <p className="feature-copy">
        This screen is focused on one recruiter workflow: upload a resume, extract structured
        details, review rule-based findings, and inspect AI-assisted summary output.
      </p>

      <div className="feature-overview__grid">
        <article className="feature-overview__card">
          <h3>Backend status</h3>
          <p>{apiStatus}</p>
        </article>
        <article className="feature-overview__card">
          <h3>Current workflow</h3>
          <p>The home page is the actual recruiter review dashboard used in this POC.</p>
        </article>
        <article className="feature-overview__card">
          <h3>Demo assets</h3>
          <p>Three synthetic sample resumes are included under `docs/sample-resumes/`.</p>
        </article>
      </div>
    </section>
  );
}
