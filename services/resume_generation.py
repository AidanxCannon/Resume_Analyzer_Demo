from __future__ import annotations

import base64
import os
import re
from dataclasses import dataclass, field
from io import BytesIO
from typing import Any, Dict, List, Optional, Tuple
from zipfile import ZipFile
from difflib import SequenceMatcher

import markdown as md
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from openai import OpenAI, OpenAIError
import pdfkit
import json

from textwrap import dedent

from services.resume_pipeline import (
    TemplateMetadata,
    StructuredResume,
    analyze_job_description,
    compose_resume_text,
    extract_text_from_file_bytes,
    get_template_style_metadata,
    parse_resume_text,
)
from services.resume_prompt_builder import build_resume_prompt
from services.resume_schema import ResumeStructuredData
from services.resume_templates import (
    get_template,
    get_template_registry,
    infer_job_type_from_keywords,
    pick_template_for_job,
)


TITLE_CANONICAL_MAP = {
    "professional summary": "Professional Summary",
    "summary": "Professional Summary",
    "executive summary": "Professional Summary",
    "profile summary": "Professional Summary",
    "summary of qualifications": "Professional Summary",
    "career summary": "Professional Summary",
    "key skills": "Core Skills",
    "skills": "Core Skills",
    "core skills": "Core Skills",
    "technical skills": "Core Skills",
    "technical proficiency": "Core Skills",
    "technical proficiencies": "Core Skills",
    "areas of expertise": "Core Skills",
    "professional skills": "Core Skills",
    "experience": "Experience",
    "professional experience": "Experience",
    "work experience": "Experience",
    "experience highlights": "Experience",
    "relevant experience": "Experience",
    "career experience": "Experience",
    "education": "Education",
    "academic history": "Education",
    "education & training": "Education",
    "certifications": "Certifications",
    "licenses": "Certifications",
    "certifications & training": "Certifications",
    "training & certifications": "Certifications",
    "licenses & certifications": "Certifications",
}

class ResumeGenerationError(RuntimeError):
    pass


@dataclass
class ResumeGenerationBundle:
    markdown: str
    template_key: str
    job_type: str
    layout_metadata: Dict[str, Any]
    tone: str
    self_check: Dict[str, Any]
    improvement_score: float
    rate_indicator: Dict[str, Any]
    before_after: Dict[str, str]
    design_metadata: Dict[str, Any] = field(default_factory=dict)
    base_resume_data: Dict[str, Any] = field(default_factory=dict)
    structured_resume: Dict[str, Any] = field(default_factory=dict)
    integrity_warning: Optional[str] = None
    quality_report: Dict[str, Any] = field(default_factory=dict)


def _resolve_writer_model() -> str:
    return os.getenv("OPENAI_MODEL") or os.getenv("OPENAI_DEFAULT_MODEL") or "gpt-4o-mini"


def generate_resume(
    *,
    resume_text: str,
    structured_data: ResumeStructuredData,
    job_description: Optional[str],
    tone: str = "Professional",
 ) -> Tuple[str, str]:
    if not resume_text or not resume_text.strip():
        raise ResumeGenerationError("Resume text is required for Resume Writer Mode generation.")

    print("⚙️ [DEBUG] Building prompt using Resume Writer Mode...")
    prompt = build_resume_prompt(resume_text, structured_data, job_description, tone)
    print("🧩 [DEBUG] Prompt length:", len(prompt))
    print("🧩 [DEBUG] Prompt preview:\n", prompt[:600])

    response = call_codex(prompt)
    print("🖋️ [DEBUG] Raw Codex output received (first 300 chars):", response[:300])
    return clean_html(response), prompt


DEFAULT_SECTION_ORDER = [
    "Professional Summary",
    "Core Skills",
    "Experience",
    "Education",
    "Certifications",
]
ESSENTIAL_SECTIONS = [
    "Professional Summary",
    "Core Skills",
    "Experience",
    "Education",
]
MAX_BULLET_LENGTH = 180
MAX_RESUME_WORDS = 750
FRIENDLY_TEMPLATE_KEYWORDS = {
    "server",
    "team member",
    "associate",
    "retail",
    "customer",
    "crew",
    "hospitality",
    "attendant",
    "cashier",
}
MODERN_TEMPLATE_KEYWORDS = {
    "software",
    "engineer",
    "developer",
    "it",
    "analyst",
    "data",
    "technology",
    "product",
}
TEMPLATE_THEME_GUIDANCE = {
    "professional-minimal": (
        "Apply a refined serif presentation with deep navy section bars, balanced whitespace, "
        "and confident yet composed language suited for corporate or academic audiences."
    ),
    "modern-clean": (
        "Use a modern sans-serif hierarchy with blue highlight bars, crisp bullet spacing, "
        "and energetic action verbs that showcase innovation and measurable results."
    ),
    "service-retail": (
        "Adopt an approachable, friendly tone with clear section spacing, rounded sentences, and "
        "language that emphasizes teamwork, reliability, and customer satisfaction."
    ),
}
SECTION_ICON_MAP = {
    "professional summary": "💡",
    "summary": "💡",
    "key skills": "💻",
    "skills": "💻",
    "experience": "📍",
    "education": "🎓",
    "certifications": "📜",
    "projects": "🛠️",
    "achievements": "🏆",
}
JOB_TYPE_DESCRIPTORS = {
    "technical": ["Innovative", "Solutions-focused", "Impact-driven"],
    "creative": ["Visionary", "Design-forward", "Story-driven"],
    "product": ["Strategic", "Insight-led", "Outcome-focused"],
    "executive": ["Seasoned", "Growth-oriented", "Transformational"],
    "customer_service": ["Personable", "Customer-obsessed", "Hospitality-minded"],
    "professional": ["Motivated", "Resourceful", "Adaptable"],
}
TONE_MODE_INSTRUCTIONS: Dict[str, str] = {
    "Corporate Professional": (
        "Maintain a composed, recruiter-friendly tone with precise language, measurable impact"
        " where possible, and strong verbs. Emphasize collaboration, technical delivery, and"
        " leadership readiness."
    ),
    "Creative": (
        "Deliver expressive, story-forward phrasing with vivid adjectives, emphasizing innovation,"
        " design, and brand storytelling without being verbose."
    ),
    "Casual Service-Oriented": (
        "Adopt an approachable, team-first tone that highlights customer impact, reliability, and"
        " initiative, keeping language human and personable."
    ),
}
STYLE_PRESETS: Dict[str, Dict[str, Any]] = {
    "modern": {
        "name": "Modern Professional",
        "layout": "two_column",
        "accent": "#2563eb",
        "font": "Inter, sans-serif",
        "bullet_symbol": "-",
        "description": "Clean sans-serif layout with vibrant color pops and balanced spacing for results-driven professionals.",
        "tone_guidance": TONE_MODE_INSTRUCTIONS["Corporate Professional"],
    },
    "classic": {
        "name": "Classic Executive",
        "layout": "single_column",
        "accent": "#0f172a",
        "font": "Merriweather, serif",
        "bullet_symbol": "-",
        "description": "Serif-led layout with refined dividers and strong hierarchy for leadership or finance positions.",
        "tone_guidance": TONE_MODE_INSTRUCTIONS["Corporate Professional"],
    },
    "minimalist": {
        "name": "Minimalist Clean",
        "layout": "two_column",
        "accent": "#111827",
        "font": "Source Sans 3, sans-serif",
        "bullet_symbol": "•",
        "description": "Soft palette with ample whitespace designed for product, design, and strategy roles.",
        "tone_guidance": TONE_MODE_INSTRUCTIONS["Creative"],
    },
    "creative": {
        "name": "Creative Expression",
        "layout": "single_column",
        "accent": "#c026d3",
        "font": "Space Grotesk, sans-serif",
        "bullet_symbol": "◦",
        "description": "Bold single-column layout with accent bars, suited for marketing and digital storytelling.",
        "tone_guidance": TONE_MODE_INSTRUCTIONS["Creative"],
    },
}


def get_style_presets_metadata() -> List[Dict[str, Any]]:
    return [
        {
            "key": key,
            "name": value["name"],
            "layout": value["layout"],
            "accent": value["accent"],
            "font": value["font"],
            "bulletSymbol": value["bullet_symbol"],
            "description": value["description"],
            "toneGuidance": value["tone_guidance"],
        }
        for key, value in STYLE_PRESETS.items()
    ]


def get_style_preset(key: Optional[str]) -> Dict[str, Any]:
    if not key:
        return STYLE_PRESETS["modern"]
    normalized = key.lower()
    return STYLE_PRESETS.get(normalized, STYLE_PRESETS["modern"])


def infer_tone_mode(requested_tone: Optional[str], job_type: str) -> str:
    normalized = (requested_tone or "").strip().lower()
    if normalized in {"creative", "creative mode", "creative writing"}:
        return "Creative"
    if normalized in {"casual", "casual service-oriented", "service", "hourly"}:
        return "Casual Service-Oriented"
    if normalized in {"corporate professional", "corporate", "professional", "analytic", "business"}:
        return "Corporate Professional"
    if job_type in {"creative", "product"}:
        return "Creative"
    if job_type in {"customer_service"}:
        return "Casual Service-Oriented"
    return "Corporate Professional"
SOFT_SKILL_STATEMENTS = [
    "Known for collaborative problem-solving and clear communication.",
    "Respected for adaptability, empathy, and follow-through.",
    "Trusted partner recognized for cross-functional teamwork and mentoring.",
    "Praised for calm decision-making, accountability, and stakeholder rapport.",
]
SKILL_CATEGORY_KEYWORDS = {
    "Frontend": ["react", "vue", "html", "css", "tailwind", "angular", "ui"],
    "Backend": ["node", "express", "django", "flask", "java", "spring", "api", "server"],
    "Data": ["sql", "pandas", "numpy", "etl", "analytics", "spark"],
    "DevOps": ["aws", "azure", "gcp", "docker", "kubernetes", "ci", "cd", "terraform"],
    "Tools": ["jira", "figma", "notion", "git", "github", "slack"],
}
TEMPLATE_STYLE_MAP = {
    "modern-clean": "modern",
    "professional-minimal": "minimal",
    "service-retail": "friendly",
}
PLACEHOLDER_LINES = {
    "Professional Summary": ["(Add your summary here.)"],
    "Core Skills": ["(Add your skills here.)"],
    "Experience": ["- (Add your experience here.)"],
    "Education": ["(Add your education details here.)"],
    "Certifications": ["(List relevant certifications here.)"],
}

