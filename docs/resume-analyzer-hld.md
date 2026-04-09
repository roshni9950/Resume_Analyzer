# Resume Analyzer HLD

## Overview

The Resume Analyzer is implemented as a monorepo with:
- a React frontend for upload and report visualization
- a FastAPI backend that orchestrates a sequential resume-processing pipeline
- local runtime assets for uploaded files and the local Hugging Face model cache

The important architectural point is that the API layer does not own all business logic.
[app/api/routes.py](d:/Gen-AI/resume-analyzer/app/api/routes.py) acts as an orchestrator and calls specialized services in sequence.
The actual processing responsibilities are distributed across parser, extraction, rule-engine, confidence, AI, and report services.

## System Characterization

- Architecture style: modular monolith
- Repository style: monorepo
- Frontend stack: React + Vite
- Backend stack: FastAPI
- AI runtime: local Hugging Face inference inside the backend process
- Storage style: local filesystem storage for uploaded resumes and model cache

## Compact Demo View

This is the simplified diagram version to use in a demo when you want the flow to be easy to explain at a glance.

```mermaid
flowchart LR
    U[Recruiter / User]
    FE[React Frontend]
    API[FastAPI API Orchestrator]

    subgraph PIPE[Sequential Processing Pipeline]
        UP[1. Upload]
        PA[2. Parsing]
        CH[3. Chunking / Sectioning]
        EX[4. Structured Extraction]
        RE[5. Rule Engine]
        CS[6. Confidence Scoring]
        AIQ[7. AI Summary + Interview Questions]
        RP[8. Final Report]
    end

    subgraph MODEL[AI Runtime]
        LLM[Local HF Model\nHuggingFaceTB/SmolLM2-135M-Instruct]
    end

    subgraph PKG[Packaging]
        MONO[Backend Packaging:\nModular Monolith]
    end

    subgraph DEPLOY[Deployable Entities]
        D1[Deployable 1:\nReact Static Frontend]
        D2[Deployable 2:\nFastAPI Backend]
    end

    U --> FE
    FE -->|POST /analyze| API
    API --> UP --> PA --> CH --> EX --> RE --> CS --> AIQ --> RP
    AIQ --> LLM
    API --> MONO
    FE --> D1
    API --> D2
    RP --> FE
    FE --> U
```

### How To Read This Diagram

- The frontend is the React UI used by the recruiter.
- The FastAPI API is only the orchestration layer.
- The actual work is done by the sequential backend pipeline.
- The AI stage uses the local Hugging Face model HuggingFaceTB/SmolLM2-135M-Instruct.
- The backend is packaged as a modular monolith.
- The practical deployable units are the React frontend and the FastAPI backend.

## Revised High-Level Architecture

```mermaid
flowchart LR
    USER[Recruiter / User]

    subgraph UI[Presentation Layer]
        REACT[React Frontend]
        PANELS[Upload + Report Panels]
    end

    subgraph API[API / Orchestration Layer]
        ROUTES[FastAPI Routes\nroutes.py]
    end

    subgraph PIPE[Processing Pipeline]
        UPLOAD[1. Upload Handling\nfile_handler.py]
        PARSE[2. Parsing\nparser_service.py]
        SEGMENT[3. Sectioning / Segmentation\nextraction_service.py + ai_service.py helpers]
        EXTRACT[4. Structured Extraction\nextraction_service.py]
        RULES[5. Rule Engine\nrule_engine.py]
        CONF[6. Confidence Scoring\nconfidence_service.py]
        AI[7. AI Enrichment\nai_service.py]
        REPORT[8. Report Assembly\nreport_service.py]
    end

    subgraph ASSETS[Runtime Assets]
        STORAGE[(storage/ uploaded resumes)]
        MODEL[(storage/hf_models local model cache)]
    end

    USER --> REACT
    REACT --> PANELS
    PANELS -->|POST /analyze| ROUTES
    ROUTES --> UPLOAD
    UPLOAD --> STORAGE
    UPLOAD --> PARSE
    PARSE --> STORAGE
    PARSE --> SEGMENT
    SEGMENT --> EXTRACT
    EXTRACT --> RULES
    RULES --> CONF
    CONF --> AI
    AI --> MODEL
    AI --> REPORT
    REPORT -->|JSON report| REACT
    REACT --> USER
```

## Why The API Layer Looks Heavy

The diagram can make the API layer look overloaded because every request enters through [app/api/routes.py](d:/Gen-AI/resume-analyzer/app/api/routes.py).
That file is best described as an orchestrator, not as the place where all business logic lives.

Its job is to:
- accept the request
- invoke each pipeline stage in order
- handle exceptions and fallback behavior
- return the final response

The actual processing logic lives in the service modules:
- [app/utils/file_handler.py](d:/Gen-AI/resume-analyzer/app/utils/file_handler.py)
- [app/services/parser_service.py](d:/Gen-AI/resume-analyzer/app/services/parser_service.py)
- [app/services/extraction_service.py](d:/Gen-AI/resume-analyzer/app/services/extraction_service.py)
- [app/services/rule_engine.py](d:/Gen-AI/resume-analyzer/app/services/rule_engine.py)
- [app/services/confidence_service.py](d:/Gen-AI/resume-analyzer/app/services/confidence_service.py)
- [app/services/ai_service.py](d:/Gen-AI/resume-analyzer/app/services/ai_service.py)
- [app/services/report_service.py](d:/Gen-AI/resume-analyzer/app/services/report_service.py)

