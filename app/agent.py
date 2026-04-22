import os

from app.config import settings
from app.agents.principal import principal_agent

os.environ.setdefault("GOOGLE_CLOUD_PROJECT", settings.effective_project())
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", settings.google_cloud_location)
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", settings.google_genai_use_vertexai)

root_agent = principal_agent
