"""AI insight generation for the resume analyzer.

This module has two layers:
1. A deterministic fallback layer that parses resume text and builds a safe summary/questions.
2. An optional free local Hugging Face model that rewrites the summary into cleaner prose.

The fallback layer is important because small free models are not always reliable. That means:
- the app still works if the model cannot be downloaded or loaded
- the app still works if generation output is poor
- the final API response stays grounded in the actual resume text
"""

import os
import re
from pathlib import Path


# These are the section titles we expect to see inside resume text.
# When we detect one of these headings, we start storing lines under that section.
SECTION_HEADINGS = {
    "OBJECTIVE",
    "SUMMARY",
    "PROFESSIONAL SUMMARY",
    "PROFILE",
    "SKILLS",
    "EXPERIENCE",
    "WORK EXPERIENCE",
    "EDUCATION",
    "PROJECTS",
    "CERTIFICATIONS",
    "ACHIEVEMENTS",
}

# These words help us detect a role/title line such as
# "Software Engineer" or "Full Stack Developer".
ROLE_KEYWORDS = (
    "developer",
    "engineer",
    "analyst",
    "architect",
    "consultant",
    "specialist",
    "manager",
    "lead",
    "intern",
    "designer",
)

# These regex patterns are used to strip obvious contact noise from lines
# when we try to extract roles or clean text.
CONTACT_PATTERNS = (
    r"\S+@\S+",
    r"https?://\S+",
    r"www\.\S+",
    r"linkedin\.com/\S+",
    r"(\+?\d[\d\-\s]{7,}\d)",
)

# This pattern removes common bullet characters from the start of a line.
BULLET_PREFIX_PATTERN = r"^(?:[-*\u2022\u25AA\u25CF\u25A0\u25C6\u25BA]+)\s*"

# Allow the active free model to be configured through environment variables.
# If nothing is set, use a very small local instruct model from Hugging Face.
DEFAULT_FREE_MODEL = os.getenv("RESUME_AI_MODEL", "HuggingFaceTB/SmolLM2-135M-Instruct")

# Store downloaded model files inside the project instead of a global cache.
MODEL_CACHE_DIR = Path(os.getenv("RESUME_AI_CACHE_DIR", "storage/hf_models"))

# Limit how much text we ask the model to generate.
MODEL_MAX_NEW_TOKENS = int(os.getenv("RESUME_AI_MAX_NEW_TOKENS", "220"))

# Limit how much resume context we feed into prompts when needed.
MODEL_CONTEXT_CHAR_LIMIT = int(os.getenv("RESUME_AI_CONTEXT_CHARS", "2500"))

# Keep the loaded pipeline in memory so repeated calls do not reload the model.
_llm_pipeline = None

# Remember the most recent model-loading error so we do not retry on every request.
_llm_load_error = None

# Track which model name was actually loaded.
_llm_loaded_model_name = None


def generate_ai_insights(text: str, structured_data: dict | None = None):
    """Return a summary and interview questions for a parsed resume.

    Flow:
    1. Normalize raw resume text.
    2. Split it into logical sections.
    3. Build a safe deterministic summary/questions fallback.
    4. Try to improve the summary with the local free model.
    5. Fall back automatically if the model is unavailable or low quality.
    """

    # Avoid None-handling everywhere else in the function.
    structured_data = structured_data or {}

    # Clean the raw parser text so section splitting becomes more reliable.
    cleaned_text = _normalize_text(text)

    # Organize the text into HEADER / SKILLS / EXPERIENCE / PROJECTS / etc.
    sections = _split_sections(cleaned_text)

    # Build a fully deterministic result first.
    # This is the safety net when the free model is unavailable or weak.
    fallback = {
        "summary": _build_summary(sections, structured_data),
        "questions": _build_interview_questions(sections, structured_data),
    }

    # Try to use the local model to polish the summary.
    llm_result = _generate_llm_output(sections, structured_data, fallback)
    if llm_result:
        return llm_result

    # If model generation fails or is unusable, return the fallback as-is.
    return _build_rule_based_ai_output(fallback)


