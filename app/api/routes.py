"""FastAPI routes for analyzing resumes."""

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.models.resume_model import AnalyzeResponseModel
from app.services import ai_service
from app.services import confidence_service, report_service
from app.services import extraction_service
from app.services import parser_service
from app.services import rule_engine
from app.utils.file_handler import (
    StoragePermissionError,
    UnsupportedFileTypeError,
    save_file,
)


# Create a router so these endpoints can be mounted in the main FastAPI app.
router = APIRouter()


@router.post("/analyze", response_model=AnalyzeResponseModel)
async def analyze_resume(file: UploadFile = File(...)):
    """Run the full resume-analysis pipeline and return the final report."""

    try:
        # Step 1: Save the uploaded resume into local storage.
        file_path = save_file(file)

        # Step 2: Parse the saved file into raw text.
        raw_text = parser_service.parse_resume(file_path)
    except UnsupportedFileTypeError as exc:
        # Return a validation-style response for unsupported formats.
        raise HTTPException(status_code=422, detail=str(exc))
    except StoragePermissionError as exc:
        # Return a clear server-side storage error when uploads cannot be written.
        raise HTTPException(status_code=500, detail=str(exc))
    except parser_service.ResumeParseError as exc:
        # Return a human-readable parsing error when text extraction fails.
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        # Surface unexpected upload/parser failures as HTTP 500 responses.
        raise HTTPException(status_code=500, detail=str(exc))

    try:
        # Step 3: Extract structured fields like name, email, experience, and skills.
        structured_data = extraction_service.extract_info(raw_text)

        # Step 4: Run rule-based validation checks on the extracted data.
        findings = rule_engine.run_checks(structured_data)

        # Step 5: Convert the findings list into a HIGH/MEDIUM/LOW confidence label.
        confidence = confidence_service.calculate_confidence(findings)

        # Keep a route-level warning list for any non-fatal processing issues.
        warnings = []

        try:
            # Step 6: Generate summary/questions through the AI + fallback service.
            ai_output = ai_service.generate_ai_insights(raw_text, structured_data)
        except Exception:
            # If AI enrichment fails unexpectedly, continue with a partial report.
            ai_output = {
                "summary": None,
                "questions": [],
                "source": "unavailable",
                "warnings": [
                    "AI enrichment failed unexpectedly, so only rule-based analysis is included."
                ],
            }
            warnings.append("AI enrichment failed unexpectedly during this request.")

        # Step 7: Combine all pieces into the final API report structure.
        final_report = report_service.build_report(
            structured_data,
            findings,
            confidence,
            ai_output,
            warnings=warnings,
        )

        # Return the saved file path together with the full report.
        return {
            "message": "Analysis complete",
            "file_path": file_path,
            "report": final_report,
        }
    except Exception as exc:
        # Surface unexpected downstream failures as HTTP 500 responses.
        raise HTTPException(status_code=500, detail=str(exc))
