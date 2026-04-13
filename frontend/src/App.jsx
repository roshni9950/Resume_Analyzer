import AppRouter from "./app/AppRouter";


export default function App() {
  return (
    <div className="page-shell">
      <div className="aurora aurora-left"></div>
      <div className="aurora aurora-right"></div>

      <header className="topbar">
        <div>
          <p className="topbar__eyebrow">Recruiter Workflow POC</p>
          <h1 className="topbar__title">Resume Analyzer</h1>
        </div>
        <div className="topbar__nav" aria-label="POC context">
          <span className="mini-badge">Demo flow: resume analysis only</span>
        </div>
      </header>

      <div className="route-shell">
        <AppRouter />
      </div>
    </div>
  );
}