def get_ai_backend_status():
    """Return the current model backend state for debugging or inspection."""

    # Attempt to load the pipeline if it is not already loaded.
    pipeline_instance = _get_llm_pipeline()

    # Return a compact status object so callers can see which backend is active.
    return {
        "mode": "local_huggingface",
        "model": DEFAULT_FREE_MODEL,
        "loaded": pipeline_instance is not None,
        "error": _llm_load_error,
    }


def _build_rule_based_ai_output(fallback: dict):
    """Return rule-based insights together with warning metadata."""

    # Use the backend status to explain why the response fell back.
    backend_status = get_ai_backend_status()

    if backend_status["loaded"]:
        warning = "AI summary generation was unavailable or low quality, so rule-based insights were returned."
    else:
        warning = "AI model was unavailable, so rule-based insights were returned."

    return {
        "summary": fallback["summary"],
        "questions": fallback["questions"][:3],
        "source": "rule_based",
        "warnings": [warning],
    }


def _generate_llm_output(sections: dict, structured_data: dict, fallback: dict):
    """Use the free local model to rewrite the fallback summary.

    We intentionally ask the model to rewrite an already-grounded summary instead of
    generating from scratch. That reduces hallucination and keeps the final result stable.
    """

    # Try to get a loaded text-generation pipeline.
    generator = _get_llm_pipeline()
    if generator is None:
        return None

    # Build a small rewriting prompt from the deterministic summary.
    prompt = _build_summary_rewrite_prompt(
        fallback["summary"],
        structured_data.get("name"),
    )

    # If the tokenizer supports chat templates, format the prompt like a chat request.
    formatted_prompt = _format_llm_prompt(generator.tokenizer, prompt)

    try:
        # Ask the model to rewrite the summary. Keep generation deterministic.
        result = generator(
            formatted_prompt,
            max_new_tokens=min(MODEL_MAX_NEW_TOKENS, 140),
            do_sample=False,
            return_full_text=False,
        )
    except Exception as exc:
        # If inference fails, fall back cleanly instead of breaking the endpoint.
        print(f"Free LLM inference failed: {exc}")
        return None

    # Pull the raw generated text from the pipeline result.
    raw_output = result[0].get("generated_text", "").strip()

    # Clean the generated summary and normalize pronouns if possible.
    summary = _clean_summary_output(raw_output, structured_data.get("name"))

    # Reject weak or malformed summaries and keep the deterministic one instead.
    if not _is_summary_usable(summary):
        return {
            "summary": fallback["summary"],
            "questions": fallback["questions"][:3],
            "source": "rule_based",
            "warnings": [
                "AI summary generation was unavailable or low quality, so rule-based insights were returned."
            ],
        }

    # Keep interview questions deterministic for now.
    return {
        "summary": summary,
        "questions": fallback["questions"][:3],
        "source": "llm_rewrite",
        "warnings": [],
    }


def _get_llm_pipeline():
    """Load the local Hugging Face model once and reuse it."""

    global _llm_pipeline, _llm_load_error, _llm_loaded_model_name

    # If the model is already loaded, reuse it immediately.
    if _llm_pipeline is not None:
        return _llm_pipeline

    # If loading already failed earlier, do not keep retrying on every request.
    if _llm_load_error is not None:
        return None

    try:
        # Import transformers lazily so the module still imports even if the ML stack is broken.
        from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline

        # Ensure the local model cache directory exists inside the project.
        MODEL_CACHE_DIR.mkdir(parents=True, exist_ok=True)

        # Load the tokenizer files for the configured free model.
        tokenizer = AutoTokenizer.from_pretrained(
            DEFAULT_FREE_MODEL,
            cache_dir=str(MODEL_CACHE_DIR),
        )

        # Load the actual model weights from cache or download them on first use.
        model = AutoModelForCausalLM.from_pretrained(
            DEFAULT_FREE_MODEL,
            cache_dir=str(MODEL_CACHE_DIR),
        )

        # Wrap the model/tokenizer in a text-generation pipeline for simple inference calls.
        _llm_pipeline = pipeline(
            "text-generation",
            model=model,
            tokenizer=tokenizer,
        )

        # Store the model name for debugging output.
        _llm_loaded_model_name = DEFAULT_FREE_MODEL
        print(f"Loaded free resume AI model: {_llm_loaded_model_name}")
        return _llm_pipeline
    except Exception as exc:
        # Store the failure so we can inspect it later and avoid repeated retries.
        _llm_load_error = str(exc)
        print(f"Falling back to rule-based AI insights. Model load failed: {_llm_load_error}")
        return None

