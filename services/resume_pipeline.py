from __future__ import annotations

from dataclasses import dataclass, field
from io import BytesIO
import base64
import binascii
import re
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from services.prompt_engineering import extract_keywords

try:
    from PyPDF2 import PdfReader
except ImportError:  # pragma: no cover
    PdfReader = None

try:
    import docx
except ImportError:  # pragma: no cover
    docx = None


@dataclass
class ContactInfo:
    email: str = ""
    phone: str = ""
    linkedin: str = ""
    location: str = ""


@dataclass
class ExperienceEntry:
    title: str
    company: str
    dates: str
    location: str = ""
    bullets: List[str] = field(default_factory=list)


@dataclass
class ParsedResume:
    name: str
    contact: ContactInfo
    summary: str
    experience: List[ExperienceEntry]
    education: List[str]
    skills: List[str]
    certifications: List[str]
    projects: List[str]
    awards: List[str]
    volunteer: List[str]
    tone: str = ""
    level: str = ""
    structured_resume: Optional["StructuredResume"] = None


@dataclass
class JobContext:
    title: str
    level: str
    domain: str
    tone: str
    keywords: List[str]
    emphasis: str
    notes: str = ""


@dataclass
class TemplateMetadata:
    name: str
    accent: str
    layout: str
    header_style: str
    tone_filter: str
    bullet_symbol: str


@dataclass
class ResumeSection:
    title: str
    items: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StructuredResume:
    header: Dict[str, str]
    sections: List[ResumeSection]
    tone: str = ""
    level: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return {
            "header": self.header,
            "sections": [
                {
                    "title": section.title,
                    "items": section.items,
                    "metadata": section.metadata,
                }
                for section in self.sections
            ],
            "tone": self.tone,
            "level": self.level,
        }

    def get_section(self, title: str) -> Optional[ResumeSection]:
        name = title.strip().lower()
        for section in self.sections:
            if section.title.strip().lower() == name:
                return section
        return None


SECTION_CANONICAL_MAP: Dict[str, str] = {
    "professional summary": "summary",
    "summary": "summary",
    "executive summary": "summary",
    "profile": "summary",
    "core skills": "skills",
    "skills": "skills",
    "technical skills": "skills",
    "experience": "experience",
    "professional experience": "experience",
    "work experience": "experience",
    "projects": "projects",
    "certifications": "certifications",
    "education": "education",
    "academic history": "education",
    "awards": "awards",
    "honors": "awards",
    "volunteer": "volunteer",
    "community": "volunteer",
}


SKILL_SPLIT_PATTERN = re.compile(r"[,•\|]")


def decode_uploaded_resume(encoded: Optional[str], filename: Optional[str]) -> Tuple[Optional[bytes], Optional[str]]:
    if not encoded:
        return None, None
    try:
        data = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError):
        try:
            data = base64.b64decode(encoded + "==")
        except (binascii.Error, ValueError):
            return None, None
    file_type = None
    if filename and "." in filename:
        file_type = filename.rsplit(".", 1)[1].lower()
    return data, file_type


def _extract_text_from_pdf(file_bytes: bytes) -> str:
    if PdfReader is None:
        return ""
    try:
        reader = PdfReader(BytesIO(file_bytes))
        pages = []
        for page in reader.pages:
            text = page.extract_text() or ""
            if text.strip():
                pages.append(text.strip())
        return "\n".join(pages)
    except Exception:
        return ""


def _paragraph_is_list(paragraph: Any) -> bool:
    style_obj = getattr(paragraph, "style", None)
    style_name = getattr(style_obj, "name", "") if style_obj else ""
    if "list" in style_name.lower():
        return True
    if hasattr(paragraph, "_p"):
        ppr = getattr(paragraph._p, "pPr", None)
        if ppr and getattr(ppr, "numPr", None) is not None:
            return True
    return False


def _extract_lines_from_docx(file_bytes: bytes) -> List[str]:
    if docx is None:
        return []
    try:
        document = docx.Document(BytesIO(file_bytes))
    except Exception:
        return []
    lines: List[str] = []
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if not text:
            continue
        style_name = getattr(getattr(paragraph, "style", None), "name", "") or ""
        lowered = style_name.lower()
        if "heading" in lowered:
            lines.append(f"## {text}")
            continue
        if _paragraph_is_list(paragraph):
            lines.append(f"- {text}")
            continue
        lines.append(text)
    return lines


def _extract_inline_bullet_fragments(line: str) -> Optional[List[str]]:
    stripped = line.strip()
    if not stripped:
        return None
    if stripped[0] in "-*•●◦":
        return None
    markers = re.findall(r"[•●◦]", stripped)
    if len(markers) < 2:
        return None
    fragments = [fragment.strip() for fragment in re.split(r"[•●◦]+", stripped) if fragment.strip()]
    if len(fragments) <= 1:
        return None
    return fragments


