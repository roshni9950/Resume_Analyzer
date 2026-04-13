# Resume Analyzer

Resume Analyzer is a proof-of-concept application for first-pass resume review.
It accepts a resume file, extracts structured candidate data, runs rule-based checks,
assigns a confidence level, and generates AI-assisted summary and interview questions.

The project is implemented as a monorepo with:
- a React frontend built with Vite
- a FastAPI backend
- a local free Hugging Face model for AI enrichment

## What The POC Does

- Upload resumes in `PDF`, `DOCX`, or `TXT`
- Save the uploaded file into local `storage/`
- Parse the file into raw text
- Split the resume into logical sections
- Extract candidate fields such as contact details, skills, education, work history, and projects
- Run rule-based checks for missing information and timeline issues
- Calculate a `HIGH`, `MEDIUM`, or `LOW` confidence value
- Generate AI summary and interview questions with fallback handling
- Return a recruiter-friendly JSON report

## Tech Stack

### Frontend

- React 18
- Vite
- React Router DOM

### Backend

- FastAPI
- Uvicorn
- Pydantic
- pdfplumber
- python-docx

### AI Layer

- Hugging Face `transformers`
- Local free model: `HuggingFaceTB/SmolLM2-135M-Instruct`
- Local model cache: `storage/hf_models`

## Architecture

This solution is best described as a modular monolith inside a monorepo.
The FastAPI API layer acts as an orchestrator over a sequential processing pipeline.

Processing pipeline:
1. Upload handling
2. Parsing
3. Sectioning / segmentation
4. Structured extraction
5. Rule engine
6. Confidence scoring
7. AI enrichment
8. Final report assembly

Detailed architecture documentation is available in [docs/resume-analyzer-hld.md](docs/resume-analyzer-hld.md).

## Repository Structure

```text
resume-analyzer/
  app/
    api/
    application/
    domain/
    models/
    services/
    utils/
    main.py
  docs/
    resume-analyzer-hld.md
  frontend/
    src/
      app/
      features/
      shared/
      assets/
      styles/
      App.jsx
      main.jsx
    package.json
    vite.config.js
  storage/
  requirements.txt
```

## Frontend Structure

The frontend follows a feature-based structure.

```text
frontend/src/
  app/
    AppRouter.jsx
    routes.jsx
    store.js
  features/
    auth/
      components/
      hooks/
      pages/
      services/
    products/
      components/
      hooks/
      pages/
      services/
  shared/
    ui/
    hooks/
    utils/
  assets/
  styles/
```

Sample scaffolded files:
- [frontend/src/App.jsx](frontend/src/App.jsx)
- [frontend/src/main.jsx](frontend/src/main.jsx)
- [frontend/src/shared/ui/Button.jsx](frontend/src/shared/ui/Button.jsx)
- [frontend/src/features/products/pages/Home.jsx](frontend/src/features/products/pages/Home.jsx)
- [frontend/src/features/products/services/api.js](frontend/src/features/products/services/api.js)
- [frontend/src/features/auth/hooks/useAuth.js](frontend/src/features/auth/hooks/useAuth.js)

## Backend Flow

The main backend entrypoint is [app/main.py](app/main.py).
The FastAPI route in [app/api/routes.py](app/api/routes.py) is now thin and delegates the workflow to [app/application/resume_analysis_service.py](app/application/resume_analysis_service.py).

Key backend modules:
- [app/domain/contracts.py](app/domain/contracts.py)
  Defines the interfaces the application layer depends on
- [app/domain/entities.py](app/domain/entities.py)
  Defines the typed resume-analysis models shared across the pipeline
- [app/application/resume_analysis_service.py](app/application/resume_analysis_service.py)
  Orchestrates the use case through injected dependencies
- [app/utils/file_handler.py](app/utils/file_handler.py)
  Validates file types, saves uploads, and handles storage permission errors
- [app/services/parser_service.py](app/services/parser_service.py)
  Extracts text from `PDF`, `DOCX`, and `TXT`
- [app/services/extraction_service.py](app/services/extraction_service.py)
  Extracts structured candidate data
- [app/services/rule_engine.py](app/services/rule_engine.py)
  Produces findings and red flags
- [app/services/confidence_service.py](app/services/confidence_service.py)
  Converts findings into confidence labels
- [app/services/ai_service.py](app/services/ai_service.py)
  Generates AI summary and interview questions with fallback behavior
- [app/services/report_service.py](app/services/report_service.py)
  Builds the final report payload

## API Endpoints

### `GET /`

Returns a simple backend health/status response.

Example response:

```json
{
  "message": "BGV Resume Analyzer API is running",
  "frontend": "Use the React app in the frontend directory."
}
```

