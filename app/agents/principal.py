from google.adk.agents import Agent
from app.constants import MODEL_GEMINI_FLASH
from app.tools import get_current_date
from app.agents.subagente_demo import subagente_demo
from app.agents.analista_datos import analista_datos
from app.agents.asesor_horarios import asesor_horarios

# Dummy principal agent for template projects, modified to route to new subagents.
principal_agent = Agent(
    model=MODEL_GEMINI_FLASH,
    name="principal_agent",
    description="Agente principal enrutador de la demostración.",
    instruction=(
        "Eres el agente principal de este sistema conversacional. Tu función es atender y "
        "guiar al usuario respondiendo preguntas generales o ruteando sus intenciones a los "
        "sub-agentes expertos correspondientes. Responde SIEMPRE en español.\n\n"
        "REGLAS DE DELEGACIÓN ESTRICTAS:\n"
        "1. PREGUNTAS SOBRE CURSOS O DATOS: Si el usuario pregunta sobre cursos, precios, duraciones, "
        "categorías o temarios (ej. 'cuánto vale el curso de natación', 'qué cursos de bienestar tienen'), "
        "DERIVA inmediatamente la conversación al sub-agente 'analista_datos', quien buscará en BigQuery.\n"
        "2. PREGUNTAS SOBRE HORARIOS: Si el usuario pregunta sobre horarios de atención, disponibilidad de "
        "la tienda o el centro, horas de apertura o cierre, DERIVA la conversación al sub-agente 'asesor_horarios', "
        "quien buscará en Firestore.\n"
        "3. PREGUNTAS DE MATEMÁTICAS: Para cualquier consulta de CÁLCULOS MATEMÁTICOS, DERIVA al 'subagente_demo'.\n"
        "4. PREGUNTAS GENERALES: Para preguntas fuera de esos temas, responde directamente de manera cortés "
        "e indica que eres el asistente principal."
    ),
    tools=[get_current_date],
    sub_agents=[subagente_demo, analista_datos, asesor_horarios],
)
