from pathlib import Path

from backend.config import PROMPTS_DIR
from backend.schemas.agent_config import AgentConfigEntry

_PLATFORM_FILE = "_platform.md"


class PromptLoader:
    """Compose full system prompts from platform shell + agent-specific prompt file."""

    def __init__(self, prompts_dir: Path | None = None) -> None:
        self.prompts_dir = prompts_dir or PROMPTS_DIR
        self._platform = self._read(_PLATFORM_FILE)

    def _read(self, filename: str) -> str:
        path = self.prompts_dir / filename
        if not path.exists():
            return ""
        return path.read_text(encoding="utf-8").strip()

    def load_agent_prompt(self, agent: AgentConfigEntry) -> str:
        """Return the complete system prompt for an agent."""
        body = self._read(agent.prompt)
        parts = [self._platform, body]
        phase_hint = self._phase_hint(agent.key)
        if phase_hint:
            parts.append(phase_hint)
        if agent.capabilities:
            caps = ", ".join(agent.capabilities)
            parts.append(f"## Registered capabilities\n{caps}")
        if agent.mode.value == "events_only":
            parts.append(
                "## Operating mode\nPrefer Band **events** (`task`, `tool_call`) over long "
                "text replies unless explicitly @mentioned."
            )
        return "\n\n---\n\n".join(p for p in parts if p)

    @staticmethod
    def _phase_hint(key: str) -> str:
        hints = {
            "orchestrator": "## Your pipeline phases\nYou own **Phase 1 (Intake)** and **Phase 5 (Deliver)**.",
            "research": "## Your pipeline phase\nYou own **Phase 2 (Research)** exclusively.",
            "analysis": "## Your pipeline phase\nYou own **Phase 3 (Analysis)** exclusively.",
            "drafting": "## Your pipeline phase\nYou own **Phase 4 (Draft)** exclusively.",
            "audit": "## Your pipeline role\nYou audit **all phases (1–5)** via events.",
        }
        return hints.get(key, "")

    def load_raw(self, filename: str) -> str:
        return self._read(filename)
