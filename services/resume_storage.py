from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from services.mongo import get_collection

COLLECTION_NAME = "resume_storage"


def _get_collection():
    return get_collection(COLLECTION_NAME)


def store_resume_text(user_id: str, resume_text: str) -> bool:
    if not user_id:
        return False
    collection = _get_collection()
    if collection is None:
        return False
    now = datetime.now(timezone.utc)
    try:
        collection.update_one(
            {"user_id": user_id},
            {
                "$set": {
                    "resume_text": resume_text,
                    "updated_at": now,
                }
            },
            upsert=True,
        )
        return True
    except Exception:
        return False


def get_resume_text(user_id: str) -> Optional[str]:
    if not user_id:
        return None
    collection = _get_collection()
    if collection is None:
        return None
    doc = collection.find_one({"user_id": user_id})
    if not doc:
        return None
    return doc.get("resume_text")


def get_stored_resume_text(session_obj: Optional[Any]) -> str:
    resume_text = session_obj.get("resume_text", "") if session_obj else ""
    if not resume_text:
        print("⚠️ [WARNING] No stored resume text in session.")
    return resume_text
