"""Cloud-agnostic OpenTelemetry tracing setup.

Exporter selection (controlled via .env):
  - OTEL_EXPORTER_OTLP_ENDPOINT set  → OTLPSpanExporter (HTTP/proto)
    Works with Jaeger, Grafana Tempo, OpenTelemetry Collector, etc.
  - OTEL_EXPORTER_OTLP_ENDPOINT empty → ConsoleSpanExporter (stdout)
    Ideal for local development; no external dependency required.

The OTLP exporter is the CNCF standard and is backend-agnostic — the same
code runs locally (Jaeger), on any cloud (GCP, AWS, Azure), or on-prem.
"""

import logging
from typing import Optional

from opentelemetry import trace
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

logger = logging.getLogger(__name__)


def configure_tracing(
    service_name: str,
    otlp_endpoint: Optional[str] = None,
) -> None:
    """Initialize the global OpenTelemetry TracerProvider.

    Call once at application startup (e.g. inside AgentEngineApp.set_up()).

    Args:
        service_name: Logical name of the service, used as the OTEL resource
                      attribute `service.name`.
        otlp_endpoint: Full base URL of an OTLP HTTP collector
                       (e.g. "http://localhost:4318"). If None or empty, the
                       ConsoleSpanExporter is used instead.
    """
    resource = Resource.create({SERVICE_NAME: service_name})
    provider = TracerProvider(resource=resource)

    if otlp_endpoint:
        exporter = _build_otlp_exporter(otlp_endpoint)
    else:
        logger.info("OTEL_EXPORTER_OTLP_ENDPOINT not set — using ConsoleSpanExporter")
        exporter = ConsoleSpanExporter()

    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    logger.info("OpenTelemetry tracing configured (service=%s)", service_name)


def _build_otlp_exporter(endpoint: str):
    """Build an OTLP HTTP span exporter, with a clear ImportError if missing."""
    try:
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
            OTLPSpanExporter,
        )
    except ImportError as exc:
        raise ImportError(
            "opentelemetry-exporter-otlp-proto-http is required to use OTLP export. "
            "Install it with: pip install opentelemetry-exporter-otlp-proto-http"
        ) from exc

    traces_endpoint = endpoint.rstrip("/") + "/v1/traces"
    logger.info("OTEL exporter → OTLP HTTP at %s", traces_endpoint)
    return OTLPSpanExporter(endpoint=traces_endpoint)
