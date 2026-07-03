"""
MemoryVerse AI - LLM Metadata Extractor
Uses Ollama to extract structured metadata from raw document text.
Includes retry logic and Pydantic validation.
"""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Any

from backend.models import ExtractedDoc

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DEFAULT_MODEL = "qwen2.5:0.5b"
MAX_RETRIES = 3
RETRY_DELAY = 2.0  # seconds between retries
MAX_TEXT_CHARS = 6000  # truncate very long texts to avoid context overflow

# ---------------------------------------------------------------------------
# Extraction prompt template
# ---------------------------------------------------------------------------
EXTRACTION_PROMPT = """\
You are extracting structured metadata from a personal document (certificate, resume, internship letter, etc).
Given the raw text below, return ONLY valid JSON matching this schema:
{{
  "doc_type": "<one of: Project, Skill, Certification, Internship, Achievement, Academic>",
  "title": "<document title>",
  "date": "<issue/completion date or null>",
  "organization": "<issuing organization or null>",
  "skills": ["<skill1>", "<skill2>"],
  "related_entities": ["<entity1>", "<entity2>"],
  "summary": "<2-3 sentence summary>"
}}
Do not include any text outside the JSON. Do not add markdown code fences.

Raw text:
{raw_text}
"""


# ---------------------------------------------------------------------------
# Helper: strip markdown code fences and extract JSON
# ---------------------------------------------------------------------------
def _clean_json_response(response_text: str) -> str:
    """Remove markdown fences and extract the first JSON object from a string."""
    # Remove ```json ... ``` or ``` ... ``` fences
    text = re.sub(r"```(?:json)?", "", response_text, flags=re.IGNORECASE)
    text = text.replace("```", "").strip()

    # Find the first { ... } block
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return match.group(0)
    return text


# ---------------------------------------------------------------------------
# Main extraction function
# ---------------------------------------------------------------------------
def extract_structured_data(
    raw_text: str,
    model: str = DEFAULT_MODEL,
    ollama_host: str = "http://localhost:11434",
) -> ExtractedDoc:
    """Extract structured document metadata using Ollama LLM.

    The function:
    1. Builds an extraction prompt with the raw text.
    2. Calls Ollama with retry logic.
    3. Parses and validates the JSON response against ExtractedDoc schema.
    4. Falls back to a best-effort ExtractedDoc on repeated failures.

    Args:
        raw_text: The raw text content of the document.
        model: Ollama model name to use.
        ollama_host: Base URL of the Ollama API server.

    Returns:
        A validated ExtractedDoc instance.
    """
    import ollama

    # Truncate very long texts
    truncated_text = raw_text[:MAX_TEXT_CHARS]
    if len(raw_text) > MAX_TEXT_CHARS:
        logger.warning(
            "Raw text truncated from %d to %d chars for LLM extraction",
            len(raw_text),
            MAX_TEXT_CHARS,
        )

    prompt = EXTRACTION_PROMPT.format(raw_text=truncated_text)

    last_error: Exception | None = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            logger.info("Extraction attempt %d/%d using model '%s'", attempt, MAX_RETRIES, model)

            client = ollama.Client(host=ollama_host)
            response = client.chat(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                options={"temperature": 0.1},  # low temp for deterministic JSON
            )

            raw_response: str = response["message"]["content"].strip()
            logger.debug("Raw LLM response: %s", raw_response[:500])

            # Clean and parse JSON
            json_str = _clean_json_response(raw_response)
            data: dict[str, Any] = json.loads(json_str)

            # Validate with Pydantic
            extracted = ExtractedDoc(**data)
            logger.info("Successfully extracted: type=%s, title='%s'", extracted.doc_type, extracted.title)
            return extracted

        except json.JSONDecodeError as exc:
            last_error = exc
            logger.warning("Attempt %d: JSON parse error — %s", attempt, exc)
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            logger.warning("Attempt %d: Extraction failed — %s", attempt, exc)

        if attempt < MAX_RETRIES:
            time.sleep(RETRY_DELAY)

    # ---------------------------------------------------------------------------
    # Fallback: return a minimal valid ExtractedDoc derived from the text itself
    # ---------------------------------------------------------------------------
    logger.error(
        "All %d extraction attempts failed (last error: %s). Using fallback.",
        MAX_RETRIES,
        last_error,
    )
    return _fallback_extraction(raw_text)


