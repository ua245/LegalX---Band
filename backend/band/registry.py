from backend.band.config_loader import load_agent_config
from backend.plans import band_limits, featherless_limits
from backend.prompts.loader import PromptLoader
from backend.schemas.agent_config import AgentConfigEntry, ResolvedAgentConfig


class AgentRegistry:
    def __init__(self, config: ResolvedAgentConfig | None = None) -> None:
        self.config = config or load_agent_config()
        self.prompts = PromptLoader()

    def reload(self) -> None:
        self.config = load_agent_config()

    def all(self) -> list[AgentConfigEntry]:
        return list(self.config.agents)

    def enabled(self) -> list[AgentConfigEntry]:
        return self.config.enabled_agents()

    def ready(self) -> list[AgentConfigEntry]:
        return self.config.ready_agents()

    def get(self, key: str) -> AgentConfigEntry | None:
        return self.config.by_key(key)

    def get_by_mention(self, mention: str) -> AgentConfigEntry | None:
        return self.config.by_mention(mention)

    def system_prompt(self, agent: AgentConfigEntry) -> str:
        return self.prompts.load_agent_prompt(agent)

    def validate_plan_limits(self) -> list[str]:
        warnings: list[str] = []
        band = band_limits()
        max_agents = int(band.get("max_remote_agents", 40))
        enabled = len(self.enabled())
        if enabled > max_agents:
            warnings.append(f"Enabled agents ({enabled}) exceed Band {band.get('plan', 'pro')} limit ({max_agents})")

        feather = featherless_limits()
        max_parallel = int(feather.get("max_parallel_inference", 2))
        specialists = sum(1 for a in self.enabled() if a.model_tier.value == "specialist" and a.mode.value == "chat")
        if specialists > max_parallel + 1:
            warnings.append(
                f"Feather Premium allows {max_parallel} parallel specialist calls; "
                f"Phases 2+3 must not exceed this."
            )
        return warnings

    def status_summary(self) -> dict:
        enabled = self.enabled()
        ready = self.ready()
        return {
            "total": len(self.config.agents),
            "enabled": len(enabled),
            "credentials_ready": len(ready),
            "plan_warnings": self.validate_plan_limits(),
            "missing_credentials": [
                {"key": a.key, "mention": a.mention}
                for a in enabled
                if not a.credentials_configured
            ],
        }

    def to_api_list(self) -> list[dict]:
        return [
            {
                "key": a.key,
                "mention": a.mention,
                "office": a.office.value,
                "kind": a.kind.value,
                "model_tier": a.model_tier.value,
                "inference_model": a.inference_model,
                "mode": a.mode.value,
                "enabled": a.enabled,
                "credentials_configured": a.credentials_configured,
            }
            for a in self.config.agents
        ]
