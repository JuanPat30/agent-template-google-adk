from google.adk.agents import Agent
from app.constants import MODEL_GEMINI_FLASH
from app.config import settings
from app.tools import get_schedule_availability

# ──────────────────────────────────────────────────────────────────────────────
# TEMPLATE NOTE — Firestore Document Connector Agent
#
# This agent demonstrates the Firestore read pattern. Configure the target
# collection and document via .env (FIRESTORE_COLLECTION, FIRESTORE_DOCUMENT).
# The tool fetches the full document and the agent interprets its contents.
# ──────────────────────────────────────────────────────────────────────────────

asesor_horarios = Agent(
    model=MODEL_GEMINI_FLASH,
    name="asesor_horarios",
    description=(
        "Firestore document connector. Retrieves and interprets structured documents "
        "stored in Firestore (e.g. configuration, schedules, availability)."
    ),
    instruction=(
        "[TEMPLATE — Firestore Connector]\n"
        "You are a document lookup specialist with access to Firestore. "
        "Your role is to retrieve configuration or operational data stored as documents "
        "and present it clearly to the user.\n\n"

        f"TARGET: collection '{settings.firestore_collection}', "
        f"document '{settings.firestore_document}' "
        f"(database: '{settings.firestore_database}')\n\n"

        "OPERATING RULES:\n"
        "1. When the user requests information that could be in the document, "
        "   call `get_schedule_availability` immediately.\n"
        "2. Interpret the returned data and respond in a clear, structured way.\n"
        "3. Do not guess or fabricate values — only use what the tool returns.\n"
        "4. If the document does not exist or the tool returns an error, "
        "   inform the user and suggest checking the Firestore configuration."
    ),
    tools=[get_schedule_availability],
)
