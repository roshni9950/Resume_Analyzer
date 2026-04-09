export function createEmptyReport() {
  return {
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
}


export function getStatusLabel(error, isSubmitting, confidence) {
  if (isSubmitting) {
    return { text: "Analyzing", className: "status-pill loading" };
  }

  if (error) {
    return { text: "Error", className: "status-pill error" };
  }

  if (confidence) {
    return { text: "Complete", className: "status-pill success" };
  }

  return { text: "Idle", className: "status-pill idle" };
}
