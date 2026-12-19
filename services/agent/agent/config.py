"""Worker config from env only (AC-4.8). Values never appear in repr, str or errors."""

import os
from collections.abc import Mapping
from dataclasses import dataclass, field

REQUIRED = (
    "LIVEKIT_URL",
    "LIVEKIT_API_KEY",
    "LIVEKIT_API_SECRET",
    "GNANI_API_KEY",
    "LLM_PROVIDER",
    "LLM_API_KEY",
    "DATABASE_URL",
)


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True)
class Config:
    livekit_url: str = field(repr=False)
    gnani_api_key: str = field(repr=False)
    llm_api_key: str = field(repr=False)
    database_url: str = field(repr=False)
    agent_name: str = "intervox"
    llm_model: str = "mistral-small-latest"


def load(env: Mapping[str, str] = os.environ) -> Config:
    missing = [k for k in REQUIRED if not env.get(k, "").strip()]
    if missing:
        raise ConfigError("missing env: " + ", ".join(missing))
    if env["LLM_PROVIDER"] != "mistral":
        raise ConfigError("LLM_PROVIDER must be 'mistral'")
    return Config(
        livekit_url=env["LIVEKIT_URL"],
        gnani_api_key=env["GNANI_API_KEY"],
        llm_api_key=env["LLM_API_KEY"],
        database_url=env["DATABASE_URL"],
        agent_name=env.get("AGENT_NAME") or "intervox",
        llm_model=env.get("LLM_MODEL") or "mistral-small-latest",
    )
