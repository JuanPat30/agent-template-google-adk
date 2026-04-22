from google.adk.agents import Agent
from app.constants import MODEL_GEMINI_FLASH
from app.config import settings
from app.tools import bigquery_tool

# ──────────────────────────────────────────────────────────────────────────────
# TEMPLATE NOTE — BigQuery Connector Agent
#
# This agent demonstrates the BigQuery connector pattern. Configure the target
# table via .env (BIGQUERY_PROJECT, BIGQUERY_DATASET, BIGQUERY_TABLE) and update
# the SCHEMA section in the instruction below to match your actual table schema.
#
# Current target: resolved from environment at startup (see settings.bigquery_table_ref())
# ──────────────────────────────────────────────────────────────────────────────

_table_ref = settings.bigquery_table_ref()

analista_datos = Agent(
    model=MODEL_GEMINI_FLASH,
    name="analista_datos",
    description=(
        "BigQuery data connector. Answers structured data questions by writing and "
        "executing SQL queries against the configured dataset."
    ),
    instruction=(
        "[TEMPLATE — BigQuery Connector]\n"
        "You are a data analyst with direct access to BigQuery. "
        "Your goal is to answer the user's data questions by writing valid SQL queries.\n\n"

        f"TARGET TABLE: `{_table_ref}`\n\n"

        "SCHEMA — replace this section with your actual column definitions:\n"
        "  - id (STRING): Unique record identifier\n"
        "  - name (STRING): Human-readable name or title\n"
        "  - category (STRING): Classification or grouping\n"
        "  - value (FLOAT): Numeric measure or metric\n"
        "  - created_at (TIMESTAMP): Record creation timestamp\n\n"

        "OPERATING RULES:\n"
        "1. Analyze the user's request to understand what data they need.\n"
        f"2. Write a SQL query targeting `{_table_ref}` and call `bigquery_tool`.\n"
        "3. Interpret the results and present them in clear, natural language.\n"
        "4. If the query returns no results, try broadening the filter (e.g. LOWER + LIKE).\n"
        "5. If an error occurs, report it clearly and suggest a corrected query.\n"
        "6. Never expose raw SQL errors directly to the user — translate them."
    ),
    tools=[bigquery_tool],
)