def _build_llm_prompt(sections: dict, structured_data: dict):
    """Build a full generation prompt from resume facts.

    This helper is currently not the main path, but it is kept for future prompt expansion.
    """

    # Convert extracted resume data into a compact text context block.
    context = _build_llm_context(sections, structured_data)

    # Return a strict instruction format that small models can follow more easily.
    return (
        "Use only the resume facts provided below.\n"
        "Write a professional summary in exactly 2 sentences and 3 interview questions.\n"
        "Do not invent experience, tools, numbers, or employers.\n"
        "Return exactly in this format:\n"
        "SUMMARY: <summary>\n"
        "QUESTION_1: <question>\n"
        "QUESTION_2: <question>\n"
        "QUESTION_3: <question>\n\n"
        f"Resume Facts:\n{context}"
    )


def _build_summary_rewrite_prompt(summary: str, candidate_name: str | None):
    """Build a short rewrite prompt from the deterministic summary."""

    # Tell the model whether it should use a real candidate name or avoid pronouns entirely.
    name_instruction = (
        f"Use '{candidate_name}' instead of pronouns."
        if candidate_name
        else "Avoid pronouns."
    )

    # Keep the prompt short and grounded so the tiny model stays focused.
    return (
        "Rewrite the following candidate summary into polished professional language.\n"
        "Keep the facts grounded in the input summary and do not add new information.\n"
        f"{name_instruction}\n"
        "Start directly with the rewritten summary.\n\n"
        f"Summary to rewrite: {summary}"
    )


def _build_llm_context(sections: dict, structured_data: dict):
    """Convert parsed resume data into a compact model-friendly text block."""

    # Build the context line by line so we can keep it readable and bounded.
    lines = []

    # Pull out the most useful fields that help the model understand the candidate.
    name = structured_data.get("name")
    role = _extract_role(sections, name)
    experience_years = structured_data.get("experience_years")
    objective_text = _extract_objective_text(sections)
    strengths = _extract_strengths(sections, objective_text)
    highlights = _select_highlight_lines(sections, limit=4)

    # Only add fields when they exist.
    if name:
        lines.append(f"Name: {name}")
    if role:
        lines.append(f"Role: {role}")
    if experience_years is not None:
        lines.append(f"Experience: {experience_years}+ years")
    if objective_text:
        lines.append(f"Profile: {objective_text}")
    if strengths:
        lines.append(f"Skills: {', '.join(strengths[:8])}")
    if highlights:
        lines.append("Experience highlights:")
        lines.extend(f"- {line}" for line in highlights)

    # Join everything into a single prompt block.
    context = "\n".join(lines).strip()

    # Keep the prompt short enough for small free models.
    if len(context) <= MODEL_CONTEXT_CHAR_LIMIT:
        return context

    # Trim the context safely at a word boundary if it gets too long.
    return context[:MODEL_CONTEXT_CHAR_LIMIT].rsplit(" ", 1)[0].strip()


def _parse_llm_output(output: str):
    """Parse a strict SUMMARY / QUESTION_1 / QUESTION_2 / QUESTION_3 output block."""

    # Start with empty parsed values.
    summary = None
    questions = []

    # Read the output line by line so labels are easy to detect.
    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        # Normalize case for label matching.
        upper_line = line.upper()

        # Extract summary text after the "SUMMARY:" label.
        if upper_line.startswith("SUMMARY:"):
            summary = _clean_generated_text(line.split(":", 1)[1])
            continue

        # Extract question text after "QUESTION_1:" / "QUESTION 1:" style labels.
        if re.match(r"^QUESTION[_ ]?\d+\s*:", line, flags=re.IGNORECASE):
            question = _clean_question(line.split(":", 1)[1])
            if question:
                questions.append(question)

    # Return both parsed values together.
    return {
        "summary": summary,
        "questions": questions,
    }