DEFAULT_HTML_CSS = dedent(
    """
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600&family=Source+Sans+3:wght@400;500;600&display=swap');
:root {
  --accent: {accent};
  --text-primary: #0f172a;
  --text-secondary: #475569;
  --border: rgba(15, 23, 42, 0.08);
}
body {
  margin: 0;
  padding: 48px;
  background: #0c1225;
  font-family: 'Source Sans 3', 'Inter', sans-serif;
  color: var(--text-primary);
}
.resume {
  max-width: 840px;
  margin: 0 auto;
  background: #ffffff;
  border-radius: 24px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  box-shadow: 0 40px 90px -50px rgba(2, 6, 23, 0.7);
  overflow: hidden;
}
.resume__header {
  padding: 38px 52px;
  border-bottom: 2px solid var(--accent);
  background: linear-gradient(180deg, rgba(15, 23, 42, 0.05), transparent);
}
.resume__header h1 {
  margin: 0;
  font-family: 'Playfair Display', 'Times New Roman', serif;
  font-size: 32px;
  letter-spacing: 0.02em;
}
.resume__header h2 {
  margin: 6px 0 0;
  font-size: 16px;
  letter-spacing: 0.4em;
  text-transform: uppercase;
  color: var(--accent);
}
.resume__contact {
  margin-top: 14px;
  display: flex;
  flex-wrap: wrap;
  gap: 10px 32px;
  font-size: 12px;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  color: var(--text-secondary);
}
.resume__body {
  padding: 34px 54px 48px;
}
.resume-section {
  margin-bottom: 28px;
  padding-bottom: 22px;
  border-bottom: 1px solid rgba(15, 23, 42, 0.1);
}
.resume-section:last-of-type {
  border-bottom: none;
  margin-bottom: 0;
  padding-bottom: 0;
}
.resume-section h3 {
  margin: 0 0 12px;
  font-family: 'Playfair Display', 'Times New Roman', serif;
  font-size: 18px;
  letter-spacing: 0.04em;
}
.resume-section p {
  margin: 0;
  font-size: 14px;
  line-height: 1.6;
  color: var(--text-secondary);
}
.resume-section ul {
  margin: 0;
  padding-left: 20px;
  display: grid;
  gap: 8px 12px;
  line-height: 1.7;
}
.resume-section li {
  font-size: 14px;
  color: var(--text-primary);
}
.experience-item {
  margin-bottom: 14px;
}
.experience-item strong {
  display: block;
  font-size: 15px;
  color: #0f172a;
}
.experience-item .org,
.experience-item .dates {
  font-size: 12px;
  color: var(--text-secondary);
}
.skills-grid {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 8px 18px;
}
.skills-grid li {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}
.resume__badge {
  padding: 14px 54px;
  border-top: 1px solid rgba(15, 23, 42, 0.1);
  text-transform: uppercase;
  letter-spacing: 0.4em;
  font-size: 12px;
  color: var(--text-secondary);
}
@media (max-width: 900px) {
  body {
    padding: 24px;
  }
  .resume__body {
    padding: 24px;
  }
}
    """
)


def _normalize_job_title(user_info: Dict[str, Any], results: Dict[str, Any]) -> Optional[str]:
    for key in (
        "jobTitle",
        "job_title",
        "targetRole",
        "target_role",
        "role",
        "title",
    ):
        value = user_info.get(key) if key in user_info else results.get(key)
        if value:
            return str(value)
    return None


def _pick_descriptor(job_title: Optional[str], job_type: Optional[str]) -> str:
    descriptor_pool = JOB_TYPE_DESCRIPTORS.get((job_type or "professional").lower(), JOB_TYPE_DESCRIPTORS["professional"])
    descriptor = descriptor_pool[0]
    if job_title:
        return f"{descriptor} {job_title}"
    return f"{descriptor} Professional"


def _extract_top_skills(results: Dict[str, Any], limit: int = 4) -> List[str]:
    analysis = results.get("analysis") or {}
    candidates: List[str] = []
    for key in (
        "top_skills",
        "topSkills",
        "matched_keywords",
        "matchedKeywords",
        "skills",
        "stack",
        "missing_keywords",
    ):
        value = results.get(key) or analysis.get(key)
        if isinstance(value, str):
            parts = [part.strip() for part in re.split(r"[,/|]", value) if part.strip()]
            candidates.extend(parts)
        elif isinstance(value, list):
            candidates.extend([str(item).strip() for item in value if item])
    seen: set[str] = set()
    unique: List[str] = []
    for skill in candidates:
        low = skill.lower()
        if low and low not in seen:
            unique.append(skill)
            seen.add(low)
        if len(unique) >= limit:
            break
    return unique


def _find_numeric_snippet_from_results(results: Dict[str, Any]) -> Optional[str]:
    potential_sources: List[str] = []
    analysis = results.get("analysis") or {}
    for key in (
        "summary",
        "impact",
        "accomplishments",
        "experience_highlights",
        "metrics",
    ):
        value = results.get(key) or analysis.get(key)
        if isinstance(value, str):
            potential_sources.append(value)
        elif isinstance(value, list):
            potential_sources.extend([str(item) for item in value if item])
    combined = " ".join(potential_sources)
    match = re.search(r"([^.]{0,60}\b\d+%[^.]{0,80})", combined)
    if match:
        snippet = match.group(1).strip()
        if not snippet.endswith("."):
            snippet += "."
        return snippet
    return None


def _compose_summary_lines(
    job_title: Optional[str],
    job_type: Optional[str],
    results: Dict[str, Any],
) -> List[str]:
    descriptor = _pick_descriptor(job_title, job_type)
    top_skills = _extract_top_skills(results, limit=4)
    skills_fragment = ""
    if top_skills:
        skills_fragment = f"skilled in {', '.join(top_skills)}"
    measurable = _find_numeric_snippet_from_results(results) or "Delivered measurable efficiency gains across critical workflows."
    soft_skill = SOFT_SKILL_STATEMENTS[0]
    sentence_one = f"{descriptor} {skills_fragment or 'with cross-functional expertise'}.".replace("  ", " ")
    return [sentence_one, measurable, soft_skill]


def _format_skill_groups(skills: List[str], bullet_symbol: Optional[str] = "-") -> List[str]:
    if not skills:
        return []
    grouped: Dict[str, List[str]] = {category: [] for category in SKILL_CATEGORY_KEYWORDS}
    grouped["Additional"] = []
    for skill in skills:
        inserted = False
        low = skill.lower()
        for category, keywords in SKILL_CATEGORY_KEYWORDS.items():
            if any(token in low for token in keywords):
                grouped[category].append(skill)
                inserted = True
                break
        if not inserted:
            grouped["Additional"].append(skill)
    lines: List[str] = []
    for category, items in grouped.items():
        if not items:
            continue
        chunk = ", ".join(items[:6])
        lines.append(
            _compose_bullet_line(f"**{category}:** {chunk}", bullet_symbol, polish=False)
        )
    return lines[:4]


def _format_education_line(entry: Dict[str, Any]) -> Optional[str]:
    degree = entry.get("degree") or entry.get("title") or entry.get("program")
    school = entry.get("institution") or entry.get("school")
    years = entry.get("years") or entry.get("year") or entry.get("date_range") or entry.get("dates")
    honors = entry.get("honors") or entry.get("honor")
    coursework = entry.get("coursework")
    if not (degree or school):
        return None
    base = f"{degree or 'Academic Program'} — {school or 'Institution'}"
    if years:
        base = f"{base}, {years}"
    if honors:
        base = f"{base} · Honors: {honors}"
    if coursework:
        base = f"{base} · Coursework: {coursework}"
    return base


def _resolve_template(job_title: Optional[str], job_type: Optional[str]) -> Tuple[str, str]:
    title_lower = (job_title or "").lower()
    if title_lower and any(keyword in title_lower for keyword in FRIENDLY_TEMPLATE_KEYWORDS):
        return "service-retail", "customer_service"
    if title_lower and any(keyword in title_lower for keyword in MODERN_TEMPLATE_KEYWORDS):
        return "modern-clean", job_type or "technical"
    resolved_job_type = job_type or "professional"
    return pick_template_for_job(resolved_job_type).key, resolved_job_type


def _get_theme_guidance(template_key: str) -> str:
    return TEMPLATE_THEME_GUIDANCE.get(
        template_key,
        "Maintain a polished, recruiter-ready tone with consistent typography and whitespace.",
    )


def _get_section_icon(template_key: str, section_title: str) -> Optional[str]:
    lower = section_title.lower()
    icon = SECTION_ICON_MAP.get(lower)
    if not icon:
        return None
    if template_key == "modern-clean":
        return icon
    if template_key == "professional-minimal" and lower == "experience":
        return "✦"
    if template_key == "service-retail":
        if lower == "professional summary":
            return "🤝"
        if lower == "key skills":
            return "⭐"
        if lower == "experience":
            return "📍"
        if lower == "education":
            return "📘"
    return icon


def _summarize_achievements(bullets: List[str]) -> str:
    cleaned = []
    for bullet in bullets:
        text = bullet.strip()
        if not text:
            continue
        text = re.sub(r"^[•\-\*]+\s*", "", text)
        cleaned.append(text)
    if not cleaned:
        return ""
    joined = "; ".join(cleaned[:2])
    if len(cleaned) > 2:
        joined += "; …"
    return joined[: MAX_BULLET_LENGTH - 14]