def _fallback_extraction(raw_text: str) -> ExtractedDoc:
    """Build a minimal ExtractedDoc from raw text when LLM extraction fails.

    Uses simple heuristics to guess doc_type and title.
    """
    text_lower = raw_text.lower()

    # Guess doc_type
    if any(kw in text_lower for kw in ["certificate", "certification", "certified"]):
        doc_type = "Certification"
    elif any(kw in text_lower for kw in ["internship", "intern"]):
        doc_type = "Internship"
    elif any(kw in text_lower for kw in ["project", "developed", "built", "implemented"]):
        doc_type = "Project"
    elif any(kw in text_lower for kw in ["resume", "curriculum vitae", "cv", "skill"]):
        doc_type = "Skill"
    elif any(kw in text_lower for kw in ["award", "achievement", "winner", "recognition"]):
        doc_type = "Achievement"
    else:
        doc_type = "Academic"

    # Guess title from first non-empty line
    title = "Untitled Document"
    for line in raw_text.splitlines():
        line = line.strip()
        if line and len(line) > 3:
            title = line[:100]
            break

    # Extract a short summary
    summary_sentences = [s.strip() for s in raw_text[:500].split(".") if s.strip()]
    summary = ". ".join(summary_sentences[:2]) + "." if summary_sentences else "No summary available."

    return ExtractedDoc(
        doc_type=doc_type,
        title=title,
        date=None,
        organization=None,
        skills=[],
        related_entities=[],
        summary=summary,
    )


# ---------------------------------------------------------------------------
# Relationship inference prompt + function (used by knowledge_graph.py)
# ---------------------------------------------------------------------------
RELATIONSHIP_PROMPT = """\
New document: {new_doc_summary}
Candidate related documents:
{candidates_list}

Which candidates are genuinely related to the new document, and how?
Return ONLY valid JSON array (no markdown, no extra text):
[
  {{
    "related_id": <int>,
    "relation_type": "<e.g. uses_skill, same_organization, builds_upon>",
    "reasoning": "<brief explanation>",
    "confidence_0_to_1": <float between 0 and 1>
  }}
]
Only include relations with confidence >= 0.4.
If none, return an empty array: []
"""


def infer_relationships(
    new_doc_id: int,
    new_doc_summary: str,
    candidates: list[dict],
    model: str = DEFAULT_MODEL,
    ollama_host: str = "http://localhost:11434",
) -> list[dict]:
    """Infer relationships between a new document and candidate documents.

    Args:
        new_doc_id: ID of the newly ingested document (excluded from candidates).
        new_doc_summary: Summary of the new document.
        candidates: List of dicts with keys: id, title, summary, doc_type.
        model: Ollama model to use.
        ollama_host: Ollama API base URL.

    Returns:
        List of relationship dicts: {related_id, relation_type, reasoning, confidence_0_to_1}
    """
    import ollama

    if not candidates:
        return []

    # Format candidate list for prompt
    candidates_text = "\n".join(
        f"  - ID {c['id']}: [{c['doc_type']}] {c['title']} — {c.get('summary', '')[:200]}"
        for c in candidates
        if c["id"] != new_doc_id
    )

    if not candidates_text.strip():
        return []

    prompt = RELATIONSHIP_PROMPT.format(
        new_doc_summary=new_doc_summary,
        candidates_list=candidates_text,
    )

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            client = ollama.Client(host=ollama_host)
            response = client.chat(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                options={"temperature": 0.1},
            )

            raw_response = response["message"]["content"].strip()
            json_str = _clean_json_response(raw_response)

            # Find JSON array
            arr_match = re.search(r"\[.*\]", json_str, re.DOTALL)
            if arr_match:
                relationships = json.loads(arr_match.group(0))
                logger.info(
                    "Inferred %d relationships for doc %d", len(relationships), new_doc_id
                )
                return relationships
            return []

        except Exception as exc:  # noqa: BLE001
            logger.warning("Relationship inference attempt %d failed: %s", attempt, exc)
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY)

    logger.error("Relationship inference failed for doc %d after %d attempts", new_doc_id, MAX_RETRIES)
    return []