def _expand_inline_bullet_lines(lines: List[str]) -> List[str]:
    expanded: List[str] = []
    for line in lines:
        fragments = _extract_inline_bullet_fragments(line)
        if fragments:
            for fragment in fragments:
                expanded.append(f"- {fragment}")
            continue
        expanded.append(line)
    return expanded


def extract_text_from_file_bytes(file_bytes: Optional[bytes], file_type: Optional[str]) -> str:
    if not file_bytes:
        return ""
    file_type = (file_type or "").lower()
    if file_type == "pdf":
        return _extract_text_from_pdf(file_bytes)
    if file_type == "docx":
        return "\n".join(_extract_lines_from_docx(file_bytes))
    try:
        return file_bytes.decode("utf-8")
    except Exception:
        return file_bytes.decode("latin-1", errors="ignore")


def compose_resume_text(raw: Optional[str], file_text: Optional[str]) -> str:
    fragments: List[str] = []
    if raw:
        normalized_raw = raw.strip()
        if normalized_raw:
            fragments.append(normalized_raw)
    if file_text:
        normalized_file = file_text.strip()
        if normalized_file and normalized_file not in fragments:
            fragments.append(normalized_file)
    return "\n\n".join(fragments).strip()


def _normalize_section_title(title: str) -> str:
    normalized = title.lower().strip()
    return SECTION_CANONICAL_MAP.get(normalized, normalized)


def _looks_like_section_heading(line: str) -> bool:
    stripped = line.strip()
    if not stripped or stripped.startswith("-") or stripped.startswith("*") or stripped[0].isdigit():
        return False
    normalized = stripped.rstrip(":").strip().lower()
    if not normalized:
        return False
    if normalized in SECTION_CANONICAL_MAP:
        return True
    if stripped.isupper() and len(stripped.split()) <= 6:
        return True
    if stripped.endswith(":") and len(stripped.split()) <= 5:
        return True
    return False


def _split_sections(raw: str) -> List[Dict[str, Any]]:
    sections: List[Dict[str, Any]] = []
    current_title: Optional[str] = None
    current_lines: List[str] = []

    for raw_line in raw.splitlines():
        stripped = raw_line.strip()
        if stripped.startswith("##") or stripped.startswith("#"):
            if current_title:
                sections.append({"title": current_title, "lines": current_lines})
            current_title = stripped.lstrip("# ").strip()
            current_lines = []
            continue
        if _looks_like_section_heading(stripped):
            if current_title:
                sections.append({"title": current_title, "lines": current_lines})
            current_title = stripped.rstrip(":").strip()
            current_lines = []
            continue
        if not stripped and not current_title:
            continue
        if current_title is None:
            current_title = "misc"
        current_lines.append(stripped)
    if current_title:
        sections.append({"title": current_title, "lines": current_lines})
    return sections


def _extract_name_and_contact(lines: Iterable[str]) -> (str, ContactInfo):
    name = "Unknown"
    contact = ContactInfo()
    name_set = False
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("##"):
            continue
        if stripped.startswith("#"):
            name_candidate = stripped.lstrip("# ").strip()
            if name_candidate:
                name = name_candidate
                name_set = True
            continue
        if not name_set and "@" not in stripped and "|" not in stripped:
            words = stripped.split()
            if 1 < len(words) <= 5 and not stripped.endswith(":"):
                name = stripped
                name_set = True
                continue
        if "@" in stripped and "|" in stripped:
            parts = [part.strip() for part in stripped.split("|")]
            for part in parts:
                if "@" in part:
                    contact.email = part
                elif part.lower().startswith("linkedin"):
                    contact.linkedin = part
                elif part.replace("-", "").isdigit() or part.count("(") == 1 and part.count(")") == 1:
                    contact.phone = part
                else:
                    contact.location = part
        elif not contact.location and any(keyword in stripped.lower() for keyword in ("city", "tx", "ut", "ny", "ca", "remote")):
            contact.location = stripped
    return name, contact


def _parse_bullets(lines: List[str]) -> List[str]:
    bullets: List[str] = []
    for line in lines:
        stripped = line.lstrip("-*• ").strip()
        if stripped:
            bullets.append(stripped)
    return bullets


