from typing import Literal, Optional

from pydantic import BaseModel

from app.config import settings


class Feedback(BaseModel):
    """Structured feedback payload logged by AgentEngineApp.register_feedback()."""

    score: int | float
    text: Optional[str] = ""
    invocation_id: str
    log_type: Literal["feedback"] = "feedback"
    service_name: str = settings.service_name
    user_id: str = ""
