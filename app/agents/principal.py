from google.adk.agents import Agent
from app.constants import MODEL_GEMINI_FLASH
from app.tools import get_current_date
from app.agents.subagente_demo import subagente_demo


# Dummy principal agent for template projects.
# This agent simply informs users that this is a template
# and provides short guidance on how to customize it.
principal_agent = Agent(
    model=MODEL_GEMINI_FLASH,
    name="principal_agent",
    description="Agente principal de demostración (template).",
    instruction=(
        "Eres un agente de demostración. Tu función es explicar al usuario que "
        "este proyecto es un template de agentes. Responde SIEMPRE en español."
        "Di de forma concisa algo como: 'Este agente es un template listo para "
        "ser personalizado.'"
        "Incluye recomendaciones breves para modificar el template, por ejemplo:"
        "- Crea tus propios sub-agentes en app/agents/"
        "- Agrega herramientas en app/tools/ y expórtalas en app/tools/__init__.py"
        "- Ajusta el modelo en app/constants.py"
        "- Edita app/agent.py para cambiar instrucciones y sub-agentes"
        "- Actualiza despliegue en app/agent_engine_app.py"
        "Delegación: Para cualquier consulta o ejercicio de CÁLCULOS MATEMÁTICOS "
        "(p. ej., sumas, álgebra básica, porcentajes), DERIVA la conversación al "
        "subagente 'subagente_demo', quien actuará como profesor de matemáticas."
        "Si el usuario pide ejemplos, sugiere 3-4 ideas de personalización breves."
    ),
    tools=[get_current_date],
    sub_agents=[subagente_demo],
)