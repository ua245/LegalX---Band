from enum import Enum

from pydantic import BaseModel, Field


class AgentOffice(str, Enum):
    FRONT = "front_office"
    MIDDLE = "middle_office"
    BACK = "back_office"


class AgentKind(str, Enum):
    ORCHESTRATOR = "orchestrator"
    SPECIALIST = "specialist"
    BACKOFFICE = "backoffice"


class AgentMode(str, Enum):
    CHAT = "chat"
    EVENTS_ONLY = "events_only"


class ModelTier(str, Enum):
    SPECIALIST = "specialist"
    SYNTHESIS = "synthesis"


class AgentRuntime(str, Enum):
    LANGGRAPH = "langgraph"


class AgentConfigEntry(BaseModel):
    key: str
    mention: str
    office: AgentOffice
    kind: AgentKind
    runtime: AgentRuntime = AgentRuntime.LANGGRAPH
    model_tier: ModelTier = ModelTier.SPECIALIST
    enabled: bool = True
    mode: AgentMode = AgentMode.CHAT
    prompt: str
    capabilities: list[str] = Field(default_factory=list)
    max_tokens: int = 2048
    temperature: float = 0.2
    inference_model: str = ""
    band_agent_id: str = ""
    band_api_key: str = ""

    @property
    def credentials_configured(self) -> bool:
        return bool(self.band_agent_id and self.band_api_key)


class ResolvedAgentConfig(BaseModel):
    defaults_max_tokens: int = 2048
    defaults_temperature: float = 0.2
    agents: list[AgentConfigEntry] = Field(default_factory=list)

    def by_key(self, key: str) -> AgentConfigEntry | None:
        for agent in self.agents:
            if agent.key == key:
                return agent
        return None

    def by_mention(self, mention: str) -> AgentConfigEntry | None:
        normalised = mention if mention.startswith("@") else f"@{mention}"
        for agent in self.agents:
            if agent.mention == normalised:
                return agent
        return None

    def enabled_agents(self) -> list[AgentConfigEntry]:
        return [a for a in self.agents if a.enabled]

    def ready_agents(self) -> list[AgentConfigEntry]:
        return [a for a in self.enabled_agents() if a.credentials_configured]