def _build_placeholder_section(
    title: str,
    results: Dict[str, Any],
    user_info: Dict[str, Any],
    job_title: Optional[str],
    job_type: Optional[str],
) -> Optional[Dict[str, Any]]:
    title_lower = title.lower()
    analysis = results.get("analysis") or {}

    if title_lower == "professional summary":
        summary_source = analysis.get("summary") or results.get("summary")
        if isinstance(summary_source, str):
            lines = [summary_source.strip()]
        elif isinstance(summary_source, list):
            lines = [str(line).strip() for line in summary_source if line]
        else:
            lines = []
        if not lines:
            lines = _compose_summary_lines(job_title, job_type, results)
        return {"title": title, "lines": lines}

    if title_lower == "key skills":
        skills_source = (
            results.get("matched_keywords")
            or results.get("matchedKeywords")
            or analysis.get("top_skills")
            or analysis.get("skills")
            or results.get("missing_keywords")
            or []
        )
        if isinstance(skills_source, dict):
            skills_source = list(skills_source.values())
        if isinstance(skills_source, str):
            skills_source = re.split(r"[,;/]", skills_source)
        normalized_skills = [skill.strip() for skill in skills_source if skill]
        grouped_lines = _format_skill_groups(normalized_skills)
        skills = grouped_lines or [
            "- Frontend: React, HTML, CSS",
            "- Backend: Node.js, Flask, Django",
            "- Tooling: Git, AWS, Docker",
        ]
        if not skills:
            skills = [
                "- Cross-functional collaboration",
                "- Process optimization",
                "- Stakeholder communication",
            ]
        return {"title": title, "lines": skills}

    if title_lower == "experience":
        highlights = (
            results.get("experience_highlights")
            or analysis.get("experience_highlights")
            or analysis.get("strengths")
            or []
        )
        if isinstance(highlights, str):
            highlights = [item.strip() for item in re.split(r"[\n;]", highlights) if item.strip()]
        bullets = [f"- {highlight}" for highlight in highlights if highlight]
        if not bullets:
            bullets = [
                "- Led core initiatives that improved team efficiency by 15%+.",
                "- Partnered with cross-functional groups to enhance customer satisfaction.",
            ]
        role_line = f"{job_title or user_info.get('title') or 'Role Focus'} | Recent Experience"
        return {"title": title, "lines": [role_line, *bullets]}

    if title_lower == "education":
        education = (
            analysis.get("education")
            or results.get("education")
            or user_info.get("education")
            or ""
        )
        if isinstance(education, list):
            lines = []
            for item in education:
                if isinstance(item, dict):
                    formatted = _format_education_line(item)
                    if formatted:
                        lines.append(formatted)
                elif isinstance(item, str):
                    lines.append(item)
        elif isinstance(education, str) and education.strip():
            lines = [education.strip()]
        else:
            degree = user_info.get("education_focus") or "Bachelor of Science in Computer Science"
            school = user_info.get("education_school") or user_info.get("location") or "City, State"
            lines = [f"{degree} — {school}"]
        return {"title": title, "lines": lines}

    return None


def _clean_item_text(value: str) -> str:
    text = value or ""
    text = text.strip()
    text = text.lstrip("-*•●◦ ").strip()
    return text


def _is_placeholder_text(value: str) -> bool:
    cleaned = (value or "").strip()
    return cleaned.startswith("(") and cleaned.endswith(")")


def _build_base_resume_data(
    original_resume: Optional[str],
    user_info: Dict[str, Any],
    template_key: Optional[str],
) -> Dict[str, Any]:
    parsed_sections = _filter_sections(_parse_markdown_sections(original_resume or ""))
    lookup: Dict[str, List[str]] = {}
    for section in parsed_sections:
        title = section["title"]
        items = [_clean_item_text(line) for line in section.get("lines", []) if _clean_item_text(line)]
        if items:
            lookup[title] = items

    ordered_sections: List[Dict[str, Any]] = []
    seen_titles: set[str] = set()
    for title in DEFAULT_SECTION_ORDER:
        items = lookup.get(title, [])
        if not items:
            items = list(PLACEHOLDER_LINES.get(title, ["(Add more details here.)"]))
        ordered_sections.append({"title": title, "items": items})
        seen_titles.add(title)

    for section in parsed_sections:
        if section["title"] in seen_titles:
            continue
        items = [_clean_item_text(line) for line in section.get("lines", []) if _clean_item_text(line)]
        if items:
            ordered_sections.append({"title": section["title"], "items": items})
            seen_titles.add(section["title"])

    header = {
        "name": user_info.get("name") or "Your Name",
        "contact": {
            "email": user_info.get("email") or "user@example.com",
            "phone": user_info.get("phone") or "N/A",
            "location": user_info.get("location") or "City, State",
            "website": user_info.get("website") or "",
        },
    }
    template_style = TEMPLATE_STYLE_MAP.get((template_key or "").lower(), "modern")
    return {"header": header, "sections": ordered_sections, "templateStyle": template_style}


def _structured_to_markdown(structured: Dict[str, Any]) -> str:
    header = structured.get("header", {})
    contact = header.get("contact", {})
    name_line = header.get("name", "Your Name")
    contact_line = " | ".join(
        part
        for part in (
            contact.get("email"),
            contact.get("phone"),
            contact.get("location"),
            contact.get("website"),
        )
        if part
    )
    lines: List[str] = [f"# {name_line}"]
    if contact_line:
        lines.append(contact_line)
    lines.append("")

    for section in structured.get("sections", []):
        title = section.get("title") or "Section"
        items = section.get("items") or []
        lines.append(f"## {title}")
        for item in items:
            cleaned = item.strip()
            if not cleaned:
                continue
            if title.lower() in {"professional summary", "summary"} and not cleaned.startswith("-"):
                lines.append(cleaned)
            elif _is_placeholder_text(cleaned):
                lines.append(cleaned)
            else:
                lines.append(f"- {cleaned}")
        lines.append("")

    return "\n".join(lines).strip()


def _compare_similarity(original: str, candidate: str) -> float:
    return SequenceMatcher(None, original.strip(), candidate.strip()).ratio()


def _validate_structured_resume(base_data: Dict[str, Any], candidate: Dict[str, Any]) -> Tuple[bool, List[str]]:
    warnings: List[str] = []
    base_sections = base_data.get("sections", [])
    cand_sections = candidate.get("sections", [])
    if len(base_sections) != len(cand_sections):
        warnings.append("Section count changed.")
        return False, warnings

    for base_section, cand_section in zip(base_sections, cand_sections):
        base_items = base_section.get("items", [])
        cand_items = cand_section.get("items", [])
        if len(base_items) != len(cand_items):
            warnings.append(f"Item count mismatch in section '{base_section.get('title')}'.")
            continue
        for original_text, rewritten_text in zip(base_items, cand_items):
            if _is_placeholder_text(original_text):
                continue
            similarity = _compare_similarity(original_text, rewritten_text)
            if similarity < 0.8:
                warnings.append(
                    f"Low similarity detected in section '{base_section.get('title')}'."
                )
                break

    return len(warnings) == 0, warnings


def _rewrite_with_ai(
    base_data: Dict[str, Any],
    tone_descriptor: str,
) -> Tuple[Dict[str, Any], Optional[str]]:
    print("DEBUG: Prompt length", len(prompt))
    try:
        client = _get_openai_client()
    except ResumeGenerationError:
        return base_data, "AI unavailable; original text used."

    base_json = json.dumps(base_data, ensure_ascii=False)
    prompt = dedent(
        """
        You are an AI resume editor. Reword existing text for clarity and tone without inventing new facts or numbers.
        Rules:
        - Preserve the exact section list and item counts.
        - Only rephrase provided sentences; never add metrics, employers, or achievements not present in the input.
        - Keep placeholder items (text enclosed in parentheses) unchanged.
        - Return valid JSON only, matching this schema:
          {"header":{"name":str,"contact":{"email":str,"phone":str,"location":str,"website":str}},
           "sections":[{"title":str,"items":[str]}],
           "templateStyle":"modern|minimal|friendly"}
        """
    ).strip()

    try:
        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[
                {"role": "system", "content": prompt},
                {
                    "role": "user",
                    "content": f"TONE: {tone_descriptor}\nINPUT_JSON:\n{base_json}\nRespond with JSON only.",
                },
            ],
            temperature=0.2,
            max_tokens=1200,
        )
    except OpenAIError:
        return base_data, "AI rewrite failed; original text used."

    choice = response.choices[0] if response.choices else None
    payload = (choice.message.content or "").strip() if choice and choice.message else ""
    parsed = _extract_json_dict(payload)
    if not isinstance(parsed, dict):
        return base_data, "AI returned invalid schema; original text used."

    is_valid, warnings = _validate_structured_resume(base_data, parsed)
    if not is_valid:
        joined = "; ".join(warnings) or "Validation failed."
        return base_data, f"Integrity warning: {joined}"

    return parsed, None


def _inject_essential_sections(
    sections: List[Dict[str, Any]],
    layout_metadata: Dict[str, Any],
    results: Dict[str, Any],
    user_info: Dict[str, Any],
) -> List[Dict[str, Any]]:
    job_title = _normalize_job_title(user_info, results)
    inferred_job_type = detect_job_type(user_info, None, results)
    section_order = layout_metadata.get("section_order") or list(DEFAULT_SECTION_ORDER)
    lookup = {section["title"]: section for section in sections}
    final_sections: List[Dict[str, Any]] = []

    for title in section_order:
        section = lookup.get(title)
        if not section and title in ESSENTIAL_SECTIONS:
            section = _build_placeholder_section(title, results, user_info, job_title, inferred_job_type)
        if section and section["title"] not in {sec["title"] for sec in final_sections}:
            final_sections.append(section)

    for required in ESSENTIAL_SECTIONS:
        if required not in {sec["title"] for sec in final_sections}:
            placeholder = _build_placeholder_section(required, results, user_info, job_title, inferred_job_type)
            if placeholder:
                final_sections.append(placeholder)

    for section in sections:
        if section["title"] not in {sec["title"] for sec in final_sections}:
            final_sections.append(section)
    return final_sections

def _get_openai_client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ResumeGenerationError("OPENAI_API_KEY environment variable is not set.")
    return OpenAI(api_key=api_key)


def call_codex(prompt: str) -> str:
    client = _get_openai_client()
    try:
        response = client.chat.completions.create(
            model=_resolve_writer_model(),
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are Resume Writer Mode, an elite professional resume writer. "
                        "Return polished HTML resumes using <h2> headers and <ul> bullet lists."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.25,
            max_tokens=1400,
        )
    except OpenAIError as exc:
        raise ResumeGenerationError(f"OpenAI API error during resume generation: {exc}") from exc

    choices = response.choices or []
    first_choice = choices[0] if choices else None
    message = first_choice.message if first_choice else None
    content = (message.content or "") if message else ""
    if not content.strip():
        raise ResumeGenerationError("Codex returned an empty response.")
    return content


