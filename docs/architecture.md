# Architecture

```text
+--------------------------------------------------+
|                    META-CORE                     |
|  +--------------------------------------------+  |
|  |             System 1 Neocortex             |  |
|  +---------------------+----------------------+  |
|                        |                         |
|                        v                         |
|  +--------------------------------------------+  |
|  |           System 0 Meta-Arbiter            |  |
|  |           (Entropy H(X) Sentry)            |  |
|  +---------------------+----------------------+  |
+------------------------|-------------------------+
                         | Metacognitive Pause
                         v
+--------------------------------------------------+
|             Chronos V3 Reality Filter            |
|    chronos_nexus.py  ->  chronos_logos.py        |
|                      (Huber Loss Filter)         |
+--------------------------------------------------+
```

The diagram is the **target design**. Today only the Chronos V3 Reality Filter is wired into a running
service; System 1 (Neocortex) and the Meta-Arbiter exist as protobuf contracts / libraries
(see "Implementation status" in the root README).

## Execution planes

- **Client plane (`frontend/`)** — Next.js. Article pages are rendered per request (server-side
  rendering) from the backend API. The control panel on `/` is a demo with built-in data.
- **Control plane (`backend/`)** — Express REST API; BullMQ jobs on Redis processed by a separate worker
  process; promise-based gRPC client for the Reality Filter with per-call deadlines.
- **Data plane (`core/`)** — gRPC `RealityFilter` service. Sterilizes telemetry with Huber-loss IRLS,
  computes a SHA-256 Merkle root over the raw values and signs `merkle_root || sha256(canonical_json)`
  with Ed25519.

## Request flow for `POST /api/verify`

1. Backend calls `IngestTelemetry(session_id, query_target)`.
2. If the signal is absent or `query_target == "corrupted"`, the backend returns `fail-fast`
   (no generated fallback for telemetry).
3. Backend calls `SterilizeAndAlign(raw_values, huber_delta)`.
4. Core returns a `KnowledgeObject`: object id, canonical JSON, Huber residual, Merkle root, signature.

To verify a Knowledge Object, check the Ed25519 signature over
`merkle_root_hash (utf-8) || sha256(rfc8785_canonical_json)` with the core's public key.

## Design-intent policies (not implemented yet)

These were part of the original design and are tracked here so they are not mistaken for features:

- **Linguistic Facade**: serve simulated output and block writes when DCU variance exceeds 0.65.
- **Zero Data Retention**: keep intermediate generation buffers in volatile memory only.
- **Immutable Reasoning Ledger**: append-only store of signed states.
- **Sub-100 ms fail-fast budget** for absent telemetry (not measured).
