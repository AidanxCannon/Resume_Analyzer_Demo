from __future__ import annotations

from dataclasses import dataclass
from textwrap import dedent
from typing import Dict, List


@dataclass(frozen=True)
class ResumeTemplate:
    key: str
    name: str
    layout: str
    accent: str
    description: str
    headline_font: str
    body_font: str
    css: str

    def as_public_dict(self) -> Dict[str, str]:
        return {
            "key": self.key,
            "name": self.name,
            "description": self.description,
            "layout": self.layout,
            "accent": self.accent,
            "headlineFont": self.headline_font,
            "bodyFont": self.body_font,
        }


BASE_CSS = dedent(
    """
    body { font-family: {body_font}; }
    """
)

TEMPLATES: Dict[str, str] = {
    "header": "<h2>{name}</h2><p>{contact}</p>",
    "summary": "<h3>Professional Summary</h3><p>{summary}</p>",
    "experience": "<h3>Experience</h3>{experience_entries}",
    "education": "<h3>Education</h3>{education_entries}",
    "skills": "<h3>Technical Skills</h3>{skills_list}",
    "projects": "<h3>Projects</h3>{projects_list}",
    "certifications": "<h3>Certifications</h3>{certifications_list}",
}

def infer_job_type_from_keywords(keywords: List[str]) -> str:
    combined = " ".join(keyword.lower() for keyword in keywords)
    if any(token in combined for token in ("engineer", "developer", "programmer", "software", "tech")):
        return "technical"
    if any(token in combined for token in ("designer", "creative", "brand", "marketing", "content")):
        return "creative"
    if any(token in combined for token in ("executive", "director", "vp", "manager")):
        return "executive"
    if any(token in combined for token in ("service", "hospitality", "customer", "retail", "associate")):
        return "customer_service"
    return "professional"


AVAILABLE_FONTS = ["Inter", "Source Sans 3", "Playfair Display", "Merriweather"]
AVAILABLE_TONES = ["Professional", "Modern", "Creative", "Casual Service-Oriented"]

_TEMPLATE_REGISTRY: Dict[str, ResumeTemplate] = {
    "modern-clean": ResumeTemplate(
        key="modern-clean",
        name="Modern Clean",
        layout="two_column",
        accent="#2563eb",
        description="Rounded sections with vibrant blue accents.",
        headline_font="Playfair Display, serif",
        body_font="Inter, sans-serif",
        css=BASE_CSS,
    ),
    "professional-minimal": ResumeTemplate(
        key="professional-minimal",
        name="Professional Minimal",
        layout="single_column",
        accent="#111827",
        description="Serif for leadership roles.",
        headline_font="Merriweather, serif",
        body_font="Source Sans 3, sans-serif",
        css=BASE_CSS,
    ),
    "service-retail": ResumeTemplate(
        key="service-retail",
        name="Service & Retail",
        layout="single_column",
        accent="#f97316",
        description="Warm, legible layout for service roles.",
        headline_font="Playfair Display, serif",
        body_font="Source Sans 3, sans-serif",
        css=BASE_CSS,
    ),
}


def get_template(key: str) -> ResumeTemplate:
    return _TEMPLATE_REGISTRY.get(key, _TEMPLATE_REGISTRY["modern-clean"])


def get_template_registry() -> Dict[str, ResumeTemplate]:
    return _TEMPLATE_REGISTRY


def pick_template_for_job(job_type: str) -> ResumeTemplate:
    normalized = (job_type or "").lower()
    if normalized in {"customer_service", "service", "retail"}:
        return _TEMPLATE_REGISTRY["service-retail"]
    if normalized in {"technical", "engineering", "developer"}:
        return _TEMPLATE_REGISTRY["modern-clean"]
    return _TEMPLATE_REGISTRY["professional-minimal"]
