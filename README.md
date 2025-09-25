# Cerebro Base Template

Template base para crear agentes con el Agent Development Kit (ADK) de Google. Incluye un agente principal Dummy listo para personalizar y ejemplos mínimos de herramientas.

## Features

- Arquitectura multi-agente (opcional)
- Construido con el Agent Development Kit de Google
- Diseño modular y escalable
- Integración sencilla con tus sistemas y datos

## Prerrequisitos

- Python 3.10+
- pip
- Git

## Instalación

### 1. Crear y activar entorno virtual

#### macOS/Linux
```bash
# Crear entorno virtual
python3 -m venv venv

# Activar entorno virtual
source venv/bin/activate
```

#### Windows
```bash
# Crear entorno virtual
python -m venv venv

# Activar entorno virtual (PowerShell)
.\venv\Scripts\Activate.ps1

# O si usas Command Prompt (cmd.exe)
venv\Scripts\activate.bat
```

### 2. Instalar dependencias

Con el entorno virtual activo, instala las dependencias:

```bash
# Instalar dependencias
pip install -r requirements.txt
```

## Estructura del proyecto

```
cerebro-base-template/
├── app/
│   ├── agent.py                 # Define el root_agent
│   ├── agent_engine_app.py      # Despliegue a Agent Engine
│   ├── agents/
│   │   ├── principal.py         # Agente Dummy de ejemplo
│   │   └── ventas.py            # Archivo con nota deprecada (guía)
│   └── tools/
│       ├── __init__.py          # Exporta herramientas
│       ├── common.py            # Ejemplo: get_current_date
│       ├── charts.py            # Utilidad para ECharts (opcional)
│       └── bigquery.py          # Ejemplo de herramienta BigQuery (demo)
├── requirements.txt
└── README.md
```

## Uso rápido

1. Clona este repositorio
2. Crea el entorno virtual e instala dependencias
3. Configura variables de entorno básicas
4. Despliega o ejecuta localmente

### Ejecutar localmente

Desde la raíz del proyecto ejecuta:

```bash
# Verifica directorio
pwd

# PYTHONPATH
export PYTHONPATH=$PWD:$PYTHONPATH

# Ejecutar
uv run app/agent_engine_app.py \
  --project ${PROJECT_ID} \
  --location ${REGION} \
  --agent-name demo-agent \
  --requirements-file requirements.txt
```

## Despliegue (Agent Engine)

### Instalar UV
```bash
pip install uv
```

### Desplegar

```bash
uv run app/agent_engine_app.py \
  --project ${PROJECT_ID} \
  --location ${REGION} \
  --agent-name demo-agent \
  --requirements-file requirements.txt
```

Ejemplo:
```bash
uv run app/agent_engine_app.py \
  --project bycerebro-agents-servi-dev \
  --location us-central1 \
  --agent-name demo-agent \
  --requirements-file requirements.txt
```

Asegúrate de definir:
- `PROJECT_ID`: ID de tu proyecto de Google Cloud
- `REGION`: Región de despliegue (p. ej., us-central1)

## Cómo personalizar el template

El agente principal Dummy vive en `app/agents/principal.py` y se expone como `root_agent` en `app/agent.py`.

- Cambia el modelo en `app/constants.py`.
- Agrega herramientas en `app/tools/` y expórtalas en `app/tools/__init__.py`.
- Crea sub-agentes en `app/agents/` y conéctalos desde `app/agent.py`.
- Ajusta textos, instrucciones y descripciones a tu dominio.
- Integra datos: usa `app/tools/bigquery.py` como referencia y reemplaza dataset/tablas por las tuyas.

Ejemplo mínimo de sub-agente:

```python
from google.adk.agents import Agent
from app.constants import MODEL_GEMINI_PRO

mi_subagente = Agent(
    model=MODEL_GEMINI_PRO,
    name="mi_subagente",
    description="Sub-agente de ejemplo",
    instruction="Responde en español y ayuda con X tarea.",
)
```

Para usarlo, impórtalo en `app/agent.py` y añádelo a tus `sub_agents` o conviértelo en el `root_agent`.

Contributions are welcome! Please feel free to submit a Pull Request.

## Licencia

Este proyecto está bajo licencia MIT. Revisa el archivo LICENSE si está presente.


## Probar por REST (opcional)
Guía rápida para interactuar con Agent Engine por REST (ver doc oficial de Google Cloud).

Referencia: [Documentación de Agent Engine REST API](https://cloud.google.com/vertex-ai/generative-ai/docs/agent-engine/use/adk?hl=es-419#rest)

1. Obtener la instancia
```bash
curl \
-H "Authorization: Bearer $(gcloud auth print-access-token)" \
-H "Content-Type: application/json" \
https://us-central1-aiplatform.googleapis.com/v1/projects/${PROJECT_ID}/locations/${REGION}/reasoningEngines/${REASONING_ENGINE_ID}
```

2. Crear sesión de usuario
```bash
curl \
-H "Authorization: Bearer $(gcloud auth print-access-token)" \
-H "Content-Type: application/json" \
https://us-central1-aiplatform.googleapis.com/v1/projects/${PROJECT_ID}/locations/${REGION}/reasoningEngines/${REASONING_ENGINE_ID}:query -d '{"class_method": "create_session", "input": {"user_id": "useridsession01"},}'
```
This will return the created session and its corresponding ID.

3. Listar sesiones
```bash
curl \
-H "Authorization: Bearer $(gcloud auth print-access-token)" \
-H "Content-Type: application/json" \
https://us-central1-aiplatform.googleapis.com/v1/projects/${PROJECT_ID}/locations/${REGION}/reasoningEngines/${REASONING_ENGINE_ID}:query -d '{"class_method": "list_sessions", "input": {"user_id": "useridsession01"},}'
```
This will return a list of sessions, including their IDs.

4. Consultar sesión
```bash
curl \
-H "Authorization: Bearer $(gcloud auth print-access-token)" \
-H "Content-Type: application/json" \
https://us-central1-aiplatform.googleapis.com/v1/projects/${PROJECT_ID}/locations/${REGION}/reasoningEngines/${REASONING_ENGINE_ID}:query -d '{"class_method": "get_session", "input": {"user_id": "useridsession01", "session_id": "${SESSION_ID}"},}'
```

This will return the session information.

5. Enviar un mensaje
```bash
curl \
-H "Authorization: Bearer $(gcloud auth print-access-token)" \
-H "Content-Type: application/json" \
https://us-central1-aiplatform.googleapis.com/v1/projects/${PROJECT_ID}/locations/${REGION}/reasoningEngines/${REASONING_ENGINE_ID}:streamQuery?alt=sse -d '{
  "class_method": "stream_query",
  "input": {
    "user_id": "useridsession01",
    "session_id": "4699115334777438208",
    "message": "Hola!, que puedes hacer por mi?",
  }
}'
```