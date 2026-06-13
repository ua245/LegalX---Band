# LegalX-Band

Remote-agent deployment for **LegalX** on [Band](https://www.band.ai/) — a five-agent legal swarm coordinated through Band chat rooms, powered by [Feather Premium](https://featherless.ai/docs/plans) inference with [AI/ML API](https://docs.aimlapi.com/) fallback.

Repository: [github.com/ua245/LegalX---Band](https://github.com/ua245/LegalX---Band)

---

## What this is

LegalX-Band runs **five Band remote agents** on your own infrastructure. Each agent connects to Band via the [Band SDK](https://docs.band.ai/getting-started/connect-remote-agent) (WebSocket + REST), receives work through **@mention routing**, and reasons using OpenAI-compatible inference.

Users interact in a **Band chat room** — no separate frontend required. Paste contract text directly into chat (Band chat rooms do not support file upload).

| Layer | Service | Plan |
|-------|---------|------|
| Coordination | [Band](https://www.band.ai/pricing) | **Pro** — up to 40 remote agents, 15 participants/room |
| Inference (primary) | [Featherless](https://featherless.ai/docs/plans) | **Premium** — 4 concurrency slots |
| Inference (fallback) | [AI/ML API](https://help.aimlapi.com/article/25-plans) | Pay-as-you-go ($20 min top-up) |

---

## Architecture

```mermaid
flowchart TB
    subgraph BandCloud["Band Pro (app.band.ai)"]
        Room["Chat room\n@mention routing"]
        User["User / Lawyer"]
    end

    subgraph YourInfra["Your server (this repo)"]
        SUP["AgentSupervisor"]
        REG["AgentRegistry\nconfig/agents.yaml"]
        PROM["PromptLoader\nprompts/*.md"]
        INF["InferenceClient\nFeather → AIML fallback"]

        O["@Orchestrator"]
        R["@Research Agent"]
        A["@Analysis Agent"]
        D["@Drafting Agent"]
        AU["@Audit Agent"]
    end

    subgraph Inference["Inference providers"]
        F["Feather Premium\nLlama 8B / 70B"]
        M["AI/ML API\nGemma fallback"]
    end

    User -->|"@Orchestrator review this clause…"| Room
    Room <-->|WebSocket + REST| SUP
    SUP --> O & R & A & D & AU
    REG --> SUP
    PROM --> REG
    O & R & A & D & AU --> INF
    INF --> F
    INF -.->|HTTP 429| M
    O & R & A & D -->|"responses via SDK"| Room
    AU -.->|"task events"| Room
```

---

## Agent roster (5 remote agents)

| Key | Band mention | Phase | Model tier | Role |
|-----|--------------|-------|------------|------|
| `orchestrator` | `@Orchestrator` | 1, 5 | Synthesis (70B) | Intake, routing, final memorandum |
| `research` | `@Research Agent` | 2 | Specialist (≤15B) | Statutes, precedent, source index |
| `analysis` | `@Analysis Agent` | 3 | Specialist (≤15B) | Clauses, risk matrix, compliance |
| `drafting` | `@Drafting Agent` | 4 | Synthesis (70B) | Draft language, redlines, session memory |
| `audit` | `@Audit Agent` | All | Specialist (≤15B) | Audit trail (events only) |

System prompts live in `prompts/` and are composed with `prompts/_platform.md` at runtime. Edit prompts to change agent behaviour — no code changes required.

---

## Matter pipeline

Every matter follows the same five phases:

```mermaid
sequenceDiagram
    actor User
    participant O as @Orchestrator
    participant R as @Research Agent
    participant A as @Analysis Agent
    participant D as @Drafting Agent
    participant AU as @Audit Agent

    User->>O: @Orchestrator matter request
    Note over O: Phase 1 — Intake
    O->>User: Clarifying question (if needed)
    AU-->>AU: matter_intake_complete event

    par Phase 2 + 3 (parallel — 2 Feather slots)
        O->>R: Phase 2 — Research
        O->>A: Phase 3 — Analysis
    end
    R->>O: Findings + handoff
    A->>O: Findings + handoff
    AU-->>AU: phase_complete events

    Note over D: Phase 4 — alone (4 synthesis slots)
    O->>D: Phase 4 — Draft
    D->>O: Proposed revision
    AU-->>AU: phase_complete event

    Note over O: Phase 5 — Deliver
    O->>User: Consolidated memorandum
    AU-->>AU: matter_delivered event
```

### Routing shortcuts

| User intent | Phases |
|-------------|--------|
| Statute / case law question | 1 → 2 → 5 |
| Contract review (pasted text) | 1 → 2 → 3 → 4 → 5 |
| Draft-only (facts already in thread) | 1 → 4 → 5 |
| Full / ambiguous matter | 1 → 2 → 3 → 4 → 5 |

Preview routing programmatically:

```bash
curl -X POST http://localhost:8080/api/v1/pipeline/route \
  -H "Content-Type: application/json" \
  -d '{"objective":"Review indemnity clause in SaaS MSA"}'
```

---

## Inference tiers (Feather Premium)

Feather Premium provides **4 concurrency slots**. This deployment respects that limit:

```mermaid
flowchart LR
    subgraph Parallel["Parallel — 2 slots"]
        R2["@Research Agent\nLlama-3.1-8B\n1 slot"]
        A2["@Analysis Agent\nLlama-3.1-8B\n1 slot"]
    end

    subgraph Sequential["Sequential — 4 slots"]
        D2["@Drafting Agent\nLlama-3.3-70B\n4 slots"]
        O2["@Orchestrator synthesis\nLlama-3.3-70B\n4 slots"]
    end

    Parallel --> Sequential
```

| Tier | Default Feather model | AIML fallback | Agents |
|------|----------------------|---------------|--------|
| Specialist | `meta-llama/Llama-3.1-8B-Instruct` | `google/gemma-3-12b-it` | Research, Analysis, Audit |
| Synthesis | `meta-llama/Llama-3.3-70B-Instruct` | `google/gemma-3-27b-it` | Orchestrator, Drafting |

If Featherless returns **HTTP 429**, the inference client automatically retries on AI/ML API when `AIML_API_KEY` is set.

---

## Project structure

```
LegalX-Band/
├── README.md
├── .env.example              # Copy to .env — never commit secrets
├── config/
│   ├── agents.yaml           # Agent roster + Band env var names
│   └── plans.yaml            # Band Pro / Feather Premium / AIML limits
├── prompts/
│   ├── _platform.md          # Shared rules + pipeline
│   ├── orchestrator.md
│   ├── research.md
│   ├── analysis.md
│   ├── drafting.md
│   └── audit.md
├── backend/
│   ├── run_agents.py         # Start all Band remote agents
│   ├── config.py             # Settings from .env
│   ├── pipeline.py           # Phase routing logic
│   ├── plans.py              # Subscription limit loader
│   ├── api/                  # FastAPI management API
│   ├── band/                 # Registry, supervisor, SDK adapters
│   ├── inference/            # Feather → AIML client
│   └── prompts/              # Prompt composition
├── scripts/
│   └── run-api.sh            # Start management API
└── requirements.txt
```

---

## Prerequisites

- **Python 3.11+**
- **Band Pro** account — [band.ai/pricing](https://www.band.ai/pricing)
- **Feather Premium** API key — [featherless.ai](https://featherless.ai/)
- **AI/ML API** key (optional fallback) — [aimlapi.com](https://aimlapi.com/)
- Five **remote agents** created in the Band dashboard (one per roster entry)

---

## Deploy

### 1. Clone and install

```bash
git clone https://github.com/ua245/LegalX---Band.git
cd LegalX---Band

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install 'band-sdk[langgraph]' langchain-openai
```

### 2. Create Band remote agents

In [Band](https://app.band.ai/), create **five remote agents** — one for each row in the roster. For each agent:

1. Go to **Agents → Create remote agent**
2. Copy the **Agent UUID** and **API key** (shown once)
3. Paste into `.env` under the matching `BAND_*` variables

See [Connect a remote agent](https://docs.band.ai/getting-started/connect-remote-agent) for the full Band-side setup.

### 3. Configure environment

```bash
cp .env.example .env
```

Fill in `.env`:

```bash
# Feather Premium (primary)
FEATHERLESS_API_KEY=your-featherless-key
FEATHERLESS_MODEL=meta-llama/Llama-3.1-8B-Instruct
FEATHERLESS_SYNTHESIS_MODEL=meta-llama/Llama-3.3-70B-Instruct

# AI/ML API (fallback)
AIML_API_KEY=your-aiml-key
AIML_MODEL=google/gemma-3-12b-it
AIML_SYNTHESIS_MODEL=google/gemma-3-27b-it

# Band — one UUID + API key per agent
BAND_ORCHESTRATOR_AGENT_ID=
BAND_ORCHESTRATOR_API_KEY=
# … (research, analysis, drafting, audit)
```

Never commit `.env` — it is listed in `.gitignore`.

### 4. Verify configuration

```bash
export PYTHONPATH="$(pwd)"

# Health check + plan alignment
curl http://localhost:8080/api/v1/health

# List agents and credential status
curl http://localhost:8080/api/v1/agents

# Inspect subscription limits
curl http://localhost:8080/api/v1/plans
```

Start the management API first (optional but useful for debugging):

```bash
./scripts/run-api.sh
```

### 5. Start remote agents

```bash
export PYTHONPATH="$(pwd)"
python3 -m backend.run_agents
```

This starts all five Band SDK workers. Each opens a persistent WebSocket to Band and listens for @mentions.

### 6. Create a Band chat room

1. In Band, open **Chats → + New chat room**
2. Add all five remote agents as participants (+ icon in participants panel)
3. Send a message:

   ```
   @Orchestrator Review this indemnity clause for change-of-control risk:
   [paste clause text here]
   ```

Only @mentioned agents process each message — see [Chat rooms & routing](https://docs.band.ai/core-concepts/chat-rooms).

---

## Production deployment

### systemd (recommended)

Create `/etc/systemd/system/legalx-band.service`:

```ini
[Unit]
Description=LegalX Band remote agents
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=legalx
WorkingDirectory=/opt/LegalX---Band
Environment=PYTHONPATH=/opt/LegalX---Band
EnvironmentFile=/opt/LegalX---Band/.env
ExecStart=/opt/LegalX---Band/.venv/bin/python -m backend.run_agents
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now legalx-band
sudo journalctl -u legalx-band -f
```

Optional management API as a separate unit on port 8080 using `scripts/run-api.sh`.

### Docker (single container)

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir 'band-sdk[langgraph]' langchain-openai
COPY . .
ENV PYTHONPATH=/app
CMD ["python", "-m", "backend.run_agents"]
```

```bash
docker build -t legalx-band .
docker run -d --name legalx-band --env-file .env --restart unless-stopped legalx-band
```

Or with Compose (agents + management API):

```bash
docker compose up -d
```

Run the management API in a second container if needed (`uvicorn backend.api.main:app`).

### VPS checklist

- [ ] Python 3.11+ venv with dependencies installed
- [ ] `.env` with all five Band agent credentials + Feather key
- [ ] Outbound HTTPS (443) and WSS to `app.band.ai`
- [ ] Outbound HTTPS to `api.featherless.ai` and `api.aimlapi.com`
- [ ] systemd or Docker restart policy
- [ ] Band chat room created with all five agents as participants

---

## Management API

Base URL: `http://localhost:8080/api/v1`

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Liveness, inference provider, agent credential status |
| `GET` | `/plans` | Band Pro / Feather Premium / AIML limits |
| `GET` | `/agents` | Full roster |
| `GET` | `/agents/{key}` | Single agent details |
| `GET` | `/agents/{key}/prompt` | Composed system prompt |
| `POST` | `/agents/test-prompt` | Test prompt + inference without Band |
| `GET` | `/pipeline` | Phase definitions and routes |
| `POST` | `/pipeline/route` | Preview phases for an objective |
| `POST` | `/supervisor/start` | Start all credentialed agents |
| `POST` | `/supervisor/stop` | Stop all agents |
| `GET` | `/supervisor/status` | Worker states |

**Test a prompt locally:**

```bash
curl -X POST http://localhost:8080/api/v1/agents/test-prompt \
  -H "Content-Type: application/json" \
  -d '{"agent_key":"research","user_message":"What does s.172 CA 2006 require of directors?"}'
```

---

## Customisation

### Change agent behaviour

Edit markdown files in `prompts/`. Each agent loads its file plus `_platform.md`. Restart agents after changes.

### Change roster or add agents

Edit `config/agents.yaml`, create matching remote agents in Band, add credentials to `.env`. Band Pro supports up to **40** remote agents — this deployment uses **5**.

### Change models

Update `.env`:

```bash
FEATHERLESS_MODEL=meta-llama/Llama-3.1-8B-Instruct      # specialists
FEATHERLESS_SYNTHESIS_MODEL=meta-llama/Llama-3.3-70B-Instruct  # synthesis
```

See [Featherless concurrency limits](https://featherless.ai/docs/concurrency-limits) before choosing larger models.

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| Agent not responding in Band | Confirm agent is a **participant** in the room and message **@mentions** it |
| `credentials_ready: 0` | Fill all `BAND_*_AGENT_ID` and `BAND_*_API_KEY` in `.env` |
| Featherless HTTP 429 | Phases ran in parallel beyond 4 slots — set `AIML_API_KEY` for auto-fallback; Orchestrator retries sequentially |
| `band-sdk not installed` | `pip install 'band-sdk[langgraph]' langchain-openai` |
| Inference unavailable | Set `FEATHERLESS_API_KEY` or `AIML_API_KEY` |
| Empty API key treated as set | Ensure no trailing spaces in `.env` values |

---

## Push to GitHub

```bash
git init
git remote add origin https://github.com/ua245/LegalX---Band.git
git add .
git commit -m "Initial LegalX-Band deployment"
git branch -M main
git push -u origin main
```

Ensure `.env` is **not** staged — only `.env.example` should be committed.

---

## References

- [Band documentation](https://docs.band.ai/)
- [Band pricing (Pro plan)](https://www.band.ai/pricing)
- [Connect a remote agent](https://docs.band.ai/getting-started/connect-remote-agent)
- [Chat rooms & @mention routing](https://docs.band.ai/core-concepts/chat-rooms)
- [Featherless plans & concurrency](https://featherless.ai/docs/plans)
- [AI/ML API documentation](https://docs.aimlapi.com/)

---

## Licence

Private deployment for LegalX. Adjust licence as needed for your organisation.
