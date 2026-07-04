"""Hybrid metadata extraction.

The application works fully offline with deterministic NLP and can optionally
ask a local Ollama model to improve the result.  This makes the demo reliable
while still exposing a genuine LLM path when one is available.
"""

from __future__ import annotations

import json
import logging
import os
import re
from collections import Counter
from typing import Any

from backend.models import ExtractedDoc

logger = logging.getLogger(__name__)
DEFAULT_MODEL = "qwen2.5:0.5b"
MAX_TEXT_CHARS = 7000

SKILL_ALIASES: dict[str, tuple[str, ...]] = {
    "Python": ("python", "pandas", "numpy"),
    "Machine Learning": ("machine learning", "ml model", "scikit-learn", "sklearn"),
    "Artificial Intelligence": ("artificial intelligence", " ai ", "generative ai"),
    "Data Science": ("data science", "data analysis", "analytics"),
    "Deep Learning": ("deep learning", "neural network", "tensorflow", "pytorch"),
    "Natural Language Processing": ("natural language processing", "nlp", "transformer"),
    "RAG": ("retrieval augmented generation", "rag pipeline", "vector search"),
    "SQL": (" sql", "mysql", "postgresql", "sqlite"),
    "FastAPI": ("fastapi",),
    "Streamlit": ("streamlit",),
    "React": ("react.js", "reactjs", " react "),
    "JavaScript": ("javascript", "typescript", "node.js"),
    "Java": (" java ", "spring boot"),
    "Cloud": ("aws", "azure", "google cloud", "cloud computing"),
    "Git": ("github", " git ", "version control"),
    "Leadership": ("leadership", "team lead", "club lead", "led a team"),
    "Communication": ("communication", "presentation", "public speaking"),
    "Problem Solving": ("problem solving", "problem-solving", "algorithms"),
}

TYPE_KEYWORDS = {
    "Certification": ("certificate", "certification", "certified", "credential"),
    "Internship": ("internship", "intern ", "trainee", "work experience"),
    "Achievement": ("award", "winner", "achievement", "hackathon", "recognition", "prize"),
    "Project": ("project", "developed", "built", "implemented", "github", "portfolio"),
    "Skill": ("resume", "curriculum vitae", "skills", "course", "training"),
    "Academic": ("transcript", "grade", "degree", "university", "college", "academic"),
}


def _clean_json_response(value: str) -> str:
    value = re.sub(r"```(?:json)?", "", value, flags=re.I).replace("```", "").strip()
    match = re.search(r"\{.*\}", value, re.S)
    return match.group(0) if match else value


def _sentences(text: str) -> list[str]:
    return [s.strip(" \n\t-") for s in re.split(r"(?<=[.!?])\s+|\n+", text) if len(s.strip()) > 12]


