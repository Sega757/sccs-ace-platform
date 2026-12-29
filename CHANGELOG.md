# Changelog

All notable changes to this project are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [3.2.0] - 2026-10-22

Repackaged to a standard multi-service layout. Algorithms are unchanged; the fixes below are for things
that were broken or unsafe.

### Fixed
- Backend Docker image could not start: it loaded `../sccs_core/protos/`, which is outside its build
  context. Protos now live in `/proto` and are copied into the image.
- `frontend/lib/renderer.ts` contained JSX in a `.ts` file (did not compile); now `renderer.tsx`.
- `NEXT_PUBLIC_API_URL=http://backend:3000/api` was baked into the browser bundle and unreachable from
  user browsers. Split into `NEXT_PUBLIC_API_URL` (browser) and `API_URL` (server-side rendering).
- BullMQ worker used a Redis connection without `maxRetriesPerRequest: null`.
- `arbiter.calculate_dcu_variance` raised on NumPy array input (`if embeddings`).
- `database/seeds.sql` was never loaded by Docker Compose.
- Compose passed `HUBER_DELTA` / `ENTROPY_TAU_HIGH` to a service that never read them.
- `aspect-w-16` Tailwind classes without the plugin; replaced with `aspect-video`.

### Security
- Removed hard-coded database credentials (compose, backend, core). `POSTGRES_PASSWORD` is required.
- Ed25519 signing key is no longer written to the process working directory; configurable path,
  mode `0600`, git-ignored, persisted in a Docker volume. Importing the module no longer touches disk.
- Added `helmet`, restricted CORS, rate limiting, request validation, JSON size limit, error handler.
- `/api/logs`, `/api/generate`, `/api/verify` protected by `ADMIN_API_KEY` (disabled in production if unset).
- Public API returns only `published` articles; all SQL is parameterized.
- Frontend renders only `https` images and YouTube (nocookie) embeds.
- Containers run as non-root; Postgres/Redis/API ports bound to `127.0.0.1`.
- Upgraded Next.js 14.0.1 → 16.x / React 19 (the 14.x line is end-of-life with unpatched advisories); `npm audit` reports 0 vulnerabilities. `next lint` was replaced by the ESLint CLI (flat config).

### Added
- `docker-compose` services: `worker`, health checks, named volumes, Redis persistence.
- `core/` as an installable Python package with gRPC health service, graceful shutdown, logging.
- Tests: 25 Python (incl. gRPC end-to-end), 13 backend; frontend typecheck/lint/build in CI.
- GitHub Actions CI, Dependabot, Makefile, `.env.example`, LICENSE, SECURITY, CONTRIBUTING.
- Database indexes and integrity constraints.

### Changed
- `IngestTelemetry` simulated drop is now opt-in (`SIMULATED_DROP_RATE`, default `0`) instead of a
  hard-coded 5% random failure. The feed is documented as simulated.
- Directory layout: `sccs_core/` → `core/src/sccs_core/`, `sccs_core/protos/` → `proto/`.

### Known issues
- PoSP challenge-probability formula in code differs from the one in the original README
  (see `docs/theory.md`).
- Frontend `/` is a demo UI with embedded data; worker is a stub; Arbiter and PoSP are not wired in.
