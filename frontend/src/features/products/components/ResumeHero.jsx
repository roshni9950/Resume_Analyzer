export default function Hero() {
  // Render the static landing copy for the recruiter dashboard.
  return (
    <header className="hero">
      <p className="eyebrow">BGV Resume Analyzer POC</p>
      <h1>First-pass resume review with timeline checks, structured extraction, and interview prompts.</h1>
      <p className="hero-copy">
        Upload a resume in PDF, DOCX, or TXT format to generate a recruiter-friendly report with
        candidate details, risk flags, confidence level, and targeted interview questions.
      </p>
    </header>
  );
}
