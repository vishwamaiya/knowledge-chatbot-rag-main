"""Request and response bodies of the deployments API."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class DeploymentCreate(BaseModel):
    """Only the persona comes from the client: the owner, the embed key and the limits are set by the server."""

    model_config = ConfigDict(extra="forbid")

    persona_name: RequiredText
    persona_system_prompt: RequiredText


class DeploymentSummary(BaseModel):
    id: str
    persona_name: str
    created_at: str


class DeploymentOut(BaseModel):
    id: str
    persona_name: str
    persona_system_prompt: str
    embed_key: str
    max_history_turns: int
    rate_limit_per_minute: int
    created_at: str
