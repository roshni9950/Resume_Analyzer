export default function UploadPanel({
  error,
  isSubmitting,
  onFileChange,
  onSubmit,
  selectedFile,
  statusLabel
}) {
  // Render the upload form and current request status.
  return (
    <section className="panel upload-panel">
      <div className="panel-heading">
        <h2>Analyze Resume</h2>
        <span className={statusLabel.className}>{statusLabel.text}</span>
      </div>

      <form className="upload-form" onSubmit={onSubmit}>
        <label className="dropzone" htmlFor="resume-file">
          <input
            id="resume-file"
            name="file"
            type="file"
            accept=".pdf,.docx,.txt"
            onChange={onFileChange}
            required
          />
          <span className="dropzone-title">Drop a resume here or click to browse</span>
          <span className="dropzone-copy">Supported formats: PDF, DOCX, TXT</span>
        </label>

        <div className="form-actions">
          <button type="submit" disabled={isSubmitting}>
            {isSubmitting ? "Running..." : "Run Analysis"}
          </button>
          <p className="file-name">{selectedFile ? selectedFile.name : "No file selected"}</p>
        </div>
      </form>

      <p className="file-name">Demo files are available in <code>docs/sample-resumes/</code>.</p>
      {error ? <div className="banner error">{error}</div> : null}
    </section>
  );
}
