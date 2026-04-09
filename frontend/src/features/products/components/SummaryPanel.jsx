export default function SummaryPanel({ report }) {
  // Derive the headline values shown at the top of the summary panel.
  const candidateName = report.candidate_summary?.name || "No analysis yet";
  const candidateExperience = report.candidate_summary?.experience_years != null
    ? `${report.candidate_summary.experience_years}+ years`
    : "Not detected";
  const aiSource = report.processing_metadata?.ai_source || "unknown";

  return (
    <section className="panel summary-panel">
      <div className="panel-heading">
        <h2>Analysis Snapshot</h2>
        <span className={`confidence-pill ${String(report.confidence || "neutral").toLowerCase()}`}>
          {report.confidence || "Waiting"}
        </span>
      </div>

      <div className="snapshot-grid">
        <article className="snapshot-card">
          <span className="snapshot-label">Candidate</span>
          <p className="snapshot-value">{candidateName}</p>
        </article>
        <article className="snapshot-card">
          <span className="snapshot-label">Experience</span>
          <p className="snapshot-value">{candidateExperience}</p>
        </article>
        <article className="snapshot-card">
          <span className="snapshot-label">AI Source</span>
          <p className="snapshot-value">{aiSource}</p>
        </article>
      </div>

      {report.warnings?.length ? (
        <div className="banner warning">{report.warnings.join(" ")}</div>
      ) : null}

      <article className="summary-card">
        <h3>AI Summary</h3>
        <p className="summary-text">
          {report.ai_summary || "The generated summary will appear here after analysis."}
        </p>
      </article>
    </section>
  );
}
