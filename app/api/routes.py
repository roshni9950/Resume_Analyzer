"""FastAPI routes for analyzing resumes."""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.api.dependencies import get_resume_analysis_service
from app.application.resume_analysis_service import ResumeAnalysisService
from app.models.resume_model import AnalyzeResponseModel
from app.utils.file_handler import (
    StoragePermissionError,
    UnsupportedFileTypeError,
)
from app.services.parser_service import ResumeParseError


# Create a router so these endpoints can be mounted in the main FastAPI app.
router = APIRouter()


@router.post("/analyze", response_model=AnalyzeResponseModel)
async def analyze_resume(
    file: UploadFile = File(...),
    analysis_service: ResumeAnalysisService = Depends(get_resume_analysis_service),
):
    """Run the full resume-analysis pipeline and return the final report."""

    try:
        return analysis_service.analyze(file).to_dict()
    except UnsupportedFileTypeError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except StoragePermissionError as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    except ResumeParseError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
