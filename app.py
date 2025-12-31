import logging
import atexit

from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from models.db import init_db
from routes.analyze import analyze_bp, analyze_resume_route
from routes.auth import auth_bp
from routes.generate_resume import generate_resume_bp, generate_resume
from routes.improve import improve_bp
from routes.previews import previews_bp
from routes.critiques import critiques_bp
from routes.resume_builder import (
    resume_builder_bp,
    export_resume,
    builder_generate,
    preview_resume,
    save_version as builder_save_version,
    get_templates as builder_get_templates,
)
from routes.payments import payments_bp
from routes.summary import summary_bp
from routes.upload import upload_bp
from services.mongo import init_mongo, close_mongo

load_dotenv()
atexit.register(close_mongo)


def create_app() -> Flask:
    app = Flask(__name__)
    # Configure CORS explicitly to satisfy browser preflight checks.
    # Using wildcards for allow_headers/methods can cause preflight failures
    # (e.g., "Request header field content-type is not allowed").
    CORS(
        app,
        resources={r"/*": {"origins": ["http://localhost:5173"]}},
        supports_credentials=True,
        allow_headers=[
            "Content-Type",
            "Authorization",
            "X-Requested-With",
        ],
        expose_headers=[
            "Content-Type",
            "Authorization",
        ],
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        vary_header=True,
    )

    mongo_db = init_mongo(app.logger)
    if mongo_db is None:
        app.logger.warning("MongoDB connection not established; persistence features disabled.")
    app.config["MONGO_DB"] = mongo_db

    app.register_blueprint(analyze_bp)
    app.register_blueprint(improve_bp)
    app.register_blueprint(summary_bp)
    app.register_blueprint(payments_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(upload_bp)
    app.register_blueprint(generate_resume_bp)
    app.register_blueprint(previews_bp)
    app.register_blueprint(critiques_bp)
    app.register_blueprint(resume_builder_bp)

    # REST aliases for new frontend endpoints
    app.add_url_rule(
        "/resume/analyze",
        "resume_analyze",
        analyze_resume_route,
        methods=["POST"],
    )
    app.add_url_rule(
        "/api/resume/analyze",
        "api_resume_analyze",
        analyze_resume_route,
        methods=["POST"],
    )
    app.add_url_rule(
        "/resume/generate",
        "resume_generate",
        generate_resume,
        methods=["POST"],
    )
    app.add_url_rule(
        "/api/resume/generate",
        "api_resume_generate",
        generate_resume,
        methods=["POST"],
    )
    app.add_url_rule(
        "/resume/export",
        "resume_export",
        export_resume,
        methods=["POST"],
    )
    app.add_url_rule(
        "/api/resume/export",
        "api_resume_export",
        export_resume,
        methods=["POST"],
    )
    app.add_url_rule(
        "/resume/preview",
        "resume_preview",
        preview_resume,
        methods=["POST"],
    )
    app.add_url_rule(
        "/api/resume/preview",
        "api_resume_preview",
        preview_resume,
        methods=["POST"],
    )
    app.add_url_rule(
        "/resume/builder/generate",
        "resume_builder_generate",
        builder_generate,
        methods=["POST"],
    )
    app.add_url_rule(
        "/api/resume/builder/generate",
        "api_resume_builder_generate",
        builder_generate,
        methods=["POST"],
    )

    app.add_url_rule(
        "/api/generate",
        "api_generate",
        generate_resume,
        methods=["POST"],
    )
    app.add_url_rule(
        "/resume/save",
        "resume_save",
        builder_save_version,
        methods=["POST"],
    )
    app.add_url_rule(
        "/api/resume/save",
        "api_resume_save",
        builder_save_version,
        methods=["POST"],
    )
    app.add_url_rule(
        "/resume/templates",
        "resume_templates",
        builder_get_templates,
        methods=["GET"],
    )
    app.add_url_rule(
        "/api/resume/templates",
        "api_resume_templates",
        builder_get_templates,
        methods=["GET"],
    )

    @app.route("/", methods=["GET"])
    def root():
        return jsonify(
            {
                "message": "Resume Genius API active",
                "routes": ["/", "/health", "/analyze", "/improve", "/summary"],
            }
        ), 200

    @app.route("/health", methods=["GET"])
    def health_check():
        return jsonify({"status": "ok"}), 200

    configure_error_handlers(app)
    init_db()

    return app


def configure_error_handlers(app: Flask) -> None:
    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException):
        response = {
            "error": {
                "code": error.code,
                "name": error.name,
                "message": error.description,
            }
        }
        return jsonify(response), error.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(error: Exception):
        app.logger.exception("Unhandled exception: %s", error)
        response = {
            "error": {
                "code": 500,
                "name": "Internal Server Error",
                "message": "An unexpected error occurred. Please try again later.",
            }
        }
        return jsonify(response), 500


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    application = create_app()
    application.run(host="0.0.0.0", port=5000)
