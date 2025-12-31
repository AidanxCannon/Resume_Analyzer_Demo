from typing import Optional

from flask import Blueprint, current_app, jsonify, request, g

from services.resume_generation import (
    ResumeGenerationError,
    create_exports,
    generate_resume_markdown,
    get_style_presets_metadata,
    get_template_metadata,
    assess_resume_quality,
    render_html,
)
from services.resume_pipeline import (
    compose_resume_text,
    decode_uploaded_resume,
    extract_text_from_file_bytes,
)
from services.resume_templates import AVAILABLE_FONTS, AVAILABLE_TONES, get_template
from services.mongo import get_collection
from services.resume_storage import get_resume_text, store_resume_text
from utils.auth import jwt_required

resume_builder_bp = Blueprint("resume_builder", __name__, url_prefix="/builder")


@resume_builder_bp.get("/templates")
@jwt_required
def get_templates():
    metadata = get_template_metadata()
    metadata["fonts"] = AVAILABLE_FONTS
    metadata["tones"] = AVAILABLE_TONES
    return jsonify(metadata), 200


@resume_builder_bp.get("/style-presets")
@jwt_required
def get_style_presets():
    presets = get_style_presets_metadata()
    return jsonify({"stylePresets": presets}), 200


@resume_builder_bp.post("/preview")
@jwt_required
def preview_resume():
    payload = request.get_json(silent=True) or {}
    resume_markdown = payload.get("markdown") or ""
    user_info = payload.get("userInfo") or {}
    job_title = payload.get("jobTitle")
    template_key = payload.get("templateKey")
    template = get_template(template_key) if template_key else None
    accent_color = payload.get("accentColor") or (template.accent if template else "#3b82f6")
    layout = payload.get("layout") or (template.layout if template else "two_column")

    html = render_html(
        resume_markdown,
        user_info,
        job_title=job_title,
        template_key=template.key if template else None,
        accent_color=accent_color,
        layout=layout,
    )
    tone_preview = (
        payload.get("tone_mode")
        or payload.get("toneMode")
        or payload.get("tone")
        or "Corporate Professional"
    )
    quality_report = assess_resume_quality(
        resume_markdown,
        user_info,
        tone=tone_preview,
    )
    exportable = quality_report.get("overall_score", 0) >= 80
    return jsonify({"html": html, "qualityReport": quality_report, "exportable": exportable}), 200


@resume_builder_bp.post("/generate")
@jwt_required
def builder_generate():
    payload = request.get_json(silent=True) or {}
    results = payload.get("analysis") or {}
    user_info = payload.get("userInfo") or {}
    job_description = payload.get("jobDescription")
    resume_text = payload.get("resumeText")
    resume_file_base64 = payload.get("resume_file_base64") or payload.get("resumeFileBase64")
    resume_file_name = payload.get("resume_file_name") or payload.get("resumeFileName")
    resume_file_bytes: Optional[bytes] = None
    resume_file_type: Optional[str] = None
    if resume_file_base64:
        resume_file_bytes, resume_file_type = decode_uploaded_resume(resume_file_base64, resume_file_name)
        parsed_file_text = extract_text_from_file_bytes(resume_file_bytes, resume_file_type)
    else:
        parsed_file_text = None
    tone_mode = (
        payload.get("tone_mode")
        or payload.get("toneMode")
        or payload.get("tone")
        or "Corporate Professional"
    )
    style_key = (
        payload.get("style_key")
        or payload.get("styleKey")
        or "modern"
    )
    user_id = g.get("current_user_id")
    stored_resume = get_resume_text(user_id) if user_id else None
    combined_resume_text = compose_resume_text(resume_text or stored_resume or "", parsed_file_text)
    if not combined_resume_text.strip():
        return jsonify({"error": "Resume text missing or not yet processed. Please upload again."}), 400

    try:
        bundle = generate_resume_markdown(
            results,
            user_info,
            tone=tone_mode,
            original_resume=combined_resume_text,
            job_description=job_description,
            resume_file_bytes=resume_file_bytes,
            resume_file_type=resume_file_type,
            style_key=style_key,
        )
        if user_id:
            store_resume_text(user_id, combined_resume_text)
            current_app.logger.debug("DEBUG: Resume text snippet: %s", combined_resume_text[:500])
    except ResumeGenerationError as exc:
        return jsonify({"error": str(exc)}), 400

    markdown = bundle.markdown
    template_key = payload.get("templateKey") or bundle.template_key
    template = get_template(template_key)
    accent_color = payload.get("accentColor") or template.accent
    layout = payload.get("layout") or template.layout

    html = render_html(
        markdown,
        user_info,
        job_title=results.get("jobTitle"),
        template_key=template.key,
        accent_color=accent_color,
        layout=layout,
        rate_indicator=bundle.rate_indicator,
    )
    quality_report = bundle.quality_report
    exportable = quality_report.get("overall_score", 0) >= 80
    return jsonify(
        {
            "markdown": markdown,
            "html": html,
            "templateKey": template.key,
            "layoutMetadata": bundle.layout_metadata,
            "selfCheck": bundle.self_check,
            "improvementScore": bundle.improvement_score,
            "rateIndicator": bundle.rate_indicator,
            "beforeAfter": bundle.before_after,
            "structuredResume": bundle.structured_resume,
            "qualityReport": quality_report,
            "exportable": exportable,
            "designMetadata": bundle.design_metadata,
        }
    ), 200


