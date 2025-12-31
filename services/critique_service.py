from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from bson import ObjectId
from pymongo.errors import PyMongoError

from services.mongo import get_collection


COLLECTION_NAME = "critiques"


def _as_object_id(identifier: str) -> Optional[ObjectId]:
    try:
        return ObjectId(identifier)
    except Exception:
        return None


def store_critique(
    user_id: str,
    payload: Dict[str, Any],
    *,
    job_title: Optional[str] = None,
    resume_text: Optional[str] = None,
    job_description: Optional[str] = None,
    resume_id: Optional[str] = None,
) -> Optional[str]:
    collection = get_collection(COLLECTION_NAME)
    if collection is None:
        return None

    now = datetime.now(timezone.utc)
    match_score = payload.get("match_score") or payload.get("matchScore")
    missing_keywords = payload.get("missing_keywords") or payload.get("missingKeywords") or []
    recommendations = payload.get("recommendations") or payload.get("recommended_focus") or []
    summary = payload.get("summary")
    derived_job_title = job_title or payload.get("job_title") or payload.get("jobTitle")

    document = {
        "user_id": user_id,
        "created_at": now,
        "updated_at": now,
        "job_title": derived_job_title,
        "resume_id": resume_id,
        "resume_text": resume_text,
        "job_description": job_description,
        "match_score": match_score,
        "missing_keywords": missing_keywords,
        "recommendations": recommendations,
        "summary": summary,
        "payload": payload,
    }
    try:
        inserted = collection.insert_one(document)
        return str(inserted.inserted_id)
    except PyMongoError:
        return None


def list_critiques(user_id: str) -> list[Dict[str, Any]]:
    collection = get_collection(COLLECTION_NAME)
    if collection is None:
        return []
    try:
        data = list(collection.find({"user_id": user_id}).sort("updated_at", -1))
    except PyMongoError:
        return []

    result: list[Dict[str, Any]] = []
    for doc in data:
        payload = doc.get("payload") or {}
        created_at = doc.get("created_at")
        updated_at = doc.get("updated_at")
        job_title = doc.get("custom_title") or doc.get("job_title") or payload.get("job_title") or payload.get("jobTitle")
        result.append(
            {
                "id": str(doc.get("_id")),
                "createdAt": created_at.isoformat() if hasattr(created_at, "isoformat") else created_at,
                "updatedAt": updated_at.isoformat() if hasattr(updated_at, "isoformat") else updated_at,
                "jobTitle": job_title,
                "customTitle": doc.get("custom_title"),
                "matchScore": doc.get("match_score") or payload.get("match_score") or payload.get("matchScore"),
                "summary": doc.get("summary") or payload.get("summary"),
                "missingKeywords": doc.get("missing_keywords") or payload.get("missing_keywords") or [],
                "recommendations": doc.get("recommendations") or payload.get("recommendations") or [],
                "analysis": payload,
                "jobDescription": doc.get("job_description"),
                "resumeText": doc.get("resume_text"),
                "resumeId": doc.get("resume_id"),
            }
        )
    return result


def get_critique(user_id: str, critique_id: str) -> Optional[Dict[str, Any]]:
    collection = get_collection(COLLECTION_NAME)
    if collection is None:
        return None
    object_id = _as_object_id(critique_id)
    if object_id is None:
        return None
    try:
        doc = collection.find_one({"_id": object_id, "user_id": user_id})
    except PyMongoError:
        return None
    if not doc:
        return None
    doc["id"] = str(doc.get("_id"))
    return doc


def delete_critique(user_id: str, critique_id: str) -> bool:
    collection = get_collection(COLLECTION_NAME)
    if collection is None:
        return False
    object_id = _as_object_id(critique_id)
    if object_id is None:
        return False
    try:
        result = collection.delete_one({"_id": object_id, "user_id": user_id})
        return result.deleted_count == 1
    except PyMongoError:
        return False


def update_critique_title(user_id: str, critique_id: str, title: str) -> Optional[Dict[str, Any]]:
    collection = get_collection(COLLECTION_NAME)
    if collection is None:
        return None
    object_id = _as_object_id(critique_id)
    if object_id is None:
        return None
    now = datetime.now(timezone.utc)
    try:
        result = collection.find_one_and_update(
            {"_id": object_id, "user_id": user_id},
            {
                "$set": {
                    "custom_title": title,
                    "job_title": title,
                    "updated_at": now,
                }
            },
            return_document=True,
        )
    except PyMongoError:
        return None
    if not result:
        return None
    result["id"] = str(result.get("_id"))
    return result


def update_critique_analysis(
    user_id: str,
    critique_id: str,
    payload: Dict[str, Any],
    *,
    resume_text: Optional[str] = None,
    job_description: Optional[str] = None,
) -> bool:
    collection = get_collection(COLLECTION_NAME)
    if collection is None:
        return False
    object_id = _as_object_id(critique_id)
    if object_id is None:
        return False
    match_score = payload.get("match_score") or payload.get("matchScore")
    missing_keywords = payload.get("missing_keywords") or payload.get("missingKeywords") or []
    recommendations = payload.get("recommendations") or payload.get("recommended_focus") or []
    summary = payload.get("summary")
    now = datetime.now(timezone.utc)
    updates: Dict[str, Any] = {
        "payload": payload,
        "match_score": match_score,
        "missing_keywords": missing_keywords,
        "recommendations": recommendations,
        "summary": summary,
        "updated_at": now,
    }
    if resume_text is not None:
        updates["resume_text"] = resume_text
    if job_description is not None:
        updates["job_description"] = job_description
    try:
        result = collection.update_one(
            {"_id": object_id, "user_id": user_id},
            {"$set": updates},
        )
        return result.matched_count == 1
    except PyMongoError:
        return False
