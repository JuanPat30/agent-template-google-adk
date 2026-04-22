import google.auth
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_project() -> str:
    try:
        _, project = google.auth.default()
        return project or ""
    except Exception:
        return ""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ── Google Cloud ────────────────────────────────────────────────────────
    google_cloud_project: str = ""
    google_cloud_location: str = "global"
    google_genai_use_vertexai: str = "True"

    # ── Agent identity ──────────────────────────────────────────────────────
    agent_name: str = "base-agent"
    agent_description: str = "Base multi-agent template deployed on Vertex AI Agent Engine."
    service_name: str = "base-agent"

    # ── Deployment (Vertex AI Agent Engine) ─────────────────────────────────
    deploy_location: str = "us-central1"
    staging_bucket_suffix: str = "agent-engine"
    num_workers: int = 2
    service_account: str = ""

    # ── LLM Models ──────────────────────────────────────────────────────────
    model_flash: str = "gemini-2.5-flash"
    model_pro: str = "gemini-2.5-pro"

    # ── BigQuery connector ──────────────────────────────────────────────────
    bigquery_project: str = ""
    bigquery_dataset: str = "my_dataset"
    bigquery_table: str = "my_table"
    bigquery_max_rows: int = 100

    # ── Firestore connector ─────────────────────────────────────────────────
    firestore_database: str = "(default)"
    firestore_collection: str = "settings"
    firestore_document: str = "config"

    # ── OpenTelemetry ───────────────────────────────────────────────────────
    # If empty → spans go to stdout (console). Set to an OTLP HTTP endpoint
    # (e.g. http://localhost:4318) for Jaeger, Grafana Tempo, or any backend.
    otel_exporter_otlp_endpoint: str = ""
    # Overrides service_name specifically for OTEL resource attributes.
    otel_service_name: str = ""

    def effective_project(self) -> str:
        return self.google_cloud_project or _default_project()

    def effective_otel_service_name(self) -> str:
        return self.otel_service_name or self.service_name

    def bigquery_table_ref(self) -> str:
        project = self.bigquery_project or self.effective_project()
        return f"{project}.{self.bigquery_dataset}.{self.bigquery_table}"

    def staging_bucket(self) -> str:
        return f"gs://{self.effective_project()}-{self.staging_bucket_suffix}"


settings = Settings()
