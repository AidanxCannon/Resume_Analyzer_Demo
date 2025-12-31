from __future__ import annotations

import json
from textwrap import dedent
from typing import Optional

from services.resume_schema import ResumeStructuredData


def build_resume_prompt(
    resume_text: str,
    structured_data: ResumeStructuredData,
    job_description: Optional[str],
    tone: str = "Professional",
) -> str:
    print("🔥 [PROMPT BUILDER] Using Resume Writer Mode prompt")
    structured_dict = structured_data.as_dict() if structured_data else {}
    if not structured_dict or len(structured_dict) < 3:
        print("⚠️ [WARNING] Structured data appears empty — fallback to raw resume text")
    else:
        print("🧾 [PROMPT BUILDER] Structured fields detected:", len(structured_dict.keys()))

    structured_json = json.dumps(structured_dict, indent=2, ensure_ascii=False)
    system_instructions = dedent(
        """
        You are a professional resume writer hired to rewrite a candidate’s resume.
        Resume Writer Mode rules:
        1. Speak directly as the candidate and never critique, grade, or reference yourself.
        2. Output production-ready HTML with semantic <h2>, <h3>, <ul>, and <li> elements.
        3. Use bold labels for company names, italicize dates, and keep bullet points concise and impact-driven.
        4. Integrate high-impact achievements using the structured data fields exactly as provided.
        5. Align tone and keyword emphasis with the supplied job description and requested tone.
        """
    ).strip()

    prompt = (
        f"{system_instructions}\n\n"
        "[RESUME TEXT]\n"
        f"{resume_text.strip()}\n\n"
        "[STRUCTURED DATA]\n"
        f"{structured_json}\n\n"
        "[JOB DESCRIPTION]\n"
        f"{(job_description or 'N/A').strip()}\n\n"
        "[TONE]\n"
        f"{tone.strip()}"
    )
    return prompt
