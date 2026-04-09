export default function FindingsPanel({ findings }) {
  // Show all rule-based findings or an empty state when none exist.
  return (
    <section className="panel findings-panel">
      <div className="panel-heading">
        <h2>Findings</h2>
        <span className="mini-badge">{findings.length} issue{findings.length === 1 ? "" : "s"}</span>
      </div>
      <div className={`chip-list ${findings.length ? "" : "empty-state"}`}>
        {findings.length ? findings.map((finding, index) => (
          <article key={`${finding.issue}-${index}`} className="finding">
            <span className={`severity ${finding.severity.toLowerCase()}`}>{finding.severity}</span>
            <span>{finding.issue}</span>
          </article>
        )) : "No rule-based findings were detected for this resume."}
      </div>
    </section>
  );
}
