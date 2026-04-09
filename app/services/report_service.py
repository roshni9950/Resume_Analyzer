"""Helpers for shaping the final API response body."""


def build_report(structured_data, findings, confidence, ai_output=None, warnings=None):
    """Build the final report object returned by the analyze endpoint."""

    # Start with route-level warnings and then append any AI-specific warnings.
    merged_warnings = list(warnings or [])
    if ai_output:
        merged_warnings.extend(ai_output.get("warnings", []))

    # Return a single dictionary so the API layer can send a clean JSON response.
    return {
        # Group the most important candidate details in one nested object.
        "candidate_summary": {
            # Pull the candidate name extracted from the resume text.
            "name": structured_data.get("name"),
            # Pull the extracted experience value so the client can display it directly.
            "experience_years": structured_data.get("experience_years"),
            # Pull the main contact values for quick recruiter review.
            "email": structured_data.get("email"),
            "phone": structured_data.get("phone"),
            "linkedin": structured_data.get("linkedin"),
        },
        # Expose richer extracted sections for the POC frontend/report rendering.
        "structured_details": {
            "skills": structured_data.get("skills", []),
            "education": structured_data.get("education", []),
            "work_history": structured_data.get("work_history", []),
            "work_experience_entries": structured_data.get("work_experience_entries", []),
            "projects": structured_data.get("projects", []),
            "project_entries": structured_data.get("project_entries", []),
        },
        # Include all issues found by the rule engine.
        "findings": findings,
        # Include the computed confidence label for the resume analysis quality.
        "confidence": confidence,
        # Include the AI-generated summary when AI output exists, otherwise return null.
        "ai_summary": ai_output.get("summary") if ai_output else None,
        # Include the AI-generated or fallback interview questions when available.
        "ai_questions": ai_output.get("questions") if ai_output else [],
        # Surface non-fatal issues so the caller can show a warning banner.
        "warnings": merged_warnings,
        # Expose which insight path was used for easier debugging and UI labeling.
        "processing_metadata": {
            "ai_source": ai_output.get("source") if ai_output else None,
            "partial_report": bool(merged_warnings),
        },
    }
