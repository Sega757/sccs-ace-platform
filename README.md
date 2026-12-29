# SCCS ACE Platform

[![CI](https://github.com/Sega757/sccs-ace-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/Sega757/sccs-ace-platform/actions/workflows/ci.yml)
![License](https://img.shields.io/badge/license-MIT-blue)

A three-plane reference implementation of the **SCCS** (Sovereign Cognitive Control System) idea: a
generative layer is gated by a deterministic **Reality Filter** that sterilizes outlier-heavy telemetry
with a Huber-loss estimator and signs the result as an Ed25519 **Knowledge Object**, so every verified
value can be traced to its inputs.

> Russian summary: [README.ru.md](README.ru.md) · Design notes: [docs/architecture.md](docs/architecture.md),
> [docs/theory.md](docs/theory.md)

## Architecture

```mermaid
flowchart LR
    UI[Frontend<br/>Next.js] -->|REST| API[Backend<br/>Express]
    API -->|SQL| PG[(PostgreSQL)]
    API -->|jobs| RQ[(Redis / BullMQ)]
    RQ --> W[Worker]
    W --> PG
    API -->|gRPC| CORE[Core<br/>Reality Filter]
    CORE -->|Ed25519-signed<br/>Knowledge Object| API
```

| Plane | Directory | Stack | Role |
|---|---|---|---|
| Client | `frontend/` | Next.js 16, React 19, Tailwind | Control panel and article pages |
| Control | `backend/` | Node 20, Express, BullMQ | REST API, job queue, gRPC client |
| Data / Reality Filter | `core/` | Python 3.12, gRPC, NumPy | Huber/ALS-IRLS sterilization, Merkle root, Ed25519 signing |
| Contracts | `proto/` | Protocol Buffers | Shared gRPC API definitions |
| Storage | `database/` | PostgreSQL 15+ | 10-table schema and demo seed data |

## Quick start

Requires Docker with Compose v2.

```bash
cp .env.example .env          # then set POSTGRES_PASSWORD (and ADMIN_API_KEY)
docker compose up -d --build
```

| URL | What |
|---|---|
| http://localhost:8080 | Frontend |
| http://localhost:3000/api/health | API liveness (`/api/ready` checks Postgres + Redis) |

Try the Reality Filter end to end (the admin key is the `ADMIN_API_KEY` from `.env`):

```bash
curl -s -X POST http://localhost:3000/api/verify \
  -H "x-api-key: $ADMIN_API_KEY" -H "content-type: application/json" \
  -d '{"session_id":"demo-1","query_target":"market_ticks"}'
```

Stop with `docker compose down` (add `-v` to also delete the database, Redis data and the signing key).

## Local development (without Docker)

Prerequisites: Python 3.11+, Node 20+, PostgreSQL 15+, Redis 7+.

```bash
# Core (gRPC on :50051)
python -m venv .venv && . .venv/bin/activate
pip install -e "core[dev]"
./scripts/gen_protos.sh             # generate gRPC stubs (not committed)
sccs-core --port 50051

# Backend (:3000) — set DATABASE_URL, REDIS_URL, CHRONOS_GRPC_HOST first (see .env.example)
cd backend && npm ci && npm run dev
npm run worker                      # second terminal

# Frontend (:3000 by default; use -p 8080)
cd frontend && npm ci && npm run dev -- -p 8080
```

Tests: `make test` (core pytest + backend `node --test` + frontend typecheck/lint/build).

## Implementation status

Be aware of what is real and what is a placeholder:

| Component | Status |
|---|---|
| `SterilizeAndAlign` (Huber / ALS-IRLS, Merkle root, Ed25519 signature) | Implemented, unit- and gRPC-tested |
| `IngestTelemetry` | **Simulated** feed (random walk with heavy-tailed spikes). Plug in a real adapter in `chronos_nexus.py` |
| Fail-fast "Signal Absent" | Implemented for `query_target=corrupted` and an optional simulated drop rate |
| `arbiter.py` (Shannon entropy, DCU variance) | Library with tests; **not yet called** by any service |
| `posp_consensus.py` (Proof of Sampling) | Library with tests; **not yet called** by any service |
| `neocortex_interface.proto`, `six_field_autonomy.proto` | Contracts only; no server implements them yet |
| REST API (articles, categories, metrics, logs, verify, generate) | Implemented |
| Worker (`generateArticle` job) | **Stub**: logs a job, does not call a model |
| Frontend `/[category]/[slug]` | Reads live data from the API |
| Frontend `/` (control panel) | **Demo UI with built-in sample data**; does not call the API yet |
| `config/*.json` | Reference configuration; not loaded by the code yet |

## Configuration

See [`.env.example`](.env.example). Notable variables:

| Variable | Used by | Purpose |
|---|---|---|
| `POSTGRES_PASSWORD` | compose | Required; no default on purpose |
| `ADMIN_API_KEY` | backend | Protects `/api/logs`, `/api/generate`, `/api/verify` via `x-api-key`. In production the routes are disabled (503) if unset |
| `CORS_ORIGINS` | backend | Allowed browser origins |
| `NEXT_PUBLIC_API_URL` | frontend (build time) | API URL as seen by the browser |
| `SCCS_SIGNING_KEY_PATH` | core | Ed25519 private key location (auto-created, mode 0600; mounted volume in Docker) |
| `HUBER_DELTA` | backend | Default Huber threshold (1.35) |

## Security notes

- No credentials are hard-coded; the signing key is generated at runtime, git-ignored and kept in a volume.
- Published ports are bound to `127.0.0.1`. Put a TLS-terminating reverse proxy in front for any real deployment.
- gRPC between backend and core is plaintext inside the Compose network; use mTLS / a service mesh across hosts.
- Containers run as non-root. Article media is restricted to `https` images and YouTube embeds.
- Report vulnerabilities as described in [SECURITY.md](SECURITY.md).

## Repository layout

```text
.
├── backend/        Express API + BullMQ worker       (src/, test/)
├── core/           Python Reality Filter package     (src/sccs_core/, tests/)
├── frontend/       Next.js application               (pages/, lib/, styles/)
├── proto/          gRPC contracts shared by core and backend
├── database/       schema.sql, seeds.sql
├── config/         Reference JSON configuration
├── docs/           Architecture and theory notes
├── scripts/        gen_protos.sh
└── docker-compose.yml
```

## License

[MIT](LICENSE)
