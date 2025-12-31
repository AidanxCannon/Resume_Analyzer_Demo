from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Sequence

INDUSTRY_TEMPLATES: Dict[str, str] = {
    "tech": (
        "You are evaluating a software or technology professional. Focus on coding languages, "
        "system design, cloud infrastructure, agile delivery, and measurable technical impact."
    ),
    "finance": (
        "You are evaluating a finance professional. Emphasize financial modeling, risk management, "
        "compliance, KPIs, and quantitative achievements that influence revenue or cost savings."
    ),
    "healthcare": (
        "You are evaluating a healthcare professional. Prioritize patient outcomes, clinical "
        "compliance, interdisciplinary collaboration, and evidence-based practices."
    ),
    "marketing": (
        "You are evaluating a marketing professional. Highlight campaign strategy, audience growth, "
        "conversion metrics, brand positioning, and cross-channel execution."
    ),
    "sales": (
        "You are evaluating a sales professional. Assess quota attainment, pipeline generation, "
        "account management, negotiation skills, and customer retention."
    ),
    "general": (
        "You are evaluating general professional experience. Consider leadership, collaboration, "
        "problem-solving, and quantifiable success metrics."
    ),
}


@dataclass(frozen=True)
class PromptComponents:
    industry_instruction: str
    keywords: Sequence[str]
    scoring_rubric: str
    user_prompt: str


def _normalize_industry(industry: str | None) -> str:
    if not industry:
        return "general"
    normalized = industry.strip().lower()
    return normalized if normalized in INDUSTRY_TEMPLATES else "general"


def extract_keywords(job_description: str, max_keywords: int = 12) -> List[str]:
    """
    Naive keyword extraction: collects capitalized phrases and common skill tokens.
    """
    if not job_description:
        return []

    skill_candidates = re.findall(r"\b[A-Z][a-zA-Z0-9\+\#]*(?:\s+[A-Z][a-zA-Z0-9\+\#]*)*\b", job_description)
    normalized = []
    seen = set()
    for candidate in skill_candidates:
        term = candidate.strip()
        if len(term) < 2:
            continue
        term_lower = term.lower()
        if term_lower in seen:
            continue
        seen.add(term_lower)
        normalized.append(term)
        if len(normalized) >= max_keywords:
            break
    return normalized


def build_scoring_rubric() -> str:
    return (
        "Scoring Rubric:\n"
        "- Relevance (0-5): Alignment of the bullet point with job requirements and keywords.\n"
        "- Clarity (0-5): Clear, concise language with active voice and specific context.\n"
        "- Impact (0-5): Demonstrated outcomes, metrics, or tangible results achieved.\n"
        "For each bullet point, provide individual scores and a brief justification."
    )


def generate_prompt(
    resume_text: str,
    job_description: str,
    industry: str | None = None,
) -> PromptComponents:
    industry_key = _normalize_industry(industry)
    industry_instruction = INDUSTRY_TEMPLATES[industry_key]
    keywords = extract_keywords(job_description)
    rubric = build_scoring_rubric()

    keyword_section = (
        "Key Job Keywords:\n- " + "\n- ".join(keywords) if keywords else "No explicit keywords detected."
    )

    user_prompt = (
        f"{industry_instruction}\n\n"
        f"{rubric}\n\n"
        f"{keyword_section}\n\n"
        "Resume Content:\n"
        f"{resume_text}\n\n"
        "Job Description:\n"
        f"{job_description}\n\n"
        "Provide a structured JSON response containing:\n"
        "1. Overall match analysis summary.\n"
        "2. Bullet point evaluations with relevance/clarity/impact scores and feedback.\n"
        "3. Missing or recommended keywords to add.\n"
        "4. Fit score (0-100) with reasoning."
    )

    return PromptComponents(
        industry_instruction=industry_instruction,
        keywords=keywords,
        scoring_rubric=rubric,
        user_prompt=user_prompt,
    )
