from typing import Dict, Any, Optional
from google.adk.tools.tool_context import ToolContext
from google.cloud import firestore

def get_schedule_availability(tool_context: ToolContext) -> Dict[str, Any]:
    """
    Obtiene la disponibilidad de horarios configurada en Firestore para responder preguntas 
    relacionadas con horarios de atención.
    Busca en la colección 'settings', documento 'schedule', y retorna el campo 'available'.

    Args:
        tool_context (ToolContext): Opcional para auth.

    Returns:
        Dict[str, Any]: Diccionario con la información del campo 'available' del documento 'schedule', o error en caso de fallo.
    """
    print("--- Tool: get_schedule_availability called ---")
    try:
        # Usa el cliente por defecto que asume el entorno o variables de entorno
        db = firestore.Client(database="(default)")
        
        # Referencia al documento especifico
        doc_ref = db.collection("settings").document("schedule")
        doc = doc_ref.get()

        if doc.exists:
            data = doc.to_dict()
            # Retorna especificamente el campo "available" o todo si no existe ese campo pero sí el documento
            available_data = data.get("available", data)
            return {"result": available_data}
        else:
            return {"result": "No se encontró configuración de horarios (documento 'schedule' en la colección 'settings')."}

    except Exception as e:
        error_msg = f"Error obteniendo horarios de Firestore: {str(e)}"
        print(f"--- Tool: {error_msg} ---")
        return {
            "status": "error",
            "error_message": error_msg
        }
