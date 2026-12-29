# sccs-core

Python data plane of the SCCS / ACE platform.

- `chronos_nexus` — gRPC server (`RealityFilter` service, port 50051)
- `chronos_logos` — Huber-loss (ALS-IRLS) noise sterilization, Merkle root, Ed25519 signing
- `arbiter` — Shannon entropy / DCU monitor (library, not wired into the gRPC server yet)
- `posp_consensus` — Proof of Sampling challenge logic (library, not wired into the gRPC server yet)

Run `make core-test` from the repository root. See the root `README.md`.
