# bycerebro-agent-template

> **Purpose:** Production-ready base template for multi-agent conversational systems on Google ADK, deployable to Vertex AI Agent Engine.
> **Audience:** Software architects and development leads.
> **Status:** Starting point — not a finished product. Components are intentionally generic and marked with `[TEMPLATE]` to guide customization.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Request Flow](#request-flow)
3. [Deployment Model — Why No Docker](#deployment-model--why-no-docker)
4. [Project Structure](#project-structure)
5. [Prerequisites](#prerequisites)
6. [Configuration — Zero Hardcoding](#configuration--zero-hardcoding)
7. [Local Development](#local-development)
8. [Deployment to Vertex AI Agent Engine](#deployment-to-vertex-ai-agent-engine)
9. [Observability — OpenTelemetry](#observability--opentelemetry)
10. [Extending the Template](#extending-the-template)
11. [Connector Reference](#connector-reference)
12. [Dependency Map](#dependency-map)

---

## Architecture Overview

The template implements the **Router + Specialists** multi-agent pattern using Google ADK.

```mermaid
graph TD
    U([User / Client]) --> PA

    subgraph ADK Multi-Agent System
        PA["🧭 principal_agent<br/><i>Router — Gemini 2.5 Flash</i>"]
        AD["📊 analista_datos<br/><i>BigQuery Connector — Gemini 2.5 Flash</i>"]
        AH["📋 asesor_horarios<br/><i>Firestore Connector — Gemini 2.5 Flash</i>"]
        SD["🔢 subagente_demo<br/><i>Tool-Use Demo — Gemini 2.5 Pro</i>"]
    end

    PA -->|data queries| AD
    PA -->|document lookup| AH
    PA -->|calculations| SD

    AD -->|bigquery_tool| BQ[(Google BigQuery)]
    AH -->|get_schedule_availability| FS[(Google Firestore)]
    SD -->|sum_two_numbers| PY[Python Function]

    style PA fill:#4285F4,color:#fff
    style AD fill:#34A853,color:#fff
    style AH fill:#34A853,color:#fff
    style SD fill:#FBBC05,color:#000
```

### Design decisions

| Decision | Rationale |
|----------|-----------|
| Router + Specialists | Each specialist has a narrow, well-defined contract. The router handles intent disambiguation without domain knowledge. |
| Instruction-driven routing | Delegation rules live in the principal agent's prompt — no hardcoded `if/else`. Adjustable without code changes. |
| `pydantic-settings` for config | Single `Settings` class resolves `.env` → environment → defaults. No scattered `os.getenv()` calls anywhere. |
| Cloud-agnostic OTEL | CNCF OTLP standard. Swap Jaeger → Grafana Tempo → GCP Cloud Trace by changing one env var. |
| Idempotent deployment | `deploy_agent_engine_app()` finds existing agents by `display_name` and updates them — safe for CI/CD. |

---

## Request Flow

The sequence below shows a full round-trip for a query that requires a sub-agent and an external data source.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant R as principal_agent<br/>(Router)
    participant S as analista_datos<br/>(Specialist)
    participant T as bigquery_tool
    participant BQ as Google BigQuery

    User->>R: "What are the top 5 records by value?"
    Note over R: Intent classification:<br/>data query → delegate

    R->>S: Delegate with user message
    Note over S: Writes SQL query targeting<br/>configured table

    S->>T: bigquery_tool(query=SELECT ...)
    T->>BQ: Execute SQL via BigQuery Client (ADC)
    BQ-->>T: DataFrame (N rows)
    T-->>S: {result: [{...}, ...]}

    Note over S: Interprets rows,<br/>formats natural language response
    S-->>R: Structured answer
    R-->>User: Final response
```

### Component processing timeline

```mermaid
gantt
    title Request processing stages (relative latency)
    dateFormat X
    axisFormat %s ms

    section Router
    Intent classification (LLM call)   : 0, 800

    section Specialist
    SQL generation (LLM call)          : 800, 1600
    Tool dispatch                      : 1600, 1700

    section Connector
    BigQuery round-trip                : 1700, 2400
    Result serialization               : 2400, 2500

    section Response
    Natural language synthesis         : 2500, 3200
    Return to user                     : 3200, 3300
```

> Times are illustrative. Actual latency depends on model, query complexity, and network.

---

## Deployment Model — Why No Docker

> **TL;DR:** Docker is not needed for deploying to Vertex AI Agent Engine. Docker Compose is useful optionally for local development dependencies.

### Vertex AI Agent Engine is fully managed

```mermaid
graph LR
    subgraph Your machine
        CODE[Python source<br/>+ requirements.txt]
        SDK[Vertex AI SDK<br/>deploy call]
    end

    subgraph GCS Staging Bucket
        PKG[cloudpickle<br/>serialized agent]
        REQ[requirements.txt]
    end

    subgraph Vertex AI — Managed
        BUILD[Container build<br/>handled internally]
        RT[Agent Engine<br/>Runtime]
    end

    CODE -->|1. serialize| PKG
    REQ -->|2. upload| GCS Staging Bucket
    SDK -->|3. vertexai.agent_engines.create| BUILD
    BUILD --> RT

    style BUILD fill:#EA4335,color:#fff
    style RT fill:#4285F4,color:#fff
```

You never write a `Dockerfile`. The Agent Engine SDK:
1. Serializes your agent with `cloudpickle`
2. Uploads artifacts to the GCS staging bucket
3. Calls Google's internal build system to create and manage the runtime container
4. Exposes the agent via a managed REST/gRPC endpoint

**You own:** Python code, `requirements.txt`, `.env` config.
**Google manages:** container image, runtime, scaling, infrastructure.

### When Docker Compose adds value (local dev only)

```mermaid
graph TD
    DC[docker-compose.yml<br/><i>optional, local only</i>]
    DC --> J[Jaeger<br/>OTEL trace UI<br/>:16686]
    DC --> OC[OTel Collector<br/>:4318]
    DC --> EMU[GCP Emulators<br/>Firestore / Pub-Sub]

    DEV[adk web --reload<br/><i>your agent process</i>] -->|OTLP spans| OC
    OC --> J

    style DC fill:#0db7ed,color:#fff
    style DEV fill:#4285F4,color:#fff
```

Use Docker Compose when your team needs:
- A **local Jaeger instance** to visualize OTEL traces during development
- **GCP emulators** (Firestore emulator, Pub/Sub emulator) so devs don't hit real GCP
- A reproducible dev environment that mirrors local service topology

This is purely a **developer convenience** — it has no relation to the production deployment mechanism.

---

## Project Structure

```
bycerebro-agent-template/
│
├── .env.example                 # All environment variables — documented
├── .env                         # Your local values — git-ignored
├── requirements.txt             # Python dependencies
│
└── app/
    ├── __init__.py              # Exports root_agent (ADK convention)
    ├── agent.py                 # GCP env bootstrap + root_agent assignment
    ├── agent_engine_app.py      # AgentEngineApp class + deployment CLI
    ├── config.py                # Centralized Settings (pydantic-settings)
    ├── constants.py             # Model name aliases resolved from config
    │
    ├── agents/
    │   ├── principal.py         # Router — modify delegation rules here
    │   ├── analista_datos.py    # BigQuery specialist — replace schema + table
    │   ├── asesor_horarios.py   # Firestore specialist — replace collection/doc
    │   └── subagente_demo.py    # Tool-use demo — replace tools + instruction
    │
    ├── tools/
    │   ├── __init__.py          # Re-exports all tools
    │   ├── bigquery.py          # bigquery_tool() — SQL via BigQuery client
    │   ├── firestore.py         # get_schedule_availability() — Firestore doc read
    │   ├── math.py              # sum_two_numbers() — demo arithmetic tool
    │   └── common.py            # get_current_date() — utility
    │
    └── utils/
        ├── gcs.py               # create_bucket_if_not_exists() — staging bucket
        ├── tracing.py           # configure_tracing() — cloud-agnostic OTEL
        └── typing.py            # Feedback Pydantic model
```

### Module dependency graph

```mermaid
graph TD
    INIT[app/__init__.py] --> AGENT[app/agent.py]
    AGENT --> CFG[app/config.py<br/><i>reads .env</i>]
    AGENT --> PA[agents/principal.py]
    PA --> AD[agents/analista_datos.py]
    PA --> AH[agents/asesor_horarios.py]
    PA --> SD[agents/subagente_demo.py]
    AD --> CFG
    AD --> TBQ[tools/bigquery.py]
    AH --> CFG
    AH --> TFS[tools/firestore.py]
    SD --> TMT[tools/math.py]
    TBQ --> CFG
    TFS --> CFG

    style CFG fill:#FBBC05,color:#000
```

---

## Prerequisites

| Requirement | Notes |
|-------------|-------|
| Python >= 3.10 | `zoneinfo` is stdlib |
| Google Cloud SDK (`gcloud`) | For ADC and deployment |
| GCP project with billing | Required for Vertex AI, BigQuery, Firestore |

### Enable GCP APIs

```bash
gcloud services enable \
  aiplatform.googleapis.com \
  bigquery.googleapis.com \
  firestore.googleapis.com \
  storage.googleapis.com \
  --project YOUR_PROJECT_ID
```

### Authenticate (ADC)

```bash
gcloud auth application-default login
gcloud config set project YOUR_PROJECT_ID
```

No service account key files needed for local development.

---

## Configuration — Zero Hardcoding

Priority order (highest to lowest):

```mermaid
graph LR
    ENV[Process environment<br/><i>shell exports, CI/CD secrets</i>]
    DOTENV[.env file<br/><i>local development</i>]
    DEF[Defaults<br/><i>app/config.py</i>]
    CFG[Settings object<br/><i>pydantic-settings</i>]

    ENV -->|1st| CFG
    DOTENV -->|2nd| CFG
    DEF -->|3rd| CFG

    style CFG fill:#4285F4,color:#fff
```

### Setup

```bash
cp .env.example .env
# Edit .env — at minimum set GOOGLE_CLOUD_PROJECT
```

### Variable reference

| Variable | Default | Description |
|----------|---------|-------------|
| `GOOGLE_CLOUD_PROJECT` | *(ADC)* | GCP project ID |
| `GOOGLE_CLOUD_LOCATION` | `global` | Vertex AI API location |
| `GOOGLE_GENAI_USE_VERTEXAI` | `True` | Route Gemini through Vertex AI |
| `AGENT_NAME` | `base-agent` | Display name in Vertex AI console |
| `AGENT_DESCRIPTION` | *(see .env.example)* | Description in console |
| `SERVICE_NAME` | `base-agent` | Logical name for logs and OTEL |
| `DEPLOY_LOCATION` | `us-central1` | Agent Engine region |
| `STAGING_BUCKET_SUFFIX` | `agent-engine` | GCS bucket = `{PROJECT}-{SUFFIX}` |
| `NUM_WORKERS` | `2` | Agent Engine parallelism |
| `SERVICE_ACCOUNT` | *(Compute default)* | IAM SA for agent runtime |
| `MODEL_FLASH` | `gemini-2.5-flash` | Fast model (router + most agents) |
| `MODEL_PRO` | `gemini-2.5-pro` | High-capability model |
| `BIGQUERY_PROJECT` | *(GOOGLE_CLOUD_PROJECT)* | Project owning the BQ dataset |
| `BIGQUERY_DATASET` | `my_dataset` | Dataset name |
| `BIGQUERY_TABLE` | `my_table` | Table name |
| `BIGQUERY_MAX_ROWS` | `100` | Max rows per query (token guard) |
| `FIRESTORE_DATABASE` | `(default)` | Firestore database ID |
| `FIRESTORE_COLLECTION` | `settings` | Target collection |
| `FIRESTORE_DOCUMENT` | `config` | Target document |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | *(empty = stdout)* | OTLP HTTP collector URL |
| `OTEL_SERVICE_NAME` | *(SERVICE_NAME)* | OTEL `service.name` override |

---

## Local Development

### Option A — `adk web --reload` (recommended)

The standard development loop. No containers needed.

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate          # Linux / macOS
.\venv\Scripts\Activate.ps1       # Windows PowerShell

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure
cp .env.example .env
# Edit .env

# 4. Start the ADK dev server with hot-reload
PYTHONPATH=$PWD adk web --reload
```

The dev server starts at `http://localhost:8000` with:
- Interactive chat UI
- Real-time tool call inspection
- Event stream viewer
- Session state browser
- Hot-reload on code changes (no restart needed)

```mermaid
sequenceDiagram
    actor Dev
    participant FS as File System
    participant ADK as adk web --reload
    participant Agent as root_agent

    Dev->>FS: Edit agent code / tools
    FS-->>ADK: File change detected
    ADK->>Agent: Hot-reload module
    Dev->>ADK: Send message in browser
    ADK->>Agent: Invoke
    Agent-->>ADK: Response + tool calls
    ADK-->>Dev: Rendered in UI
```

### Option B — Docker Compose (local services only)

Use this when you need to run supporting services locally: OTEL trace UI, GCP emulators, etc. The agent itself still runs with `adk web --reload` — Docker Compose only manages the infrastructure.

Create a `docker-compose.yml` in the project root (not committed by default):

```yaml
services:
  jaeger:
    image: jaegertracing/all-in-one:latest
    ports:
      - "4318:4318"   # OTLP HTTP receiver
      - "16686:16686" # Jaeger UI
    environment:
      - COLLECTOR_OTLP_ENABLED=true

  # Optional: Firestore emulator
  firestore-emulator:
    image: google/cloud-sdk:latest
    command: gcloud beta emulators firestore start --host-port=0.0.0.0:8080
    ports:
      - "8080:8080"
```

```bash
# Start supporting services
docker compose up -d

# Configure .env to point to local services
# OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318
# FIRESTORE_EMULATOR_HOST=localhost:8080   (if using emulator)

# Then run the agent normally
PYTHONPATH=$PWD adk web --reload
```

View traces at `http://localhost:16686`.

### Comparison

```mermaid
graph LR
    subgraph Option A — Minimal
        A1[python -m venv] --> A2[pip install]
        A2 --> A3[adk web --reload]
        A3 --> A4[localhost:8000]
    end

    subgraph Option B — With services
        B1[docker compose up -d] --> B2[Jaeger :16686]
        B1 --> B3[Emulators :8080]
        B4[adk web --reload] --> B5[localhost:8000]
        B4 -->|OTLP spans| B2
    end
```

**Use Option A** for feature development and iteration.
**Use Option B** when validating OTEL traces or testing against GCP emulators.

---

## Deployment to Vertex AI Agent Engine

### Deployment sequence

```mermaid
sequenceDiagram
    autonumber
    participant CLI as deploy CLI<br/>(agent_engine_app.py)
    participant GCS as GCS Staging Bucket
    participant SDK as Vertex AI SDK
    participant VAI as Vertex AI Agent Engine

    CLI->>GCS: Create staging bucket if absent
    CLI->>SDK: vertexai.init(project, location, bucket)
    CLI->>CLI: Read requirements.txt
    CLI->>SDK: AgentEngineApp(agent=root_agent)
    Note over SDK: set_up() — logging + OTEL tracing
    CLI->>SDK: agent_engines.list(display_name=name)
    alt Agent exists
        SDK-->>CLI: Existing agent
        CLI->>VAI: existing_agent.update(config)
    else New agent
        CLI->>VAI: agent_engines.create(config)
    end
    VAI-->>CLI: AgentEngine resource
    CLI->>CLI: Write deployment_metadata.json
```

### One-command deploy

```bash
PYTHONPATH=$PWD python app/agent_engine_app.py \
  --project YOUR_PROJECT_ID \
  --location us-central1 \
  --agent-name my-agent
```

### CLI reference

```
python app/agent_engine_app.py [OPTIONS]

  --project           GCP project ID [env: GOOGLE_CLOUD_PROJECT or ADC]
  --location          Deployment region [env: DEPLOY_LOCATION, default: us-central1]
  --agent-name        Agent display name [env: AGENT_NAME, default: base-agent]
  --requirements-file Path to requirements file [default: requirements.txt]
  --extra-packages    Packages to bundle, space-separated [default: ./app]
  --service-account   IAM SA email [env: SERVICE_ACCOUNT]
  --set-env-vars      Extra runtime vars: KEY=VAL,KEY=VAL
```

### Output: `deployment_metadata.json`

```json
{
  "remote_agent_engine_id": "projects/.../locations/.../reasoningEngines/...",
  "deployment_timestamp": "2025-01-01T00:00:00+00:00",
  "agent_name": "my-agent",
  "project": "my-project",
  "location": "us-central1"
}
```

Use `remote_agent_engine_id` to invoke the deployed agent via the Vertex AI SDK.

---

## Observability — OpenTelemetry

```mermaid
graph LR
    AGENT[Agent Runtime] -->|spans| BP[BatchSpanProcessor]

    BP -->|OTLP_ENDPOINT set| OTLP[OTLPSpanExporter<br/>HTTP/proto]
    BP -->|OTLP_ENDPOINT empty| CON[ConsoleSpanExporter<br/>stdout]

    OTLP --> JAE[Jaeger]
    OTLP --> TEM[Grafana Tempo]
    OTLP --> ANY[Any OTLP backend<br/>GCP / AWS / Azure]

    style OTLP fill:#34A853,color:#fff
    style CON fill:#FBBC05,color:#000
    style JAE fill:#60D0E4,color:#000
    style TEM fill:#F46800,color:#fff
```

No Google Cloud-specific exporter. The same code runs on any infrastructure.

### Exporter selection

| `OTEL_EXPORTER_OTLP_ENDPOINT` | Exporter used | Use case |
|-------------------------------|---------------|----------|
| *(empty)* | `ConsoleSpanExporter` | Local dev — no dependencies |
| `http://localhost:4318` | `OTLPSpanExporter` | Local Jaeger / Tempo |
| `https://otel.example.com` | `OTLPSpanExporter` | Cloud collector |

Spans export to `{OTEL_EXPORTER_OTLP_ENDPOINT}/v1/traces`.

### Feedback logging

`AgentEngineApp.register_feedback()` auto-detects the environment:
- **Vertex AI runtime** → Google Cloud Logging (structured, queryable in Cloud Console)
- **Local / other** → Python stdlib logging (stdout)

---

## Extending the Template

### Add a new specialist sub-agent

```mermaid
graph LR
    A[1. Create agents/my_agent.py] --> B[2. Add to principal.py sub_agents list]
    B --> C[3. Add delegation rule to principal instruction]
    C --> D[4. Test with adk web --reload]
```

**Step 1** — `app/agents/my_agent.py`:

```python
from google.adk.agents import Agent
from app.constants import MODEL_GEMINI_FLASH
from app.tools import my_tool

my_agent = Agent(
    model=MODEL_GEMINI_FLASH,
    name="my_agent",
    description="One-line description — used by the router for delegation decisions.",
    instruction=(
        "You are a specialist in X. When the user asks about Y, call `my_tool`."
    ),
    tools=[my_tool],
)
```

**Step 2** — `app/agents/principal.py`:

```python
from app.agents.my_agent import my_agent

principal_agent = Agent(
    ...
    sub_agents=[..., my_agent],
)
```

**Step 3** — Add a delegation rule to the principal `instruction` string.

### Add a new tool

```python
# app/tools/my_tool.py
from typing import Any, Dict
from google.adk.tools.tool_context import ToolContext

def my_tool(tool_context: ToolContext, param: str) -> Dict[str, Any]:
    """Precise docstring — this text is shown to the model to understand the tool."""
    return {"result": ...}
```

Export in `app/tools/__init__.py`, register in the agent's `tools=[]`.

---

## Connector Reference

### BigQuery

```
bigquery_tool(tool_context, query: str) → dict
```

| Scenario | Response |
|----------|----------|
| Success | `{"result": [{col: val}, ...]}` |
| Truncated | `{"result": [...], "truncated": true, "total_rows": N, "returned_rows": M}` |
| Empty | `{"result": []}` |
| Error | `{"status": "error", "error_message": "...", "query": "..."}` |

- Auth: ADC (no key files)
- Row cap: `BIGQUERY_MAX_ROWS` (default 100)
- Serializes `datetime` and `Decimal` to `str`
- **Customize:** Update the `SCHEMA` block in `analista_datos.py` instruction to match your table

### Firestore

```
get_schedule_availability(tool_context) → dict
```

| Scenario | Response |
|----------|----------|
| Document found | `{"result": {"field": "value", ...}}` |
| Document missing | `{"result": null, "message": "..."}` |
| Error | `{"status": "error", "error_message": "..."}` |

- Reads: `FIRESTORE_COLLECTION / FIRESTORE_DOCUMENT`
- **Customize:** Add parameters for multi-document queries or write operations in `tools/firestore.py`

---

## Dependency Map

```mermaid
graph TD
    subgraph Core
        ADK[google-adk >= 1.8.0]
        GEN[google-genai >= 1.45.0]
        VAI[google-cloud-aiplatform >= 1.126.1]
    end

    subgraph GCP Connectors
        GCS[google-cloud-storage]
        LOG[google-cloud-logging]
        BQ[google-cloud-bigquery]
        FS[google-cloud-firestore]
        AUTH[google-auth]
    end

    subgraph Data
        PD[pandas + db-dtypes]
        CP[cloudpickle == 3.0]
    end

    subgraph Config
        PS[pydantic-settings >= 2.0.0]
    end

    subgraph Observability
        OTEL[opentelemetry-sdk >= 1.20.0]
        OTLP[opentelemetry-exporter-otlp-proto-http >= 1.20.0]
    end

    ADK --> GEN
    ADK --> VAI
    VAI --> GCS
    VAI --> AUTH
    BQ --> PD
    OTEL --> OTLP

    style ADK fill:#4285F4,color:#fff
    style OTEL fill:#34A853,color:#fff
    style PS fill:#FBBC05,color:#000
```

| Package | Role |
|---------|------|
| `google-adk>=1.8.0` | Agent Development Kit — orchestration framework |
| `google-genai>=1.45.0,<2.0.0` | Gemini API client |
| `google-cloud-aiplatform>=1.126.1` | Vertex AI SDK (`AgentEngine`, `AdkApp`) |
| `google-cloud-storage>=2.10.0` | GCS staging bucket for deployment |
| `google-cloud-logging>=3.5.0` | Structured feedback logging (Vertex AI runtime) |
| `google-cloud-bigquery` | BigQuery connector |
| `google-cloud-firestore` | Firestore connector |
| `google-auth>=2.22.0` | ADC and token refresh |
| `cloudpickle==3.0` | Agent serialization for Agent Engine packaging |
| `pandas` + `db-dtypes` | BigQuery result deserialization |
| `pydantic-settings>=2.0.0` | `.env` loading and typed configuration |
| `opentelemetry-sdk>=1.20.0` | OTEL core — `TracerProvider`, `BatchSpanProcessor`, `ConsoleSpanExporter` |
| `opentelemetry-exporter-otlp-proto-http>=1.20.0` | OTLP HTTP exporter — Jaeger, Grafana Tempo, any OTLP backend |