@resume_builder_bp.post("/export")
@jwt_required
def export_resume():
    payload = request.get_json(silent=True) or {}
    resume_markdown = payload.get("markdown") or ""
    user_info = payload.get("userInfo") or {}
    job_title = payload.get("jobTitle")
    template_key = payload.get("templateKey")
    template = get_template(template_key) if template_key else None
    accent_color = payload.get("accentColor") or (template.accent if template else "#3b82f6")
    layout = payload.get("layout") or (template.layout if template else "two_column")
    tone = (
        payload.get("tone_mode")
        or payload.get("toneMode")
        or payload.get("tone")
        or "Corporate Professional"
    )

    quality_report = assess_resume_quality(resume_markdown, user_info, tone=tone)
    if quality_report.get("overall_score", 0) < 80:
        return jsonify(
            {
                "error": "Resume quality score is below 80%. Refine the draft before exporting.",
                "qualityReport": quality_report,
                "exportable": False,
            }
        ), 422

    zip_b64, docx_b64, pdf_b64, html_b64 = create_exports(
        resume_markdown,
        user_info,
        job_title=job_title,
        template_key=template.key if template else None,
        accent_color=accent_color,
        layout=layout,
        quality_report=quality_report,
    )
    return jsonify(
        {
            "zip_base64": zip_b64,
            "docx_base64": docx_b64,
            "pdf_base64": pdf_b64,
            "html_base64": html_b64,
            "qualityReport": quality_report,
            "exportable": True,
        }
    ), 200


@resume_builder_bp.post("/save")
@jwt_required
def save_version():
    payload = request.get_json(silent=True) or {}
    resume_markdown = payload.get("markdown") or ""
    user_info = payload.get("userInfo") or {}
    job_title = payload.get("jobTitle")
    template_key = payload.get("templateKey")
    template = get_template(template_key) if template_key else None
    accent_color = payload.get("accentColor") or (template.accent if template else "#3b82f6")
    layout = payload.get("layout") or (template.layout if template else "two_column")

    collection = get_collection("resume_versions")
    user_id = g.get("current_user_id")
    if collection is None or user_id is None:
        return jsonify({"error": "Unable to persist version"}), 503

    document = {
        "user_id": str(user_id),
        "markdown": resume_markdown,
        "user_info": user_info,
        "job_title": job_title,
        "accent_color": accent_color,
        "layout": layout,
        "template_key": template.key if template else None,
        "design_metadata": payload.get("designMetadata"),
    }
    inserted = collection.insert_one(document)
    return jsonify({"success": True, "id": str(inserted.inserted_id)}), 201