def _extract_date(text: str) -> str | None:
    month = (
        r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
        r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    )
    patterns = [
        rf"\b({month}\s+\d{{1,2}},?\s+\d{{4}})\b",
        rf"\b({month}\s+\d{{4}})\b",
        r"\b(20\d{2}[-/]\d{1,2}[-/]\d{1,2})\b",
        r"\b((?:19|20)\d{2})\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            return match.group(1)
    return None


def _extract_skills(text: str) -> list[str]:
    padded = f" {text.lower()} "
    found = [name for name, aliases in SKILL_ALIASES.items() if any(a in padded for a in aliases)]
    return found[:12]


def _extract_org(text: str) -> str | None:
    patterns = [
        r"(?:issued by|presented by|awarded by|at|from|with)\s+([A-Z][A-Za-z0-9& .'-]{2,60}?)(?=\s+(?:completed|updated|from|in|on|during)\b|[\n,;]|$)",
        r"(?:company|organization|university|institute|college)\s*[:\-]\s*([^\n,]{3,60})",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            return match.group(1).strip(" .,-")[:80]
    for line in text.splitlines()[:10]:
        if re.search(r"\b(University|Institute|College|Technologies|Labs|Academy|Foundation)\b", line):
            return line.strip()[:80]
    return None


def _fallback_extraction(raw_text: str) -> ExtractedDoc:
    text = re.sub(r"[ \t]+", " ", raw_text).strip()
    lower = f" {text.lower()} "
    lines = [re.sub(r"\s+", " ", line).strip() for line in raw_text.splitlines() if len(line.strip()) > 3]
    title = next((line for line in lines[:8] if len(line) <= 110), "Untitled document")
    title_lower = f" {title.lower()} "
    strong_cues = [
        ("Skill", (" resume", "curriculum vitae", " cv ")),
        ("Certification", ("certificate", "certification", "certified")),
        ("Internship", ("internship", "intern letter")),
        ("Achievement", ("winner", "award", "achievement")),
        ("Academic", ("bachelor", "degree", "transcript", "academic record")),
        ("Project", ("project", "portfolio", "github")),
    ]
    doc_type = next(
        (kind for kind, cues in strong_cues if any(cue in title_lower for cue in cues)),
        None,
    )
    if not doc_type:
        scores = {
            kind: sum(2 if phrase in lower else 0 for phrase in phrases)
            for kind, phrases in TYPE_KEYWORDS.items()
        }
        doc_type = max(scores, key=scores.get) if max(scores.values(), default=0) else "Academic"
    skills = _extract_skills(text)
    date = _extract_date(text)
    organization = None if doc_type == "Skill" else _extract_org(raw_text)
    snippets = _sentences(text)
    summary_parts = snippets[2:5] if len(snippets) >= 4 else snippets[:3]
    summary = " ".join(summary_parts)[:480]
    if not summary:
        summary = f"A {doc_type.lower()} record containing the student's academic or professional experience."
    entities = []
    if organization:
        entities.append(organization)
    entities.extend(skills[:5])
    return ExtractedDoc(
        doc_type=doc_type, title=title[:110], date=date, organization=organization,
        skills=skills, related_entities=entities, summary=summary,
    )


def extract_structured_data(
    raw_text: str,
    model: str = DEFAULT_MODEL,
    ollama_host: str = "http://localhost:11434",
) -> ExtractedDoc:
    """Extract metadata, optionally enhancing the reliable offline NLP result."""
    baseline = _fallback_extraction(raw_text)
    if os.environ.get("MEMORYVERSE_USE_OLLAMA", "0") != "1":
        return baseline
    prompt = f"""Return only JSON with keys doc_type, title, date, organization, skills,
related_entities, summary. doc_type must be Project, Skill, Certification, Internship,
Achievement, or Academic. Extract facts only from this document:
{raw_text[:MAX_TEXT_CHARS]}"""
    try:
        import ollama
        client = ollama.Client(host=ollama_host, timeout=8)
        response = client.chat(
            model=model, messages=[{"role": "user", "content": prompt}],
            options={"temperature": 0.1},
        )
        return ExtractedDoc(**json.loads(_clean_json_response(response["message"]["content"])))
    except Exception as exc:
        logger.info("Local LLM unavailable; using offline NLP: %s", exc)
        return baseline


def infer_relationships(
    new_doc_id: int,
    new_doc_summary: str,
    candidates: list[dict],
    model: str = DEFAULT_MODEL,
    ollama_host: str = "http://localhost:11434",
) -> list[dict[str, Any]]:
    """Infer explainable relationships with semantic token overlap and type rules."""
    del model, ollama_host
    new_tokens = set(re.findall(r"[a-z][a-z+#.-]{2,}", new_doc_summary.lower()))
    new_skills = set(_extract_skills(new_doc_summary))
    relations: list[dict[str, Any]] = []
    type_rules = {
        ("Project", "Certification"): "applies_certified_skill",
        ("Project", "Skill"): "demonstrates_skill",
        ("Internship", "Project"): "produced_project",
        ("Achievement", "Project"): "recognizes_work",
        ("Academic", "Project"): "foundation_for",
    }
    new_type = next((k for k, words in TYPE_KEYWORDS.items() if any(w in new_doc_summary.lower() for w in words)), "Project")
    for candidate in candidates:
        blob = f"{candidate.get('title', '')} {candidate.get('summary', '')}"
        old_tokens = set(re.findall(r"[a-z][a-z+#.-]{2,}", blob.lower()))
        shared_skills = new_skills & set(_extract_skills(blob))
        overlap = len(new_tokens & old_tokens) / max(1, min(len(new_tokens), len(old_tokens)))
        old_type = candidate.get("doc_type", "")
        relation = type_rules.get((new_type, old_type)) or type_rules.get((old_type, new_type))
        confidence = min(0.97, 0.48 + len(shared_skills) * 0.12 + overlap)
        if shared_skills or relation or overlap > 0.16:
            relations.append({
                "related_id": candidate["id"],
                "relation_type": relation or "shares_domain",
                "reasoning": (
                    f"Connected through {', '.join(sorted(shared_skills))}."
                    if shared_skills else "The records share related topics and career context."
                ),
                "confidence_0_to_1": round(confidence, 2),
            })
    return sorted(relations, key=lambda item: item["confidence_0_to_1"], reverse=True)[:5]
