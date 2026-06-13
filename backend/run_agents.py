#!/usr/bin/env python3
"""Start 5 Band Pro remote agents (Feather Premium + AIML fallback)."""
from __future__ import annotations

import asyncio
import logging
import signal

from backend.band.registry import AgentRegistry
from backend.band.supervisor import AgentSupervisor

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
logger = logging.getLogger(__name__)


async def main() -> None:
    registry = AgentRegistry()
    summary = registry.status_summary()

    for warning in summary.get("plan_warnings", []):
        logger.warning("Plan: %s", warning)

    logger.info(
        "Band Pro roster: %d agents, %d credentialed",
        summary["enabled"],
        summary["credentials_ready"],
    )

    if summary["missing_credentials"]:
        for row in summary["missing_credentials"]:
            logger.warning("Missing Band credentials: %s", row["key"])

    supervisor = AgentSupervisor(registry)
    result = await supervisor.start_all(only_ready=True)

    if not result["started"]:
        logger.error("No agents started — set FEATHERLESS_API_KEY or AIML_API_KEY + Band credentials")
        return

    logger.info("Running: %s", result["started"])

    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)
    await stop.wait()

    await supervisor.stop_all()


if __name__ == "__main__":
    asyncio.run(main())