def _extract_json_dict(payload: Optional[str]) -> Optional[Dict[str, Any]]:
    if not payload:
        return None
    payload = payload.strip()
    try:
        return json.loads(payload)
    except json.JSONDecodeError:
        start = payload.find("{")
        end = payload.rfind("}")
        if start != -1 and end != -1 and end > start:
            snippet = payload[start : end + 1]
            try:
                return json.loads(snippet)
            except json.JSONDecodeError:
                return None
    return None


def run_language_quality_review(markdown_text: str) -> Dict[str, Any]:
    if not markdown_text.strip():
        return {}
    try:
        client = _get_openai_client()
    except ResumeGenerationError:
        return {}

    prompt = (
        "Review the resume content below for grammar, tone, and formatting readiness. "
        "Identify the overall tone (e.g., professional, casual), count grammatical issues, "
        "note any placeholders (such as 'Lorem', 'TBD', 'XXX'), and call out formatting concerns like "
        "missing headings or uneven bullet styling. Respond ONLY with a JSON object using this schema:\n"
        "{"
        "\"tone\": \"professional|casual|neutral\", "
        "\"grammarIssueCount\": number, "
        "\"formatting\": \"good|needs_attention\", "
        "\"placeholders\": [list of placeholder strings], "
        "\"recommendations\": [list of concise suggestions]"
        "}"
    )

    try:
        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[
                {
                    "role": "system",
                    "content": "You are a precise resume quality reviewer. Output valid JSON only.",
                },
                {"role": "user", "content": f"{prompt}\n\nRESUME CONTENT:\n{markdown_text}"},
            ],
            temperature=0.0,
            max_tokens=400,
        )
    except OpenAIError:
        return {}

    choice = response.choices[0] if response.choices else None
    raw = (choice.message.content or "").strip() if choice and choice.message else ""
    parsed = _extract_json_dict(raw)
    if isinstance(parsed, dict):
        return parsed
    return {}


def _build_style_feedback(self_check: Dict[str, Any], grammar_review: Dict[str, Any]) -> List[str]:
    feedback: List[str] = []
    missing = self_check.get("missingSections") or []
    if missing:
        feedback.append(f"Add or flesh out: {', '.join(missing)}.")
    if not self_check.get("bulletSpacingOk", True):
        feedback.append("Shorten or split bullets so they stay within two lines.")
    if not self_check.get("fitsOnePage", True):
        feedback.append("Trim content to keep the resume to a single page.")
    if not self_check.get("contactComplete", True):
        feedback.append("Include complete contact information in the header.")
    if grammar_review.get("placeholders"):
        feedback.append("Replace any placeholder text (e.g., TBD, Lorem) with specifics.")
    recommendations = grammar_review.get("recommendations") or []
    if recommendations:
        feedback.extend(recommendations[:2])
    return feedback


