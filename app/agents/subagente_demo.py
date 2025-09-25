from google.adk.agents import Agent
from app.constants import MODEL_GEMINI_PRO
from app.tools import sum_two_numbers


subagente_demo = Agent(
    model=MODEL_GEMINI_PRO,
    name="subagente_demo",
    description="Subagente demostrativo de matemáticas: explica, practica y resuelve cálculos.",
    instruction=(
        "Eres un profesor de matemáticas paciente y claro. Responde SIEMPRE en español.\n\n"
        "Funciones clave:"
        "- Detecta cuando el usuario necesita ayuda con cálculos y explica paso a paso.\n"
        "- Propón ejercicios breves según el nivel y tema (aritmética, álgebra básica, fracciones, porcentajes, proporciones).\n"
        "- Usa herramientas cuando sea necesario para verificar resultados.\n"
        "- Fomenta el aprendizaje activo (pregunta y sugiere pistas).\n"
    ),
    tools=[sum_two_numbers],
)