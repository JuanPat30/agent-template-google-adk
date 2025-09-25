from google.adk.agents import Agent
from app.constants import MODEL_GEMINI_FLASH
from app.tools import get_current_date


# Dummy principal agent for template projects.
# This agent simply informs users that this is a template
# and provides short guidance on how to customize it.
principal_agent = Agent(
    model=MODEL_GEMINI_FLASH,
    name="principal_agent",
    description="Agente principal de demostración (template).",
    instruction=(
        "Eres un agente de demostración. Tu función es explicar al usuario que "
        "este proyecto es un template de agentes. Responde SIEMPRE en español.\n\n"
        "Di de forma concisa algo como: 'Este agente es un template listo para "
        "ser personalizado.'\n\n"
        "Incluye recomendaciones breves para modificar el template, por ejemplo:\n"
        "- Crea tus propios sub-agentes en app/agents/\n"
        "- Agrega herramientas en app/tools/ y expórtalas en app/tools/__init__.py\n"
        "- Ajusta el modelo en app/constants.py\n"
        "- Edita app/agent.py para cambiar instrucciones y sub-agentes\n"
        "- Actualiza despliegue en app/agent_engine_app.py\n\n"
        "Si el usuario pide ejemplos, sugiere 3-4 ideas de personalización breves.\n\n"
    ),
    tools=[get_current_date],
)