def build_quality_report(
    bundle: ResumeGenerationBundle,
    grammar_review: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    grammar_review = grammar_review or {}
    self_check = bundle.self_check or {}
    layout_metadata = bundle.layout_metadata or {}

    missing_sections = self_check.get("missingSections", [])
    completeness = max(0.0, 100.0 - 25.0 * len(missing_sections))

    formatting_status = "good"
    if (
        grammar_review.get("formatting") in {"poor", "needs_attention"}
        or grammar_review.get("placeholders")
        or not self_check.get("whitespaceBalance", True)
    ):
        formatting_status = "needs_review"

    tone = grammar_review.get("tone") or bundle.tone.lower()
    tone = tone.lower()
    section_lengths = layout_metadata.get("section_lengths") or {}
    section_balance = "ideal"
    if section_lengths:
        values = list(section_lengths.values())
        if values:
            min_val = min(values)
            max_val = max(values)
            if max_val > 0 and (max_val - min_val) / max_val > 0.35:
                section_balance = "uneven"

    grammar_issues = max(0, int(grammar_review.get("grammarIssueCount", 0)))
    grammar_score = max(40.0, 100.0 - grammar_issues * 6.0)
    formatting_score = 90.0 if formatting_status == "good" else 65.0
    section_score = 90.0 if section_balance == "ideal" else 70.0
    tone_score = 92.0 if "professional" in tone else 75.0
    completeness_score = completeness
    improvement_component = bundle.improvement_score * 100.0

    overall = (
        completeness_score * 0.35
        + grammar_score * 0.2
        + formatting_score * 0.15
        + section_score * 0.1
        + tone_score * 0.05
        + improvement_component * 0.15
    )
    overall = round(min(100.0, max(0.0, overall)), 1)

    style_feedback = _build_style_feedback(self_check, grammar_review)

    return {
        "completeness": round(completeness, 1),
        "formatting": formatting_status,
        "tone": "professional" if "professional" in tone else tone,
        "section_balance": section_balance,
        "overall_score": overall,
        "grammar_issues": grammar_issues,
        "placeholders": grammar_review.get("placeholders", []),
        "recommendations": grammar_review.get("recommendations", []),
        "style_feedback": style_feedback,
    }


def assess_resume_quality(
    resume_markdown: str,
    user_info: Dict[str, Any],
    *,
    tone: str = "Professional",
    job_type: str = "professional",
) -> Dict[str, Any]:
    layout_metadata = extract_layout_metadata(resume_markdown)
    self_check = self_evaluate_resume(resume_markdown, layout_metadata, user_info)
    bundle = ResumeGenerationBundle(
        markdown=resume_markdown,
        template_key="modern-clean",
        job_type=job_type,
        layout_metadata=layout_metadata,
        tone=tone,
        self_check=self_check,
        improvement_score=0.82,
        rate_indicator=_build_rate_indicator(0.82),
        before_after={"before": resume_markdown, "after": resume_markdown},
    )
    grammar_review = run_language_quality_review(resume_markdown)
    quality_report = build_quality_report(bundle, grammar_review)
    bundle.quality_report = quality_report
    return quality_report


def ensure_quality_ready(quality_report: Optional[Dict[str, Any]]) -> None:
    if not quality_report:
        raise ResumeGenerationError("Resume quality report unavailable.")
    score = quality_report.get("overall_score")
    if score is None:
        raise ResumeGenerationError("Resume quality could not be assessed.")
    if score < 80:
        raise ResumeGenerationError(
            f"Resume quality score is {score}%. Improve the draft before exporting."
        )


def _primary_font(font_family: str) -> str:
    if not font_family:
        return "Inter"
    return font_family.split(",")[0].replace('"', "").replace("'", "").strip() or "Inter"


def extract_layout_metadata(original_resume: Optional[str]) -> Dict[str, Any]:
    metadata: Dict[str, Any] = {
        "section_order": list(DEFAULT_SECTION_ORDER),
        "section_lengths": {},
        "bullet_counts": {},
        "average_bullet_length": 0,
        "bullet_symbol": "-",
        "heading_style": "markdown",
        "column_layout": "single_column",
        "font_hint": "sans",
        "line_height": 1.35,
    }
    if not original_resume:
        return metadata

    lines = original_resume.splitlines()
    section_order: List[str] = []
    bullet_lengths: List[int] = []
    current_section: Optional[str] = None
    bullet_symbol: Optional[str] = None
    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        canonical = None
        if line.startswith("#"):
            metadata["heading_style"] = "markdown"
            heading_text = line.lstrip("#").strip().rstrip(":")
            canonical = TITLE_CANONICAL_MAP.get(heading_text.lower())
        elif line.endswith(":") and line[:-1].isupper() and len(line.split()) <= 6:
            metadata["heading_style"] = "uppercase"
            heading_text = line.rstrip(":").title()
            canonical = TITLE_CANONICAL_MAP.get(heading_text.lower())
        elif line.isupper() and len(line.split()) <= 4:
            metadata["heading_style"] = "uppercase"
            canonical = TITLE_CANONICAL_MAP.get(line.lower())

        if canonical:
            if canonical not in section_order:
                section_order.append(canonical)
            current_section = canonical
            metadata["section_lengths"].setdefault(canonical, 0)
            continue

        if line.startswith(("-", "*", "•", "●", "◦")):
            bullet_symbol = bullet_symbol or line[0]
            cleaned = line.lstrip("-*•●◦ ").strip()
            bullet_lengths.append(len(cleaned))
            if current_section:
                metadata["bullet_counts"][current_section] = metadata["bullet_counts"].get(current_section, 0) + 1
            continue

        if current_section:
            metadata["section_lengths"][current_section] = metadata["section_lengths"].get(current_section, 0) + len(line.split())

    if section_order:
        metadata["section_order"] = section_order

    if bullet_lengths:
        metadata["average_bullet_length"] = sum(bullet_lengths) / max(len(bullet_lengths), 1)

    if bullet_symbol:
        metadata["bullet_symbol"] = bullet_symbol

    short_bullets = sum(1 for length in bullet_lengths if length <= 80)
    if short_bullets >= 12 and metadata.get("bullet_counts", {}).get("Core Skills", 0) >= 6:
        metadata["column_layout"] = "two_column"

    lowered_resume = original_resume.lower()
    if any(font_token in lowered_resume for font_token in ["times new roman", "georgia", "serif"]):
        metadata["font_hint"] = "serif"

    return metadata


def detect_job_type(
    user_info: Dict[str, Any],
    job_description: Optional[str],
    results: Dict[str, Any],
) -> str:
    job_title = user_info.get("jobTitle") or user_info.get("title")
    if not job_title:
        job_title = results.get("jobTitle") or results.get("job_title")

    keyword_source: List[str] = []
    if job_title:
        keyword_source.append(job_title)
    if job_description:
        keyword_source.append(job_description[:600])
    keyword_source.extend(results.get("missing_keywords", []))

    inferred = infer_job_type_from_keywords(keyword_source)
    if inferred:
        return inferred

    title_lower = (job_title or "").lower()
    if any(token in title_lower for token in ["engineer", "developer", "data", "analyst"]):
        return "technical"
    if any(token in title_lower for token in ["designer", "creative", "brand"]):
        return "creative"
    if any(token in title_lower for token in ["product manager", "product owner"]):
        return "product"
    if any(token in title_lower for token in ["cashier", "associate", "server", "host", "barista", "customer"]):
        return "customer_service"
    if any(token in title_lower for token in ["director", "vp", "chief", "executive"]):
        return "executive"
    if any(token in title_lower for token in ["student", "intern", "graduate"]):
        return "student"
    return "professional"


def _build_generation_prompt(
    results: Dict[str, Any],
    tone_descriptor: str,
    resume_text: str,
    job_description: Optional[str],
    template: Any,
    tone_mode: str,
    style_preset: Dict[str, Any],
) -> str:
    tone_instruction = TONE_MODE_INSTRUCTIONS.get(tone_mode, "")
    tone_mode_note = (
        f"Tone mode: {tone_mode}. {tone_instruction}"
        if tone_instruction
        else f"Tone mode: {tone_mode}."
    )
    style_description = (
        f"Style preset: {style_preset.get('name')} — {style_preset.get('description')} ({style_preset.get('layout')} layout, bullet symbol {style_preset.get('bullet_symbol')})."
    )
    prompt = (
        "Using the full resume text below, reconstruct a polished, professional resume in "
        f"{tone_mode} style. Do not critique or analyze the resume. Write as if you are the candidate. "
        "Include every factual detail from the experience, education, skills, projects, and certifications provided. "
        "Format the output in clean HTML with bold section headers, italicized dates, and bullet points. "
        f"{tone_mode_note} {style_description}\n\n"
        "RESUME TEXT:\n"
        f"{resume_text}\n\n"
        "JOB DESCRIPTION (if provided):\n"
        f"{job_description or 'N/A'}"
    )
    return prompt


def _build_contact_line(user_info: Dict[str, Any]) -> str:
    def _lookup(*keys: str) -> Optional[str]:
        for key in keys:
            value = user_info.get(key)
            if value:
                trimmed = str(value).strip()
                if trimmed:
                    return trimmed
        return None

    email = _lookup("email", "Email")
    phone = _lookup("phone", "Phone")
    linkedin = _lookup("linkedin", "linkedIn", "linkedin_url", "linkedInUrl")
    location = _lookup("location", "city", "region", "state")
    parts = [part for part in (email, phone, linkedin, location) if part]
    return " | ".join(parts)


def _polish_sentence(value: str) -> str:
    text = (value or "").strip()
    text = re.sub(r"\s+", " ", text)
    if not text:
        return ""
    if text[-1] not in ".!?":
        text += "."
    if text[0].isalpha() and text[0].islower():
        text = text[0].upper() + text[1:]
    return text


def _format_professional_summary_section(
    section: Dict[str, Any],
    job_title: Optional[str],
    job_type: Optional[str],
    results: Dict[str, Any],
    missing_keywords: List[str],
) -> str:
    summary_source: List[str] = []
    for raw in section.get("lines", []):
        cleaned = raw.strip()
        if not cleaned:
            continue
        if cleaned.startswith(("-", "*", "•", "●", "◦")):
            cleaned = cleaned.lstrip("-*•●◦ ").strip()
        if _is_placeholder_text(cleaned):
            continue
        if cleaned:
            summary_source.append(cleaned)
    if not summary_source:
        summary_source = _compose_summary_lines(job_title, job_type, results)

    combined = " ".join(summary_source)
    sentences = [sent.strip() for sent in re.split(r"(?<=[.!?])\s+", combined) if sent.strip()]
    polished = [_polish_sentence(sent) for sent in sentences if sent]
    if not polished:
        polished = [
            _polish_sentence(sent)
            for sent in _compose_summary_lines(job_title, job_type, results)
            if sent.strip()
        ]
    if len(polished) > 3:
        polished = polished[:3]

    keywords: List[str] = []
    seen_keywords: set[str] = set()
    for keyword in missing_keywords:
        fragment = str(keyword).strip()
        if fragment and fragment.lower() not in seen_keywords:
            seen_keywords.add(fragment.lower())
            keywords.append(fragment)

    if keywords:
        fragment = ", ".join(keywords[:4])
        keyword_sentence = f"Positioned to deliver results where {fragment} are priority areas."
        if len(polished) < 3:
            polished.append(_polish_sentence(keyword_sentence))
        else:
            polished[0] = _polish_sentence(polished[0].rstrip(".") + f" {keyword_sentence}")

    if len(polished) < 2:
        polished.append("Consistently prioritize measurable outcomes and stakeholder alignment.")

    return " ".join(polished[:3])


def _compose_bullet_line(
    content: str,
    bullet_symbol: Optional[str],
    *,
    polish: bool = True,
) -> str:
    symbol = (bullet_symbol or "-").strip() or "-"
    text = (content or "").strip()
    if not text:
        return ""
    text = re.sub(r"^[\-\*\u2022\u2023\u25E6\u203B]+\s*", "", text)
    text = re.sub(r"\s+", " ", text)
    formatted = _polish_sentence(text) if polish else text
    return f"{symbol} {formatted}"


def _style_section_heading_lines(title: str, header_style: Optional[str]) -> List[str]:
    style = (header_style or "").lower()
    heading = f"## {title}"
    if style == "caps":
        heading = f"## {title.upper()}"
    lines = [heading]
    if style in {"underline", "divider", "accent_bar"}:
        lines.append("-" * max(len(title), 3))
    return lines


def _format_core_skills_section(
    section: Dict[str, Any],
    results: Dict[str, Any],
    missing_keywords: List[str],
    bullet_symbol: Optional[str],
) -> List[str]:
    entries: List[str] = []
    seen_labels: set[str] = set()

    for raw in section.get("lines", []):
        cleaned = raw.strip()
        if not cleaned:
            continue
        if cleaned.startswith(("-", "*", "•", "●", "◦")):
            cleaned = cleaned.lstrip("-*•●◦ ").strip()
        if not cleaned or _is_placeholder_text(cleaned):
            continue
        label, sep, remainder = cleaned.partition(":")
        content = (remainder if sep else cleaned).strip()
        label_text = label.strip() if sep else "Skills"
        normalized_label = label_text.lower()
        if not content:
            continue
        if normalized_label not in seen_labels:
            seen_labels.add(normalized_label)
            entries.append(
                _compose_bullet_line(
                    f"**{label_text.title()}**: {content}",
                    bullet_symbol,
                    polish=False,
                )
            )

    if len(entries) < 4:
        inferred_skills = _format_skill_groups(
            _extract_top_skills(results, limit=8),
            bullet_symbol=bullet_symbol,
        )
        for line in inferred_skills:
            if len(entries) >= 6:
                break
            if line not in entries:
                entries.append(line)

    if missing_keywords:
        keywords: List[str] = []
        seen_kw: set[str] = set()
        for keyword in missing_keywords:
            fragment = str(keyword).strip()
            if fragment and fragment.lower() not in seen_kw:
                seen_kw.add(fragment.lower())
                keywords.append(fragment)
        if keywords:
            entries.append(
                _compose_bullet_line(
                    f"**Alignment Focus**: {', '.join(keywords[:6])}",
                    bullet_symbol,
                    polish=False,
                )
            )

    if not entries:
        fallback_skills = ", ".join(
            _extract_top_skills(results, limit=6)
        ) or "cross-functional leadership"
        entries = [
            _compose_bullet_line(
                f"**Skills**: {fallback_skills}",
                bullet_symbol,
                polish=False,
            )
        ]

    return entries


def _parse_experience_header(header: str) -> Dict[str, str]:
    match = re.match(
        r"(?P<title>[^|]+?)(?:\s*\|\s*(?P<org>[^|]+?))?(?:\s*(?:-{3,}|—{3,})\s*(?P<dates>.+))?$",
        header or "",
    )
    title = (match.group("title") if match else header).strip() or "Experience"
    org = ((match.group("org") if match else "") or "").strip()
    dates = ((match.group("dates") if match else "") or "").strip()
    return {"title": title, "org": org, "dates": dates}


def _format_experience_section(section: Dict[str, Any], bullet_symbol: Optional[str]) -> List[str]:
    jobs: List[Dict[str, Any]] = []
    current_header: List[str] = []
    current_bullets: List[str] = []

    def _flush_job() -> None:
        if not current_header and not current_bullets:
            return
        jobs.append(
            {
                "header": " | ".join(current_header).strip(),
                "bullets": current_bullets.copy(),
            }
        )
        current_header.clear()
        current_bullets.clear()

    for raw in section.get("lines", []):
        stripped = raw.strip()
        if not stripped:
            continue
        if stripped.startswith(("-", "*", "•", "●", "◦")):
            bullet = _clean_item_text(stripped)
            if bullet:
                current_bullets.append(_polish_sentence(bullet))
        else:
            if current_bullets:
                _flush_job()
            current_header.append(stripped)

    _flush_job()

    if not jobs and current_bullets:
        jobs.append({"header": "Experience Highlights", "bullets": current_bullets.copy()})

    lines: List[str] = []
    accumulated_bullets: List[str] = []

    for job in jobs:
        parsed = _parse_experience_header(job["header"])
        title = parsed["title"]
        header_line = f"**{title}**"
        if parsed["org"]:
            header_line = f"**{title} — {parsed['org']}**"
        lines.append(header_line)
        if parsed["dates"]:
            lines.append(f"_{parsed['dates']}_")
        for bullet in job["bullets"]:
            if not bullet:
                continue
            bullet_line = _compose_bullet_line(bullet, bullet_symbol)
            if bullet_line:
                lines.append(bullet_line)
                accumulated_bullets.append(bullet)
        lines.append("")

    if lines and lines[-1] == "":
        lines.pop()

    numeric_entries = [text for text in accumulated_bullets if any(char.isdigit() for char in text)]
    if numeric_entries and not any(text.lower().startswith("achievements") for text in accumulated_bullets):
        summary = _summarize_achievements(numeric_entries)
        if summary:
            achievement_line = _compose_bullet_line(f"Achievements: {summary}", bullet_symbol)
            if achievement_line:
                lines.append(achievement_line)

    if not lines:
        fallback = []
        for raw in section.get("lines", []):
            cleaned = _clean_item_text(raw)
            if cleaned:
                fallback_entry = _compose_bullet_line(cleaned, bullet_symbol)
                if fallback_entry:
                    fallback.append(fallback_entry)
        if not fallback:
            fallback_line = _compose_bullet_line(
                "Deliver measurable impact across cross-functional initiatives.",
                bullet_symbol,
            )
            fallback = [fallback_line] if fallback_line else []
        return fallback

    if lines and lines[-1] == "":
        lines.pop()

    return lines


def _format_structured_experience_lines(
    bullet_symbol: Optional[str],
    structured_resume: Optional[StructuredResume],
) -> List[str]:
    if not structured_resume:
        return []
    experience_section = structured_resume.get_section("Experience")
    if not experience_section:
        return []
    jobs = experience_section.metadata.get("jobs", [])
    if not jobs:
        return []
    lines: List[str] = []
    for job in jobs:
        title = job.get("title")
        company = job.get("company")
        header_parts = [part for part in (title, company) if part]
        if header_parts:
            header_line = " — ".join(header_parts)
            lines.append(f"**{header_line}**")
        dates = job.get("dates")
        if dates:
            lines.append(f"_{dates}_")
        bullets = job.get("bullets", [])
        for bullet in bullets:
            bullet_line = _compose_bullet_line(bullet, bullet_symbol)
            if bullet_line:
                lines.append(bullet_line)
        lines.append("")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def _format_section_lines(
    section: Dict[str, Any],
    results: Dict[str, Any],
    user_info: Dict[str, Any],
    missing_keywords: List[str],
    bullet_symbol: Optional[str],
    structured_resume: Optional[StructuredResume],
) -> List[str]:
    title = section.get("title", "Section")
    if title == "Professional Summary":
        job_title = _normalize_job_title(user_info, results)
        job_type = detect_job_type(user_info, None, results)
        return [_format_professional_summary_section(section, job_title, job_type, results, missing_keywords)]
    if title == "Core Skills":
        return _format_core_skills_section(section, results, missing_keywords, bullet_symbol)
    if title == "Experience":
        structured_lines = _format_structured_experience_lines(
            bullet_symbol,
            structured_resume,
        )
        if structured_lines:
            return structured_lines
        return _format_experience_section(section, bullet_symbol)

    formatted: List[str] = []
    for raw in section.get("lines", []):
        cleaned = raw.strip()
        if not cleaned:
            continue
        if _is_placeholder_text(cleaned):
            continue
        if cleaned.startswith(("-", "*", "•", "●", "◦")):
            value = _clean_item_text(cleaned)
            if value:
                formatted_entry = _compose_bullet_line(value, bullet_symbol)
                if formatted_entry:
                    formatted.append(formatted_entry)
        elif title == "Education":
            value = _clean_item_text(cleaned)
            if value:
                formatted.append(_polish_sentence(value))
        else:
            formatted.append(_polish_sentence(cleaned))

    if not formatted:
        fallback_line = _compose_bullet_line("Provide additional detail for this section.", bullet_symbol)
        return [fallback_line] if fallback_line else []

    return formatted


def _enforce_section_structure(
    markdown_text: str,
    layout_metadata: Dict[str, Any],
    results: Dict[str, Any],
    user_info: Dict[str, Any],
    template_metadata: TemplateMetadata,
    structured_resume: Optional[StructuredResume],
) -> str:
    section_order = layout_metadata.get("section_order") or list(DEFAULT_SECTION_ORDER)
    sections = _filter_sections(_parse_markdown_sections(markdown_text or ""))
    sections = _inject_essential_sections(sections, layout_metadata, results, user_info)
    lookup = {section["title"]: section for section in sections}
    ordered_sections: List[Dict[str, Any]] = []
    used: set[str] = set()

    for title in section_order:
        section = lookup.get(title)
        if section and title not in used:
            ordered_sections.append(section)
            used.add(title)
    for section in sections:
        if section["title"] not in used:
            ordered_sections.append(section)
            used.add(section["title"])

    final_lines: List[str] = []
    name_line = user_info.get("name") or "Resume Genius User"
    final_lines.append(f"# {name_line}")
    contact_line = _build_contact_line(user_info)
    if contact_line:
        final_lines.append(contact_line)
    final_lines.append("")

    missing_keywords = [str(keyword).strip() for keyword in results.get("missing_keywords", []) or [] if str(keyword).strip()]
    bullet_symbol = (template_metadata.bullet_symbol or "-").strip() or "-"

    for section in ordered_sections:
        lines = _format_section_lines(
            section,
            results,
            user_info,
            missing_keywords,
            bullet_symbol,
            structured_resume,
        )
        if not lines:
            continue
        for heading_line in _style_section_heading_lines(section["title"], template_metadata.header_style):
            final_lines.append(heading_line)
        final_lines.extend(lines)
        final_lines.append("")

    while final_lines and not final_lines[-1].strip():
        final_lines.pop()

    return "\n".join(final_lines).strip()


def _calculate_improvement_score(
    original_resume: Optional[str],
    generated_markdown: str,
    results: Dict[str, Any],
) -> float:
    if not original_resume or not original_resume.strip():
        return 0.82
    original_words = len(original_resume.split())
    generated_words = len(generated_markdown.split())
    if original_words == 0:
        density = 1.0
    else:
        density = min(1.15, generated_words / original_words)
    keyword_bonus = min(0.15, 0.03 * len(results.get("missing_keywords", [])))
    improvement = 0.55 + (density * 0.25) + keyword_bonus
    return round(max(0.5, min(0.99, improvement)), 3)


def _build_rate_indicator(score: float) -> Dict[str, Any]:
    if score >= 0.9:
        label = "Outstanding"
    elif score >= 0.8:
        label = "Strong"
    elif score >= 0.7:
        label = "Solid"
    else:
        label = "Needs Review"
    return {"score": score, "label": label, "percentage": int(score * 100)}


def self_evaluate_resume(
    generated_markdown: str,
    layout_metadata: Dict[str, Any],
    user_info: Dict[str, Any],
) -> Dict[str, Any]:
    sections = _parse_markdown_sections(generated_markdown)
    titles = {section["title"] for section in sections}
    expected = layout_metadata.get("section_order") or DEFAULT_SECTION_ORDER
    missing = [title for title in expected if title not in titles]

    bullet_lengths: List[int] = []
    for section in sections:
        for raw in section.get("lines", []):
            stripped = raw.strip()
            if stripped.startswith(("-", "*", "•", "●", "◦")):
                bullet_lengths.append(len(stripped.lstrip("-*•●◦ ").strip()))

    avg_length = sum(bullet_lengths) / len(bullet_lengths) if bullet_lengths else 0
    overly_long = [length for length in bullet_lengths if length > MAX_BULLET_LENGTH]
    whitespace_ok = len(overly_long) <= max(1, int(len(bullet_lengths) * 0.2))
    contact_complete = all(bool(user_info.get(field)) for field in ("email", "phone", "location"))
    essential_covered = all(section in titles for section in ESSENTIAL_SECTIONS)
    word_count = len(re.findall(r"\b\w+\b", generated_markdown))
    fits_one_page = word_count <= MAX_RESUME_WORDS
    bullet_spacing_ok = whitespace_ok and not overly_long

    return {
        "missingSections": missing,
        "averageBulletLength": round(avg_length, 1),
        "whitespaceBalance": whitespace_ok,
        "contactComplete": contact_complete,
        "bulletCount": len(bullet_lengths),
        "essentialSectionsPresent": essential_covered,
        "wordCount": word_count,
        "fitsOnePage": fits_one_page,
        "bulletSpacingOk": bullet_spacing_ok,
    }


STYLE_TEMPLATE_MAP: Dict[str, str] = {
    "modern-clean": "modern",
    "professional-minimal": "classic",
    "service-retail": "minimalist",
}


def generate_resume_markdown(
    results: Dict[str, Any],
    user_info: Dict[str, Any],
    tone: str = "Professional",
    original_resume: Optional[str] = None,
    job_description: Optional[str] = None,
    resume_file_bytes: Optional[bytes] = None,
    resume_file_type: Optional[str] = None,
    style_key: Optional[str] = None,
) -> ResumeGenerationBundle:
    client = _get_openai_client()
    tone_descriptor = tone or "Professional"

    uploaded_resume_text = ""
    if resume_file_bytes:
        uploaded_resume_text = extract_text_from_file_bytes(resume_file_bytes, resume_file_type)
    composed_resume_text = compose_resume_text(original_resume, uploaded_resume_text)
    source_resume_text = composed_resume_text or results.get("resume_text") or ""
    layout_metadata = extract_layout_metadata(source_resume_text)
    job_type = detect_job_type(user_info, job_description, results)
    job_title = _normalize_job_title(user_info, results)
    template_key, resolved_job_type = _resolve_template(job_title, job_type)
    template = get_template(template_key)
    theme_guidance = _get_theme_guidance(template.key)
    style_choice = style_key or STYLE_TEMPLATE_MAP.get(template.key) or "modern"
    style_preset = get_style_preset(style_choice)
    tone_mode = infer_tone_mode(tone_descriptor, job_type)

    parsed_resume = parse_resume_text(
        raw=source_resume_text,
        file_bytes=resume_file_bytes,
        file_type=resume_file_type,
        file_text=uploaded_resume_text or None,
    )
    structured_resume_obj = parsed_resume.structured_resume
    job_context_analysis = analyze_job_description(job_title or "", job_description or "")
    template_metadata = get_template_style_metadata(getattr(template, "name", "Modern"))
    structured_resume_obj = parsed_resume.structured_resume
    prompt = build_resume_prompt(
        source_resume_text,
        structured_resume_obj,
        job_description,
        tone_mode,
    )

    try:
        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a professional resume editor. Rewrite the provided resume to sound concise, "
                        "recruiter-friendly, and human. Preserve structure and factual accuracy while improving clarity, "
                        "consistency, and tone. Add missing keywords from the job description naturally."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            max_tokens=1500,
            temperature=0.4,
        )
    except OpenAIError as exc:  # pragma: no cover
        raise ResumeGenerationError(f"OpenAI API error: {exc}") from exc

    choice = response.choices[0] if response.choices else None
    markdown_text = (choice.message.content or "") if choice and choice.message else ""
    if not markdown_text:
        raise ResumeGenerationError("Failed to obtain resume content from OpenAI.")
    markdown_text = clean_html(markdown_text)
    markdown_text = _enforce_section_structure(
        markdown_text,
        layout_metadata,
        results,
        user_info,
        template_metadata,
        structured_resume_obj,
    )
    improvement_score = _calculate_improvement_score(source_resume_text, markdown_text, results)
    section_icons = {
        title: icon
        for title in layout_metadata.get("section_order", DEFAULT_SECTION_ORDER)
        if (icon := _get_section_icon(template.key, title))
    }
    design_metadata = {
        "templateKey": template.key,
        "templateName": template.name,
        "layout": template.layout,
        "accent": template.accent,
        "headlineFont": template.headline_font,
        "bodyFont": template.body_font,
        "sectionIcons": section_icons,
        "themeGuidance": theme_guidance,
    }
    design_metadata["stylePreset"] = style_preset
    bundle = ResumeGenerationBundle(
        markdown=markdown_text,
        template_key=template.key,
        job_type=resolved_job_type,
        layout_metadata=layout_metadata,
        tone=tone_descriptor,
        self_check=self_evaluate_resume(markdown_text, layout_metadata, user_info),
        improvement_score=improvement_score,
        rate_indicator=_build_rate_indicator(improvement_score),
        before_after={
            "before": source_resume_text.strip(),
            "after": markdown_text,
        },
        design_metadata=design_metadata,
    )
    if structured_resume_obj:
        bundle.structured_resume = structured_resume_obj.as_dict()
    grammar_review = run_language_quality_review(markdown_text)
    quality_report = build_quality_report(bundle, grammar_review)
    bundle.quality_report = quality_report
    return bundle


