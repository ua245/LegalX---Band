import os
from pathlib import Path

import yaml

from backend.config import ROOT, get_settings
from backend.schemas.agent_config import (
    AgentConfigEntry,
    AgentKind,
    AgentMode,
    AgentOffice,
    AgentRuntime,
    ModelTier,
    ResolvedAgentConfig,
)


def _load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def load_agent_config(config_path: Path | None = None) -> ResolvedAgentConfig:
    settings = get_settings()
    if config_path is not None:
        path = config_path
    else:
        path = Path(settings.agents_config_path)
        if not path.is_absolute():
            path = ROOT / path

    data = _load_yaml(path)
    defaults = data.get("defaults", {})
    default_max_tokens = int(defaults.get("max_tokens", 2048))
    default_temperature = float(defaults.get("temperature", 0.2))
    default_runtime = AgentRuntime(defaults.get("runtime", "langgraph"))

    agents: list[AgentConfigEntry] = []
    for key, row in (data.get("agents") or {}).items():
        band = row.get("band", {})
        tier = ModelTier(row.get("model_tier", "specialist"))

        agents.append(
            AgentConfigEntry(
                key=key,
                mention=row["mention"],
                office=AgentOffice(row["office"]),
                kind=AgentKind(row.get("kind", "specialist")),
                runtime=AgentRuntime(row.get("runtime", default_runtime.value)),
                model_tier=tier,
                enabled=bool(row.get("enabled", True)),
                mode=AgentMode(row.get("mode", "chat")),
                prompt=row["prompt"],
                capabilities=list(row.get("capabilities", [])),
                max_tokens=int(row.get("max_tokens", default_max_tokens)),
                temperature=float(row.get("temperature", default_temperature)),
                inference_model=settings.model_for_tier(tier.value),
                band_agent_id=os.getenv(band.get("agent_id_env", ""), "").strip(),
                band_api_key=os.getenv(band.get("api_key_env", ""), "").strip(),
            )
        )

    return ResolvedAgentConfig(
        defaults_max_tokens=default_max_tokens,
        defaults_temperature=default_temperature,
        agents=agents,
    )
