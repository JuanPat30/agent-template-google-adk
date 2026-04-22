from typing import Any, Dict

from google.adk.tools.tool_context import ToolContext
from google.cloud import firestore

from app.config import settings


def get_schedule_availability(tool_context: ToolContext) -> Dict[str, Any]:
    """Fetch a Firestore document and return its contents.

    Reads from the collection/document configured in .env
    (FIRESTORE_COLLECTION, FIRESTORE_DOCUMENT, FIRESTORE_DATABASE).

    Args:
        tool_context: ADK tool context (carries session state; unused for auth).

    Returns:
        {"result": <document_data>} on success, or
        {"status": "error", "error_message": "..."} on failure.
    """
    print(
        f"--- Tool: get_schedule_availability — "
        f"{settings.firestore_collection}/{settings.firestore_document} ---"
    )
    try:
        db = firestore.Client(database=settings.firestore_database)
        doc_ref = (
            db.collection(settings.firestore_collection)
            .document(settings.firestore_document)
        )
        doc = doc_ref.get()

        if not doc.exists:
            return {
                "result": None,
                "message": (
                    f"Document '{settings.firestore_document}' not found in "
                    f"collection '{settings.firestore_collection}'."
                ),
            }

        return {"result": doc.to_dict()}

    except Exception as exc:
        error_msg = f"Firestore error: {exc}"
        print(f"--- Tool: {error_msg} ---")
        return {"status": "error", "error_message": error_msg}