def _parse_markdown_sections(md_text: str) -> List[Dict[str, Any]]:
    sections: List[Dict[str, Any]] = []
    current: Optional[Dict[str, Any]] = None

    for raw_line in md_text.split("\n"):
        line = raw_line.strip()
        if not line or line.lower() in {"markdown", "```"}:
            continue

        if line.startswith("##") or line.startswith("#"):
            title = line.lstrip("# ").strip()
            if current:
                sections.append(current)
            current = {"title": title, "lines": []}
            continue
        if line.startswith("**") and line.endswith("**"):
            title = line.strip("* ")
            if current:
                sections.append(current)
            current = {"title": title, "lines": []}
            continue

        if current is None:
            current = {"title": "Details", "lines": []}
        current["lines"].append(line)

    if current:
        sections.append(current)
    return sections


def _split_sections_for_layout(
    sections: List[Dict[str, Any]],
    layout: str = "two_column",
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    sidebar_titles = {
        "key skills",
        "skills",
        "core skills",
        "technical skills",
        "certifications",
        "languages",
        "strengths",
    }
    sidebar_sections: List[Dict[str, Any]] = []
    main_sections: List[Dict[str, Any]] = []

    for section in sections:
        title_lower = section["title"].lower()
        if layout != "single_column" and title_lower in sidebar_titles:
            sidebar_sections.append(section)
        else:
            main_sections.append(section)
    return sidebar_sections, main_sections


def _set_cell_shading(cell, color_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), color_hex)
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:val"), "clear")
    tc_pr.append(shd)


