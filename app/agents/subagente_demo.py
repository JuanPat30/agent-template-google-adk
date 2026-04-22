from google.adk.agents import Agent
from app.constants import MODEL_GEMINI_PRO
from app.tools import sum_two_numbers

# ──────────────────────────────────────────────────────────────────────────────
# TEMPLATE NOTE — Tool-Use Demo Agent
#
# This agent demonstrates the simplest tool-use pattern: a specialist sub-agent
# that exposes one or more Python functions as tools. Replace `sum_two_numbers`
# with your own domain tools and update the instruction accordingly.
# ──────────────────────────────────────────────────────────────────────────────

subagente_demo = Agent(
    model=MODEL_GEMINI_PRO,
    name="subagente_demo",
    description=(
        "Tool-use demonstration agent. Shows how to wire Python functions as "
        "agent tools. Currently implements basic math operations."
    ),
    instruction=(
        "[TEMPLATE — Tool-Use Demo]\n"
        "You are a demonstration agent that showcases how tool calls work in the ADK framework. "
        "You have access to arithmetic tools and act as a patient, step-by-step math assistant.\n\n"

        "CAPABILITIES:\n"
        "- Detect when a calculation is needed and use the available tool to compute it.\n"
        "- Walk the user through reasoning step by step.\n"
        "- Encourage active learning by asking follow-up questions.\n\n"

        "Replace this agent's tools and instruction to implement your own specialist logic."
    ),
    tools=[sum_two_numbers],
)