## Processing Phases

### 1. Upload handling

- Module: [app/utils/file_handler.py](d:/Gen-AI/resume-analyzer/app/utils/file_handler.py)
- Responsibility: validate file type, generate a unique filename, save into `storage/`
- Output: saved file path

### 2. Parsing

- Module: [app/services/parser_service.py](d:/Gen-AI/resume-analyzer/app/services/parser_service.py)
- Responsibility: read PDF, DOCX, or TXT and convert it into plain text
- Output: raw resume text

### 3. Sectioning / segmentation

- Modules: [app/services/extraction_service.py](d:/Gen-AI/resume-analyzer/app/services/extraction_service.py), [app/services/ai_service.py](d:/Gen-AI/resume-analyzer/app/services/ai_service.py)
- Responsibility: split raw text into logical sections such as skills, experience, education, and projects
- Important note: this is not vector chunking or RAG chunking; it is heuristic section splitting
- Output: organized text blocks for downstream logic

### 4. Structured extraction

- Module: [app/services/extraction_service.py](d:/Gen-AI/resume-analyzer/app/services/extraction_service.py)
- Responsibility: extract structured fields like name, email, phone, skills, education, work history, and dated entries
- Output: structured candidate data

### 5. Rule engine

- Module: [app/services/rule_engine.py](d:/Gen-AI/resume-analyzer/app/services/rule_engine.py)
- Responsibility: identify missing fields, suspicious chronology, overlaps, future dates, and other red flags
- Output: findings list

### 6. Confidence scoring

- Module: [app/services/confidence_service.py](d:/Gen-AI/resume-analyzer/app/services/confidence_service.py)
- Responsibility: convert findings severity into one final confidence bucket
- Output: `HIGH`, `MEDIUM`, or `LOW`

### 7. AI enrichment

- Module: [app/services/ai_service.py](d:/Gen-AI/resume-analyzer/app/services/ai_service.py)
- Responsibility: generate a polished AI summary and interview questions, with deterministic fallback when the model is unavailable or weak
- Output: `ai_summary`, `ai_questions`, AI metadata/warnings

### 8. Report assembly

- Module: [app/services/report_service.py](d:/Gen-AI/resume-analyzer/app/services/report_service.py)
- Responsibility: combine structured data, findings, confidence, and AI output into the final response payload
- Output: recruiter-facing report JSON

## Model Used

The current POC uses the following free local LLM:
- `HuggingFaceTB/SmolLM2-135M-Instruct`

This model is configured in [app/services/ai_service.py](d:/Gen-AI/resume-analyzer/app/services/ai_service.py) through the `DEFAULT_FREE_MODEL` setting.
The model runs locally through Hugging Face `transformers` and the downloaded model artifacts are stored in `storage/hf_models`.

Important behavior:
- the model is used only in the AI enrichment phase
- the rest of the system is deterministic service logic
- if the model fails, the backend still returns a usable fallback report

## Packaging View

This solution should be described as a modular monolith packaged inside a monorepo.

```mermaid
flowchart TD
    subgraph REPO[Monorepo]
        FE[frontend/\nReact application]
        BE[app/\nFastAPI modular monolith]
        ST[storage/\nlocal uploads + local model cache]
    end
```

### Packaging notes

- `frontend/` contains the React application
- `app/` contains one backend application with multiple service modules
- the backend is not split into microservices
- all resume-analysis stages run in-process inside the FastAPI runtime
- local model inference is embedded inside the backend service layer

## Deployable Entities

There are two practical deployable entities in this design.

### Deployable entity 1: Frontend

- Built React static assets
- Can be hosted by Vite preview in development or by any static hosting/web server in deployment
- Talks to the backend over HTTP

### Deployable entity 2: Backend

- FastAPI application served by Uvicorn or another ASGI runtime
- Includes orchestration, parsing, extraction, rule engine, confidence scoring, AI enrichment, and report assembly
- Requires access to `storage/` for uploaded resumes
- Requires access to `storage/hf_models` for the local model cache

## Deployment View

```mermaid
flowchart LR
    BROWSER[Browser]
    STATIC[React Static App]
    API[FastAPI Backend / Uvicorn]
    FILES[(storage/ uploads)]
    HF[(storage/hf_models)]

    BROWSER --> STATIC
    STATIC -->|HTTP /analyze| API
    API --> FILES
    API --> HF
```

## Demo-Friendly Description

Use this wording in your demo:

- The frontend is a React client.
- The backend is a FastAPI modular monolith.
- The API route acts as an orchestrator for a sequential resume-processing pipeline.
- The pipeline phases are upload handling, parsing, sectioning, structured extraction, rule validation, confidence scoring, AI enrichment, and report generation.
- The AI model currently used is the free local Hugging Face model `HuggingFaceTB/SmolLM2-135M-Instruct`.
- The deployable units are the React frontend and the FastAPI backend, with the model bundled alongside the backend runtime assets.