### `POST /analyze`

Runs the full resume-analysis pipeline and returns the report.

Example response shape:

```json
{
  "message": "Analysis complete",
  "file_path": "storage/uuid.pdf",
  "report": {
    "candidate_summary": {
      "name": "Candidate Name",
      "experience_years": 3,
      "email": "candidate@example.com",
      "phone": "+91-0000000000",
      "linkedin": "linkedin.com/in/example"
    },
    "structured_details": {
      "skills": [],
      "education": [],
      "work_history": [],
      "work_experience_entries": [],
      "projects": [],
      "project_entries": []
    },
    "findings": [],
    "confidence": "HIGH",
    "ai_summary": "...",
    "ai_questions": [
      "..."
    ],
    "warnings": [],
    "processing_metadata": {
      "ai_source": "llm_rewrite",
      "partial_report": false
    }
  }
}
```

## Quick Start From A Fresh Clone

This is the simplest way to run the project after cloning the repository.

### Prerequisites

- Git
- Python 3.11+ recommended
- Node.js 18+ recommended
- `pip`
- `npm`

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd resume-analyzer
```

### 2. Start the backend in terminal 1

From the project root:

```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Backend URL:
- `http://127.0.0.1:8000`

Useful backend URLs:
- API root: `http://127.0.0.1:8000/`
- Swagger docs: `http://127.0.0.1:8000/docs`

Notes:
- Run these commands from the repository root.
- Keep this terminal running while using the app.
- On the first AI request, the local Hugging Face model may take longer because it may need to be loaded from `storage/hf_models`.

### 3. Start the frontend in terminal 2

Open a new terminal and run:

```bash
cd frontend
npm install
npm run dev
```

Frontend URL:
- `http://127.0.0.1:5173`

Notes:
- Keep this terminal running as well.
- The frontend calls the backend from the browser, so the backend must already be running.

### 4. Use the app

1. Open `http://127.0.0.1:5173`
2. Upload a resume in `PDF`, `DOCX`, or `TXT`
3. Wait for the analysis to finish
4. Review the summary, findings, confidence, and interview questions

Synthetic demo resumes are included in `docs/sample-resumes/`:
- `strong-backend-engineer.txt`
- `timeline-risk-analyst.txt`
- `minimal-support-profile.txt`

### 5. Development proxy behavior

During development, the Vite frontend proxies `/analyze` requests to the FastAPI backend.
That behavior is configured in [frontend/vite.config.js](frontend/vite.config.js).

### 6. If you want to stop the app

- Press `Ctrl + C` in the backend terminal
- Press `Ctrl + C` in the frontend terminal

## Local Setup Details

If you already cloned the repo and only need the commands, use this order:

### Backend

```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Environment Variables

The AI layer can be configured with optional environment variables:

- `RESUME_AI_MODEL`
  Override the local Hugging Face model name
- `RESUME_AI_CACHE_DIR`
  Override the model cache directory
- `RESUME_AI_MAX_NEW_TOKENS`
  Control maximum generated tokens
- `RESUME_AI_CONTEXT_CHARS`
  Control prompt context length
- `VITE_API_BASE_URL`
  Override frontend API base URL instead of using the Vite proxy

## Example Run Order

1. Start the backend with Uvicorn
2. Start the frontend with Vite
3. Open the frontend in the browser
4. Upload a resume file
5. Review the generated candidate summary, findings, confidence, and interview questions

## Current POC Scope

Implemented:
- resume upload and parsing
- structured extraction
- rule-based checks
- confidence scoring
- local free LLM summary/questions
- React frontend with feature-based structure
- HLD documentation
- synthetic demo resumes for POC walkthroughs

Not implemented yet:
- OCR for scanned resumes
- external background verification APIs
- production authentication and authorization
- persistent database storage
- enterprise-grade resume parsing

## Troubleshooting

### Storage permission error

If the backend does not have permission to write to `storage/`, the API returns a clear error message from the file handler.

### Parse failure

Unreadable or empty resumes return `422` with a parser error message.

### AI model not available

If the local model cannot be loaded, the backend still returns a fallback summary/questions.
The report metadata and warnings indicate when a partial or fallback result was used.

### Frontend dependency issue

The frontend requires `react-router-dom` from [frontend/package.json](frontend/package.json).
Run `npm install` inside `frontend/` before starting Vite.

## Demo Notes

For demo conversations, this is the shortest accurate description of the project:

- The frontend is a React client.
- The backend is a FastAPI modular monolith.
- The API orchestrates a sequential resume-analysis pipeline.
- The AI layer uses the free local Hugging Face model `HuggingFaceTB/SmolLM2-135M-Instruct`.
- The deployable units are the React frontend and the FastAPI backend.
