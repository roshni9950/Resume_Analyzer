// Centralize frontend configuration and default response state in one place.

// Allow the React app to use either the Vite proxy or a direct backend URL.
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

// Keep the initial report state predictable before any analysis runs.
export const EMPTY_REPORT = {
  candidate_summary: {},
  structured_details: {
    skills: [],
    education: [],
    work_history: [],
    work_experience_entries: [],
    projects: [],
    project_entries: []
  },
  findings: [],
  confidence: null,
  ai_summary: null,
  ai_questions: [],
  warnings: [],
  processing_metadata: {
    ai_source: null,
    partial_report: false
  }
};