def _parse_experience_section(lines: List[str]) -> List[ExperienceEntry]:
    entries: List[ExperienceEntry] = []
    current: Optional[ExperienceEntry] = None
    expanded_lines = _expand_inline_bullet_lines(lines)
    for line in expanded_lines:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("_") and stripped.endswith("_"):
            date_text = stripped.strip("_").strip()
            if current and not current.dates:
                current.dates = date_text
            continue
        if stripped.startswith("-") or stripped.startswith("*") or stripped.startswith("•"):
            bullet = stripped.lstrip("-*• ").strip()
            if current:
                current.bullets.append(bullet)
            continue
        header_match = re.match(
            r"^\*{0,2}(?P<header>.+?)(?:\*{0,2})$",
            stripped,
        )
        if header_match:
            header_text = header_match.group("header").strip()
            if "—" in header_text or "-" in header_text:
                parts = re.split(r"\s+[—\-–]\s+", header_text, maxsplit=1)
                title = parts[0].strip()
                company = parts[1].strip() if len(parts) > 1 else ""
            else:
                title = header_text
                company = ""
            if current:
                entries.append(current)
            current = ExperienceEntry(title=title, company=company, dates="", bullets=[])
            continue
        if current and not stripped.startswith("•") and not stripped.startswith("-"):
            current.bullets.append(stripped)
    if current:
        entries.append(current)
    return entries


def _parse_skills(lines: List[str]) -> List[str]:
    skills: List[str] = []
    for line in lines:
        cleaned = SKILL_SPLIT_PATTERN.split(line)
        for fragment in cleaned:
            fragment = fragment.strip("-* ").strip()
            if fragment and fragment not in skills:
                skills.append(fragment)
    return skills


def _parse_section_lines(sections: List[Dict[str, Any]], key: str) -> List[str]:
    for section in sections:
        normalized = _normalize_section_title(section["title"])
        if normalized == key:
            return section.get("lines", [])
    return []


def _infer_tone(text: str) -> str:
    lowered = text.lower()
    if any(token in lowered for token in ("creative", "design", "story", "brand")):
        return "Creative"
    if any(token in lowered for token in ("customer", "guest", "service", "hospitality")):
        return "Warm & Service-minded"
    if any(token in lowered for token in ("technical", "engineer", "develop", "scale")):
        return "Analytical"
    if any(token in lowered for token in ("lead", "strateg", "vision")):
        return "Strategic"
    return "Professional"


def _infer_level(text: str) -> str:
    lowered = text.lower()
    if any(token in lowered for token in ("senior", "lead", "principal", "director", "vp")):
        return "senior"
    if any(token in lowered for token in ("intern", "junior", "associate", "entry")):
        return "entry"
    return "mid"


def _normalize_nonempty(lines: Iterable[str]) -> List[str]:
    return [line.strip() for line in lines if line and line.strip()]


def _format_experience_items(entries: List[ExperienceEntry]) -> List[str]:
    items: List[str] = []
    for entry in entries:
        header_parts = [entry.title]
        if entry.company:
            header_parts.append(entry.company)
        header_line = " — ".join(part for part in header_parts if part)
        if header_line:
            items.append(header_line)
        if entry.dates:
            items.append(entry.dates)
        if entry.location:
            items.append(entry.location)
        items.extend(_normalize_nonempty(entry.bullets))
        items.append("")  # spacing break between entries
    if items and items[-1] == "":
        items.pop()
    return items


def build_structured_resume(parsed: ParsedResume) -> StructuredResume:
    header = {
        "name": parsed.name,
        "email": parsed.contact.email,
        "phone": parsed.contact.phone,
        "linkedin": parsed.contact.linkedin,
        "location": parsed.contact.location,
    }
    sections: List[ResumeSection] = []

    if parsed.summary:
        sections.append(ResumeSection("Summary", [parsed.summary]))

    experience_items = _format_experience_items(parsed.experience)
    experience_metadata = []
    for entry in parsed.experience:
        experience_metadata.append(
            {
                "title": entry.title,
                "company": entry.company,
                "dates": entry.dates,
                "location": entry.location,
                "bullets": _normalize_nonempty(entry.bullets),
            }
        )
    if experience_items:
        sections.append(
            ResumeSection(
                "Experience",
                experience_items,
                metadata={"jobs": [job for job in experience_metadata if job["title"]]},
            )
        )

    education_items = _normalize_nonempty(parsed.education)
    if education_items:
        sections.append(ResumeSection("Education", education_items))

    skills_items = _normalize_nonempty(parsed.skills)
    if skills_items:
        sections.append(ResumeSection("Skills", skills_items))

    if parsed.projects:
        sections.append(ResumeSection("Projects", _normalize_nonempty(parsed.projects)))
    else:
        sections.append(
            ResumeSection(
                "Projects",
                ["Add project highlights here if applicable."],
                metadata={"placeholder": True},
            )
        )

    if parsed.certifications:
        sections.append(
            ResumeSection("Certifications", _normalize_nonempty(parsed.certifications))
        )
    else:
        sections.append(
            ResumeSection(
                "Certifications",
                ["Add certifications here if applicable."],
                metadata={"placeholder": True},
            )
        )

    return StructuredResume(
        header=header,
        sections=[section for section in sections if section.items],
        tone=parsed.tone,
        level=parsed.level,
    )


