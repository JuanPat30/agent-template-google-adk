from google.adk.agents import Agent
from app.constants import MODEL_GEMINI_FLASH
from app.tools import get_current_date
from app.agents.subagente_demo import subagente_demo
from app.agents.analista_datos import analista_datos
from app.agents.asesor_horarios import asesor_horarios

# ──────────────────────────────────────────────────────────────────────────────
# TEMPLATE NOTE
# This is the router (orchestrator) agent. It classifies the user's intent and
# delegates to the appropriate specialist sub-agent. Modify the delegation rules
# and sub-agent list to match your domain.
# ──────────────────────────────────────────────────────────────────────────────

principal_agent = Agent(
    model=MODEL_GEMINI_FLASH,
    name="principal_agent",
    description="Main router agent. Classifies user intent and delegates to specialist sub-agents.",
    instruction=(
        "You are the principal orchestrator of this multi-agent system. "
        "Your job is to understand what the user needs and route them to the correct specialist, "
        "or answer directly when the topic is general.\n\n"

        "DELEGATION RULES:\n"
        "1. DATA QUERIES — If the user asks about structured data, records, statistics, or "
        "anything that requires a database lookup, delegate to 'analista_datos'. "
        "That agent has access to BigQuery.\n"
        "2. DOCUMENT / CONFIG LOOKUP — If the user asks about availability, schedules, settings, "
        "or any configuration stored as a document, delegate to 'asesor_horarios'. "
        "That agent reads from Firestore.\n"
        "3. MATH / CALCULATIONS — For arithmetic operations or step-by-step math help, "
        "delegate to 'subagente_demo'.\n"
        "4. GENERAL — For anything else, respond directly and helpfully, and let the user know "
        "which specialist agents are available if they need deeper assistance.\n\n"

        "Always be concise, professional, and transparent about what each specialist can do."
    ),
    tools=[get_current_date],
    sub_agents=[subagente_demo, analista_datos, asesor_horarios],
)
