from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any, Dict, List, Optional


@dataclass
class ResumeEntry:
    title: str
    company: str
    dates: str
    location: str
    bullets: List[str] = field(default_factory=list)


@dataclass
class ResumeStructuredData:
    name: str
    contact: str
    summary: str
    education: List[str]
    experience: List[ResumeEntry]
    skills: List[str]
    projects: List[str]
    certifications: List[str]

    def as_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "contact": self.contact,
            "summary": self.summary,
            "education": self.education,
            "experience": [
                {
                    "title": entry.title,
                    "company": entry.company,
                    "dates": entry.dates,
                    "location": entry.location,
                    "bullets": entry.bullets,
                }
                for entry in self.experience
            ],
            "skills": self.skills,
            "projects": self.projects,
            "certifications": self.certifications,
        }


SECTION_ALIASES: Dict[str, set[str]] = {
    "summary": {"summary", "professional summary", "profile", "about", "overview"},
    "experience": {
        "experience",
        "work experience",
        "professional experience",
        "career experience",
        "experience highlights",
    },
    "education": {"education", "academic history", "academics", "education & training"},
    "skills": {"skills", "core skills", "technical skills", "competencies"},
    "projects": {"projects", "selected projects", "project experience"},
    "certifications": {"certifications", "licenses", "training & certifications"},
}


def build_structured_resume_data(resume_text: str) -> ResumeStructuredData:
    cleaned = (resume_text or "").strip()
    if not cleaned:
        return ResumeStructuredData(
            name="Resume Genius Candidate",
            contact="",
            summary="",
            education=[],
            experience=[],
            skills=[],
            projects=[],
            certifications=[],
        )

    raw_lines = resume_text.splitlines()
    dense_lines = [line.strip() for line in raw_lines if line.strip()]
    name = dense_lines[0] if dense_lines else "Resume Genius Candidate"
    contact_line = _extract_contact_line(dense_lines)
    sections = _split_into_sections(raw_lines)

    summary_block = sections.get("summary") or dense_lines[:4]
    summary = _collapse_lines(summary_block) or (
        "Results-driven professional ready to deliver measurable impact."
    )

    education_lines = [line for line in sections.get("education", []) if line.strip()]
    if not education_lines:
        education_lines = [
            line
            for line in dense_lines
            if re.search(r"(university|college|b\.?s\.|m\.?s\.|diploma)", line, re.IGNORECASE)
        ]
    if not education_lines:
        education_lines = ["Education details available upon request."]

    skills = _extract_skills(sections.get("skills"), dense_lines)
    projects = [line.strip() for line in sections.get("projects", []) if line.strip()]
    certifications = [
        line.strip() for line in sections.get("certifications", []) if line.strip()
    ]
    experience_entries = _build_experience_entries(sections.get("experience"))
    if not experience_entries:
        placeholder_bullets = [
            "Delivered cross-functional initiatives that exceeded stakeholder expectations.",
            "Collaborated with teams to streamline workflows and improve quality.",
        ]
        experience_entries = [
            ResumeEntry(
                title="Professional Experience",
                company="Confidential Company",
                dates="Present",
                location="Remote",
                bullets=placeholder_bullets,
            )
        ]

    return ResumeStructuredData(
        name=name,
        contact=contact_line,
        summary=summary,
        education=education_lines,
        experience=experience_entries,
        skills=skills,
        projects=projects,
        certifications=certifications,
    )


def _split_into_sections(raw_lines: List[str]) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = {key: [] for key in SECTION_ALIASES.keys()}
    current_section = "summary"
    for raw_line in raw_lines:
        stripped = raw_line.strip()
        canonical = _match_section(stripped)
        if canonical:
            current_section = canonical
            continue
        sections.setdefault(current_section, []).append(stripped)
    return sections


