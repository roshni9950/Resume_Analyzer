export default function DetailsPanel({ report }) {
  const details = report.structured_details;
  const projectEntries = details.project_entries || [];
  const rawProjects = details.projects || [];

  // Render the extracted contact details, skills, timeline, education, and projects.
  return (
    <section className="panel details-panel">
      <div className="panel-heading">
        <h2>Structured Details</h2>
      </div>

      <div className="detail-columns">
        <div className="detail-card">
          <h3>Contact</h3>
          <dl className="detail-list">
            <div><dt>Email</dt><dd>{report.candidate_summary?.email || "-"}</dd></div>
            <div><dt>Phone</dt><dd>{report.candidate_summary?.phone || "-"}</dd></div>
            <div><dt>LinkedIn</dt><dd>{report.candidate_summary?.linkedin || "-"}</dd></div>
          </dl>
        </div>

        <div className="detail-card">
          <h3>Skills</h3>
          <div className={`chip-list ${details.skills.length ? "" : "empty-state"}`}>
            {details.skills.length
              ? details.skills.map((skill) => <span key={skill} className="chip">{skill}</span>)
              : "No skills extracted yet."}
          </div>
        </div>
      </div>

      <div className="detail-columns">
        <div className="detail-card">
          <h3>Work Timeline</h3>
          <div className={`timeline ${details.work_experience_entries.length ? "" : "empty-state"}`}>
            {details.work_experience_entries.length
              ? details.work_experience_entries.map((entry, index) => (
                <article key={`${entry.title}-${index}`} className="timeline-item">
                  <h4>{entry.title || "Role not detected"}{entry.organization ? `, ${entry.organization}` : ""}</h4>
                  <p className="timeline-meta">{entry.raw_date_range || "Date not detected"}</p>
                  <p className="timeline-copy">
                    {entry.highlights?.length
                      ? entry.highlights.slice(0, 2).join(" ")
                      : "No detailed highlights extracted for this entry."}
                  </p>
                </article>
              ))
              : "No work timeline extracted yet."}
          </div>
        </div>

        <div className="detail-card">
          <h3>Education</h3>
          <div className={`stack-list ${details.education.length ? "" : "empty-state"}`}>
            {details.education.length
              ? details.education.map((item, index) => (
                <article key={`${item}-${index}`} className="stack-item">{item}</article>
              ))
              : "No education details extracted yet."}
          </div>
        </div>
      </div>

      <div className="detail-card project-card">
        <h3>Projects</h3>
        <div className={`${projectEntries.length ? "timeline" : rawProjects.length ? "stack-list" : "empty-state"}`}>
          {projectEntries.length
            ? projectEntries.map((entry, index) => (
              <article key={`${entry.title}-${index}`} className="timeline-item">
                <h4>{entry.title || "Project not detected"}{entry.organization ? `, ${entry.organization}` : ""}</h4>
                <p className="timeline-meta">{entry.raw_date_range || "Date not detected"}</p>
                <p className="timeline-copy">
                  {entry.highlights?.length
                    ? entry.highlights.slice(0, 2).join(" ")
                    : "No detailed highlights extracted for this project."}
                </p>
              </article>
            ))
            : rawProjects.length
              ? rawProjects.map((item, index) => (
                <article key={`${item}-${index}`} className="stack-item">{item}</article>
              ))
            : "No project details extracted yet."}
        </div>
      </div>
    </section>
  );
}
