# bycerebro-agent-template

> **Purpose:** A production-ready base template for building multi-agent conversational systems on Google's Agent Development Kit (ADK), deployable to Vertex AI Agent Engine.
>
> **Audience:** Software architects and development leads.
>
> **Status:** This is a starting point — not a finished product. Every component is intentionally generic and documented with `[TEMPLATE]` markers to guide customization.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Project Structure](#project-structure)
3. [Prerequisites](#prerequisites)
4. [Configuration — Zero Hardcoding](#configuration--zero-hardcoding)
5. [Local Development](#local-development)
6. [Deployment to Vertex AI Agent Engine](#deployment-to-vertex-ai-agent-engine)
7. [Observability — OpenTelemetry](#observability--opentelemetry)
8. [Extending the Template](#extending-the-template)
9. [Connector Reference](#connector-reference)
10. [Dependency Map](#dependency-map)

---

## Architecture Overview

This template implements the **Router + Specialists** multi-agent pattern:

```
┌─────────────────────────────────────────────────────────────────┐
│                        User / Client                            │
└────────────────────────────┬────────────────────────────────────┘
                             │  natural language
                ┌────────────▼────────────┐
                │     principal_agent     │  Intent router
                │   (Gemini 2.5 Flash)   │  Delegates or responds directly
                └──────┬────────┬─────────┘
                       │        │
          ┌────────────┘        └──────────────┐
          │                                    │
┌─────────▼──────────┐            ┌────────────▼──────────┐
│   analista_datos   │            │    asesor_horarios     │
│  (Gemini 2.5 Flash)│            │  (Gemini 2.5 Flash)   │
│  BigQuery connector│            │  Firestore connector   │
└─────────┬──────────┘            └────────────┬───────────┘
          │ bigquery_tool                       │ get_schedule_availability
          ▼                                    ▼
     Google BigQuery                      Google Firestore

                ┌──────────────────────┐
                │    subagente_demo    │
                │  (Gemini 2.5 Pro)   │
                │  Tool-use demo       │
                └──────────┬───────────┘
                           │ sum_two_numbers
                           ▼
                    Python function
```

### Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| Router + Specialists | Each specialist has a narrow, well-defined contract. The router handles intent disambiguation without domain knowledge. |
| Instruction-driven routing | No hardcoded if/else logic — the principal agent's instruction prompt encodes delegation rules, making it easy to adjust without code changes. |
| Config via `pydantic-settings` | Single `Settings` class resolves env vars, `.env` file, and defaults in priority order. No scattered `os.getenv()` calls. |
| Cloud-agnostic OTEL | Tracing uses the CNCF OTLP standard. Swap backends (Jaeger → Grafana Tempo → Google Cloud Trace) by changing one env var. |
| Idempotent deployment | `deploy_agent_engine_app()` checks for an existing agent by name and updates it — safe to re-run on every CI/CD push. |

---

## Project Structure

```
bycerebro-agent-template/
│
├── .env.example                 # All environment variables, documented
├── .env                         # Your local values — git-ignored
├── requirements.txt             # Dependencies
│
└── app/
    ├── __init__.py              # Exports root_agent (ADK convention)
    ├── agent.py                 # GCP env bootstrap + root_agent assignment
    ├── agent_engine_app.py      # AgentEngineApp class + deployment CLI
    ├── config.py                # Centralized Settings (pydantic-settings)
    ├── constants.py             # Model name aliases (resolved from config)
    │
    ├── agents/
    │   ├── principal.py         # Router agent — modify delegation rules here
    │   ├── analista_datos.py    # BigQuery specialist — replace schema + table
    │   ├── asesor_horarios.py   # Firestore specialist — replace collection/doc
    │   └── subagente_demo.py    # Tool-use demo — replace tools + instruction
    │
    ├── tools/
    │   ├── __init__.py          # Re-exports all tools
    │   ├── bigquery.py          # bigquery_tool() — executes SQL via BigQuery client
    │   ├── firestore.py         # get_schedule_availability() — reads Firestore doc
    │   ├── math.py              # sum_two_numbers() — demo arithmetic tool
    │   └── common.py            # get_current_date() — utility
    │
    └── utils/
        ├── gcs.py               # create_bucket_if_not_exists() — staging bucket setup
        ├── tracing.py           # configure_tracing() — cloud-agnostic OTEL setup
        └── typing.py            # Feedback Pydantic model
```

### Module Dependency Flow

```
app/__init__.py
  └── app/agent.py
        ├── app/config.py                    ← reads .env
        └── app/agents/principal.py
              ├── app/agents/analista_datos.py
              │     ├── app/config.py
              │     └── app/tools/bigquery.py
              ├── app/agents/asesor_horarios.py
              │     ├── app/config.py
              │     └── app/tools/firestore.py
              └── app/agents/subagente_demo.py
                    └── app/tools/math.py
```

---

## Prerequisites

| Requirement | Version | Notes |
|-------------|---------|-------|
| Python | >= 3.10 | `zoneinfo` stdlib required |
| Google ADK | >= 1.8.0 | Installed via `requirements.txt` |
| Google Cloud SDK (`gcloud`) | latest | For ADC and deployment |
| GCP Project | — | Billing enabled |
| APIs enabled | — | Vertex AI, BigQuery, Firestore, Cloud Storage |

### Enable required GCP APIs

```bash
gcloud services enable \
  aiplatform.googleapis.com \
  bigquery.googleapis.com \
  firestore.googleapis.com \
  storage.googleapis.com \
  --project YOUR_PROJECT_ID
```

### Authentication

This template uses **Application Default Credentials (ADC)**. No service account key files are required for local development.

```bash
gcloud auth application-default login
gcloud config set project YOUR_PROJECT_ID
```

---

## Configuration — Zero Hardcoding

All runtime parameters are resolved from environment variables. Priority order (highest to lowest):

1. **Process environment** (shell exports, CI/CD secrets)
2. **`.env` file** in the project root (local development)
3. **Defaults** defined in `app/config.py`

### Setup

```bash
cp .env.example .env
# Edit .env — at minimum set GOOGLE_CLOUD_PROJECT
```

### Variable Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `GOOGLE_CLOUD_PROJECT` | *(from ADC)* | GCP project ID |
| `GOOGLE_CLOUD_LOCATION` | `global` | Vertex AI API location |
| `GOOGLE_GENAI_USE_VERTEXAI` | `True` | Route Gemini calls through Vertex AI |
| `AGENT_NAME` | `base-agent` | Display name in Vertex AI console |
| `AGENT_DESCRIPTION` | *(see .env.example)* | Description shown in console |
| `SERVICE_NAME` | `base-agent` | Logical service name for logs and OTEL |
| `DEPLOY_LOCATION` | `us-central1` | Agent Engine deployment region |
| `STAGING_BUCKET_SUFFIX` | `agent-engine` | GCS bucket = `{PROJECT}-{SUFFIX}` |
| `NUM_WORKERS` | `2` | Agent Engine parallelism |
| `SERVICE_ACCOUNT` | *(Compute default)* | IAM SA for agent runtime |
| `MODEL_FLASH` | `gemini-2.5-flash` | Fast model (router + most agents) |
| `MODEL_PRO` | `gemini-2.5-pro` | High-capability model (complex agents) |
| `BIGQUERY_PROJECT` | *(GOOGLE_CLOUD_PROJECT)* | Project owning the BQ dataset |
| `BIGQUERY_DATASET` | `my_dataset` | Dataset name |
| `BIGQUERY_TABLE` | `my_table` | Table name |
| `BIGQUERY_MAX_ROWS` | `100` | Max rows per query (token guard) |
| `FIRESTORE_DATABASE` | `(default)` | Firestore database ID |
| `FIRESTORE_COLLECTION` | `settings` | Target collection |
| `FIRESTORE_DOCUMENT` | `config` | Target document |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | *(empty = console)* | OTLP HTTP collector URL |
| `OTEL_SERVICE_NAME` | *(SERVICE_NAME)* | OTEL resource `service.name` override |

All variables are validated and typed at startup by `app/config.py`. A misconfigured value raises a clear error before any agent is instantiated.

---

## Local Development

```bash
# 1. Create and activate virtual environment
python -m venv venv
source venv/bin/activate          # Linux / macOS
.\venv\Scripts\Activate.ps1       # Windows PowerShell

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env

# 4. Run the ADK development server (interactive web UI at http://localhost:8000)
PYTHONPATH=$PWD adk web

# Or run as a CLI
PYTHONPATH=$PWD adk run app
```

The `adk web` command starts a local web UI where you can chat with the agent, inspect tool calls, and view the event stream in real time.

---

## Deployment to Vertex AI Agent Engine

### One-command deploy

```bash
PYTHONPATH=$PWD python app/agent_engine_app.py \
  --project YOUR_PROJECT_ID \
  --location us-central1 \
  --agent-name my-agent
```

All other parameters default to values from `.env`.

### CLI reference

```
python app/agent_engine_app.py [OPTIONS]

  --project           GCP project ID [default: GOOGLE_CLOUD_PROJECT or ADC]
  --location          Deployment region [default: DEPLOY_LOCATION]
  --agent-name        Agent display name [default: AGENT_NAME]
  --requirements-file Path to requirements file [default: requirements.txt]
  --extra-packages    Packages to bundle, space-separated [default: ./app]
  --service-account   IAM SA email [default: SERVICE_ACCOUNT]
  --set-env-vars      Extra runtime vars: KEY=VAL,KEY=VAL
```

### Deployment sequence

1. **Staging bucket** — Creates `gs://{PROJECT}-{STAGING_BUCKET_SUFFIX}` if absent.
2. **Vertex AI init** — Calls `vertexai.init(project, location, staging_bucket)`.
3. **Requirements** — Reads `requirements.txt` and passes it to the agent engine.
4. **App instantiation** — Creates `AgentEngineApp(agent=root_agent)`, invoking `set_up()` (logging + tracing).
5. **Create or update** — Lists agents by `display_name`; updates existing or creates new (idempotent).
6. **Metadata** — Writes `deployment_metadata.json` with `remote_agent_engine_id` and timestamp.

### Deployment metadata

```json
{
  "remote_agent_engine_id": "projects/.../locations/.../reasoningEngines/...",
  "deployment_timestamp": "2025-01-01T00:00:00+00:00",
  "agent_name": "my-agent",
  "project": "my-project",
  "location": "us-central1"
}
```

Use `remote_agent_engine_id` to interact with the deployed agent via the Vertex AI SDK.

---

## Observability — OpenTelemetry

Tracing is configured in `app/utils/tracing.py` using the **CNCF OTLP standard**. No cloud-provider-specific exporter is used — the same code runs everywhere.

### Local development (default)

When `OTEL_EXPORTER_OTLP_ENDPOINT` is not set, spans are written to **stdout** (`ConsoleSpanExporter`). No infrastructure required.

### With a collector

Set `OTEL_EXPORTER_OTLP_ENDPOINT` to any OTLP HTTP endpoint:

```bash
# Jaeger — local Docker
docker run -p 4318:4318 -p 16686:16686 jaegertracing/all-in-one
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318
# View traces at http://localhost:16686

# Grafana Tempo — local or cloud
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318

# Any OTLP-compatible backend (GCP Cloud Trace, Datadog, Honeycomb, etc.)
# Use their published OTLP ingestion endpoint
```

Spans are exported to `{OTEL_EXPORTER_OTLP_ENDPOINT}/v1/traces`.

### Feedback logging

`AgentEngineApp.register_feedback()` logs structured feedback:
- **Google Cloud Logging** when running on Vertex AI (auto-detected).
- **Python stdlib logging** otherwise (visible in the local console).

---

## Extending the Template

### Add a new specialist sub-agent

**Step 1** — Create `app/agents/my_agent.py`:

```python
from google.adk.agents import Agent
from app.constants import MODEL_GEMINI_FLASH
from app.tools import my_tool

my_agent = Agent(
    model=MODEL_GEMINI_FLASH,
    name="my_agent",
    description="One-line description used by the router for delegation decisions.",
    instruction=(
        "You are a specialist in X. When the user asks about Y, call `my_tool`. "
        "Always respond in clear, structured language."
    ),
    tools=[my_tool],
)
```

**Step 2** — Register in `app/agents/principal.py`:

```python
from app.agents.my_agent import my_agent

principal_agent = Agent(
    ...
    sub_agents=[..., my_agent],
)
```

**Step 3** — Add a delegation rule to the principal agent's `instruction` string.

### Add a new tool

Create `app/tools/my_tool.py`:

```python
from typing import Any, Dict
from google.adk.tools.tool_context import ToolContext

def my_tool(tool_context: ToolContext, param: str) -> Dict[str, Any]:
    """Describe inputs and outputs precisely — this docstring is visible to the model."""
    result = ...  # your logic
    return {"result": result}
```

Export it in `app/tools/__init__.py` and add it to the relevant agent's `tools=[]`.

### Change the LLM model

Update `MODEL_FLASH` or `MODEL_PRO` in `.env`. All agents referencing those constants update automatically.

---

## Connector Reference

### BigQuery — `bigquery_tool`

```
bigquery_tool(tool_context, query: str) → dict
```

- Auth: Application Default Credentials (no key files).
- Caps rows at `BIGQUERY_MAX_ROWS` to protect token budgets.
- Serializes `datetime` and `Decimal` columns to `str`.
- Returns `{"truncated": true, "total_rows": N, "returned_rows": M}` when capped.
- Error format: `{"status": "error", "error_message": "...", "query": "..."}`.

**To customize:** Update the `SCHEMA` block in `app/agents/analista_datos.py`'s instruction to match your actual table. The model uses this description to generate correct SQL.

### Firestore — `get_schedule_availability`

```
get_schedule_availability(tool_context) → dict
```

- Reads a single document from `FIRESTORE_COLLECTION/FIRESTORE_DOCUMENT`.
- Returns the full document: `{"result": {...}}`.
- Missing document: `{"result": null, "message": "..."}`.
- Error format: `{"status": "error", "error_message": "..."}`.

**To customize:** Add parameters to support multiple documents or write operations in `app/tools/firestore.py`.

---

## Dependency Map

| Package | Role |
|---------|------|
| `google-adk>=1.8.0` | Agent Development Kit — core orchestration framework |
| `google-genai>=1.45.0,<2.0.0` | Gemini API client |
| `google-cloud-aiplatform>=1.126.1` | Vertex AI SDK (`AgentEngine`, `AdkApp`) |
| `google-cloud-storage>=2.10.0` | GCS staging bucket for deployment |
| `google-cloud-logging>=3.5.0` | Structured feedback logging (Vertex AI runtime) |
| `google-cloud-bigquery` | BigQuery connector |
| `google-cloud-firestore` | Firestore connector |
| `google-auth>=2.22.0` | ADC and token refresh |
| `google-api-python-client>=2.142.0` | Google API HTTP client |
| `cloudpickle==3.0` | Agent serialization for Agent Engine |
| `pandas` + `db-dtypes` | BigQuery result deserialization |
| `pydantic-settings>=2.0.0` | `.env` loading and typed configuration |
| `opentelemetry-sdk>=1.20.0` | OTEL core (`TracerProvider`, `BatchSpanProcessor`, `ConsoleSpanExporter`) |
| `opentelemetry-exporter-otlp-proto-http>=1.20.0` | OTLP HTTP span exporter (Jaeger, Tempo, any OTLP backend) |