def _format_llm_prompt(tokenizer, prompt: str):
    """Format the prompt for chat models when chat templates are available."""

    # Some tokenizers support a chat template API that improves instruction following.
    if hasattr(tokenizer, "apply_chat_template"):
        try:
            return tokenizer.apply_chat_template(
                [
                    {"role": "system", "content": "You are a precise resume analysis assistant."},
                    {"role": "user", "content": prompt},
                ],
                tokenize=False,
                add_generation_prompt=True,
            )
        except Exception:
            # If template formatting fails, fall back to the raw prompt string.
            return prompt

    # Non-chat tokenizers just receive the raw prompt.
    return prompt


def _clean_summary_output(text: str, candidate_name: str | None):
    """Clean the model's rewritten summary text."""

    # Normalize spaces and remove bullet/list formatting noise.
    cleaned = _clean_generated_text(text)

    # Strip obvious labels if the model echoed them back.
    cleaned = re.sub(r"^summary\s*:\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"^summary to rewrite\s*:\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    # Replace gendered pronouns with the actual candidate name when possible.
    if candidate_name:
        cleaned = re.sub(r"\b(He|She)\s+is\b", f"{candidate_name} is", cleaned)
        cleaned = re.sub(r"\b(He|She)\s+has\b", f"{candidate_name} has", cleaned)
        cleaned = re.sub(r"\b(His|Her)\b", f"{candidate_name}'s", cleaned)

    return cleaned


def _clean_generated_text(text: str):
    """Collapse whitespace and remove simple bullet prefixes from generated text."""

    # Convert repeated spaces/newlines to a single space.
    cleaned = re.sub(r"\s+", " ", text).strip()

    # Remove leading bullet/list characters if the model used them.
    cleaned = cleaned.strip("-* ")

    return cleaned


def _clean_question(text: str):
    """Normalize generated question text."""

    # Reuse the generic generated-text cleaner first.
    cleaned = _clean_generated_text(text)
    if not cleaned:
        return None

    # Ensure the question starts with a capital letter.
    cleaned = cleaned[0].upper() + cleaned[1:] if len(cleaned) > 1 else cleaned.upper()

    # Ensure the final character is a question mark.
    if not cleaned.endswith("?"):
        cleaned = f"{cleaned.rstrip('.')}?"

    return cleaned


def _is_summary_usable(summary: str | None):
    """Reject obviously bad model summaries."""

    # Empty output is unusable by definition.
    if not summary:
        return False

    # Re-clean the summary before validation.
    normalized = _clean_generated_text(summary)
    lowered = normalized.lower()

    # Extremely short summaries are usually low quality.
    if len(normalized.split()) < 12:
        return False

    # Reject contact-info style outputs such as "Email: xyz".
    if lowered.startswith(("email:", "phone:", "name:", "linkedin:")):
        return False

    # Reject outputs that still contain prompt labels.
    if "question_1" in lowered or "summary:" in lowered:
        return False

    # Reject summaries that leak raw email addresses.
    if "@" in normalized:
        return False

    return True


def _merge_questions(primary_questions: list[str], fallback_questions: list[str]):
    """Merge generated and fallback questions while removing duplicates."""

    # Build a temporary merged list before deduplicating.
    merged = []

    # Keep generated questions first, then fill any gaps with fallback ones.
    for question in primary_questions + fallback_questions:
        cleaned = _clean_question(question)
        if not cleaned:
            continue
        merged.append(cleaned)

    return _unique_items(merged, limit=3)

def _normalize_text(text: str):
    """Normalize raw parsed resume text before section extraction."""

    # Standardize line endings.
    text = text.replace("\r", "\n")

    # Turn heading lines like "OBJECTIVE------" into clean heading lines.
    text = re.sub(r"([A-Za-z][A-Za-z &/]{2,})(?:-){4,}", r"\n\1\n", text)

    # Collapse repeated spaces/tabs.
    text = re.sub(r"[ \t]+", " ", text)

    # Collapse repeated blank lines.
    text = re.sub(r"\n{2,}", "\n", text)

    return text.strip()


def _split_sections(text: str):
    """Split normalized resume text into logical sections."""

    # Start with a HEADER bucket for lines before any explicit section heading.
    sections = {"HEADER": []}

    # Track which section new lines should be appended to.
    current_section = "HEADER"

    # Process the text line by line.
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        # Remove trailing colons or dashes so headings match more easily.
        normalized_line = re.sub(r"[:\-]+$", "", line).strip()
        heading = normalized_line.upper()

        # If this line is a known section heading, switch context.
        if heading in SECTION_HEADINGS:
            current_section = heading
            sections.setdefault(current_section, [])
            continue

        # Remove bullet noise from content lines.
        cleaned_line = _clean_content_line(normalized_line)
        if not cleaned_line:
            continue

        # Get the list for the active section.
        section_lines = sections.setdefault(current_section, [])

        # If the current line looks like a continuation of the previous line,
        # merge it into the previous entry instead of starting a new one.
        if section_lines and current_section != "HEADER" and not _is_new_entry(current_section, normalized_line):
            section_lines[-1] = f"{section_lines[-1]} {cleaned_line}".strip()
            continue

        # Otherwise store it as a fresh line inside the section.
        section_lines.append(cleaned_line)

    return sections


def _build_summary(sections: dict, structured_data: dict):
    """Build a deterministic summary directly from parsed resume content."""

    # Pull the most important candidate fields we want to express in the summary.
    name = structured_data.get("name") or "The candidate"
    experience_years = structured_data.get("experience_years")
    role = _extract_role(sections, structured_data.get("name"))
    objective_text = _extract_objective_text(sections)
    strengths = _extract_strengths(sections, objective_text)

    # Try to capture one leadership-style line and one quantified impact line.
    leadership_line = _extract_best_line(
        sections,
        keywords=("lead", "leading", "owned", "owning", "technical point of contact", "poc"),
    )
    impact_line = _extract_best_line(
        sections,
        keywords=("reduced", "improved", "optimized", "performance", "latency", "%", "1,000+"),
    )

    # Build the summary sentence by sentence.
    sentences = []

    # Sentence 1: role + experience + focus area.
    intro = _build_intro_sentence(name, role, experience_years, objective_text)
    if intro:
        sentences.append(intro)

    # Sentence 2: top extracted strengths.
    if strengths:
        if len(strengths) > 1:
            sentences.append(
                f"Core strengths include {', '.join(strengths[:-1])}, and {strengths[-1]}."
            )
        else:
            sentences.append(f"Core strength: {strengths[0]}.")

    # Sentence 3: a leadership or impact highlight when available.
    highlight = _build_highlight_sentence(name, leadership_line, impact_line)
    if highlight:
        sentences.append(highlight)

    # If nothing useful was extracted, return a safe fallback message.
    if not sentences:
        return "Candidate summary not available."

    # Join the sentences into one readable summary paragraph.
    return " ".join(sentences)


def _build_intro_sentence(name: str, role: str | None, experience_years: int | None, objective_text: str):
    """Build the first summary sentence."""

    # Prefer an explicit role. If missing, try to infer one from the objective text.
    description = role or _extract_role_from_objective(objective_text) or "professional"

    # Try to pull a specific "building X" / "developing Y" focus area from the objective.
    focus_area = _extract_focus_area(objective_text)

    # Handle the generic "professional" fallback wording separately.
    if description.lower() == "professional":
        subject = name if name != "The candidate" else "The candidate"
        if experience_years:
            if focus_area:
                return f"{subject} has {experience_years}+ years of experience {focus_area}."
            return f"{subject} has {experience_years}+ years of experience across relevant technical work."
        return f"{subject} has relevant technical experience."

    # If we know both the role and experience, build a stronger intro sentence.
    if experience_years:
        if focus_area:
            return f"{name} is a {description} with {experience_years}+ years of experience {focus_area}."
        return f"{name} is a {description} with {experience_years}+ years of experience building scalable software solutions."

    # Final fallback when only the role is known.
    return f"{name} is a {description} with hands-on experience across software delivery."


def _extract_role(sections: dict, name: str | None):
    """Find the candidate's role/title from header or experience lines."""

    # Header lines often contain the title right below the candidate name.
    header_lines = sections.get("HEADER", [])

    # Experience lines are a fallback source if the header is not clear.
    experience_lines = sections.get("EXPERIENCE", []) + sections.get("WORK EXPERIENCE", [])

    # Check header lines first because they usually contain the cleanest role label.
    for raw_line in header_lines:
        cleaned_line = _sanitize_line(raw_line)
        if not cleaned_line:
            continue

        # Skip a line that is just the candidate's name.
        if name and cleaned_line.lower() == name.lower():
            continue

        lowered = cleaned_line.lower()
        if any(keyword in lowered for keyword in ROLE_KEYWORDS):
            return cleaned_line

    # If header extraction fails, inspect the first few experience lines.
    for raw_line in experience_lines[:3]:
        cleaned_line = _sanitize_line(raw_line)
        if not cleaned_line:
            continue

        lowered = cleaned_line.lower()
        if any(keyword in lowered for keyword in ROLE_KEYWORDS):
            # For experience lines like "Software Engineer / Company / Date",
            # keep only the role fragment before the separator.
            if " / " in cleaned_line:
                return cleaned_line.split(" / ")[0].strip()
            return cleaned_line

    return None


def _extract_objective_text(sections: dict):
    """Return the first available summary/objective/profile section as plain text."""

    # Check likely summary-like sections in priority order.
    for key in ("OBJECTIVE", "SUMMARY", "PROFESSIONAL SUMMARY", "PROFILE"):
        lines = sections.get(key)
        if not lines:
            continue

        # Merge section lines into one paragraph.
        merged = " ".join(lines).strip()
        merged = re.sub(r"\s+", " ", merged)
        if merged:
            return merged

    return ""


def _extract_role_from_objective(objective_text: str):
    """Try to infer a role from phrases like 'Software Engineer with 3+ years...'."""

    if not objective_text:
        return None

    match = re.match(r"([A-Za-z .+/]+?)\s+with\b", objective_text, flags=re.IGNORECASE)
    if match:
        return match.group(1).strip()

    return None


def _extract_focus_area(objective_text: str):
    """Extract a focus phrase like 'building scalable real-time applications'."""

    if not objective_text:
        return None

    match = re.search(
        r"experience (?:in )?((?:building|developing|delivering)\s+.+?)(?=\s+(?:using|with)\b|\.\s+[A-Z]|$)",
        objective_text,
        flags=re.IGNORECASE,
    )
    if match:
        return match.group(1).strip()

    return None


def _extract_strengths(sections: dict, objective_text: str):
    """Extract top strengths/technologies from the objective or skills section."""

    # Collect candidate strengths in order, then deduplicate later.
    strengths = []

    # These patterns look for phrases like "using ASP.NET Core, SignalR..."
    objective_patterns = (
        r"using (.+?)(?=\.\s+[A-Z]|$)",
        r"expertise in (.+?)(?=\.\s+[A-Z]|$)",
        r"skilled in (.+?)(?=\.\s+[A-Z]|$)",
        r"specializing in (.+?)(?=\.\s+[A-Z]|$)",
    )

    # Try to extract strengths from the narrative summary/objective first.
    for pattern in objective_patterns:
        match = re.search(pattern, objective_text, flags=re.IGNORECASE)
        if match:
            strengths.extend(_split_phrase_list(match.group(1)))

    # If the objective did not give enough, fall back to the explicit SKILLS section.
    if not strengths:
        for line in sections.get("SKILLS", []):
            if ":" not in line:
                continue
            _, values = line.split(":", 1)
            strengths.extend(_split_phrase_list(values))

    return _unique_items(strengths, limit=7)

def _extract_best_line(sections: dict, keywords: tuple[str, ...]):
    """Pick the best matching line from EXPERIENCE/PROJECTS for a keyword set."""

    # Search across both work experience and project highlights.
    candidates = sections.get("EXPERIENCE", []) + sections.get("PROJECTS", [])

    best_line = None
    best_score = 0

    for line in candidates:
        lowered = line.lower()

        # Score lines higher when they contain the target keywords.
        score = sum(2 for keyword in keywords if keyword in lowered)

        # Give extra credit to lines with metrics like 35% or 1000+.
        if re.search(r"\d+%|\d+\+|~\d+%", line):
            score += 2

        # Penalize lines that are too short to be meaningful.
        if len(line.split()) < 6:
            score -= 2

        if score > best_score:
            best_score = score
            best_line = line.strip().rstrip(".")

    return best_line


def _select_highlight_lines(sections: dict, limit: int):
    """Select the strongest experience/project lines for model context."""

    # Build a combined candidate pool from experience and project sections.
    candidates = sections.get("EXPERIENCE", []) + sections.get("PROJECTS", [])
    scored_lines = []

    for line in candidates:
        lowered = line.lower()
        score = 0

        # Reward strong action words that usually indicate meaningful work.
        if any(keyword in lowered for keyword in ("lead", "owned", "delivered", "developed", "optimized", "reduced", "improved", "designed")):
            score += 2

        # Reward quantified impact.
        if re.search(r"\d+%|\d+\+|~\d+%", line):
            score += 2

        # Reward fuller descriptive lines.
        if len(line.split()) >= 8:
            score += 1

        if score:
            scored_lines.append((score, line.strip().rstrip(".")))

    # Put the highest-scoring lines first.
    scored_lines.sort(key=lambda item: item[0], reverse=True)

    # Remove duplicates and cap the number of lines returned.
    return _unique_items([line for _, line in scored_lines], limit=limit)


def _build_highlight_sentence(name: str, leadership_line: str | None, impact_line: str | None):
    """Build the closing summary sentence from leadership/impact evidence."""

    # Prefer the real candidate name when available.
    subject = name if name and name != "The candidate" else "The candidate"

    # Best case: we found both leadership evidence and quantified impact evidence.
    if leadership_line and impact_line:
        cleaned_impact = impact_line[0].lower() + impact_line[1:] if len(impact_line) > 1 else impact_line.lower()
        return f"{subject} has led delivery ownership as a primary technical point of contact and {cleaned_impact}."

    # If only leadership was found, still produce a useful line.
    if leadership_line:
        return f"{subject} has taken ownership of delivery and client-facing technical discussions in recent work."

    # If only quantified impact was found, highlight that instead.
    if impact_line:
        cleaned_impact = impact_line[0].lower() + impact_line[1:] if len(impact_line) > 1 else impact_line.lower()
        return f"A notable recent impact includes {cleaned_impact}."

    return None


def _build_interview_questions(sections: dict, structured_data: dict):
    """Build deterministic resume-specific interview questions."""

    # Start with an empty questions list and fill it based on detected resume themes.
    questions = []

    # Combine the most useful text sections into one lowercase blob for keyword matching.
    combined_text = " ".join(
        sections.get("OBJECTIVE", [])
        + sections.get("SKILLS", [])
        + sections.get("EXPERIENCE", [])
        + sections.get("PROJECTS", [])
    ).lower()

    # Add a real-time systems question when the resume mentions SignalR or real-time work.
    if "signalr" in combined_text or "real-time" in combined_text:
        questions.append(
            "You mention building real-time systems with SignalR. How did you handle scalability, connection lifecycle, and latency under load?"
        )

    # Add a leadership question when client-facing or ownership signals are present.
    if any(term in combined_text for term in ("lead", "technical point of contact", "poc", "client")):
        questions.append(
            "You have led delivery and client-facing technical discussions. How do you balance architecture decisions, stakeholder communication, and execution?"
        )

    # Add a backend/performance question when those themes appear in the resume.
    if any(term in combined_text for term in ("sql server", "dapper", "entity framework", "api", "performance")):
        questions.append(
            "Walk me through a backend or database optimization you made, how you measured the impact, and what tradeoffs you considered?"
        )

    # If we still need more questions, generate technology-specific ones from extracted strengths.
    strengths = _extract_strengths(sections, _extract_objective_text(sections))
    for strength in strengths:
        if len(questions) == 3:
            break
        questions.append(f"What is the most complex problem you solved using {strength}?")

    # If nothing was extracted at all, return a safe generic-but-technical fallback set.
    if not questions:
        role = _extract_role(sections, structured_data.get("name")) or "your recent projects"
        questions = [
            f"Can you walk me through the most impactful work you have done in {role} roles?",
            "How do you approach debugging and improving production issues in a live system?",
            "Which recent project best represents your strengths, and what tradeoffs did you handle?",
        ]

    return _unique_items(questions, limit=3)


def _sanitize_line(line: str):
    """Remove contact noise and normalize separators inside a single line."""

    # Start from the raw line and progressively clean it.
    cleaned = line

    # Remove emails, links, and phone numbers.
    for pattern in CONTACT_PATTERNS:
        cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)

    # Normalize vertical-bar separators into a readable slash format.
    cleaned = cleaned.replace("|", " / ")

    # Collapse repeated spaces created during cleanup.
    cleaned = re.sub(r"\s+", " ", cleaned)

    # Trim leftover punctuation and separators from the edges.
    cleaned = cleaned.strip(" ,|-")

    return cleaned


