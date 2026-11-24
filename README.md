<div align="center">

# Cloud-Native Code Execution Harness

**Stateless AI coding runtime orchestrating up to 50 concurrent agents in hardened Docker sandboxes.**

<p align="center"><img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" /> <img src="https://img.shields.io/badge/FastAPI-SSE-009688?style=flat-square&logo=fastapi&logoColor=white" /> <img src="https://img.shields.io/badge/Docker-Sandboxes-2496ED?style=flat-square&logo=docker&logoColor=white" /> <img src="https://img.shields.io/badge/React-TypeScript-61DAFB?style=flat-square&logo=react&logoColor=black" /> <img src="https://img.shields.io/badge/PostgreSQL-S3-4169E1?style=flat-square&logo=postgresql&logoColor=white" /></p>

[Architecture](#architecture) • [Security](#sandbox-hardening) • [Benchmarks](#benchmarks) • [Quickstart](#quickstart)

</div>

---

Stateless execution runtime orchestrating up to 50 concurrent AI coding agents in isolated, hardened Docker sandboxes. Runs autonomous self-correcting loops spanning code generation, shell execution, debugging, and `.tar` workspace archiving while streaming live traces to a React control plane over SSE.

---

## Highlights

| Pillar | Implementation |
| :--- | :--- |
| **Stateless Concurrency** | Orchestrates up to 50 concurrent agents via `asyncio.Semaphore(50)` and `asyncio.to_thread()` (`30/30` verified E2E, `49/50` at 50, `0` leaks) |
| **Self-Correcting Loop** | Up to 25 tool-calling iterations (`create_file`, `read_file`, `list_files`, `run_command`) feeding `stderr` back for autonomous debugging |
| **Sub-ms Warm Startup** | Cuts sandbox startup from ~513 ms cold start to `< 1 ms` using a prebuilt base image and pre-warmed container pool |
| **React SSE Control Plane** | Streams live execution traces, terminal output, and downloadable `.tar` workspace archives over Server-Sent Events |
| **BYOK Provider Panel** | Switch between OpenRouter, Gemini, OpenAI, Groq, or `.env` directly in the UI |

---

## Architecture

### Black-Box Modules
Each backend folder exposes only a thin public interface in `__init__.py`; internal `_`-prefixed files are never imported from outside.

![Modular Architecture](docs/architecture.png)

- **Swappable runtime:** Swap Docker for Firecracker/E2B inside `backend/sandbox/` only.
- **Swappable storage:** Switch local Postgres/RustFS to Neon + Cloudflare R2 via `.env` only.

### Parallel Data Flows (Vertical Slices)
Each endpoint is an independent `controller -> brain -> DB/sandbox` slice:

![Parallel Data Flows](docs/data-flows.png)

- `POST /api/send_message`: Runs the sandboxed agent loop, streams SSE traces, uploads `.tar` to S3, logs run in Postgres.
- `GET /api/projects/{run_id}/download`: Streams `runs/{run_id}/workspace.tar` from S3.

---

## Sandbox Hardening

- `network_mode="none"`: No outbound internet or lateral movement
- `UID 1000` + `cap_drop=["ALL"]` + `no-new-privileges`: Non-root, zero capabilities
- `512 MB` RAM, `0.5` vCPU, `64` PIDs, `64 MB` `tmpfs` `/workspace`: Fork-bomb and OOM safe
- `posixpath.normpath` + `readlink -f`: Blocks path traversal and symlink escapes
- `timeout 30s` + `8,000`-char cap: Prevents hung commands and log floods

---

## Benchmarks

Measured locally on Docker Desktop (`benchmark.py` and `benchmark.py --mock-llm`):

| Metric | Result |
| :--- | :--- |
| Cold container start (avg of 3) | **513 ms** (`542ms`, `528ms`, `471ms`) |
| Warm pool acquisition (avg of 3) | **< 1 ms** (sub-millisecond `asyncio.Queue` pop) |
| 10 concurrent E2E runs | **10/10 passed** in `11.25s` · `0` leaked |
| 20 concurrent E2E runs | **20/20 passed** in `28.16s` · `0` leaked |
| 30 concurrent E2E runs | **30/30 passed** in `32.16s` · `0` leaked |
| 50 concurrent E2E runs | **49/50 passed** in `46.05s` · `0` leaked |

---

## Quickstart

```bash
# 1. Build sandbox image
docker build -t ai-harness-sandbox:latest ./sandbox-image

# 2. Configure env & start local Postgres + S3 (RustFS)
cp .env.example .env
docker compose up -d

# 3. Start backend
python -m venv .venv
# Activate .venv, then:
pip install -r backend/requirements.txt
cd backend && uvicorn main:app --reload --port 8000

# 4. Start frontend (new terminal)
cd frontend && npm install && npm run dev
```

Open `http://localhost:5173`.

---

## Roadmap

- Multi-turn workspace persistence & chat history (`/get-chats`, `/create-chat`, `/get-chat-history`)
- Managed auth (Neon Auth / Better Auth)
- GitHub repo cloning & patch/PR export in `harness/`
- Firecracker / E2B microVM backend in `sandbox/`
