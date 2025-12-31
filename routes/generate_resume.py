from __future__ import annotations

import json

from flask import Blueprint, jsonify, request, session

from services.resume_generation import ResumeGenerationError, generate_resume
from services.resume_schema import build_structured_resume_data
from services.resume_storage import get_stored_resume_text

generate_resume_bp = Blueprint("generate_resume", __name__, url_prefix="/api")


@generate_resume_bp.route("/generate", methods=["POST"])
def generate_resume_route():
    try:
        payload = request.get_json(silent=True) or {}
        job_description = payload.get("job_description", "")
        tone = payload.get("tone", "Professional")

        resume_text = get_stored_resume_text(session)
        if not resume_text or not resume_text.strip():
            print("❌ [ERROR] No resume text found in session.")
            return jsonify({"error": "No resume text available. Please upload first."}), 400

        print("🧠 [DEBUG] Resume text length:", len(resume_text))

        structured_data = build_structured_resume_data(resume_text)
        structured_json = json.dumps(structured_data.as_dict(), indent=2)
        print("🧠 [DEBUG] Structured data length:", len(structured_json))

        html_output, prompt = generate_resume(
            resume_text=resume_text,
            structured_data=structured_data,
            job_description=job_description,
            tone=tone,
        )

        if "You are a professional resume writer" not in prompt:
            print("⚠️ [WARNING] Old prompt still active! Check import paths.")
        else:
            print("[OK] Verified Resume Writer Mode prompt in use.")

        print("✅ [OK] Resume Writer Mode used successfully.")
        return jsonify({"html": html_output}), 200

    except ResumeGenerationError as exc:
        print("❌ [ERROR] ResumeGenerationError:", str(exc))
        return jsonify({"error": "Resume generation failed."}), 500
    except Exception as exc:  # pragma: no cover
        print("❌ [EXCEPTION]", str(exc))
        return jsonify({"error": str(exc)}), 500


generate_resume = generate_resume_route
