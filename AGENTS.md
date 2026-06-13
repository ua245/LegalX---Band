# AGENTS.md

## Cursor Cloud specific instructions

LegalX-Band is a Python 3.11+ / FastAPI app (no database). It has two runnable in-repo services plus external cloud dependencies. See `README.md` for full architecture and the management API endpoint table.

### Environment
- Dependencies are installed into a virtualenv at `.venv` by the startup update script. Activate it (`source .venv/bin/activate`) or call binaries directly (`.venv/bin/python`, `.venv/bin/uvicorn`).
- All commands must run from the repo root with the repo root on `PYTHONPATH` (e.g. `export PYTHONPATH=/workspace`). `scripts/run-api.sh` sets this automatically.
- Optional: `cp .env.example .env` and fill credentials. The app runs without `.env` (settings default to empty), but agent workers and `/agents/test-prompt` need real keys.

### SDK version gotcha (non-obvious, important)
- The agent code imports the `thenvoi` module (`backend/band/adapter_factory.py`: `from thenvoi import Agent`, `from thenvoi.adapters import LangGraphAdapter`).
- This module is provided **only by `band-sdk==0.2.11`**. The SDK was renamed in `band-sdk==1.0.0` (module `thenvoi` → `band`), so installing the latest `band-sdk` breaks the agent workers with `ModuleNotFoundError: No module named 'thenvoi'`. The update script pins `band-sdk[langgraph]==0.2.11` for this reason. The `README.md`/`Dockerfile` say `band-sdk[langgraph]` (unpinned) — that is out of date relative to the code.

### Services
- **Management API (FastAPI, port 8080)** — runnable with zero external credentials; best surface for local testing.
  - Run: `./scripts/run-api.sh` (uvicorn with `--reload`).
  - Interactive docs at `http://localhost:8080/docs`; health at `/api/v1/health`.
  - Credential-free endpoints exercise core logic: `/api/v1/agents`, `/api/v1/plans`, `/api/v1/agents/{key}/prompt`, `POST /api/v1/pipeline/route`.
  - `POST /api/v1/agents/test-prompt` and `/supervisor/start` reach external inference/Band and need real keys.
- **Agent workers (`python -m backend.run_agents`)** — the product itself; 5 Band remote agents. With no Band/inference credentials it logs missing-credential warnings and exits cleanly. A live run requires external paid accounts (Band Pro + Featherless and/or AI/ML API) reachable over the network; these cannot be mocked from this repo.

### Lint/test/build
- There is no committed lint config, automated test suite, or build step in this repo (no `pytest`, no linter config, no `Makefile`). "Build" for the app is just installing deps and running the services above. Docker is available via `docker compose up` but is not needed for local dev.
