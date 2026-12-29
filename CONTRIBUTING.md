# Contributing

1. Set up as described in the README ("Local development").
2. Run `make test` and `make lint` before pushing; CI runs the same checks.
3. Python: `ruff` (lint + format). Node: `eslint`. TypeScript is `strict`.
4. Change `proto/*.proto` → run `./scripts/gen_protos.sh`; generated stubs are not committed.
5. Update `CHANGELOG.md` for user-visible changes.
