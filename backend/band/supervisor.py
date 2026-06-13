import asyncio
import logging
from enum import Enum
from typing import Any

from backend.band.adapter_factory import create_band_agent
from backend.band.registry import AgentRegistry
from backend.schemas.agent_config import AgentConfigEntry

logger = logging.getLogger(__name__)


class AgentRunState(str, Enum):
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    FAILED = "failed"


class AgentWorker:
    """Wraps a single Band remote-agent lifecycle."""

    def __init__(self, agent: AgentConfigEntry, registry: AgentRegistry) -> None:
        self.agent = agent
        self.registry = registry
        self.state = AgentRunState.STOPPED
        self.error: str | None = None
        self._task: asyncio.Task[None] | None = None
        self._band_agent: Any = None

    async def start(self) -> None:
        if self._task and not self._task.done():
            return

        self.state = AgentRunState.STARTING
        self.error = None
        self._task = asyncio.create_task(self._run(), name=f"band-agent-{self.agent.key}")

    async def stop(self) -> None:
        if self._band_agent is not None:
            try:
                await self._band_agent.stop()
            except Exception as exc:  # noqa: BLE001
                logger.debug("Stop %s: %s", self.agent.key, exc)
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self.state = AgentRunState.STOPPED

    async def _run(self) -> None:
        try:
            system_prompt = self.registry.system_prompt(self.agent)
            self._band_agent = create_band_agent(self.agent, system_prompt)
            self.state = AgentRunState.RUNNING
            logger.info("Band agent running: %s (%s)", self.agent.key, self.agent.mention)
            await self._band_agent.run()
        except ImportError as exc:
            self.state = AgentRunState.FAILED
            self.error = f"band-sdk not installed: {exc}"
            logger.error("%s — pip install 'band-sdk[langgraph,pydantic-ai,crewai]'", self.error)
        except Exception as exc:  # noqa: BLE001
            self.state = AgentRunState.FAILED
            self.error = str(exc)
            logger.exception("Agent %s failed", self.agent.key)

    def status(self) -> dict[str, Any]:
        return {
            "key": self.agent.key,
            "mention": self.agent.mention,
            "state": self.state.value,
            "error": self.error,
            "credentials_configured": self.agent.credentials_configured,
        }


class AgentSupervisor:
    """
    Loads config/agents.yaml, validates credentials, and runs all ready agents
    as concurrent Band remote-agent workers.
    """

    def __init__(self, registry: AgentRegistry | None = None) -> None:
        self.registry = registry or AgentRegistry()
        self._workers: dict[str, AgentWorker] = {}

    def refresh_registry(self) -> None:
        self.registry.reload()

    async def start_all(self, *, only_ready: bool = True) -> dict[str, Any]:
        agents = self.registry.ready() if only_ready else self.registry.enabled()
        started: list[str] = []
        skipped: list[str] = []

        for agent in self.registry.enabled():
            if only_ready and not agent.credentials_configured:
                skipped.append(agent.key)
                continue

            worker = self._workers.get(agent.key) or AgentWorker(agent, self.registry)
            self._workers[agent.key] = worker
            await worker.start()
            started.append(agent.key)

        return {"started": started, "skipped_missing_credentials": skipped}

    async def stop_all(self) -> None:
        await asyncio.gather(*[w.stop() for w in self._workers.values()])

    def worker_status(self) -> list[dict[str, Any]]:
        return [w.status() for w in self._workers.values()]

    def summary(self) -> dict[str, Any]:
        base = self.registry.status_summary()
        base["workers"] = self.worker_status()
        return base