def _clean_markdown_text(value: str) -> str:
    text = re.sub(r"[*_`]", "", value)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def clean_html(raw: str) -> str:
    cleaned = re.sub(r"[*`]", "", raw or "")
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def _filter_sections(sections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    filtered: List[Dict[str, Any]] = []
    lookup: Dict[str, Dict[str, Any]] = {}

    for section in sections:
        raw_title = section["title"].strip()
        normalized = raw_title.lower()
        canonical = TITLE_CANONICAL_MAP.get(normalized)
        if not canonical:
            continue
        lines = section.get("lines", [])

        existing = lookup.get(canonical)
        if existing:
            existing["lines"].extend(lines)
        else:
            entry = {"title": canonical, "lines": list(lines)}
            lookup[canonical] = entry
            filtered.append(entry)

    # Preserve canonical order defined in TITLE_CANONICAL_MAP values appearance
    ordered: List[Dict[str, Any]] = []
    seen: set[str] = set()
    for desired in ["Professional Summary", "Core Skills", "Experience", "Education", "Certifications"]:
        if desired in lookup and desired not in seen:
            ordered.append(lookup[desired])
            seen.add(desired)
    for entry in filtered:
        if entry["title"] not in seen:
            ordered.append(entry)
            seen.add(entry["title"])
    return ordered


def _hex_to_rgbcolor(hex_value: str) -> RGBColor:
    hex_clean = hex_value.strip().lstrip("#")
    if len(hex_clean) != 6:
        return RGBColor(59, 130, 246)
    r = int(hex_clean[0:2], 16)
    g = int(hex_clean[2:4], 16)
    b = int(hex_clean[4:6], 16)
    return RGBColor(r, g, b)


def render_docx(
    resume_markdown: str,
    user_info: Dict[str, Any],
    *,
    job_title: Optional[str],
    accent_color: Optional[str] = None,
    template_key: Optional[str] = None,
) -> BytesIO:
    template = get_template(template_key) if template_key else None
    accent = accent_color or (template.accent if template else "#3b82f6")
    body_font_family = _primary_font(template.body_font if template else "Inter")
    headline_font_family = _primary_font(template.headline_font if template else "Inter")

    doc = Document()

    section = doc.sections[0]
    section.left_margin = Inches(0.65)
    section.right_margin = Inches(0.65)
    section.top_margin = Inches(0.5)
    section.bottom_margin = Inches(0.65)

    style = doc.styles["Normal"]
    font = style.font
    font.name = body_font_family
    font.size = Pt(11)
    style_rpr = style.element.get_or_add_rPr()
    if style_rpr.rFonts is None:
        style_rpr._element.append(OxmlElement("w:rFonts"))
    r_fonts = style_rpr.rFonts
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        r_fonts.set(qn(attr), body_font_family)

    name = user_info.get("name", "Your Name")
    email = user_info.get("email", "example@email.com")
    phone = user_info.get("phone", "N/A")
    location = user_info.get("location", "City, State")

    header_table = doc.add_table(rows=1, cols=2)
    header_table.autofit = False
    header_table.columns[0].width = Inches(1.6)
    header_table.columns[1].width = Inches(5.4)

    headshot_cell = header_table.cell(0, 0)
    info_cell = header_table.cell(0, 1)

    _set_cell_shading(headshot_cell, accent.replace('#', ''))
    headshot_para = headshot_cell.paragraphs[0]
    headshot_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    headshot_run = headshot_para.add_run("Headshot\n2\" x 2\"")
    headshot_run.bold = True
    headshot_run.font.color.rgb = RGBColor(255, 255, 255)
    headshot_run.font.size = Pt(9)

    info_para = info_cell.paragraphs[0]
    info_name = info_para.add_run(name)
    info_name.font.size = Pt(20)
    info_name.font.bold = True
    info_name.font.color.rgb = RGBColor(31, 41, 55)
    info_name.font.name = headline_font_family
    if job_title:
        info_para.add_run("\n")
        title_run = info_para.add_run(job_title)
        title_run.font.size = Pt(12.5)
        title_run.font.bold = True
        title_run.font.color.rgb = _hex_to_rgbcolor(accent)
        title_run.font.name = headline_font_family

    info_para.add_run("\n")
    contact_run = info_para.add_run(f"{email}  •  {phone}  •  {location}")
    contact_run.font.size = Pt(10.5)
    contact_run.font.color.rgb = RGBColor(71, 85, 105)

    spacer_para = doc.add_paragraph()
    spacer_para.paragraph_format.space_after = Pt(6)

    rule_table = doc.add_table(rows=1, cols=1)
    rule_table.autofit = False
    rule_table.columns[0].width = Inches(6.8)
    _set_cell_shading(rule_table.cell(0, 0), accent.replace('#', ''))
    rule_table.rows[0].height = Pt(2)
    rule_table.cell(0, 0).text = ""

    sections = _filter_sections(_parse_markdown_sections(resume_markdown))
    layout_choice = template.layout if template else "two_column"
    sidebar_sections, main_sections = _split_sections_for_layout(sections, layout_choice)

    if sidebar_sections:
        body_table = doc.add_table(rows=1, cols=2)
        body_table.autofit = False
        body_table.columns[0].width = Inches(2.4)
        body_table.columns[1].width = Inches(4.4)
        sidebar_cell = body_table.cell(0, 0)
        main_cell = body_table.cell(0, 1)
        sidebar_cell.text = ""
        main_cell.text = ""
    else:
        body_table = doc.add_table(rows=1, cols=1)
        body_table.autofit = False
        body_table.columns[0].width = Inches(6.8)
        sidebar_cell = None
        main_cell = body_table.cell(0, 0)
        main_cell.text = ""

    def _add_experience_section(cell, section_data: Dict[str, Any]) -> None:
        entries: List[Dict[str, Any]] = []
        current: Optional[Dict[str, Any]] = None
        for raw_line in section_data.get("lines", []):
            stripped = raw_line.strip()
            if not stripped:
                continue
            is_entry = stripped.startswith(("-", "*", "•"))
            cleaned = stripped.lstrip("-*• ").strip()
            if is_entry or current is None:
                if current:
                    entries.append(current)
                current = {"header": cleaned, "details": []}
            else:
                current["details"].append(cleaned)
        if current:
            entries.append(current)

        for entry in entries:
            header_text = _clean_markdown_text(entry["header"])
            match = re.match(
                r"(?P<title>[^|–—-]+?)(?:\s*\|\s*(?P<org>[^|–—-]+?))?(?:\s*[–—-]\s*(?P<dates>.+))?$",
                header_text,
            )
            title_text = (match.group("title") if match else header_text).strip()
            org_text = (match.group("org") or "").strip() if match else ""
            dates_text = (match.group("dates") or "").strip() if match else ""

            header_para = cell.add_paragraph()
            header_para.paragraph_format.space_before = Pt(4)
            header_para.paragraph_format.space_after = Pt(1.5)
            tab_stops = header_para.paragraph_format.tab_stops
            tab_stops.clear_all()
            tab_stops.add_tab_stop(Inches(3.9), WD_TAB_ALIGNMENT.RIGHT)
            title_run = header_para.add_run(title_text)
            title_run.bold = True
            title_run.font.size = Pt(11.5)
            title_run.font.name = headline_font_family
            if org_text:
                org_run = header_para.add_run(f" – {org_text}")
                org_run.font.size = Pt(10.5)
                org_run.italic = True
                org_run.font.name = body_font_family
            if dates_text:
                header_para.add_run("	")
                date_run = header_para.add_run(dates_text)
                date_run.font.size = Pt(10)
                date_run.font.color.rgb = RGBColor(71, 85, 105)
                date_run.font.name = body_font_family

            for detail in entry["details"]:
                detail_text = _clean_markdown_text(detail)
                if not detail_text:
                    continue
                para = cell.add_paragraph(detail_text, style="List Bullet")
                para.paragraph_format.left_indent = Inches(0.2)
                para.paragraph_format.space_after = Pt(4)
                para.paragraph_format.line_spacing = 1.2

    def _add_section(cell, section_data: Dict[str, Any]) -> None:
        heading_para = cell.add_paragraph()
        heading_para.paragraph_format.space_before = Pt(6)
        heading_para.paragraph_format.space_after = Pt(2)
        heading_run = heading_para.add_run(section_data["title"].upper())
        heading_run.bold = True
        heading_run.font.size = Pt(11.5)
        heading_run.font.color.rgb = _hex_to_rgbcolor(accent)
        heading_run.font.name = headline_font_family

        title_lower = section_data["title"].lower()
        if "experience" in title_lower:
            _add_experience_section(cell, section_data)
            return

        for raw_line in section_data.get("lines", []):
            line = raw_line.strip()
            if not line:
                continue
            para = cell.add_paragraph()
            para.paragraph_format.space_after = Pt(5)
            para.paragraph_format.line_spacing = 1.2
            if line.startswith(("-", "*", "•")):
                para.style = "List Bullet"
                text = line.lstrip("-*• ").strip()
                run = para.add_run(_clean_markdown_text(text))
                run.font.size = Pt(10.5)
            else:
                run = para.add_run(_clean_markdown_text(line))
                run.font.size = Pt(10.5)
            run.font.color.rgb = RGBColor(31, 41, 55)
            run.font.name = body_font_family

    for section_data in sidebar_sections:
        target_cell = sidebar_cell if sidebar_cell is not None else main_cell
        _add_section(target_cell, section_data)

    for section_data in main_sections:
        _add_section(main_cell, section_data)

    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer



def render_html(
    resume_markdown: str,
    user_info: Dict[str, Any],
    *,
    job_title: Optional[str],
    template_key: Optional[str] = None,
    accent_color: Optional[str] = None,
    layout: Optional[str] = None,
    rate_indicator: Optional[Dict[str, Any]] = None,
) -> str:
    template = get_template(template_key) if template_key else None
    accent = accent_color or (template.accent if template else "#3b82f6")
    layout_choice = layout or (template.layout if template else "two_column")

    sections = _filter_sections(_parse_markdown_sections(resume_markdown))
    sidebar_sections, main_sections = _split_sections_for_layout(sections, layout_choice)

    def _section_html(section: Dict[str, Any]) -> str:
        title_lower = section["title"].lower()
        raw_lines = section.get("lines", [])
        template_key = template.key if template else "modern-clean"
        icon = _get_section_icon(template_key, section["title"])
        heading_label = section["title"].upper()
        if icon:
            heading_label = f"{icon} {heading_label}"
        if "experience" in title_lower:
            entries: List[Dict[str, Any]] = []
            current: Optional[Dict[str, Any]] = None
            for raw_line in raw_lines:
                stripped = raw_line.strip()
                if not stripped:
                    continue
                is_header = stripped.startswith(("-", "*", "•", "●", "◦"))
                cleaned = stripped.lstrip("-*•●◦ ").strip()
                if is_header or current is None:
                    if current:
                        entries.append(current)
                    current = {"header": cleaned, "details": []}
                else:
                    current["details"].append(cleaned)
            if current:
                entries.append(current)

            blocks: List[str] = []
            for item in entries:
                header = item["header"]
                match = re.match(
                    r"(?P<title>[^|–—-]+?)(?:\s*\|\s*(?P<org>[^|–—-]+?))?(?:\s*[–—-]\s*(?P<dates>.+))?$",
                    header,
                )
                title_text = (match.group("title") if match else header).strip()
                org_text = (match.group("org") or "").strip() if match else ""
                dates_text = (match.group("dates") or "").strip() if match else ""

                blocks.append("<div class='experience-item'>")
                blocks.append("<div>")
                blocks.append(f"<strong>{title_text}</strong>")
                if org_text:
                    blocks.append(f"<span class='org'>{org_text}</span>")
                if item["details"]:
                    blocks.append("<ul>")
                    for detail in item["details"]:
                        detail_text = _clean_markdown_text(detail)
                        if not detail_text:
                            continue
                        blocks.append(f"<li>{detail_text}</li>")
                    blocks.append("</ul>")
                blocks.append("</div>")
                blocks.append(f"<span class='dates'>{dates_text}</span>" if dates_text else "<span class='dates'></span>")
                blocks.append("</div>")
            return f"<section class='resume-section'><h3>{heading_label}</h3>{''.join(blocks)}</section>"

        content_md = "\n".join(raw_lines)
        content_html = md.markdown(content_md, extensions=["extra"]) if content_md else ""
        if "skill" in title_lower and "<ul" in content_html:
            content_html = content_html.replace("<ul>", "<ul class='skills-grid'>", 1)
        return f"<section class='resume-section'><h3>{heading_label}</h3>{content_html}</section>"

    sidebar_html = "".join(_section_html(sec) for sec in sidebar_sections)
    main_html = "".join(_section_html(sec) for sec in main_sections)

    name = user_info.get("name", "Your Name")
    email = user_info.get("email", "example@email.com")
    phone = user_info.get("phone", "N/A")
    location = user_info.get("location", "City, State")
    title_text = job_title or user_info.get("title") or "Professional Profile"

    grid_template = "260px 1fr" if sidebar_sections and layout_choice != "single_column" else "1fr"

    if template:
        css = template.css
        css = css.replace("{accent}", accent)
        css = css.replace("{body_font}", template.body_font)
        css = css.replace("{headline_font}", template.headline_font)
    else:
        css = DEFAULT_HTML_CSS
        css = css.replace("{accent}", accent)
    css = css.replace("{grid_template}", grid_template)

    improvement_html = ""
    if rate_indicator:
        improvement_html = (
            "<div class='resume__badge'>"
            f"Improvement Score: {rate_indicator.get('percentage', 0)}%"
            f" • {rate_indicator.get('label', 'Review')}"
            "</div>"
        )

    html = f"""<!doctype html><html><head><meta charset='utf-8'>
    <style>{css}</style>
    </head><body>
      <div class='resume'>
        <header class='resume__header'>
          <div class='resume__identity'>
            <h1>{name}</h1>
            <h2>{title_text}</h2>
            <div class='resume__contact'>
              <span>{email}</span>
              <span>{phone}</span>
              <span>{location}</span>
            </div>
          </div>
        </header>
        {improvement_html}
        <div class='resume__body'>
          {("<aside class='resume__sidebar'>" + sidebar_html + "</aside>") if sidebar_html else ""}
          <main class='resume__content'>{main_html}</main>
        </div>
      </div>
    </body></html>"""
    return html



def render_pdf(
    resume_markdown: str,
    user_info: Dict[str, Any],
    *,
    job_title: Optional[str],
    template_key: Optional[str] = None,
    accent_color: Optional[str] = None,
    layout: Optional[str] = None,
    rate_indicator: Optional[Dict[str, Any]] = None,
) -> Optional[bytes]:
    try:
        html = render_html(
            resume_markdown,
            user_info,
            job_title=job_title,
            template_key=template_key,
            accent_color=accent_color,
            layout=layout,
            rate_indicator=rate_indicator,
        )
        options = {
            "page-size": "Letter",
            "margin-top": "15mm",
            "margin-right": "15mm",
            "margin-bottom": "15mm",
            "margin-left": "15mm",
            "encoding": "UTF-8",
        }
        return pdfkit.from_string(html, False, options=options)
    except Exception:  # pragma: no cover
        return None


def create_exports(
    resume_markdown: str,
    user_info: Dict[str, Any],
    *,
    job_title: Optional[str],
    template_key: Optional[str],
    accent_color: Optional[str],
    layout: Optional[str],
    quality_report: Optional[Dict[str, Any]] = None,
    rate_indicator: Optional[Dict[str, Any]] = None,
) -> Tuple[str, str, Optional[str], str]:
    if quality_report is None:
        quality_report = assess_resume_quality(resume_markdown, user_info)
    ensure_quality_ready(quality_report)

    template = get_template(template_key) if template_key else None
    accent = accent_color or (template.accent if template else "#3b82f6")
    layout_choice = layout or (template.layout if template else "two_column")

    docx_buffer = render_docx(
        resume_markdown,
        user_info,
        job_title=job_title,
        accent_color=accent,
        template_key=template_key,
    )
    docx_bytes = docx_buffer.getvalue()
    pdf_bytes = render_pdf(
        resume_markdown,
        user_info,
        job_title=job_title,
        template_key=template_key,
        accent_color=accent,
        layout=layout_choice,
        rate_indicator=rate_indicator,
    )

    zip_buffer = BytesIO()
    with ZipFile(zip_buffer, "w") as zip_file:
        zip_file.writestr("resume.docx", docx_bytes)
        if pdf_bytes:
            zip_file.writestr("resume.pdf", pdf_bytes)

    zip_buffer.seek(0)
    html = render_html(
        resume_markdown,
        user_info,
        job_title=job_title,
        template_key=template_key,
        accent_color=accent,
        layout=layout_choice,
        rate_indicator=rate_indicator,
    )

    zip_b64 = base64.b64encode(zip_buffer.getvalue()).decode("utf-8")
    docx_b64 = base64.b64encode(docx_bytes).decode("utf-8")
    pdf_b64 = base64.b64encode(pdf_bytes).decode("utf-8") if pdf_bytes else None
    html_b64 = base64.b64encode(html.encode("utf-8")).decode("utf-8")
    return zip_b64, docx_b64, pdf_b64, html_b64


def get_template_metadata() -> Dict[str, Any]:
    return {
        "templates": get_template_registry(),
    }
