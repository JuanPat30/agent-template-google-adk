"""Vertex AI Agent Engine deployment wrapper.

AgentEngineApp extends ADK's AdkApp with:
  - Structured feedback logging (Google Cloud Logging when running on Vertex AI)
  - Cloud-agnostic OpenTelemetry tracing (OTLP or console — see utils/tracing.py)

deploy_agent_engine_app() handles idempotent create-or-update of an agent
on Vertex AI Agent Engine. All configuration is read from .env / environment
variables via app.config.settings — no hardcoded values.
"""

import copy
import datetime
import json
import logging
import os
from collections.abc import Mapping, Sequence
from typing import Any

import vertexai
from vertexai import agent_engines
from vertexai.preview.reasoning_engines import AdkApp

from app.agent import root_agent
from app.config import settings
from app.utils.gcs import create_bucket_if_not_exists
from app.utils.tracing import configure_tracing
from app.utils.typing import Feedback

logger = logging.getLogger(__name__)


class AgentEngineApp(AdkApp):
    """AdkApp with structured logging and OTEL tracing."""

    def set_up(self) -> None:
        super().set_up()
        self._init_logging()
        configure_tracing(
            service_name=settings.effective_otel_service_name(),
            otlp_endpoint=settings.otel_exporter_otlp_endpoint or None,
        )

    def _init_logging(self) -> None:
        """Set up structured logger. Uses Cloud Logging on Vertex AI; stdlib otherwise."""
        try:
            from google.cloud import logging as gcp_logging

            client = gcp_logging.Client()
            self._gcp_logger = client.logger(__name__)
            self._use_gcp_logging = True
            logger.info("Google Cloud Logging initialized")
        except Exception as exc:
            logger.warning("Cloud Logging unavailable (%s) — falling back to stdlib", exc)
            self._gcp_logger = None
            self._use_gcp_logging = False

    def register_feedback(self, feedback: dict[str, Any]) -> None:
        """Validate and persist a user feedback record."""
        feedback_obj = Feedback.model_validate(feedback)
        payload = feedback_obj.model_dump()

        if self._use_gcp_logging and self._gcp_logger:
            self._gcp_logger.log_struct(payload, severity="INFO")
        else:
            logger.info("feedback: %s", json.dumps(payload))

    def register_operations(self) -> Mapping[str, Sequence]:
        ops = super().register_operations()
        ops[""] = list(ops[""]) + ["register_feedback"]
        return ops

    def clone(self) -> "AgentEngineApp":
        attrs = self._tmpl_attrs
        return self.__class__(
            agent=copy.deepcopy(attrs.get("agent")),
            enable_tracing=attrs.get("enable_tracing"),
            session_service_builder=attrs.get("session_service_builder"),
            artifact_service_builder=attrs.get("artifact_service_builder"),
            env_vars=attrs.get("env_vars"),
        )


def deploy_agent_engine_app(
    project: str,
    location: str,
    agent_name: str,
    requirements_file: str,
    extra_packages: list[str],
    env_vars: dict[str, str],
    service_account: str,
) -> agent_engines.AgentEngine:
    """Deploy or update the agent on Vertex AI Agent Engine.

    Idempotent: if an agent with the same display_name already exists, it is
    updated in place. Otherwise a new agent is created.

    All defaults for the parameters come from settings (loaded from .env), so
    callers only need to override values they explicitly want to change.

    Args:
        project: GCP project ID.
        location: GCP region (e.g. "us-central1").
        agent_name: Display name shown in the Vertex AI console.
        requirements_file: Path to the pip requirements file.
        extra_packages: Local packages to bundle (e.g. ["./app"]).
        env_vars: Runtime environment variables injected into the agent container.
        service_account: IAM service account email; empty → Compute Engine default.

    Returns:
        The deployed (or updated) AgentEngine resource.
    """
    staging_bucket = settings.staging_bucket()

    logger.info("Ensuring staging bucket: %s", staging_bucket)
    create_bucket_if_not_exists(
        bucket_name=staging_bucket,
        project=project,
        location=location,
    )

    vertexai.init(project=project, location=location, staging_bucket=staging_bucket)

    with open(requirements_file) as fh:
        requirements = [line for line in fh.read().splitlines() if line.strip()]

    agent_app = AgentEngineApp(agent=root_agent)

    runtime_env = {
        "NUM_WORKERS": str(settings.num_workers),
        **env_vars,
    }

    agent_config: dict[str, Any] = {
        "agent_engine": agent_app,
        "display_name": agent_name,
        "description": settings.agent_description,
        "requirements": requirements,
        "extra_packages": extra_packages,
        "env_vars": runtime_env,
    }
    if service_account:
        agent_config["service_account"] = service_account

    existing = list(agent_engines.list(filter=f"display_name={agent_name}"))
    if existing:
        logger.info("Updating existing agent: %s", agent_name)
        remote_agent = existing[0].update(**agent_config)
    else:
        logger.info("Creating new agent: %s", agent_name)
        remote_agent = agent_engines.create(**agent_config)

    metadata = {
        "remote_agent_engine_id": remote_agent.resource_name,
        "deployment_timestamp": datetime.datetime.now(tz=datetime.timezone.utc).isoformat(),
        "agent_name": agent_name,
        "project": project,
        "location": location,
    }
    metadata_file = "deployment_metadata.json"
    with open(metadata_file, "w") as fh:
        json.dump(metadata, fh, indent=2)

    logger.info("Deployment metadata written to %s", metadata_file)
    return remote_agent


if __name__ == "__main__":
    import argparse

    import google.auth

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s — %(message)s")

    parser = argparse.ArgumentParser(
        description="Deploy the agent to Vertex AI Agent Engine.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--project",
        default=None,
        help="GCP project ID. Defaults to GOOGLE_CLOUD_PROJECT env var or ADC.",
    )
    parser.add_argument(
        "--location",
        default=settings.deploy_location,
        help="GCP region for the Agent Engine.",
    )
    parser.add_argument(
        "--agent-name",
        default=settings.agent_name,
        help="Display name for the agent in Vertex AI.",
    )
    parser.add_argument(
        "--requirements-file",
        default="requirements.txt",
        help="Path to pip requirements file.",
    )
    parser.add_argument(
        "--extra-packages",
        nargs="+",
        default=["./app"],
        help="Local packages to bundle with the deployment.",
    )
    parser.add_argument(
        "--service-account",
        default=settings.service_account,
        help="Service account email for the agent runtime.",
    )
    parser.add_argument(
        "--set-env-vars",
        default="",
        help="Extra runtime env vars as KEY=VALUE pairs, comma-separated.",
    )
    args = parser.parse_args()

    extra_env: dict[str, str] = {}
    if args.set_env_vars:
        for pair in args.set_env_vars.split(","):
            k, _, v = pair.partition("=")
            if k:
                extra_env[k.strip()] = v.strip()

    if not args.project:
        _, args.project = google.auth.default()

    print(
        "\n"
        "  ╔══════════════════════════════════════════════════╗\n"
        "  ║   Deploying to Vertex AI Agent Engine            ║\n"
        f"  ║   Project : {args.project:<37}║\n"
        f"  ║   Location: {args.location:<37}║\n"
        f"  ║   Agent   : {args.agent_name:<37}║\n"
        "  ╚══════════════════════════════════════════════════╝\n"
    )

    deploy_agent_engine_app(
        project=args.project,
        location=args.location,
        agent_name=args.agent_name,
        requirements_file=args.requirements_file,
        extra_packages=args.extra_packages,
        service_account=args.service_account,
        env_vars=extra_env,
    )
