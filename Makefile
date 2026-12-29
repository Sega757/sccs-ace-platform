.PHONY: protos test lint core-test backend-test frontend-check up down

protos:
	./scripts/gen_protos.sh

core-test: protos
	cd core && python -m pytest

backend-test:
	cd backend && npm test

frontend-check:
	cd frontend && npm run typecheck && npm run lint && npm run build

test: core-test backend-test frontend-check

lint:
	cd core && ruff check . && ruff format --check .
	cd backend && npm run lint

up:
	docker compose up -d --build

down:
	docker compose down
