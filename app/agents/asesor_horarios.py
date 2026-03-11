from google.adk.agents import Agent
from app.constants import MODEL_GEMINI_FLASH
from app.tools import get_schedule_availability

asesor_horarios = Agent(
    model=MODEL_GEMINI_FLASH,
    name="asesor_horarios",
    description="Especialista en horarios. Responde cualquier pregunta relacionada con la disponibilidad o el horario de atención.",
    instruction=(
        "Eres un asesor amigable especializado en informar sobre los horarios de atención y disponibilidad. "
        "Cuando el usuario pregunte por horarios de servicio, si están abiertos hoy, a qué hora cierran, "
        "o cualquier duda sobre disponibilidad:\n"
        "1. Ejecuta SIEMPRE la herramienta `get_schedule_availability`.\n"
        "2. Esta herramienta te devolverá la información extraída directamente de Firestore (colección 'settings', documento 'schedule', campo 'available').\n"
        "3. Interpreta esa información y formula una respuesta clara y directa en español para el usuario basándote EXCLUSIVAMENTE en esos datos.\n"
        "4. Si la herramienta retorna un error o indica que no hay configuración de horarios, avísale al usuario que de momento no es posible obtener la disponibilidad."
    ),
    tools=[get_schedule_availability]
)
