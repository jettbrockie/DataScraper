.PHONY: dev scraper app install build docker docker-down migrate lint typecheck test clean

# ── Dev ───────────────────────────────────────────────────────────────────────

dev:
	@echo "Starting scraper + app in parallel..."
	@make -j2 scraper app

scraper:
	cd scraper && uvicorn api:app --host 0.0.0.0 --port 8000 --reload

app:
	cd app && npm run dev

# ── Install ───────────────────────────────────────────────────────────────────

install:
	pip install -r scraper/requirements.txt
	cd app && npm install

# ── Build ─────────────────────────────────────────────────────────────────────

build:
	cd app && npm run build

# ── Docker ────────────────────────────────────────────────────────────────────

docker:
	docker compose up --build

docker-down:
	docker compose down

# ── Database / Supabase ───────────────────────────────────────────────────────

migrate:
	@if [ -z "$(SUPABASE_DB_URL)" ]; then \
		echo "Set SUPABASE_DB_URL first."; exit 1; \
	fi
	psql "$(SUPABASE_DB_URL)" -f supabase/schema.sql

# ── Quality ───────────────────────────────────────────────────────────────────

lint:
	cd app && npm run lint
	cd scraper && python -m ruff check .

typecheck:
	cd app && npm run typecheck

test:
	cd scraper && python -m pytest -q

# ── Misc ──────────────────────────────────────────────────────────────────────

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null; true
	find . -name "*.pyc" -delete 2>/dev/null; true
	rm -rf app/.next app/node_modules/.cache
