.PHONY: test test-backend test-frontend lint content

test: test-backend test-frontend content

test-backend:
	cd backend && python -m pytest

test-frontend:
	cd frontend && pnpm test

lint:
	cd backend && ruff check app scripts
	cd frontend && pnpm run lint && pnpm exec tsc --noEmit

content:
	python content/import.py --course sa-en --dry-run