def _clean_content_line(line: str):
    """Remove bullet markers and normalize whitespace for a content line."""

    # Strip bullets such as "-", "*", or Unicode bullet symbols.
    cleaned = re.sub(BULLET_PREFIX_PATTERN, "", line).strip()

    # Collapse repeated spaces into a single space.
    cleaned = re.sub(r"\s+", " ", cleaned)

    return cleaned


def _is_new_entry(section: str, line: str):
    """Decide whether a line starts a new item instead of continuing the previous one."""

    # Bullet-prefixed lines always start new entries.
    if re.match(BULLET_PREFIX_PATTERN, line):
        return True

    # In the SKILLS section, category labels like "Languages:" start new entries.
    if section == "SKILLS" and ":" in line:
        return True

    # In experience/projects, date ranges usually indicate a fresh role/project line.
    if section in {"EXPERIENCE", "WORK EXPERIENCE", "PROJECTS"} and re.search(
        r"\b\d{1,2}/\d{4}\s*-\s*(?:present|\d{1,2}/\d{4})\b",
        line,
        flags=re.IGNORECASE,
    ):
        return True

    # Pipe-separated lines in experience/projects usually represent title/company/date headers.
    if section in {"EXPERIENCE", "WORK EXPERIENCE", "PROJECTS"} and "|" in line:
        return True

    return False

