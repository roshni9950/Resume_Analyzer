import { NavLink } from "react-router-dom";

import AppRouter from "./app/AppRouter";


export default function App() {
  return (
    <div className="page-shell">
      <div className="aurora aurora-left"></div>
      <div className="aurora aurora-right"></div>

      <header className="topbar">
        <div>
          <p className="topbar__eyebrow">Feature-Based Vite + React</p>
          <h1 className="topbar__title">Resume Analyzer Frontend</h1>
        </div>
        <nav className="topbar__nav" aria-label="Primary">
          <NavLink
            className={({ isActive }) => `nav-link${isActive ? " nav-link--active" : ""}`}
            to="/"
          >
            Home
          </NavLink>
          <NavLink
            className={({ isActive }) => `nav-link${isActive ? " nav-link--active" : ""}`}
            to="/login"
          >
            Login
          </NavLink>
        </nav>
      </header>

      <div className="route-shell">
        <AppRouter />
      </div>
    </div>
  );
}
