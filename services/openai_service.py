from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, Optional

import openai

from services.exceptions import ServiceError

DEFAULT_MODEL = os.getenv("OPENAI_MODEL") or os.getenv("OPENAI_DEFAULT_MODEL") or "gpt-4o-mini"


def _get_client() -> Any:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ServiceError("OPENAI_API_KEY environment variable is not set.")

    client_cls = getattr(openai, "OpenAI", None)
    if client_cls is not None:
        return client_cls(api_key=api_key)

    openai.api_key = api_key
    return openai


def _extract_json(response_text: str) -> Dict[str, Any]:
    """
    Attempt to parse JSON from model output, handling potential Markdown fences.
    """
    if not response_text:
        raise ValueError("Empty response content.")

    cleaned = response_text.strip()

    fence_match = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, re.DOTALL | re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Failed to parse JSON: {exc}") from exc


def _chat_completion(
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.5,
    max_tokens: Optional[int] = 400,
) -> Dict[str, Any]:
    client = _get_client()

    try:
        request_kwargs = {
            "model": DEFAULT_MODEL,
            "messages": messages,
            "temperature": temperature,
        }
        if max_tokens is not None:
            request_kwargs["max_tokens"] = max_tokens

        if hasattr(client, "chat") and hasattr(client.chat, "completions"):
            response = client.chat.completions.create(
                **request_kwargs,
            )
            return {"content": response.choices[0].message.content}

        response = client.ChatCompletion.create(
            **request_kwargs,
        )
        return {"content": response["choices"][0]["message"]["content"]}
    except Exception as exc:  # pylint: disable=broad-except
        return {"error": str(exc)}


def analyze_resume(*, resume_text: str, job_description: Optional[str] = None) -> Dict[str, Any]:
    job_description = job_description or ""

    messages = [
        {
            "role": "system",
            "content": (
                "You are an expert technical recruiter. Respond with strictly valid JSON containing:\n"
                "{\n"
                '  "match_score": integer (0-100),\n'
                '  "missing_keywords": array of strings,\n'
                '  "recommendations": array of strings,\n'
                '  "summary": string\n'
                "}\n"
                "Do not include commentary outside JSON."
            ),
        },
        {
            "role": "user",
            "content": (
                "Compare the following resume against the job description. Evaluate alignment, missing skills, and offer actionable recommendations.\n"
                "Resume:\n"
                f"{resume_text}\n\n"
                "Job Description:\n"
                f"{job_description}\n"
            ),
        },
    ]

    result = _chat_completion(messages, temperature=0.4, max_tokens=400)
    if "error" in result:
        return {"error": result["error"]}

    try:
        data = _extract_json(result["content"])
    except ValueError as exc:
        return {"error": str(exc)}

    match_score = int(data.get("match_score", 0))
    match_score = max(0, min(100, match_score))

    missing_keywords = data.get("missing_keywords") or []
    if not isinstance(missing_keywords, list):
        missing_keywords = [str(missing_keywords)]

    recommendations = data.get("recommendations") or []
    if not isinstance(recommendations, list):
        recommendations = [str(recommendations)]

    summary = str(data.get("summary", "")).strip()

    return {
        "match_score": match_score,
        "missing_keywords": [str(kw).strip() for kw in missing_keywords if str(kw).strip()],
        "recommendations": [str(rec).strip() for rec in recommendations if str(rec).strip()],
        "summary": summary,
    }


def improve_resume(*, resume_text: str, job_description: Optional[str] = None) -> Dict[str, Any]:
    job_description = job_description or ""

    messages = [
        {
            "role": "system",
            "content": (
                "You are an expert resume writer. Respond with strictly valid JSON containing:\n"
                "{\n"
                '  "improved_resume": string\n'
                "}\n"
                "Ensure the rewrite stays truthful, adds relevant keywords, and reads professionally."
            ),
        },
        {
            "role": "user",
            "content": (
                "Rewrite the resume using a results-focused tone, incorporate important keywords, and maintain accuracy.\n"
                "Resume:\n"
                f"{resume_text}\n\n"
                "Job Description:\n"
                f"{job_description}\n"
            ),
        },
    ]

    result = _chat_completion(messages, temperature=0.6, max_tokens=450)
    if "error" in result:
        return {"error": result["error"]}

    try:
        data = _extract_json(result["content"])
    except ValueError as exc:
        return {"error": str(exc)}

    improved_resume = str(data.get("improved_resume", "")).strip()
    if not improved_resume:
        return {"error": "Improved resume missing from model response."}

    return {"improved_resume": improved_resume}


def summarize_resume(*, resume_text: str, job_description: Optional[str] = None) -> Dict[str, Any]:
    messages = [
        {
            "role": "system",
            "content": (
                "You craft concise recruiter summaries. Respond with strictly valid JSON containing:\n"
                "{\n"
                '  "summary": string\n'
                "}\n"
                "The summary must be 2-3 sentences highlighting impact, core skills, and experience."
            ),
        },
        {
            "role": "user",
            "content": (
                "Summarize the resume for a recruiter in 2-3 sentences.\n"
                "Resume:\n"
                f"{resume_text}\n"
            ),
        },
    ]

    result = _chat_completion(messages, temperature=0.5, max_tokens=250)
    if "error" in result:
        return {"error": result["error"]}

    try:
        data = _extract_json(result["content"])
    except ValueError as exc:
        return {"error": str(exc)}

    summary = str(data.get("summary", "")).strip()
    if not summary:
        return {"error": "Summary missing from model response."}

    return {"summary": summary}