def _split_phrase_list(value: str):
    """Split a comma/and-separated phrase into clean strength items."""

    # Normalize "A and B" into "A, B" so a simple split works better.
    value = value.replace(" and ", ", ")

    # Split on commas and trim punctuation/spacing around each item.
    parts = [part.strip(" .") for part in value.split(",")]

    # Drop weak or meaningless items.
    return [part for part in parts if _is_valid_strength(part)]


def _is_valid_strength(value: str):
    """Filter out weak skill labels like 'tools' or 'documentation'."""

    # Ignore empty or extremely short values.
    if not value or len(value) < 2:
        return False

    lowered = value.lower()

    # Skip category labels that are not actual candidate strengths.
    invalid_values = {
        "tools",
        "languages",
        "frameworks",
        "architecture",
        "best practices",
        "testing & documentation",
        "testing",
        "documentation",
    }

    return lowered not in invalid_values


def _unique_items(items: list[str], limit: int):
    """Return the first unique items up to the requested limit."""

    # Keep insertion order while deduplicating.
    unique = []
    seen = set()

    for item in items:
        normalized = item.strip()
        if not normalized:
            continue

        # Use lowercase for case-insensitive deduplication.
        key = normalized.lower()
        if key in seen:
            continue

        seen.add(key)
        unique.append(normalized)

        # Stop once we have enough items.
        if len(unique) == limit:
            break

    return unique