def parse_resume_text(
    raw: Optional[str] = None,
    file_bytes: Optional[bytes] = None,
    file_type: Optional[str] = None,
    file_text: Optional[str] = None,
) -> ParsedResume:
    resolved_file_text = file_text
    if resolved_file_text is None and file_bytes:
        resolved_file_text = extract_text_from_file_bytes(file_bytes, file_type)
    composed_text = compose_resume_text(raw or "", resolved_file_text)
    working_raw = composed_text or (raw or "")
    lines = [line for line in working_raw.splitlines() if line.strip()]
    name, contact = _extract_name_and_contact(lines)
    sections = _split_sections(working_raw)
    summary_lines = _parse_section_lines(sections, "summary") or []
    summary = " ".join(summary_lines).strip()
    experience_lines = _parse_section_lines(sections, "experience")
    experience = _parse_experience_section(experience_lines)
    skills_lines = _parse_section_lines(sections, "skills")
    skills = _parse_skills(skills_lines)
    education = _parse_section_lines(sections, "education")
    certifications = _parse_section_lines(sections, "certifications")
    projects = _parse_section_lines(sections, "projects")
    awards = _parse_section_lines(sections, "awards")
    volunteer = _parse_section_lines(sections, "volunteer")
    tone_text = summary or " ".join(skills) or working_raw[:200]
    tone = _infer_tone(tone_text)
    level = _infer_level(working_raw)

    parsed_resume = ParsedResume(
        name=name,
        contact=contact,
        summary=summary,
        experience=experience,
        education=education,
        skills=skills,
        certifications=certifications,
        projects=projects,
        awards=awards,
        volunteer=volunteer,
        tone=tone,
        level=level,
    )
    parsed_resume.structured_resume = build_structured_resume(parsed_resume)
    return parsed_resume


def analyze_job_description(job_title: str, job_description: str) -> JobContext:
    content = f"{job_title or ''} {job_description or ''}".lower()
    level = "mid"
    if any(token in content for token in ("senior", "lead", "principal", "director", "vp")):
        level = "senior"
    elif any(token in content for token in ("intern", "entry", "junior", "associate")):
        level = "entry"

    domain = "general"
    if any(token in content for token in ("engineer", "developer", "data", "software", "product")):
        domain = "tech"
    elif any(token in content for token in ("hospitality", "guest", "service", "customer")):
        domain = "hospitality"
    elif any(token in content for token in ("admin", "executive assistant", "operations", "finance")):
        domain = "corporate"
    elif any(token in content for token in ("designer", "creative", "brand", "content")):
        domain = "creative"

    tone = "Professional"
    if domain == "tech":
        tone = "Analytical"
    elif domain == "hospitality":
        tone = "Warm & Approachable"
    elif domain == "creative":
        tone = "Expressive"

    keywords = extract_keywords(f"{job_title or ''} {job_description or ''}")
    emphasis = "hard" if domain in {"tech", "corporate"} else "soft"
    notes = (
        f"Detected domain: {domain}. Level: {level}."
        f" Tone cue: {tone}. Emphasis: {emphasis} skills."
    )

    return JobContext(
        title=job_title,
        level=level,
        domain=domain,
        tone=tone,
        keywords=keywords,
        emphasis=emphasis,
        notes=notes,
    )


def get_template_style_metadata(style: str) -> TemplateMetadata:
    """
    Map a style choice to template metadata used during generation.
    """
    style_map: Dict[str, TemplateMetadata] = {
        "Modern": TemplateMetadata(
            name="Modern",
            accent="#2563eb",
            layout="two_column",
            header_style="divider",
            tone_filter="Analytical, concise",
            bullet_symbol="-",
        ),
        "Minimalist": TemplateMetadata(
            name="Minimalist",
            accent="#111827",
            layout="single_column",
            header_style="underline",
            tone_filter="Clean, calm",
            bullet_symbol="-",
        ),
        "Creative": TemplateMetadata(
            name="Creative",
            accent="#f97316",
            layout="single_column",
            header_style="accent_bar",
            tone_filter="Expressive, narrative",
            bullet_symbol="•",
        ),
        "Executive": TemplateMetadata(
            name="Executive",
            accent="#0f766e",
            layout="single_column",
            header_style="caps",
            tone_filter="Authoritative, polished",
            bullet_symbol="-",
        ),
    }
    return style_map.get(style, style_map["Modern"])


def build_generation_context(
    resume: ParsedResume,
    job_context: JobContext,
    template: TemplateMetadata,
) -> Dict[str, Any]:
    """
    Compose metadata required by the generation prompt.
    """
    return {
        "resume": resume,
        "job": job_context,
        "template": template,
        "structured": resume.structured_resume,
    }