def _match_section(line: str) -> Optional[str]:
    if not line:
        return None
    normalized = re.sub(r"[^a-z0-9 ]", " ", line.lower())
    normalized = re.sub(r"\s+", " ", normalized).strip()
    for canonical, aliases in SECTION_ALIASES.items():
        if normalized in aliases:
            return canonical
    if line.isupper() and len(line.split()) <= 4:
        simplified = normalized
        for canonical, aliases in SECTION_ALIASES.items():
            if simplified in aliases:
                return canonical
    return None


def _collapse_lines(lines: List[str]) -> str:
    collapsed = " ".join(line.strip() for line in lines if line.strip())
    return re.sub(r"\s+", " ", collapsed).strip()


def _extract_contact_line(lines: List[str]) -> str:
    for candidate in lines[1:4]:
        if "@" in candidate or re.search(r"\d", candidate):
            return candidate
    return ", ".join(filter(None, lines[1:3])) if len(lines) > 2 else ""


def _extract_skills(section_lines: Optional[List[str]], dense_lines: List[str]) -> List[str]:
    candidates: List[str] = []
    source = section_lines or []
    for line in source:
        parts = re.split(r"[,;|]", line)
        for part in parts:
            cleaned = part.strip(" -*•\t")
            if cleaned:
                candidates.append(cleaned)
    if not candidates:
        sample_block = " ".join(dense_lines[:12])
        tokens = re.findall(r"[A-Za-z0-9+#/.]+", sample_block)
        seen: set[str] = set()
        for token in tokens:
            lowered = token.lower()
            if len(token) <= 2 or lowered in {"the", "and", "for"}:
                continue
            if lowered not in seen:
                seen.add(lowered)
                candidates.append(token)
    unique: List[str] = []
    seen_tokens: set[str] = set()
    for skill in candidates:
        lowered = skill.lower()
        if lowered not in seen_tokens:
            seen_tokens.add(lowered)
            unique.append(skill)
    if not unique:
        unique = ["Leadership", "Collaboration", "Problem Solving"]
    return unique[:15]


def _build_experience_entries(section_lines: Optional[List[str]]) -> List[ResumeEntry]:
    if not section_lines:
        return []
    entries: List[ResumeEntry] = []
    chunk: List[str] = []
    for line in section_lines:
        stripped = line.strip()
        if not stripped:
            if chunk:
                entries.append(_chunk_to_entry(chunk))
                chunk = []
            continue
        chunk.append(stripped)
    if chunk:
        entries.append(_chunk_to_entry(chunk))
    return [entry for entry in entries if entry]


def _chunk_to_entry(lines: List[str]) -> ResumeEntry:
    if not lines:
        return ResumeEntry("Role", "Company", "Present", "Remote", [])

    title = lines[0]
    company = ""
    dates = ""
    location = ""
    bullets: List[str] = []

    for line in lines[1:]:
        if not company and _looks_like_company(line):
            company = line
            continue
        if not dates and _looks_like_dates(line):
            dates = line
            continue
        if not location and _looks_like_location(line):
            location = line
            continue
        cleaned = line.lstrip("-*• ").strip()
        if cleaned:
            bullets.append(cleaned)

    if not bullets and len(lines) > 1:
        bullets = [line.strip() for line in lines[1:] if line.strip()]

    if not bullets:
        bullets = ["Led day-to-day responsibilities with accountability and rigor."]

    return ResumeEntry(
        title=title,
        company=company or "Confidential Company",
        dates=dates or "Present",
        location=location or "Remote",
        bullets=bullets,
    )


def _looks_like_company(line: str) -> bool:
    return bool(re.search(r"(LLC|Inc\.|Corporation|Company|Studio|Agency)", line)) or len(line.split()) <= 5


def _looks_like_dates(line: str) -> bool:
    return bool(re.search(r"(19|20)\d{2}|present", line.lower()))


def _looks_like_location(line: str) -> bool:
    if "," in line:
        return True
    return any(token in line.lower() for token in {"remote", "hybrid", "onsite"})
